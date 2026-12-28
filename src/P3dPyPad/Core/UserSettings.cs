using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows;
using System.Windows.Forms;
using System.Windows.Interop;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace P3dPyPad
{
    /// <summary>
    /// 轻量的用户偏好持久化（%APPDATA%\P3dPyPad\settings.json）。
    ///
    /// 只存「上次用过的东西」——目录、勾选状态这类，不存业务数据。
    /// 语言选项沿用 LocalizationManager 自己的读写，这里不接管，避免两处写入互相覆盖：
    /// 每次保存都先把文件里已有的键读出来合并，再整体写回。
    /// </summary>
    internal static class UserSettings
    {
        private static readonly string SettingsDir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            "P3dPyPad");

        private static readonly string SettingsFile = Path.Combine(SettingsDir, "settings.json");

        private static readonly object Sync = new object();

        public static string Get(string key, string fallback = null)
        {
            if (string.IsNullOrEmpty(key)) return fallback;
            lock (Sync)
            {
                var map = ReadAll();
                string value;
                return map.TryGetValue(key, out value) && !string.IsNullOrEmpty(value) ? value : fallback;
            }
        }

        public static void Set(string key, string value)
        {
            if (string.IsNullOrEmpty(key)) return;
            lock (Sync)
            {
                var map = ReadAll();
                if (string.IsNullOrEmpty(value)) map.Remove(key);
                else map[key] = value;
                WriteAll(map);
            }
        }

        /// <summary>
        /// 读一个目录类偏好。只在目录仍然存在时才返回，否则视为无效并回退到默认值——
        /// 避免用户删掉了目录、下次打开却停在一个不存在的路径上。
        /// </summary>
        public static string GetDirectory(string key, string fallback = null)
        {
            var saved = Get(key);
            return !string.IsNullOrEmpty(saved) && Directory.Exists(saved) ? saved : fallback;
        }

        private static Dictionary<string, string> ReadAll()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            try
            {
                if (!File.Exists(SettingsFile)) return map;
                var text = File.ReadAllText(SettingsFile, Encoding.UTF8);
                foreach (var kv in ParseFlatJson(text))
                {
                    map[kv.Key] = kv.Value;
                }
            }
            catch
            {
                // 设置文件损坏时退回默认值，不影响启动。
            }
            return map;
        }

        private static void WriteAll(Dictionary<string, string> map)
        {
            try
            {
                Directory.CreateDirectory(SettingsDir);
                var sb = new StringBuilder();
                sb.Append("{\n");
                var first = true;
                foreach (var kv in map)
                {
                    if (!first) sb.Append(",\n");
                    first = false;
                    sb.Append("  \"").Append(Escape(kv.Key)).Append("\": \"")
                      .Append(Escape(kv.Value)).Append('"');
                }
                sb.Append("\n}\n");
                File.WriteAllText(SettingsFile, sb.ToString(), new UTF8Encoding(false));
            }
            catch
            {
                // 写失败（只读环境等）时静默忽略，下次打开只是回到默认目录。
            }
        }

        /// <summary>
        /// 解析扁平 JSON（一层键值对）。设置文件只有这种结构，
        /// 不引入 JSON 依赖，也避免 Newtonsoft 与 AutoCAD 自带版本冲突。
        /// </summary>
        private static IEnumerable<KeyValuePair<string, string>> ParseFlatJson(string text)
        {
            var i = 0;
            while (i < text.Length)
            {
                var keyStart = text.IndexOf('"', i);
                if (keyStart < 0) break;
                var keyEnd = FindStringEnd(text, keyStart + 1);
                if (keyEnd < 0) break;

                var colon = text.IndexOf(':', keyEnd);
                if (colon < 0) break;

                var valueStart = text.IndexOf('"', colon);
                if (valueStart < 0) break;
                var valueEnd = FindStringEnd(text, valueStart + 1);
                if (valueEnd < 0) break;

                var key = Unescape(text.Substring(keyStart + 1, keyEnd - keyStart - 1));
                var value = Unescape(text.Substring(valueStart + 1, valueEnd - valueStart - 1));
                yield return new KeyValuePair<string, string>(key, value);

                i = valueEnd + 1;
            }
        }

        private static int FindStringEnd(string text, int from)
        {
            for (var i = from; i < text.Length; i++)
            {
                if (text[i] == '\\') { i++; continue; }
                if (text[i] == '"') return i;
            }
            return -1;
        }

        private static string Escape(string s)
        {
            if (string.IsNullOrEmpty(s)) return string.Empty;
            return s.Replace("\\", "\\\\").Replace("\"", "\\\"");
        }

        private static string Unescape(string s)
        {
            if (string.IsNullOrEmpty(s)) return string.Empty;
            return s.Replace("\\\"", "\"").Replace("\\\\", "\\");
        }

        // ---------- 窗口定位（与 SteelStructureSuite 相同的实现） ----------

        [StructLayout(LayoutKind.Sequential)]
        private struct NativeRect
        {
            public int Left;
            public int Top;
            public int Right;
            public int Bottom;
        }

        [DllImport("user32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool GetWindowRect(IntPtr hWnd, out NativeRect lpRect);

        [DllImport("user32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool SetWindowPos(
            IntPtr hWnd, IntPtr hWndInsertAfter,
            int X, int Y, int cx, int cy, uint uFlags);

        private const uint SwpNoSize = 0x0001;
        private const uint SwpNoZOrder = 0x0004;
        private const uint SwpNoActivate = 0x0010;

        /// <summary>获取 AutoCAD 主窗口句柄，供双屏定位使用。</summary>
        private static IntPtr GetAutoCadMainWindowHandle()
        {
            try
            {
                if (AcadApp.MainWindow != null && AcadApp.MainWindow.Handle != IntPtr.Zero)
                    return AcadApp.MainWindow.Handle;
            }
            catch { }

            try
            {
                return Process.GetCurrentProcess().MainWindowHandle;
            }
            catch
            {
                return IntPtr.Zero;
            }
        }

        /// <summary>
        /// 在 AutoCAD 主窗口所在屏幕上以模态方式打开 WPF 对话框：
        /// 显式绑定 AutoCAD 主窗口为 Owner、置顶并显示任务栏按钮，避免 Win+D 切换后窗口藏在宿主后面导致看似卡死。
        /// </summary>
        public static bool? ShowModalWindowOnAutoCad(Window window, bool topmost = true)
        {
            if (window == null) return false;
            window.Topmost = topmost;
            window.ShowInTaskbar = true;

            IntPtr acadHwnd = GetAutoCadMainWindowHandle();
            if (acadHwnd != IntPtr.Zero)
            {
                try
                {
                    new WindowInteropHelper(window).Owner = acadHwnd;
                }
                catch { }
                return AcadApp.ShowModalWindow(acadHwnd, window, false);
            }
            return window.ShowDialog();
        }

        /// <summary>
        /// 在 AutoCAD 主窗口所在屏幕上以非模态方式打开 WPF 窗口（显式禁用 AutoCAD 自身的注册表位置覆写）。
        /// </summary>
        public static void ShowModelessWindowOnAutoCad(Window window, bool topmost = false)
        {
            if (window == null) return;
            if (topmost)
            {
                window.Topmost = true;
                window.ShowInTaskbar = true;
            }
            IntPtr acadHwnd = GetAutoCadMainWindowHandle();
            if (acadHwnd != IntPtr.Zero)
            {
                try
                {
                    new WindowInteropHelper(window).Owner = acadHwnd;
                }
                catch { }
                AcadApp.ShowModelessWindow(acadHwnd, window, false);
            }
            else
            {
                AcadApp.ShowModelessWindow(window);
            }
        }

        /// <summary>
        /// 确保窗口始终弹出在 AutoCAD 主窗口当前所在的显示器上（支持双屏/多屏与异 DPI 缩放）。
        /// </summary>
        public static void AlignWindowToAutoCadScreen(Window window, string key = null)
        {
            if (window == null) return;

            // 先设为 Manual，避免 WPF 的 CenterScreen 强制把窗口拉回 Windows 主屏
            window.WindowStartupLocation = WindowStartupLocation.Manual;

            void ApplyPosition()
            {
                try
                {
                    IntPtr winHwnd = new WindowInteropHelper(window).Handle;
                    if (winHwnd == IntPtr.Zero) return;

                    IntPtr acadHwnd = GetAutoCadMainWindowHandle();
                    Screen cadScreen = acadHwnd != IntPtr.Zero
                        ? Screen.FromHandle(acadHwnd)
                        : Screen.PrimaryScreen;
                    System.Drawing.Rectangle work = cadScreen.WorkingArea;

                    if (!GetWindowRect(winHwnd, out NativeRect winRect)) return;
                    int winW = Math.Max(100, winRect.Right - winRect.Left);
                    int winH = Math.Max(100, winRect.Bottom - winRect.Top);

                    // 若窗口比当前屏工作区还大，先限制尺寸防止溢出
                    bool resizeNeeded = false;
                    if (winW > work.Width) { winW = work.Width; resizeNeeded = true; }
                    if (winH > work.Height) { winH = work.Height; resizeNeeded = true; }

                    int targetX;
                    int targetY;

                    if (!string.IsNullOrEmpty(key))
                    {
                        double savedPx = GetDouble(key + ".PX", double.NaN);
                        double savedPy = GetDouble(key + ".PY", double.NaN);
                        if (!double.IsNaN(savedPx) && !double.IsNaN(savedPy))
                        {
                            int sx = (int)Math.Round(savedPx);
                            int sy = (int)Math.Round(savedPy);
                            // 判断上次窗口中心是否仍在 AutoCAD 当前所在的同一块显示器内
                            System.Drawing.Point savedCenter = new System.Drawing.Point(sx + winW / 2, sy + winH / 2);
                            Screen savedScreen = Screen.FromPoint(savedCenter);
                            if (string.Equals(savedScreen.DeviceName, cadScreen.DeviceName, StringComparison.OrdinalIgnoreCase))
                            {
                                targetX = Clamp(sx, work.Left, Math.Max(work.Left, work.Right - winW));
                                targetY = Clamp(sy, work.Top, Math.Max(work.Top, work.Bottom - winH));
                                SetWindowPos(
                                    winHwnd, IntPtr.Zero, targetX, targetY,
                                    resizeNeeded ? winW : 0,
                                    resizeNeeded ? winH : 0,
                                    (resizeNeeded ? 0u : SwpNoSize) | SwpNoZOrder | SwpNoActivate);
                                return;
                            }
                        }
                    }

                    // 优先居中于 AutoCAD 主窗口，若主窗口不可用则居中于 AutoCAD 所在屏工作区
                    if (acadHwnd != IntPtr.Zero && GetWindowRect(acadHwnd, out NativeRect acadRect) &&
                        (acadRect.Right - acadRect.Left) > 200 && (acadRect.Bottom - acadRect.Top) > 200)
                    {
                        int acadCenterX = (acadRect.Left + acadRect.Right) / 2;
                        int acadCenterY = (acadRect.Top + acadRect.Bottom) / 2;
                        targetX = acadCenterX - winW / 2;
                        targetY = acadCenterY - winH / 2;
                    }
                    else
                    {
                        targetX = work.Left + (work.Width - winW) / 2;
                        targetY = work.Top + (work.Height - winH) / 2;
                    }

                    targetX = Clamp(targetX, work.Left, Math.Max(work.Left, work.Right - winW));
                    targetY = Clamp(targetY, work.Top, Math.Max(work.Top, work.Bottom - winH));

                    SetWindowPos(
                        winHwnd, IntPtr.Zero, targetX, targetY,
                        resizeNeeded ? winW : 0,
                        resizeNeeded ? winH : 0,
                        (resizeNeeded ? 0u : SwpNoSize) | SwpNoZOrder | SwpNoActivate);
                }
                catch
                {
                    // 定位异常时保持默认行为，不影响弹窗打开
                }
            }

            if (new WindowInteropHelper(window).Handle != IntPtr.Zero)
            {
                ApplyPosition();
            }
            else
            {
                EventHandler sourceHandler = null;
                sourceHandler = (s, e) =>
                {
                    window.SourceInitialized -= sourceHandler;
                    ApplyPosition();
                };
                window.SourceInitialized += sourceHandler;
            }

            // Loaded 时窗口已完成最终布局尺寸测量，再次对齐可消除 SizeToContent/异 DPI 导致的居中偏差
            RoutedEventHandler loadedHandler = null;
            loadedHandler = (s, e) =>
            {
                window.Loaded -= loadedHandler;
                ApplyPosition();
            };
            window.Loaded += loadedHandler;
        }

        private static int Clamp(int value, int min, int max)
        {
            if (value < min) return min;
            if (value > max) return max;
            return value;
        }

        private static double GetDouble(string key, double fallback)
        {
            var raw = Get(key);
            return !string.IsNullOrEmpty(raw) &&
                   double.TryParse(raw, System.Globalization.NumberStyles.Float,
                       System.Globalization.CultureInfo.InvariantCulture, out double value)
                ? value
                : fallback;
        }
    }
}
