using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace P3dPyPad
{
    /// <summary>
    /// 一键部署 (PYDEPLOY) 结果与详细日志展示窗口：
    /// 替代原有紧凑不可滚动的 Win32 MessageBox，提供状态横幅、核心计数卡片、
    /// 可复制明细页签以及按需加载的完整日志文件页签，支持 Esc/Enter 直接关闭。
    /// </summary>
    public partial class DeployResultWindow : Window
    {
        private readonly string _logPath;
        private readonly string _summaryText;
        private readonly bool _zh;
        private bool _rawLogLoaded;

        internal DeployResultWindow(OneClickDeployService.DeployResult res, string logPath, string summaryText)
        {
            InitializeComponent();
            _zh = LocalizationManager.IsChinese;
            _logPath = logPath ?? string.Empty;
            _summaryText = summaryText ?? string.Empty;

            ApplyResult(res);
            try { UserSettings.AlignWindowToAutoCadScreen(this); } catch { }
        }

        private void ApplyResult(OneClickDeployService.DeployResult res)
        {
            var ok = res != null && res.Success;
            var hasWarn = ok && res.Warnings.Count > 0;

            if (!ok)
            {
                Title = _zh ? "P3dPyPad 一键部署失败" : "P3dPyPad Deployment Failed";
                TxtStatusTitle.Text = _zh ? "一键部署失败" : "Deployment Failed";
                TxtStatusTitle.Foreground = Brushes.Firebrick;
                TxtStatusSub.Text = res?.ErrorMessage ?? (_zh ? "未知错误" : "Unknown error");
                TxtRestartHint.Visibility = Visibility.Collapsed;
            }
            else if (hasWarn)
            {
                Title = _zh ? "P3dPyPad 一键部署完成（含告警）" : "P3dPyPad Deployment Completed with Warnings";
                TxtStatusTitle.Text = _zh
                    ? string.Format("一键部署完成（{0} 项告警）", res.Warnings.Count)
                    : string.Format("Completed ({0} warnings)", res.Warnings.Count);
                TxtStatusTitle.Foreground = Brushes.DarkGoldenrod;
                TxtStatusSub.Text = string.IsNullOrEmpty(_logPath) ? string.Empty : (_zh ? "日志文件：" + _logPath : "Log: " + _logPath);
                TxtRestartHint.Text = _zh ? "需完全重启 Plant 3D 刷新列表" : "Restart Plant 3D to refresh";
            }
            else
            {
                Title = _zh ? "P3dPyPad 一键部署完成" : "P3dPyPad Deployment Complete";
                TxtStatusTitle.Text = _zh ? "一键部署完成" : "Deployment Complete";
                TxtStatusTitle.Foreground = Brushes.DarkGreen;
                TxtStatusSub.Text = string.IsNullOrEmpty(_logPath) ? string.Empty : (_zh ? "日志文件：" + _logPath : "Log: " + _logPath);
                TxtRestartHint.Text = _zh ? "需完全重启 Plant 3D 刷新列表" : "Restart Plant 3D to refresh";
            }
            TxtStatusSub.ToolTip = _logPath;

            if (res != null)
            {
                ValKpiScripts.Text = string.Format("{0:N0}", res.ScriptsCopied);
                if (res.ScriptsAndPreviewsOnly)
                {
                    var skipped = _zh ? "已跳过" : "Skipped";
                    ValKpiEquip.Text = skipped;
                    ValKpiCats.Text = skipped;
                    ValKpiSpecs.Text = skipped;
                    ValKpiAppend.Text = skipped;
                }
                else
                {
                    ValKpiEquip.Text = string.Format("{0:N0}", res.EquipmentRegistered);
                    ValKpiCats.Text = string.Format("{0} / {1:N0}", res.CatalogsCopied, res.CatalogThumbFilesCopied);
                    ValKpiSpecs.Text = string.Format("{0} / {1}", res.CpakSpecsCopied, res.SpecsCopied);
                    ValKpiAppend.Text = _zh ? string.Format("{0} 项", res.NativeAppendLogs.Count) : string.Format("{0}", res.NativeAppendLogs.Count);
                }
            }
            if (!_zh)
            {
                LblKpiScripts.Text = "Scripts & PNGs";
                LblKpiEquip.Text = "Equipment";
                LblKpiCats.Text = "Catalogs / PNGs";
                LblKpiSpecs.Text = "Specs (CPak/Proj)";
                LblKpiAppend.Text = "Native Append";
                TabSummary.Header = "Summary";
                TabRawLog.Header = "Full Log";
                BtnOpenLog.Content = "Open Log File";
                BtnCopy.Content = "Copy Summary";
                TxtCopiedHint.Text = "Copied";
                BtnOk.Content = "OK";
            }

            TxtSummaryBody.Text = _summaryText;
            BtnOpenLog.IsEnabled = !string.IsNullOrEmpty(_logPath) && File.Exists(_logPath);
        }

        private void DetailTabs_SelectionChanged(object sender, SelectionChangedEventArgs e)
        {
            if (DetailTabs.SelectedItem == TabRawLog && !_rawLogLoaded)
            {
                _rawLogLoaded = true;
                LoadRawLog();
            }
        }

        private void LoadRawLog()
        {
            if (string.IsNullOrEmpty(_logPath) || !File.Exists(_logPath))
            {
                TxtRawLogBody.Text = _zh ? "（未找到日志文件）" : "(Log file not found)";
                return;
            }
            try
            {
                // 只读共享打开，避免与其他句柄冲突
                using (var fs = new FileStream(_logPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                using (var sr = new StreamReader(fs, Encoding.UTF8, true))
                {
                    TxtRawLogBody.Text = sr.ReadToEnd();
                }
                TxtRawLogBody.ScrollToEnd();
            }
            catch (Exception ex)
            {
                TxtRawLogBody.Text = (_zh ? "读取日志文件失败：" : "Failed to read log: ") + ex.Message;
            }
        }

        private void OpenLog_Click(object sender, RoutedEventArgs e)
        {
            if (string.IsNullOrEmpty(_logPath) || !File.Exists(_logPath)) return;
            try
            {
                Process.Start(new ProcessStartInfo(_logPath) { UseShellExecute = true });
            }
            catch
            {
            }
        }

        private void Copy_Click(object sender, RoutedEventArgs e)
        {
            try
            {
                var text = DetailTabs.SelectedItem == TabRawLog && !string.IsNullOrEmpty(TxtRawLogBody.Text)
                    ? TxtRawLogBody.Text
                    : _summaryText;
                Clipboard.SetText(text ?? string.Empty);
                TxtCopiedHint.Visibility = Visibility.Visible;
            }
            catch
            {
            }
        }

        private void Ok_Click(object sender, RoutedEventArgs e)
        {
            DialogResult = true;
            Close();
        }
    }
}
