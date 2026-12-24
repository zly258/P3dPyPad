using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Threading;
using System.Windows.Forms;

namespace P3dPyPad
{
    // The AutoCAD API stays on its command thread. Only the progress UI has its own STA message loop
    // so the topmost loading card appears immediately and keeps repainting smoothly during long copies
    // and PLANTREGISTERCUSTOMSCRIPTS without blocking or being frozen by the CAD main thread.
    internal sealed class DeployProgress : IDisposable
    {
        private readonly Stopwatch elapsed = Stopwatch.StartNew();
        private readonly Thread worker;
        private readonly object logLock = new object();
        private readonly ManualResetEventSlim shownEvent = new ManualResetEventSlim(false);
        private Form activeForm;
        private volatile string status = "准备部署...";
        private volatile int percent;
        private volatile bool done;
        private int disposed;

        public readonly string LogPath = Path.Combine(
            Path.GetTempPath(),
            "P3dPyPad-deploy-" + DateTime.Now.ToString("yyyyMMdd-HHmmss-fff") + ".log");

        public DeployProgress()
        {
            worker = new Thread(Show) { IsBackground = true, Name = "P3dPyPad Deploy UI" };
            worker.SetApartmentState(ApartmentState.STA);
            worker.Start();
            // Briefly wait so the window handle is created before work starts, without ever blocking long.
            shownEvent.Wait(400);
        }

        public void Report(int value, string text)
        {
            if (value < 0) value = 0;
            if (value > 100) value = 100;

            // Enforce monotonic non-decreasing progress across all stages.
            int current = percent;
            while (value > current)
            {
                int prev = Interlocked.CompareExchange(ref percent, value, current);
                if (prev == current) break;
                current = prev;
            }

            if (!string.IsNullOrWhiteSpace(text))
            {
                status = text;
            }

            lock (logLock)
            {
                try
                {
                    File.AppendAllText(
                        LogPath,
                        string.Format("{0:HH:mm:ss.fff} [{1,3}%] {2}{3}", DateTime.Now, percent, status, Environment.NewLine));
                }
                catch (Exception ex)
                {
                    Trace.WriteLine(ex);
                }
            }
        }

        private void Show()
        {
            try
            {
                if (done)
                {
                    shownEvent.Set();
                    return;
                }

                using (var form = new Form
                {
                    Text = LocalizationManager.IsChinese ? "P3dPyPad · 一键部署中..." : "P3dPyPad · Deploying...",
                    ClientSize = new Size(580, 166),
                    StartPosition = FormStartPosition.CenterScreen,
                    FormBorderStyle = FormBorderStyle.FixedDialog,
                    MaximizeBox = false,
                    MinimizeBox = false,
                    ControlBox = false,
                    ShowInTaskbar = true,
                    TopMost = true
                })
                using (var timer = new System.Windows.Forms.Timer { Interval = 90 })
                {
                    var stage = new Label
                    {
                        Left = 18,
                        Top = 16,
                        Width = 544,
                        Height = 26,
                        AutoEllipsis = true,
                        Text = status
                    };
                    var bar = new ProgressBar
                    {
                        Left = 18,
                        Top = 48,
                        Width = 544,
                        Height = 20,
                        Minimum = 0,
                        Maximum = 100,
                        Style = ProgressBarStyle.Continuous,
                        Value = ClampPercent(percent)
                    };
                    var time = new Label
                    {
                        Left = 18,
                        Top = 80,
                        Width = 544,
                        Height = 22,
                        Text = FormatStats(ClampPercent(percent))
                    };
                    var log = new TextBox
                    {
                        Left = 18,
                        Top = 112,
                        Width = 544,
                        Text = LogPath,
                        ReadOnly = true
                    };
                    form.Controls.AddRange(new Control[] { stage, bar, time, log });

                    form.Shown += (sender, args) =>
                    {
                        activeForm = form;
                        shownEvent.Set();
                        if (done && !form.IsDisposed)
                        {
                            form.Close();
                        }
                    };
                    form.FormClosed += (sender, args) =>
                    {
                        activeForm = null;
                        timer.Stop();
                    };

                    timer.Tick += (sender, args) =>
                    {
                        if (done)
                        {
                            timer.Stop();
                            if (!form.IsDisposed)
                            {
                                form.Close();
                            }
                            return;
                        }

                        var p = ClampPercent(percent);
                        var s = status;
                        if (!string.Equals(stage.Text, s, StringComparison.Ordinal))
                        {
                            stage.Text = s;
                        }
                        if (bar.Value != p)
                        {
                            bar.Value = p;
                        }
                        time.Text = FormatStats(p);
                    };

                    timer.Start();
                    System.Windows.Forms.Application.Run(form);
                }
            }
            catch (Exception ex)
            {
                Trace.WriteLine(ex);
            }
            finally
            {
                activeForm = null;
                shownEvent.Set();
            }
        }

        private string FormatStats(int p)
        {
            return LocalizationManager.IsChinese
                ? string.Format("阶段进度 {0}%     已用 {1:0.0} 秒     日志路径：", p, elapsed.Elapsed.TotalSeconds)
                : string.Format("Progress {0}%     Elapsed {1:0.0}s     Log file:", p, elapsed.Elapsed.TotalSeconds);
        }

        private static int ClampPercent(int value)
        {
            if (value < 0) return 0;
            if (value > 100) return 100;
            return value;
        }

        public void Dispose()
        {
            if (Interlocked.Exchange(ref disposed, 1) != 0)
            {
                return;
            }

            done = true;

            var form = activeForm;
            if (form != null && !form.IsDisposed && form.IsHandleCreated)
            {
                try
                {
                    form.BeginInvoke((Action)(() =>
                    {
                        try
                        {
                            if (!form.IsDisposed)
                            {
                                form.Close();
                            }
                        }
                        catch (Exception ex)
                        {
                            Trace.WriteLine(ex);
                        }
                    }));
                }
                catch (Exception ex)
                {
                    Trace.WriteLine(ex);
                }
            }

            try
            {
                if (worker.IsAlive)
                {
                    worker.Join(1500);
                }
            }
            catch (Exception ex)
            {
                Trace.WriteLine(ex);
            }

            try
            {
                shownEvent.Dispose();
            }
            catch (Exception ex)
            {
                Trace.WriteLine(ex);
            }
        }
    }
}
