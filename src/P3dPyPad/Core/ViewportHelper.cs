using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace P3dPyPad
{
    public enum CadViewDirection
    {
        IsoSE,  // 东南等轴测
        Front,  // 正视 (XZ)
        Top,    // 俯视 (XY)
        Right   // 右视 (YZ)
    }

    internal static class ViewportHelper
    {
        public static void ConfigureViewport(Document doc, CadViewDirection dir, Extents3d? bounds, string visualStyle = "Shaded with edges", double targetAspect = 1.0)
        {
            if (doc == null) return;
            var db = doc.Database;
            var ed = doc.Editor;

            // 1. 关闭网格与坐标系图标
            try
            {
                AcadApp.SetSystemVariable("GRIDMODE", 0);
                AcadApp.SetSystemVariable("UCSICON", 0);
                // 2019 的视口截图会把 ViewCube 一起抓进去，出图前先关掉。
                AcadApp.SetSystemVariable("NAVVCUBEDISPLAY", 0);
            }
            catch (Exception)
            {
                // 部分环境下只读保护容错
            }

            // 2. 获取着色带边框视觉样式 ID (优先 Shaded with edges / 带边框着色)
            var vsId = GetVisualStyleId(db, visualStyle);

            // 3. 构造视口记录并应用
            using (var view = ed.GetCurrentView())
            {
                view.ViewDirection = GetDirectionVector(dir);
                view.ViewTwist = 0.0;
                view.PerspectiveEnabled = false; // 正交视图，无透视畸变

                if (vsId != ObjectId.Null)
                {
                    view.VisualStyleId = vsId;
                }

                // 4. 聚焦到模型三维包围盒（严格按目标视口宽高比对齐，消除各向异性拉伸变形）
                if (bounds.HasValue)
                {
                    FitViewToExtents(view, bounds.Value, targetAspect);
                }

                ed.SetCurrentView(view);
            }

            ed.UpdateScreen();
            System.Windows.Forms.Application.DoEvents();
        }

        private static Vector3d GetDirectionVector(CadViewDirection dir)
        {
            switch (dir)
            {
                case CadViewDirection.IsoSE:
                    return new Vector3d(1.0, -1.0, 1.0).GetNormal();
                case CadViewDirection.Front:
                    return new Vector3d(0.0, -1.0, 0.0);
                case CadViewDirection.Top:
                    return new Vector3d(0.0, 0.0, 1.0);
                case CadViewDirection.Right:
                    return new Vector3d(1.0, 0.0, 0.0);
                default:
                    return new Vector3d(1.0, -1.0, 1.0).GetNormal();
            }
        }

        /// <summary>
        /// 正交视图的投影上下文：把世界坐标映射到画面像素所需的全部参数。
        /// 视图定位 (FitViewToExtents) 与尺寸标注必须共用同一份计算，
        /// 否则标注点会整体偏离模型。
        /// </summary>
        private struct ViewProjection
        {
            public Point3d Center;
            public Vector3d DcsX;
            public Vector3d DcsY;
            public double CenterX;
            public double CenterY;
            public double Width;
            public double Height;
        }

        /// <summary>画面四周留白比例，与呼吸边距一致。</summary>
        private const double ViewMarginFactor = 1.25;

        private static ViewProjection ComputeProjection(Extents3d extents, Vector3d viewDir, double targetAspect = 1.0)
        {
            var center = extents.MinPoint + (extents.MaxPoint - extents.MinPoint) * 0.5;

            // 构造显示坐标系 (DCS) 正交基底 (Screen X, Screen Y)
            Vector3d dcsX, dcsY;
            if (Math.Abs(viewDir.Z) > 0.99999)
            {
                dcsX = Vector3d.XAxis;
                dcsY = viewDir.Z > 0 ? Vector3d.YAxis : -Vector3d.YAxis;
            }
            else
            {
                dcsX = Vector3d.ZAxis.CrossProduct(viewDir).GetNormal();
                dcsY = viewDir.CrossProduct(dcsX).GetNormal();
            }

            // 投影 8 个角点到 DCS 平面
            var pts = new[]
            {
                new Point3d(extents.MinPoint.X, extents.MinPoint.Y, extents.MinPoint.Z),
                new Point3d(extents.MinPoint.X, extents.MinPoint.Y, extents.MaxPoint.Z),
                new Point3d(extents.MinPoint.X, extents.MaxPoint.Y, extents.MinPoint.Z),
                new Point3d(extents.MinPoint.X, extents.MaxPoint.Y, extents.MaxPoint.Z),
                new Point3d(extents.MaxPoint.X, extents.MinPoint.Y, extents.MinPoint.Z),
                new Point3d(extents.MaxPoint.X, extents.MinPoint.Y, extents.MaxPoint.Z),
                new Point3d(extents.MaxPoint.X, extents.MaxPoint.Y, extents.MinPoint.Z),
                new Point3d(extents.MaxPoint.X, extents.MaxPoint.Y, extents.MaxPoint.Z)
            };

            double minX = double.MaxValue, maxX = double.MinValue;
            double minY = double.MaxValue, maxY = double.MinValue;

            for (var i = 0; i < pts.Length; i++)
            {
                var v = pts[i] - center;
                var x = v.DotProduct(dcsX);
                var y = v.DotProduct(dcsY);
                if (x < minX) minX = x;
                if (x > maxX) maxX = x;
                if (y < minY) minY = y;
                if (y > maxY) maxY = y;
            }

            var spanX = Math.Max((maxX - minX) * ViewMarginFactor, 20.0);
            var spanY = Math.Max((maxY - minY) * ViewMarginFactor, 20.0);

            // 核心：相机的视域范围必须与渲染画面的物理宽高比严格保持一致！
            // 否则 AutoCAD 离屏渲染器会将视口拉伸填充到画面中，导致圆变扁、正方形变长方形！
            double viewW, viewH;
            if (targetAspect > 0.001)
            {
                var boxAspect = spanX / Math.Max(1e-6, spanY);
                if (boxAspect > targetAspect)
                {
                    viewW = spanX;
                    viewH = spanX / targetAspect;
                }
                else
                {
                    viewH = spanY;
                    viewW = spanY * targetAspect;
                }
            }
            else
            {
                viewW = spanX;
                viewH = spanY;
            }

            return new ViewProjection
            {
                Center = center,
                DcsX = dcsX,
                DcsY = dcsY,
                CenterX = (minX + maxX) * 0.5,
                CenterY = (minY + maxY) * 0.5,
                Width = viewW,
                Height = viewH
            };
        }

        /// <summary>世界点 → 画面像素。画面尺寸必须与投影宽高比一致，否则映射不成立。</summary>
        private static PointF ProjectToPixel(ViewProjection p, Point3d pt, int imgW, int imgH)
        {
            var v = pt - p.Center;
            var u = v.DotProduct(p.DcsX);
            var w = v.DotProduct(p.DcsY);
            var nx = (u - p.CenterX) / p.Width;
            var ny = (w - p.CenterY) / p.Height;
            return new PointF((float)((nx + 0.5) * imgW), (float)((0.5 - ny) * imgH));
        }

        private static void FitViewToExtents(ViewTableRecord view, Extents3d extents, double targetAspect = 1.0)
        {
            var p = ComputeProjection(extents, view.ViewDirection.GetNormal(), targetAspect);

            view.Target = p.Center;
            view.CenterPoint = new Point2d(p.CenterX, p.CenterY);
            view.Width = p.Width;
            view.Height = p.Height;
        }

        public static ObjectId GetVisualStyleId(Database db, string styleName = "Shaded with edges")
        {
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var dict = (DBDictionary)tr.GetObject(db.VisualStyleDictionaryId, OpenMode.ForRead);
                    string[] candidates = {
                        styleName,
                        "Shaded with edges",
                        "带边框着色",
                        "ShadedWithEdges",
                        "Realistic",
                        "真实",
                        "Shaded",
                        "着色",
                        "Conceptual",
                        "概念"
                    };
                    foreach (var s in candidates)
                    {
                        if (!string.IsNullOrEmpty(s) && dict.Contains(s))
                        {
                            return dict.GetAt(s);
                        }
                    }
                    tr.Commit();
                }
            }
            catch (Exception)
            {
                // ignored
            }

            return ObjectId.Null;
        }

        private static void DrawAxis(Graphics g, System.Drawing.Font font, Color color, string label, int x, int y)
        {
            using (var pen = new Pen(color, 3))
            using (var brush = new SolidBrush(color))
            {
                pen.EndCap = System.Drawing.Drawing2D.LineCap.ArrowAnchor;
                g.DrawLine(pen, 56, 962, x, y);
                g.DrawString(label, font, brush, x + 3, y - 12);
            }
        }

        public static bool CaptureIsometricOnly(Document doc, Extents3d? bounds, string outputPngPath, string title)
        {
            double screenAspect = 1.3333;
            try
            {
                using (var curV = doc.Editor.GetCurrentView())
                {
                    if (curV.Height > 1e-4)
                    {
                        screenAspect = curV.Width / curV.Height;
                    }
                }
            }
            catch { }

            const int size = 1024;
            const int header = 44;
            // Preserve the current CAD aspect during capture. Resample only once.
            screenAspect = Math.Max(0.5, Math.Min(3.0, screenAspect));
            int width = (int)Math.Round(2048 * Math.Min(1, screenAspect));
            int height = (int)Math.Round(width / screenAspect);
            try
            {
                ConfigureViewport(doc, CadViewDirection.IsoSE, bounds, "Shaded", screenAspect);
                doc.Editor.UpdateScreen();
                System.Windows.Forms.Application.DoEvents();
                using (var preview = CapturePreviewWithRetry(doc, (uint)width, (uint)height))
                using (var canvas = new Bitmap(size, size))
                using (var g = Graphics.FromImage(canvas))
                {
                    if (preview == null) return false;
                    g.Clear(Color.White);
                    g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
                    g.InterpolationMode = System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
                    g.PixelOffsetMode = System.Drawing.Drawing2D.PixelOffsetMode.HighQuality;
                    // Sample the content envelope, ignoring the outermost frame.
                    var left = preview.Width;
                    var top = preview.Height;
                    int right = 0, bottom = 0;
                    var bg = preview.GetPixel(5, 5);
                    for (int y = 4; y < preview.Height - 4; y += 4)
                    for (int x = 4; x < preview.Width - 4; x += 4)
                    {
                        var c = preview.GetPixel(x, y);
                        if (Math.Abs(c.R-bg.R) + Math.Abs(c.G-bg.G) + Math.Abs(c.B-bg.B) < 22) continue;
                        left = Math.Min(left, x);
                        right = Math.Max(right, x);
                        top = Math.Min(top, y);
                        bottom = Math.Max(bottom, y);
                    }
                    if (right <= left || bottom <= top) return false;
                    var src = System.Drawing.Rectangle.Intersect(new System.Drawing.Rectangle(0, 0, preview.Width, preview.Height),
                        System.Drawing.Rectangle.FromLTRB(left-12, top-12, right+12, bottom+12));
                    var scale = Math.Min(900.0 / src.Width, 810.0 / src.Height);
                    int w = (int)Math.Round(src.Width * scale), h = (int)Math.Round(src.Height * scale);
                    g.DrawImage(preview, new System.Drawing.Rectangle((size-w)/2, (size-h)/2, w, h), src, GraphicsUnit.Pixel);
                    using (var headBrush = new SolidBrush(Color.FromArgb(38, 50, 56)))
                    using (var font = new System.Drawing.Font("Segoe UI", 13, System.Drawing.FontStyle.Bold))
                    {
                        g.FillRectangle(headBrush, 0, 0, size, header);
                        g.DrawString(title ?? "P3D", font, Brushes.White, 16, 8);
                    }
                    using (var font = new System.Drawing.Font("Segoe UI", 11, System.Drawing.FontStyle.Bold))
                    {
                        DrawAxis(g, font, Color.Firebrick, "X", 99, 987);
                        DrawAxis(g, font, Color.SeaGreen, "Y", 99, 937);
                        DrawAxis(g, font, Color.RoyalBlue, "Z", 56, 912);
                    }

                    var outDir = Path.GetDirectoryName(outputPngPath);
                    if (!string.IsNullOrEmpty(outDir)) Directory.CreateDirectory(outDir);
                    canvas.Save(outputPngPath, ImageFormat.Png);
                    return true;
                }
            }
            catch (Exception)
            {
                return false;
            }
        }

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool SetForegroundWindow(IntPtr hWnd);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool IsIconic(IntPtr hWnd);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern IntPtr GetForegroundWindow();

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern void SwitchToThisWindow(IntPtr hWnd, bool fAltTab);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);

        [System.Runtime.InteropServices.DllImport("kernel32.dll")]
        private static extern uint GetCurrentThreadId();

        private const int SwRestore = 9;
        private const int SwShow = 5;

        /// <summary>把 AutoCAD 主窗口恢复到前台，供 2019 的窗口抓屏式预览使用。</summary>
        private static void BringCadWindowToFront()
        {
            try
            {
                var main = AcadApp.MainWindow;
                if (main == null) return;
                var handle = main.Handle;
                if (handle == IntPtr.Zero) return;
                if (IsIconic(handle))
                {
                    ShowWindow(handle, SwRestore);
                }
                ShowWindow(handle, SwShow);
                SwitchToThisWindow(handle, true);
                var fg = SetForegroundWindow(handle);
                if (!fg || GetForegroundWindow() != handle)
                {
                    // 后台进程直接 SetForegroundWindow 会被 Windows 拒绝：临时把本线程挂到
                    // 当前前台线程的输入队列上，即可合法抢占前台，抓完再解绑。
                    var fore = GetForegroundWindow();
                    uint forePid;
                    var foreThread = fore != IntPtr.Zero ? GetWindowThreadProcessId(fore, out forePid) : 0u;
                    var thisThread = GetCurrentThreadId();
                    var attached = foreThread != 0 && foreThread != thisThread &&
                                   AttachThreadInput(thisThread, foreThread, true);
                    try
                    {
                        SetForegroundWindow(handle);
                        SwitchToThisWindow(handle, true);
                        var deadline = DateTime.UtcNow.AddMilliseconds(1200);
                        while (DateTime.UtcNow < deadline && GetForegroundWindow() != handle)
                        {
                            System.Windows.Forms.Application.DoEvents();
                            System.Threading.Thread.Sleep(50);
                        }
                    }
                    finally
                    {
                        if (attached)
                        {
                            AttachThreadInput(thisThread, foreThread, false);
                        }
                    }
                }
                System.Windows.Forms.Application.DoEvents();
                System.Threading.Thread.Sleep(250);
                TraceCapture(string.Format("window handle={0} iconic={1} foreground={2} isCad={3}",
                    handle, IsIconic(handle), GetForegroundWindow(), GetForegroundWindow() == handle));
            }
            catch
            {
                // 无交互桌面（服务/CI）时忽略，继续尝试抓图
            }
        }

        /// <summary>抓图；空白时恢复窗口、Regen 后重试一次。</summary>
        private static Bitmap CapturePreviewWithRetry(Document doc, uint width, uint height)
        {
            TraceCapture("capture start doc=" + doc.Name + " size=" + width + "x" + height);
            try
            {
                using (var v = doc.Editor.GetCurrentView())
                {
                    TraceCapture(string.Format(CultureInfo.InvariantCulture,
                        "view before: target={0} center={1} w={2} h={3} dir={4}",
                        v.Target, v.CenterPoint, v.Width, v.Height, v.ViewDirection));
                }
            }
            catch (Exception ex)
            {
                TraceCapture("read view failed: " + ex.Message);
            }

            // 先尝试离屏抓图：2025+ 的 CapturePreviewImage 直接渲染，拿到的是真实模型，
            // 此时不动窗口前台，批量出图不会打断用户操作。
            var preview = TryCapture(doc, width, height);
            if (preview != null)
            {
                TraceCapture(string.Format(CultureInfo.InvariantCulture,
                    "preview #{0}x{1} blank={2} whiteRatio={3:F3}",
                    preview.Width, preview.Height, IsBlank(preview), WhiteRatio(preview)));
            }
            if (preview != null && !IsBlank(preview))
            {
                return preview;
            }

            try
            {
                preview?.Dispose();
            }
            catch { }

            // 空白才把宿主抬到前台：2019 的 CapturePreviewImage 抓的是宿主窗口位图，
            // 模型视口由 DirectX 直接呈现，窗口不在前台时位图里只有空白客户区。
            BringCadWindowToFront();
            var windowed = TryCapture(doc, width, height);
            if (windowed != null && !IsBlank(windowed))
            {
                TraceCapture("windowed preview ok");
                return windowed;
            }

            try
            {
                windowed?.Dispose();
            }
            catch { }

            // 2019 即使在前台，窗口位图里也没有视口内容：直接对文档窗口做屏幕抓图。
            var screen = TryCaptureDocumentWindow(doc, width, height);
            if (screen != null && !IsBlank(screen))
            {
                TraceCapture(string.Format(CultureInfo.InvariantCulture,
                    "screen #{0}x{1} whiteRatio={2:F3}", screen.Width, screen.Height, WhiteRatio(screen)));
                return screen;
            }
            screen?.Dispose();

            try
            {
                doc.Editor.Regen();
                doc.Editor.UpdateScreen();
                System.Windows.Forms.Application.DoEvents();
                System.Threading.Thread.Sleep(200);
            }
            catch { }

            var retry = TryCapture(doc, width, height);
            if (retry != null && !IsBlank(retry))
            {
                TraceCapture("retry preview ok");
                return retry;
            }

            var retryScreen = TryCaptureDocumentWindow(doc, width, height);
            if (retryScreen != null && !IsBlank(retryScreen))
            {
                return retryScreen;
            }
            retryScreen?.Dispose();
            retry?.Dispose();
            return null;
        }

        [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
        private struct Rect
        {
            public int Left;
            public int Top;
            public int Right;
            public int Bottom;
        }

        [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
        private struct Point32
        {
            public int X;
            public int Y;
        }

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool GetClientRect(IntPtr hWnd, out Rect rect);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool ClientToScreen(IntPtr hWnd, ref Point32 point);

        /// <summary>把文档视口区域按屏幕真实像素抓下来（2019 唯一可靠的出图途径）。</summary>
        private static Bitmap TryCaptureDocumentWindow(Document doc, uint width, uint height)
        {
            try
            {
                var win = doc.Window;
                if (win == null) return null;
                var hwnd = win.Handle;
                if (hwnd == IntPtr.Zero) return null;

                Rect rect;
                if (!GetClientRect(hwnd, out rect)) return null;
                var w = rect.Right - rect.Left;
                var h = rect.Bottom - rect.Top;
                if (w < 32 || h < 32) return null;

                var origin = new Point32 { X = 0, Y = 0 };
                if (!ClientToScreen(hwnd, ref origin)) return null;

                // 视口左上角有 "[−]东南等轴测[带边缘着色]" 视图标签，裁掉顶部 30px 再出图。
                const int skipTop = 30;
                var cropH = Math.Max(32, h - skipTop);

                using (var full = new Bitmap(w, cropH, PixelFormat.Format24bppRgb))
                {
                    using (var g = Graphics.FromImage(full))
                    {
                        g.CopyFromScreen(origin.X, origin.Y + skipTop, 0, 0, new Size(w, cropH), CopyPixelOperation.SourceCopy);
                    }
                    var scaled = new Bitmap((int)width, (int)height, PixelFormat.Format24bppRgb);
                    using (var g2 = Graphics.FromImage(scaled))
                    {
                        g2.InterpolationMode = System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
                        g2.DrawImage(full, 0, 0, (int)width, (int)height);
                    }
                    return scaled;
                }
            }
            catch (Exception ex)
            {
                TraceCapture("screen capture failed: " + ex.Message);
                return null;
            }
        }

        private static void TraceCapture(string message)
        {
            if (!string.Equals(Environment.GetEnvironmentVariable("P3D_CAPTURE_DEBUG"), "1", StringComparison.Ordinal))
            {
                return;
            }
            try
            {
                var path = Path.Combine(Path.GetTempPath(), "p3dpypad_capture.log");
                File.AppendAllText(path, DateTime.Now.ToString("HH:mm:ss.fff") + " " + message + Environment.NewLine);
            }
            catch { }
        }

        private static Bitmap TryCapture(Document doc, uint width, uint height)
        {
            try
            {
                var bmp = doc.CapturePreviewImage(width, height);
                if (bmp == null) return null;
                // 统一转成 24bpp 位图，避免后续 GDI+ 绘制差异
                var copy = new Bitmap(bmp.Width, bmp.Height, PixelFormat.Format24bppRgb);
                using (var g = Graphics.FromImage(copy))
                {
                    g.DrawImage(bmp, 0, 0, bmp.Width, bmp.Height);
                }
                bmp.Dispose();
                if (string.Equals(Environment.GetEnvironmentVariable("P3D_CAPTURE_DEBUG"), "1", StringComparison.Ordinal))
                {
                    try
                    {
                        copy.Save(Path.Combine(Path.GetTempPath(), "p3dpypad_preview_raw.png"), ImageFormat.Png);
                    }
                    catch { }
                }
                return copy;
            }
            catch
            {
                return null;
            }
        }

        /// <summary>判断抓图是否空白（忽略顶部 15% 的标题/功能区条带，只看绘图区）。</summary>
        internal static bool IsBlank(Bitmap bmp)
        {
            if (bmp == null || bmp.Width < 8 || bmp.Height < 8) return true;
            var top = (int)(bmp.Height * 0.15);
            var sample = 0;
            var white = 0;
            var stepX = Math.Max(1, bmp.Width / 96);
            var stepY = Math.Max(1, bmp.Height / 96);
            for (var y = top; y < bmp.Height; y += stepY)
            {
                for (var x = 0; x < bmp.Width; x += stepX)
                {
                    var c = bmp.GetPixel(x, y);
                    sample++;
                    if (c.R > 244 && c.G > 244 && c.B > 244)
                    {
                        white++;
                    }
                }
            }
            return sample > 0 && white >= sample * 0.995;
        }

        /// <summary>调试用：绘图区（跳过顶部 15%）白色像素占比。</summary>
        private static double WhiteRatio(Bitmap bmp)
        {
            if (bmp == null || bmp.Width < 8 || bmp.Height < 8) return 1.0;
            var top = (int)(bmp.Height * 0.15);
            var sample = 0;
            var white = 0;
            var stepX = Math.Max(1, bmp.Width / 96);
            var stepY = Math.Max(1, bmp.Height / 96);
            for (var y = top; y < bmp.Height; y += stepY)
            {
                for (var x = 0; x < bmp.Width; x += stepX)
                {
                    var c = bmp.GetPixel(x, y);
                    sample++;
                    if (c.R > 244 && c.G > 244 && c.B > 244) white++;
                }
            }
            return sample > 0 ? white / (double)sample : 1.0;
        }
    }
}
