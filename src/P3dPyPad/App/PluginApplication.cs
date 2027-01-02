using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
#if NET8_0_OR_GREATER
using System.Runtime.Loader;
#endif
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;
using Exception = System.Exception;

[assembly: ExtensionApplication(typeof(P3dPyPad.PluginApplication))]
[assembly: CommandClass(typeof(P3dPyPad.PluginApplication))]

namespace P3dPyPad
{
    public sealed class PluginApplication : IExtensionApplication
    {
        private static ScriptPadWindow _window;
        private static BatchTestWindow _batchWindow;
        private static EquipmentManagerWindow _equipmentWindow;
        private static bool _ribbonAttached;
        private static bool _bannerPrinted;
        private static bool _startupIdleHooked;

        static PluginApplication()
        {
            AppDomain.CurrentDomain.AssemblyResolve += ResolvePluginAssembly;
#if NET8_0_OR_GREATER
            // AutoCAD 2025+ (.NET 8.0) 下插件可能位于独立 AssemblyLoadContext，
            // 同时注册 Default 与当前 ALC 的 Resolving 事件以确保 WPF BAML 顺利解析 AvalonEdit。
            AssemblyLoadContext.Default.Resolving += ResolveInLoadContext;
            var alc = AssemblyLoadContext.GetLoadContext(typeof(PluginApplication).Assembly);
            if (alc != null && alc != AssemblyLoadContext.Default)
            {
                alc.Resolving += ResolveInLoadContext;
            }
#endif
        }

        public void Initialize()
        {
            if (ProductGuard.IsPlant3D)
            {
                ActivateForPlant3D();
                return;
            }

            // 若在极端早期阶段 Plant 3D 特征尚未就绪，挂一次 Idle 复检；
            // 普通 AutoCAD 复检仍为 false 时静默卸载监听，不创建任何 UI。
            if (!_startupIdleHooked)
            {
                _startupIdleHooked = true;
                AcadApp.Idle += OnStartupCheckIdle;
            }
        }

        private static void OnStartupCheckIdle(object sender, EventArgs e)
        {
            AcadApp.Idle -= OnStartupCheckIdle;
            _startupIdleHooked = false;

            if (ProductGuard.IsPlant3D)
            {
                ActivateForPlant3D();
            }
        }

        private static int _pendingArchivedCount;

        private static void ActivateForPlant3D()
        {
            // 启动阶段（项目尚未锁定 .pspc）静默归档此前因文件占用而延后的废弃旧库
            try { _pendingArchivedCount = OneClickDeployService.TryFlushPendingObsoleteArchives(); } catch { }
            EnsureRibbon();
            GitHubUpdateService.StartBackgroundCheckOnLoad();

            if (!TryPrintLoadedBanner())
            {
                // 启动页（无活动文档）时延后到首次打开文档时输出提示并复核 Ribbon
                AcadApp.DocumentManager.DocumentBecameCurrent -= OnDocumentBecameCurrent;
                AcadApp.DocumentManager.DocumentBecameCurrent += OnDocumentBecameCurrent;
            }
        }

        private static void OnDocumentBecameCurrent(object sender, DocumentCollectionEventArgs e)
        {
            EnsureRibbon();
            if (TryPrintLoadedBanner())
            {
                AcadApp.DocumentManager.DocumentBecameCurrent -= OnDocumentBecameCurrent;
            }
        }

        private static bool TryPrintLoadedBanner()
        {
            if (_bannerPrinted)
            {
                return true;
            }

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null)
            {
                return false;
            }

            try
            {
                doc.Editor.WriteMessage(
                    LocalizationManager.IsChinese
                        ? "\nP3dPyPad 已加载。命令: PYPAD 单个测试 | PYBATCH 批量测试 | " +
                          "PYEQCREATE 创建设备 | PYDEPLOY 一键部署 | PYTRAYCONV 管转桥架直段 | PYTRAYFLIP 翻转弯通 | " +
                          "PYCLEANCACHE 清理缓存 | PYPACKLOG 打包日志 | PYLANG 切换语言 | PYABOUT 关于\n"
                        : "\nP3dPyPad loaded. Commands: PYPAD single test | PYBATCH batch test | " +
                          "PYEQCREATE equipment | PYDEPLOY deploy | PYROLLBACK rollback | PYTRAYCONV tray convert | " +
                          "PYTRAYFLIP flip tray elbow | PYCHECK check | PYCLEANCACHE clean cache | PYPACKLOG pack logs | " +
                          "PYMANUAL manual | PYLANG language | PYABOUT about\n");
                if (_pendingArchivedCount > 0)
                {
                    var count = _pendingArchivedCount;
                    _pendingArchivedCount = 0;
                    doc.Editor.WriteMessage(
                        LocalizationManager.IsChinese
                            ? $"\nP3dPyPad：已在启动阶段安全归档 {count} 项此前被占用的废弃旧库至 %LOCALAPPDATA%\\P3dPyPad\\deploy_backup\\obsolete_libs\\（未删除文件，未修改项目数据）。\n"
                            : $"\nP3dPyPad: Safely archived {count} previously locked legacy library item(s) to %LOCALAPPDATA%\\P3dPyPad\\deploy_backup\\obsolete_libs\\ on startup (no files deleted, project data untouched).\n");
                }
                _bannerPrinted = true;
                return true;
            }
            catch
            {
                return false;
            }
        }

        public void Terminate()
        {
            GitHubUpdateService.CancelPendingNotification();

            if (_startupIdleHooked)
            {
                AcadApp.Idle -= OnStartupCheckIdle;
                _startupIdleHooked = false;
            }
            AcadApp.DocumentManager.DocumentBecameCurrent -= OnDocumentBecameCurrent;
            RibbonSetup.Detach();

            if (_window != null)
            {
                _window.Close();
                _window = null;
            }
            if (_batchWindow != null)
            {
                _batchWindow.Close();
                _batchWindow = null;
            }
            if (_equipmentWindow != null)
            {
                _equipmentWindow.Close();
                _equipmentWindow = null;
            }
        }

        [CommandMethod("PYPAD", CommandFlags.Session)]
        public void ShowPad()
        {
            if (!EnsurePlant3D()) return;
            OpenSingleTest(null);
        }

        [CommandMethod("PYBATCH", CommandFlags.Session)]
        public void ShowBatch()
        {
            if (!EnsurePlant3D()) return;
            OpenBatchTest(null);
        }

        [CommandMethod("PYEQCREATE", CommandFlags.Session)]
        public void ShowEquipmentCreate()
        {
            if (!EnsurePlant3D()) return;
            OpenEquipmentCreate();
        }

        /// <summary>
        /// 设备交互放置内部命令（运行在标准文档命令上下文中，支持拖拽期间中键平移、滚轮缩放与透明命令）。
        /// </summary>
        [CommandMethod("PYEQPLACE")]
        public void PlacePendingEquipment()
        {
            if (!EnsurePlant3D()) return;
            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            EquipmentBridge.ExecutePendingPlacement(doc);
        }

        /// <summary>
        /// 无人值守自动化批量测试入口：支持从命令行、LISP 或 COM 自动化静默调用，无需人工点开窗口。
        /// 可通过环境变量 P3D_BATCH_SRC / P3D_BATCH_OUT 覆盖输入输出目录。
        /// 执行完毕后自动写入 batch_report.json 与 unattended_done.flag。
        /// </summary>
        [CommandMethod("PYBATCH_RUN", CommandFlags.Session)]
        public void RunBatchHeadless()
        {
            if (!EnsurePlant3D()) return;

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;

            var ed = doc.Editor;
            string srcDir, outDir, configError;
            if (!TryResolveBatchPaths(out srcDir, out outDir, out configError))
            {
                ed.WriteMessage("\n[P3dPyPad] " + configError + "\n");
                return;
            }

            Directory.CreateDirectory(outDir);

            ed.WriteMessage(string.Format("\n[P3dPyPad] 开始无人值守批量测试...\n  源目录: {0}\n  输出目录: {1}\n", srcDir, outDir));

            var sw = System.Diagnostics.Stopwatch.StartNew();
            var results = BatchRunner.RunDirectory(
                doc,
                srcDir,
                outDir,
                recursive: true,
                onProgress: (item, cur, total) =>
                {
                    ed.WriteMessage(string.Format("\n[{0}/{1}] {2} -> {3} ({4}ms)",
                        cur, total, item.ScriptName, item.StatusDisplay, item.DurationMs));
                },
                isCancelled: () => false
            );
            sw.Stop();

            var reportPath = BatchReport.Write(outDir, srcDir, results, sw.Elapsed, false);
            var flagPath = Path.Combine(outDir, "unattended_done.flag");
            File.WriteAllText(flagPath, DateTime.Now.ToString("o") + "\n" + (reportPath ?? string.Empty));


            ed.WriteMessage(string.Format("\n[P3dPyPad] 无人值守批量测试完成！总数: {0}, 耗时: {1:F1}s, 报告: {2}\n",
                results.Count, sw.Elapsed.TotalSeconds, reportPath));
        }

        /// <summary>
        /// 无人值守设备创建测试：逐个 .peqx 模板调用 Plant 3D 原生创建接口，在原点生成设备实体、
        /// 量取包围盒并出轴测图，用来验证"设备脚本到底能不能在真机里创建设备"。
        /// 目录约定同 PYBATCH_RUN（P3D_BATCH_SRC 只用于筛出同名 .py 脚本）。
        /// </summary>
        [CommandMethod("PYEQTEST", CommandFlags.Session)]
        public void RunEquipmentTestHeadless()
        {
            if (!EnsurePlant3D()) return;

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            var ed = doc.Editor;

            string srcDir, outDir, configError;
            if (!TryResolveBatchPaths(out srcDir, out outDir, out configError))
            {
                ed.WriteMessage("\n[P3dPyPad] " + configError + "\n");
                return;
            }
            Directory.CreateDirectory(outDir);

            if (!EquipmentBridge.IsAvailable)
            {
                ed.WriteMessage("\n[P3dPyPad] 当前环境未加载 Plant 3D 设备模块，无法测试设备创建。\n");
                WriteEquipmentFlag(outDir, "unavailable");
                return;
            }

            string equipmentFolder;
            var templates = EquipmentCatalogService.LoadTemplates(out equipmentFolder);
            if (templates == null || templates.Count == 0)
            {
                ed.WriteMessage("\n[P3dPyPad] 未找到任何设备模板。\n");
                WriteEquipmentFlag(outDir, "no-templates");
                return;
            }

            ed.WriteMessage(string.Format("\n[P3dPyPad] 开始无人值守设备创建测试...\n  模板目录: {0}\n  脚本目录: {1}\n  输出目录: {2}\n",
                equipmentFolder, srcDir, outDir));

            var results = new List<EquipmentTestResult>();
            var sw = System.Diagnostics.Stopwatch.StartNew();
            foreach (var template in templates)
            {
                if (template == null || string.IsNullOrEmpty(template.Name))
                {
                    continue;
                }
                // 只测源目录里确有同名脚本的模板（本仓库 06_equipment 下的构件）
                if (!File.Exists(Path.Combine(srcDir, template.Name + ".py")))
                {
                    continue;
                }

                var item = new EquipmentTestResult
                {
                    Index = results.Count + 1,
                    Name = template.Name,
                    FilePath = template.FilePath,
                    PartType = template.PartType,
                    PartSubType = template.PartSubType
                };
                var itemSw = System.Diagnostics.Stopwatch.StartNew();
                try
                {
                    var session = EquipmentBridge.CreateSessionFromTemplate(template);
                    ObjectId createdId;
                    string error;
                    var ok = EquipmentBridge.PlaceNewEquipmentAt(doc, session, Point3d.Origin, 0.0, out createdId, out error);
                    item.Success = ok && !createdId.IsNull;
                    item.Error = error ?? string.Empty;
                    if (!item.Success && !string.IsNullOrEmpty(EquipmentBridge.LastTemplateLoadError))
                    {
                        var loadDetail = "模板加载: " + EquipmentBridge.LastTemplateLoadError;
                        item.Error = string.IsNullOrEmpty(item.Error)
                            ? loadDetail
                            : item.Error + " | " + loadDetail;
                    }

                    if (item.Success)
                    {
                        using (doc.LockDocument())
                        using (var tr = doc.Database.TransactionManager.StartTransaction())
                        {
                            var ent = tr.GetObject(createdId, OpenMode.ForRead) as Entity;
                            if (ent != null)
                            {
                                try
                                {
                                    var ext = ent.GeometricExtents;
                                    item.Bounds = new[]
                                    {
                                        ext.MinPoint.X, ext.MinPoint.Y, ext.MinPoint.Z,
                                        ext.MaxPoint.X, ext.MaxPoint.Y, ext.MaxPoint.Z
                                    };
                                    var isoPath = Path.Combine(outDir, template.Name + "_iso.png");
                                    ViewportHelper.CaptureIsometricOnly(doc, ext, isoPath, template.Name);
                                    item.ImagePath = isoPath;
                                }
                                catch (Exception exEnt)
                                {
                                    item.Success = false;
                                    item.Error = "读取设备包围盒失败: " + exEnt.Message;
                                }
                            }
                            tr.Commit();
                        }

                        // 擦除测试设备，避免下一个模板受干扰
                        using (doc.LockDocument())
                        using (var tr = doc.Database.TransactionManager.StartTransaction())
                        {
                            var ent = tr.GetObject(createdId, OpenMode.ForWrite, false) as Entity;
                            if (ent != null) ent.Erase();
                            tr.Commit();
                        }
                    }
                }
                catch (Exception ex)
                {
                    item.Success = false;
                    item.Error = ex.Message;
                }
                finally
                {
                    itemSw.Stop();
                    item.DurationMs = itemSw.ElapsedMilliseconds;
                    results.Add(item);
                    ed.WriteMessage(string.Format("\n[{0}] {1} -> {2} ({3}ms)",
                        item.Index, item.Name, item.Success ? "成功" : "失败", item.DurationMs));
                }
            }
            sw.Stop();

            var success = 0;
            for (var i = 0; i < results.Count; i++)
            {
                if (results[i].Success) success++;
            }
            WriteEquipmentReport(Path.Combine(outDir, "equipment_report.json"),
                Path.Combine(outDir, "equipment_report.txt"), results, success, sw.Elapsed);
            WriteEquipmentFlag(outDir, "done");

            ed.WriteMessage(string.Format("\n[P3dPyPad] 设备创建测试完成！总数: {0}, 成功: {1}, 失败: {2}\n",
                results.Count, success, results.Count - success));
        }

        private sealed class EquipmentTestResult
        {
            public int Index { get; set; }
            public string Name { get; set; }
            public string FilePath { get; set; }
            public string PartType { get; set; }
            public string PartSubType { get; set; }
            public bool Success { get; set; }
            public double[] Bounds { get; set; }
            public string ImagePath { get; set; }
            public string Error { get; set; }
            public long DurationMs { get; set; }
        }

        /// <summary>
        /// 等级库/元件库真机闭环测试：读取 ChemicalPlant170.pspx，按真实行创建 Pipe / Elbow / Tee /
        /// Reducer / Flange / Valve 等元件，并验证两根管道通过端口真实连接（匹配）。
        /// 结果写入 pipetest_report.json 与 pipetest_done.flag，供无人值守脚本消费。
        /// </summary>
        [CommandMethod("PYPIPETEST", CommandFlags.Session)]
        public void RunPipeSpecTestHeadless()
        {
            if (!EnsurePlant3D()) return;

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            var ed = doc.Editor;

            string srcDir, outDir, configError;
            if (!TryResolveBatchPaths(out srcDir, out outDir, out configError))
            {
                ed.WriteMessage("\n[P3dPyPad] " + configError + "\n");
                return;
            }
            Directory.CreateDirectory(outDir);

            if (!PlantSpecTest.EnsureLoaded())
            {
                WritePipeFlag(outDir, "unavailable");
                ed.WriteMessage("\n[P3dPyPad] 当前环境未加载 Plant 3D 等级库模块。\n");
                return;
            }

            var specFile = Environment.GetEnvironmentVariable("P3D_SPEC_FILE");
            if (string.IsNullOrEmpty(specFile))
            {
                var candidates = new[]
                {
                    @"D:\zTEMP\TestProject2026\等级库工作表\ChemicalPlant170.pspx",
                    @"D:\zTEMP\Project 1\等级库工作表\ChemicalPlant170.pspx"
                };
                specFile = candidates.FirstOrDefault(File.Exists);
            }
            if (string.IsNullOrEmpty(specFile) || !File.Exists(specFile))
            {
                WritePipeFlag(outDir, "no-spec");
                ed.WriteMessage("\n[P3dPyPad] 未找到 ChemicalPlant170.pspx，请设置 P3D_SPEC_FILE。\n");
                return;
            }

            ed.WriteMessage(string.Format("\n[P3dPyPad] 开始等级库真机测试...\n  等级库: {0}\n  输出: {1}\n",
                specFile, outDir));

            var sw = System.Diagnostics.Stopwatch.StartNew();
            var results = new List<PipeTestResult>();
            object repository = null;
            var specName = Path.GetFileNameWithoutExtension(specFile);
            try
            {
                repository = PlantSpecTest.OpenSpecification(specFile);

                var available = PlantSpecTest.GetAvailablePartTypes(repository);
                var wanted = new[] { "Pipe", "Elbow", "Tee", "Reducer", "Flange", "Valve", "Gasket", "Bolt" };
                var targetTypes = wanted.Where(t => available.Any(a =>
                    string.Equals(a, t, StringComparison.OrdinalIgnoreCase))).ToArray();
                if (targetTypes.Length == 0)
                {
                    targetTypes = available.Take(8).ToArray();
                }

                object firstPipeWrapper = null;
                foreach (var type in targetTypes)
                {
                    var item = new PipeTestResult { PartType = type };
                    var itemSw = System.Diagnostics.Stopwatch.StartNew();
                    try
                    {
                        var rows = PlantSpecTest.SelectParts(repository, type, 1);
                        if (rows.Count == 0)
                        {
                            item.Error = "等级库中没有该类型行";
                        }
                        else
                        {
                            var row = rows[0];
                            item.Part = PlantSpecTest.GetPartDisplay(row);
                            if (string.Equals(type, "Pipe", StringComparison.OrdinalIgnoreCase))
                            {
                                object specPart = null;
                                string directError = null;
                                try
                                {
                                    specPart = PlantSpecTest.MakeSpecPart(row);
                                    item.Method = "PipePart.CreatePipe + Append";
                                    var lineGroupIds = new[] { 1, 0, -1 };
                                    object wrapper = null;
                                    foreach (var lineGroupId in lineGroupIds)
                                    {
                                        wrapper = PlantSpecTest.CreatePipe(specPart,
                                            Point3d.Origin, new Point3d(3000.0, 0.0, 0.0),
                                            null, lineGroupId, out directError);
                                        if (wrapper != null) break;
                                    }
                                    if (wrapper != null)
                                    {
                                        firstPipeWrapper = wrapper;
                                        item.Success = true;
                                        item.Created = true;
                                        item.NewIds = CountCreated(wrapper);
                                        item.Bounds = FirstBounds(doc.Database, wrapper);
                                    }
                                    else
                                    {
                                        item.Error = directError;
                                    }
                                }
                                catch (Exception exPipe)
                                {
                                    item.Error = "Pipe 直建: " + exPipe.Message;
                                }
                            }
                            else
                            {
                                item.Method = "InsertInModel(Part)";
                                var before = new HashSet<ObjectId>(PlantSpecTest.GetModelSpaceIds(doc.Database));
                                try
                                {
                                    using (doc.LockDocument())
                                    {
                                        PlantSpecTest.InsertPartIntoModel(row);
                                    }
                                    var after = PlantSpecTest.GetModelSpaceIds(doc.Database);
                                    var added = after.Where(id => !before.Contains(id)).ToArray();
                                    item.NewIds = added.Length;
                                    item.Created = added.Length > 0;
                                    item.Success = added.Length > 0;
                                    if (added.Length > 0)
                                    {
                                        item.Bounds = PlantSpecTest.GetBounds(doc.Database, added[0]);
                                        item.CreatedTypes = DescribeEntities(doc.Database, added);
                                    }
                                    else
                                    {
                                        item.Error = "InsertInModel 未新增实体";
                                    }
                                }
                                catch (Exception exIns)
                                {
                                    item.Error = "InsertInModel: " + (exIns.InnerException ?? exIns).Message;
                                }
                            }
                        }
                    }
                    catch (Exception ex)
                    {
                        item.Error = (ex.InnerException ?? ex).Message;
                    }
                    finally
                    {
                        itemSw.Stop();
                        item.DurationMs = itemSw.ElapsedMilliseconds;
                        results.Add(item);
                        ed.WriteMessage(string.Format("\n[{0}] {1} -> {2} ({3}ms)",
                            results.Count, type, item.Success ? "成功" : "失败", item.DurationMs));
                    }
                }

                // 真实匹配：第二根管以第一根管的末端端口为起点创建，验证端口解析和坐标重合。
                var match = new PipeTestResult
                {
                    PartType = "PipeMatch",
                    Method = "PipePart.CreatePipe + Append(prevPort)"
                };
                var matchSw = System.Diagnostics.Stopwatch.StartNew();
                try
                {
                    if (firstPipeWrapper == null)
                    {
                        match.Error = "第一根管未创建，无法测试匹配";
                    }
                    else
                    {
                        var rows = PlantSpecTest.SelectParts(repository, "Pipe", 1);
                        var specPart = PlantSpecTest.MakeSpecPart(rows[0]);
                        var prevPort = firstPipeWrapper.GetType().GetProperty("LastCreatedPort")
                            .GetValue(firstPipeWrapper, null);
                        string matchError;
                        var wrapper = PlantSpecTest.CreatePipe(specPart,
                            new Point3d(3000.0, 0.0, 0.0), new Point3d(6000.0, 0.0, 0.0),
                            prevPort, 1, out matchError);
                        match.Created = wrapper != null;
                        match.NewIds = wrapper == null ? 0 : CountCreated(wrapper);
                        match.Bounds = wrapper == null ? null : FirstBounds(doc.Database, wrapper);
                        if (wrapper == null)
                        {
                            match.Error = matchError;
                        }
                        else
                        {
                            var firstPort = wrapper.GetType().GetProperty("FirstCreatedPort")
                                .GetValue(wrapper, null);
                            var resolvedPrev = PlantSpecTest.PairResolved(prevPort);
                            var resolvedNew = PlantSpecTest.PairResolved(firstPort);
                            var p1 = PlantSpecTest.PairPosition(prevPort);
                            var p2 = PlantSpecTest.PairPosition(firstPort);
                            match.PortResolved = resolvedPrev && resolvedNew;
                            match.PortDistance = p1.HasValue && p2.HasValue ? p1.Value.DistanceTo(p2.Value) : (double?)null;
                            match.Success = match.Created && match.PortResolved == true &&
                                match.PortDistance.HasValue && match.PortDistance.Value < 0.01;
                            if (!match.Success)
                            {
                                match.Error = string.Format("端口解析={0}/{1}, 距离={2}",
                                    resolvedPrev, resolvedNew,
                                    match.PortDistance.HasValue
                                        ? match.PortDistance.Value.ToString("F4", CultureInfo.InvariantCulture)
                                        : "n/a");
                            }
                        }
                    }
                }
                catch (Exception exMatch)
                {
                    match.Error = (exMatch.InnerException ?? exMatch).Message;
                }
                finally
                {
                    matchSw.Stop();
                    match.DurationMs = matchSw.ElapsedMilliseconds;
                    results.Add(match);
                    ed.WriteMessage(string.Format("\n[{0}] PipeMatch -> {1} ({2}ms)",
                        results.Count, match.Success ? "成功" : "失败", match.DurationMs));
                }
            }
            catch (Exception ex)
            {
                ed.WriteMessage("\n[P3dPyPad] 等级库测试异常: " + (ex.InnerException ?? ex).Message + "\n");
                results.Add(new PipeTestResult
                {
                    PartType = "SpecOpen",
                    Error = (ex.InnerException ?? ex).Message
                });
            }
            finally
            {
                var disposable = repository as IDisposable;
                if (disposable != null)
                {
                    try { disposable.Dispose(); } catch { }
                }
            }
            sw.Stop();

            var ok = results.Count(r => r.Success);
            WritePipeReport(Path.Combine(outDir, "pipetest_report.json"),
                Path.Combine(outDir, "pipetest_report.txt"),
                specFile, results, ok, sw.Elapsed);
            WritePipeFlag(outDir, "done");

            ed.WriteMessage(string.Format(
                "\n[P3dPyPad] 等级库真机测试完成！总数: {0}, 成功: {1}, 失败: {2}\n",
                results.Count, ok, results.Count - ok));
        }

        private sealed class PipeTestResult
        {
            public string PartType { get; set; }
            public string Part { get; set; }
            public string Method { get; set; }
            public bool Success { get; set; }
            public bool Created { get; set; }
            public int NewIds { get; set; }
            public string CreatedTypes { get; set; }
            public double[] Bounds { get; set; }
            public bool? PortResolved { get; set; }
            public double? PortDistance { get; set; }
            public long DurationMs { get; set; }
            public string Error { get; set; }
        }

        private static int CountCreated(object pipeWrapper)
        {
            var ids = pipeWrapper.GetType().GetProperty("CreatedIds").GetValue(pipeWrapper, null) as ObjectId[];
            return ids == null ? 0 : ids.Length;
        }

        private static double[] FirstBounds(Database db, object pipeWrapper)
        {
            var ids = pipeWrapper.GetType().GetProperty("CreatedIds").GetValue(pipeWrapper, null) as ObjectId[];
            if (ids == null || ids.Length == 0) return null;
            return PlantSpecTest.GetBounds(db, ids[0]);
        }

        private static string DescribeEntities(Database db, ObjectId[] ids)
        {
            var names = new List<string>();
            using (var tr = db.TransactionManager.StartTransaction())
            {
                foreach (var id in ids)
                {
                    try
                    {
                        var obj = tr.GetObject(id, OpenMode.ForRead, false);
                        var ent = obj as Entity;
                        names.Add(ent == null ? obj.GetType().Name :
                            ent.GetType().FullName + " [" + ent.GetRXClass().DxfName + "]");
                    }
                    catch { }
                }
                tr.Commit();
            }
            return string.Join(" | ", names.ToArray());
        }

        private static void WritePipeFlag(string outDir, string state)
        {
            try
            {
                File.WriteAllText(Path.Combine(outDir, "pipetest_done.flag"),
                    DateTime.Now.ToString("o") + "\n" + state);
            }
            catch { }
        }

        private static void WritePipeReport(string jsonPath, string textPath, string specFile,
            List<PipeTestResult> results, int success, TimeSpan elapsed)
        {
            var sb = new StringBuilder();
            sb.Append("{\n");
            sb.AppendFormat("  \"generated\": \"{0}\",\n", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"));
            sb.AppendFormat("  \"spec_file\": \"{0}\",\n", EscapeJson(specFile));
            sb.AppendFormat("  \"total\": {0},\n", results.Count);
            sb.AppendFormat("  \"success\": {0},\n", success);
            sb.AppendFormat("  \"failed\": {0},\n", results.Count - success);
            sb.AppendFormat(CultureInfo.InvariantCulture,
                "  \"duration_seconds\": {0:F2},\n", elapsed.TotalSeconds);
            sb.Append("  \"results\": [\n");
            for (var i = 0; i < results.Count; i++)
            {
                var it = results[i];
                sb.Append("    {\n");
                sb.AppendFormat("      \"part_type\": \"{0}\",\n", EscapeJson(it.PartType));
                sb.AppendFormat("      \"part\": \"{0}\",\n", EscapeJson(it.Part));
                sb.AppendFormat("      \"method\": \"{0}\",\n", EscapeJson(it.Method));
                sb.AppendFormat("      \"success\": {0},\n", it.Success ? "true" : "false");
                sb.AppendFormat("      \"created\": {0},\n", it.Created ? "true" : "false");
                sb.AppendFormat("      \"new_ids\": {0},\n", it.NewIds);
                sb.AppendFormat("      \"created_types\": \"{0}\",\n", EscapeJson(it.CreatedTypes));
                if (it.Bounds != null && it.Bounds.Length == 6)
                {
                    sb.AppendFormat(CultureInfo.InvariantCulture,
                        "      \"bbox\": [{0:F3}, {1:F3}, {2:F3}, {3:F3}, {4:F3}, {5:F3}],\n",
                        it.Bounds[0], it.Bounds[1], it.Bounds[2], it.Bounds[3], it.Bounds[4], it.Bounds[5]);
                }
                else
                {
                    sb.Append("      \"bbox\": null,\n");
                }
                sb.AppendFormat("      \"port_resolved\": {0},\n",
                    it.PortResolved.HasValue ? (it.PortResolved.Value ? "true" : "false") : "null");
                sb.AppendFormat(CultureInfo.InvariantCulture, "      \"port_distance\": {0},\n",
                    it.PortDistance.HasValue ? it.PortDistance.Value.ToString("F6", CultureInfo.InvariantCulture) : "null");
                sb.AppendFormat("      \"duration_ms\": {0},\n", it.DurationMs);
                sb.AppendFormat("      \"error\": \"{0}\"\n", EscapeJson(it.Error));
                sb.Append(i < results.Count - 1 ? "    },\n" : "    }\n");
            }
            sb.Append("  ]\n}\n");
            File.WriteAllText(jsonPath, sb.ToString(), new UTF8Encoding(false));

            var tb = new StringBuilder();
            tb.AppendLine("P3dPyPad 等级库/元件库真机测试报告");
            tb.AppendLine(new string('=', 66));
            tb.AppendFormat("等级库 : {0}\n", specFile);
            tb.AppendFormat("生成时间 : {0}\n", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"));
            tb.AppendFormat("总数 : {0}，成功 {1}，失败 {2}\n", results.Count, success, results.Count - success);
            tb.AppendFormat("总耗时 : {0:F1} 秒\n\n", elapsed.TotalSeconds);
            foreach (var it in results)
            {
                tb.AppendFormat("{0} {1} [{2}] {3}ms\n",
                    it.Success ? "OK  " : "FAIL", it.PartType, it.Method, it.DurationMs);
                if (!string.IsNullOrEmpty(it.Part)) tb.AppendFormat("      part: {0}\n", it.Part);
                if (!string.IsNullOrEmpty(it.CreatedTypes)) tb.AppendFormat("      types: {0}\n", it.CreatedTypes);
                if (!string.IsNullOrEmpty(it.Error)) tb.AppendFormat("      {0}\n", it.Error);
            }
            File.WriteAllText(textPath, tb.ToString(), new UTF8Encoding(false));
        }

        private static void WriteEquipmentFlag(string outDir, string state)
        {
            try
            {
                File.WriteAllText(Path.Combine(outDir, "equipment_done.flag"),
                    DateTime.Now.ToString("o") + "\n" + state);
            }
            catch { }
        }

        private static void WriteEquipmentReport(string jsonPath, string textPath,
            List<EquipmentTestResult> results, int success, TimeSpan elapsed)
        {
            var sb = new StringBuilder();
            sb.Append("{\n");
            sb.AppendFormat("  \"generated\": \"{0}\",\n", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"));
            sb.AppendFormat("  \"total\": {0},\n", results.Count);
            sb.AppendFormat("  \"success\": {0},\n", success);
            sb.AppendFormat("  \"failed\": {0},\n", results.Count - success);
            sb.AppendFormat("  \"duration_seconds\": {0:F2},\n", elapsed.TotalSeconds.ToString(System.Globalization.CultureInfo.InvariantCulture));
            sb.Append("  \"results\": [\n");
            for (var i = 0; i < results.Count; i++)
            {
                var it = results[i];
                sb.Append("    {\n");
                sb.AppendFormat("      \"index\": {0},\n", it.Index);
                sb.AppendFormat("      \"name\": \"{0}\",\n", EscapeJson(it.Name));
                sb.AppendFormat("      \"script_path\": \"{0}\",\n", EscapeJson(it.FilePath));
                sb.AppendFormat("      \"part_type\": \"{0}\",\n", EscapeJson(it.PartType));
                sb.AppendFormat("      \"part_sub_type\": \"{0}\",\n", EscapeJson(it.PartSubType));
                sb.AppendFormat("      \"success\": {0},\n", it.Success ? "true" : "false");
                if (it.Bounds != null && it.Bounds.Length == 6)
                {
                    sb.AppendFormat(System.Globalization.CultureInfo.InvariantCulture,
                        "      \"bbox\": [{0:F3}, {1:F3}, {2:F3}, {3:F3}, {4:F3}, {5:F3}],\n",
                        it.Bounds[0], it.Bounds[1], it.Bounds[2], it.Bounds[3], it.Bounds[4], it.Bounds[5]);
                }
                else
                {
                    sb.Append("      \"bbox\": null,\n");
                }
                sb.AppendFormat("      \"duration_ms\": {0},\n", it.DurationMs);
                sb.AppendFormat("      \"image_path\": \"{0}\",\n", EscapeJson(it.ImagePath));
                sb.AppendFormat("      \"error\": \"{0}\"\n", EscapeJson(it.Error));
                sb.Append(i < results.Count - 1 ? "    },\n" : "    }\n");
            }
            sb.Append("  ]\n}\n");
            File.WriteAllText(jsonPath, sb.ToString(), new UTF8Encoding(false));

            var tb = new StringBuilder();
            tb.AppendLine("P3dPyPad 设备创建测试报告");
            tb.AppendLine(new string('=', 60));
            tb.AppendFormat("生成时间 : {0}\n", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"));
            tb.AppendFormat("总数     : {0}，成功 {1}，失败 {2}\n", results.Count, success, results.Count - success);
            tb.AppendFormat("总耗时   : {0:F1} 秒\n\n", elapsed.TotalSeconds);
            foreach (var it in results)
            {
                tb.AppendFormat("{0} {1} [{2} / {3}] {4}ms\n",
                    it.Success ? "OK  " : "FAIL", it.Name, it.PartType, it.PartSubType, it.DurationMs);
                if (!string.IsNullOrEmpty(it.Error))
                {
                    tb.AppendFormat("      {0}\n", it.Error);
                }
            }
            File.WriteAllText(textPath, tb.ToString(), new UTF8Encoding(false));
        }

        private static string EscapeJson(string value)
        {
            if (string.IsNullOrEmpty(value)) return string.Empty;
            return value.Replace("\\", "\\\\").Replace("\"", "\\\"")
                        .Replace("\r", "\\r").Replace("\n", "\\n").Replace("\t", "\\t");
        }

        /// <summary>读取批量测试的源/输出目录：环境变量优先，其次临时配置文件。</summary>
        private static bool TryResolveBatchPaths(out string srcDir, out string outDir, out string error)
        {
            srcDir = null;
            outDir = null;
            error = null;

            var srcEnv = Environment.GetEnvironmentVariable("P3D_BATCH_SRC");
            var outEnv = Environment.GetEnvironmentVariable("P3D_BATCH_OUT");

            var cfgFile = Path.Combine(Path.GetTempPath(), "p3d_batch_cfg.txt");
            if (File.Exists(cfgFile))
            {
                try
                {
                    var lines = File.ReadAllLines(cfgFile);
                    if (string.IsNullOrEmpty(srcEnv) && lines.Length > 0 && Directory.Exists(lines[0].Trim()))
                    {
                        srcEnv = lines[0].Trim();
                    }
                    if (string.IsNullOrEmpty(outEnv) && lines.Length > 1 && !string.IsNullOrEmpty(lines[1].Trim()))
                    {
                        outEnv = lines[1].Trim();
                    }
                }
                catch { }
            }

            srcDir = !string.IsNullOrEmpty(srcEnv) && Directory.Exists(srcEnv) ? Path.GetFullPath(srcEnv) : null;
            if (string.IsNullOrEmpty(srcDir))
            {
                error = "未指定批量测试源目录，请设置 P3D_BATCH_SRC 或配置文件。";
                return false;
            }

            outDir = !string.IsNullOrEmpty(outEnv) ? Path.GetFullPath(outEnv) : null;
            if (string.IsNullOrEmpty(outDir))
            {
                error = "未指定批量测试输出目录，请设置 P3D_BATCH_OUT 或配置文件。";
                return false;
            }
            return true;
        }

        [CommandMethod("PYLANG", CommandFlags.Session)]
        public void ToggleLanguage()
        {
            if (!EnsurePlant3D()) return;

            var next = LocalizationManager.IsChinese ? LanguageOption.English : LanguageOption.Chinese;
            LocalizationManager.SetLanguage(next);
            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc != null)
            {
                doc.Editor.WriteMessage(string.Format("\nP3dPyPad: UI 语言已切换为 {0} ({1})\n",
                    LocalizationManager.IsChinese ? "中文 (Chinese)" : "English",
                    LocalizationManager.CurrentCultureCode));
            }
        }

        [CommandMethod("PYMANUAL", CommandFlags.Session)]
        public void ShowUserManual()
        {
            if (!EnsurePlant3D()) return;

            var asmDir = Path.GetDirectoryName(typeof(PluginApplication).Assembly.Location) ?? string.Empty;
            var candidates = new[]
            {
                Path.Combine(asmDir, "Resources", "user_manual.html"),
                Path.Combine(asmDir, "..", "Resources", "user_manual.html"),
                Path.Combine(asmDir, "..", "..", "docs", "工程师使用手册.md"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "P3dPyPad", "pyscripts", "index.html"),
            };

            string target = null;
            foreach (var c in candidates)
            {
                try
                {
                    var full = Path.GetFullPath(c);
                    if (File.Exists(full))
                    {
                        target = full;
                        break;
                    }
                }
                catch { }
            }

            if (string.IsNullOrEmpty(target))
            {
                System.Windows.MessageBox.Show(
                    LocalizationManager.IsChinese
                        ? "未找到离线用户手册文件 (Resources\\user_manual.html)。\n可访问项目文档：https://github.com/zly258/P3dPyPad"
                        : "Offline user manual (Resources\\user_manual.html) not found.\nOnline docs: https://github.com/zly258/P3dPyPad",
                    "P3dPyPad",
                    System.Windows.MessageBoxButton.OK,
                    System.Windows.MessageBoxImage.Information);
                return;
            }

            try
            {
                System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo
                {
                    FileName = target,
                    UseShellExecute = true,
                });
            }
            catch (Exception ex)
            {
                System.Windows.MessageBox.Show(
                    (LocalizationManager.IsChinese ? "打开用户手册失败：" : "Failed to open user manual: ") + ex.Message + "\n" + target,
                    "P3dPyPad",
                    System.Windows.MessageBoxButton.OK,
                    System.Windows.MessageBoxImage.Warning);
            }
        }

        [CommandMethod("PYABOUT", CommandFlags.Session)]
        public void ShowAbout()
        {
            if (!EnsurePlant3D()) return;

            var win = new AboutWindow();
            UserSettings.ShowModalWindowOnAutoCad(win, topmost: true);
        }

        public static void OpenSingleTest(string scriptPath)
        {
            if (!ProductGuard.EnsurePlant3D()) return;

            try
            {
                EnsureAvalonEditLoaded();

                if (_window == null)
                {
                    _window = new ScriptPadWindow();
                    _window.Closed += delegate { _window = null; };
                    UserSettings.ShowModelessWindowOnAutoCad(_window);
                }
                else
                {
                    if (_window.WindowState == System.Windows.WindowState.Minimized)
                    {
                        _window.WindowState = System.Windows.WindowState.Normal;
                    }
                    _window.Activate();
                }

                if (!string.IsNullOrEmpty(scriptPath) && File.Exists(scriptPath))
                {
                    _window.OpenScriptPath(scriptPath);
                }
            }
            catch (System.Exception ex)
            {
                ReportWindowError("脚本测试窗口打开失败", ex);
            }
        }

        private static void EnsureAvalonEditLoaded()
        {
            try
            {
                var path = FindDependencyPath("ICSharpCode.AvalonEdit");
                if (string.IsNullOrEmpty(path) || !File.Exists(path)) return;

                foreach (var loaded in AppDomain.CurrentDomain.GetAssemblies())
                {
                    try
                    {
                        if (string.Equals(loaded.GetName().Name, "ICSharpCode.AvalonEdit", StringComparison.OrdinalIgnoreCase))
                        {
                            return;
                        }
                    }
                    catch { }
                }

#if NET8_0_OR_GREATER
                var alc = AssemblyLoadContext.GetLoadContext(typeof(PluginApplication).Assembly) ?? AssemblyLoadContext.Default;
                alc.LoadFromAssemblyPath(path);
#else
                Assembly.LoadFrom(path);
#endif
            }
            catch
            {
            }
        }

        private static void ReportWindowError(string title, System.Exception ex)
        {
            var detail = ex?.InnerException != null ? (ex.Message + "\n" + ex.InnerException.Message) : (ex?.Message ?? "未知错误");
            try
            {
                var doc = AcadApp.DocumentManager.MdiActiveDocument;
                doc?.Editor?.WriteMessage("\n[P3dPyPad] " + title + ": " + detail + "\n");
            }
            catch { }

            try
            {
                System.Windows.MessageBox.Show(detail, "P3dPyPad - " + title, System.Windows.MessageBoxButton.OK, System.Windows.MessageBoxImage.Error);
            }
            catch { }
        }

        public static void OpenBatchTest(string folderPath)
        {
            if (!ProductGuard.EnsurePlant3D()) return;

            if (_batchWindow == null)
            {
                _batchWindow = new BatchTestWindow();
                _batchWindow.Closed += delegate { _batchWindow = null; };
                UserSettings.ShowModelessWindowOnAutoCad(_batchWindow);
            }
            else
            {
                if (_batchWindow.WindowState == System.Windows.WindowState.Minimized)
                {
                    _batchWindow.WindowState = System.Windows.WindowState.Normal;
                }
                _batchWindow.Activate();
            }

            if (!string.IsNullOrEmpty(folderPath) && Directory.Exists(folderPath))
            {
                _batchWindow.SetSourceDirectory(folderPath);
            }
        }

        public static void OpenEquipmentCreate()
        {
            if (!ProductGuard.EnsurePlant3D()) return;

            try
            {
                if (_equipmentWindow == null)
                {
                    _equipmentWindow = new EquipmentManagerWindow();
                    _equipmentWindow.Closed += delegate { _equipmentWindow = null; };
                    UserSettings.ShowModelessWindowOnAutoCad(_equipmentWindow);
                }
                else
                {
                    if (_equipmentWindow.WindowState == System.Windows.WindowState.Minimized)
                    {
                        _equipmentWindow.WindowState = System.Windows.WindowState.Normal;
                    }
                    _equipmentWindow.Activate();
                }
            }
            catch (System.Exception ex)
            {
                ReportWindowError("创建设备窗口打开失败", ex);
            }
        }

        private static string FindDependencyPath(string simpleName)
        {
            if (string.IsNullOrEmpty(simpleName))
            {
                return null;
            }

            var fileName = simpleName + ".dll";
            var folder = Path.GetDirectoryName(typeof(PluginApplication).Assembly.Location);
            var searchDirs = new[]
            {
                folder,
                AppDomain.CurrentDomain.BaseDirectory,
                Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "PLNT3D"),
            };

            foreach (var dir in searchDirs)
            {
                if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) continue;
                var candidate = Path.Combine(dir, fileName);
                if (File.Exists(candidate))
                {
                    return candidate;
                }
            }

            return null;
        }

#if NET8_0_OR_GREATER
        private static Assembly ResolveInLoadContext(AssemblyLoadContext context, AssemblyName assemblyName)
        {
            var candidate = FindDependencyPath(assemblyName != null ? assemblyName.Name : null);
            return !string.IsNullOrEmpty(candidate) ? context.LoadFromAssemblyPath(candidate) : null;
        }
#endif

        private static Assembly ResolvePluginAssembly(object sender, ResolveEventArgs args)
        {
            var candidate = FindDependencyPath(new AssemblyName(args.Name).Name);
            return !string.IsNullOrEmpty(candidate) ? Assembly.LoadFrom(candidate) : null;
        }

        private static bool EnsurePlant3D()
        {
            if (!ProductGuard.EnsurePlant3D())
            {
                return false;
            }

            EnsureRibbon();
            return true;
        }

        [CommandMethod("PYDEPLOY", CommandFlags.Modal)]
        public void OpenOneClickDeploy()
        {
            if (!EnsurePlant3D())
            {
                return;
            }

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            string loadErr;
            var scanCtx = OneClickDeployService.PrepareDeployScanContext(doc, out loadErr);
            if (!string.IsNullOrEmpty(loadErr))
            {
                System.Windows.MessageBox.Show(
                    loadErr,
                    LocalizationManager.IsChinese ? "P3dPyPad 一键部署" : "P3dPyPad One-Click Deploy",
                    System.Windows.MessageBoxButton.OK,
                    System.Windows.MessageBoxImage.Warning);
                return;
            }

            // 先秒开界面并显示 Loading，后台异步扫描 23 个 SQLite 等级库，消除打开卡顿
            var selector = new DeploySpecSelectWindow(scanCtx);
            if (UserSettings.ShowModalWindowOnAutoCad(selector, topmost: true) != true)
            {
                try
                {
                    doc?.Editor.WriteMessage(LocalizationManager.IsChinese
                        ? "\n[PYDEPLOY] 已取消部署。\n"
                        : "\n[PYDEPLOY] Deployment cancelled.\n");
                }
                catch { }
                return;
            }
            var selectedSpecStems = selector.SelectedSpecStems;
            var syncScriptsAndEquipment = selector.SyncScriptsAndEquipment;
            var appendToNativeLibraries = selector.AppendToNativeLibraries;
            var scriptsAndPreviewsOnly = selector.ScriptsAndPreviewsOnly;
            var archiveObsoleteLibraries = selector.ArchiveObsoleteLibraries;

            OneClickDeployService.DeployResult res;
            string logPath;
            using (var ui = new DeployProgress())
            {
                logPath = ui.LogPath;
                try
                {
                    res = OneClickDeployService.Execute(doc, ui.Report, selectedSpecStems, syncScriptsAndEquipment, appendToNativeLibraries, scriptsAndPreviewsOnly, archiveObsoleteLibraries);
                    ui.Report(100, res.Success
                        ? (res.ScriptsAndPreviewsOnly
                            ? $"脚本与预览图更新完成：已同步 {res.ScriptsCopied} 个文件（未改动任何库数据）"
                            : $"部署完成：元件库 {res.CatalogsCopied}，缩略图 {res.CatalogThumbDirsCopied} 目录/{res.CatalogThumbFilesCopied} 张，CPak 等级库 {res.CpakSpecsCopied}，项目等级库 {res.SpecsCopied}（新挂载 {res.SpecsAttached}）")
                        : res.ErrorMessage);
                }
                catch (Exception ex)
                {
                    ui.Report(100, ex.ToString());
                    res = new OneClickDeployService.DeployResult { ErrorMessage = ex.GetBaseException().Message };
                }
            }
            if (!res.Success)
            {
                var failWin = new DeployResultWindow(res, logPath, res.ErrorMessage ?? string.Empty);
                UserSettings.ShowModalWindowOnAutoCad(failWin, topmost: true);
                return;
            }

            var sb = new StringBuilder();
            sb.AppendLine("Log: " + logPath);
            if (LocalizationManager.IsChinese)
            {
                if (res.ScriptsAndPreviewsOnly)
                {
                    sb.AppendLine("脚本与预览图更新已完成（未修改任何库数据）：");
                    sb.AppendLine($"• 已按分类更新脚本与缩略图（.py 与四档 PNG）：{res.ScriptsCopied} 个");
                    sb.AppendLine($"  目标目录：{res.TargetCpakDir}\\CustomScripts");
                    sb.AppendLine("• 已跳过设备模板 (.peqx)、元件库 (.pcat/.acat)、等级库 (.pspc/.pspx)、项目挂载 (Piping.dcf) 与原厂库。");
                }
                else
                {
                sb.AppendLine("一键部署已完成：");
                sb.AppendLine($"• 已按分类拷贝脚本与缩略图（.py 与四档 PNG）：{res.ScriptsCopied} 个");
                if (res.ObsoleteArchivedCount > 0 && !string.IsNullOrEmpty(res.ObsoleteBackupDir))
                {
                    sb.AppendLine($"• 已归档废弃旧库：{res.ObsoleteArchivedCount} 项（备份至：{res.ObsoleteBackupDir}）");
                }
                sb.AppendLine($"  目标目录：{res.TargetCpakDir}\\CustomScripts");
                sb.AppendLine($"• 已自动注册设备模板（.peqx）：{res.EquipmentRegistered} 台");
                sb.AppendLine($"• 已拷贝扩展元件库（.pcat/.acat）：{res.CatalogsCopied} 个（缩略图 {res.CatalogThumbDirsCopied} 目录 / {res.CatalogThumbFilesCopied} 张）");
                if (res.CpakSpecsCopied > 0)
                {
                    sb.AppendLine($"• 已拷贝等级库（.pspc/.pspx）至 CPak Common：{res.CpakSpecsCopied} 个文件");
                }
                if (!string.IsNullOrEmpty(res.ProjectSpecDir))
                {
                    sb.AppendLine($"• 已拷贝扩展等级库（.pspc/.pspx）至当前项目：{res.SpecsCopied} 个文件（本次新挂载 {res.SpecsAttached} 套）");
                    sb.AppendLine($"  项目等级库目录：{res.ProjectSpecDir}");
                }
                else
                {
                    sb.AppendLine("• 提示：当前未检测到打开的 Plant 3D 项目，请打开项目后再次点击或手动拷贝 .pspc/.pspx 到项目 Spec Sheets 目录。");
                }
                if (res.NativeAppendLogs.Count > 0)
                {
                    sb.AppendLine($"• 已按模板幂等追加至原厂库（{res.NativeAppendLogs.Count} 项，零重复）：");
                    foreach (var line in res.NativeAppendLogs)
                    {
                        sb.AppendLine("  - " + line);
                    }
                }
                }
                if (res.Warnings.Count > 0)
                {
                    sb.AppendLine($"• 注意（{res.Warnings.Count} 项告警）：");
                    foreach (var w in res.Warnings)
                    {
                        sb.AppendLine("  - " + w);
                    }
                }
                if (res.RegisterVerified)
                {
                    sb.AppendLine("• 已执行 PLANTREGISTERCUSTOMSCRIPTS，注册表由官方命令生成并回读验证通过。");
                }
                else if (res.RegisterCommandSent)
                {
                    sb.AppendLine("• PLANTREGISTERCUSTOMSCRIPTS 注册未通过：" + (res.RegistryMessage ?? "未知"));
                    sb.AppendLine("  请查看命令行报错并手动运行 PLANTREGISTERCUSTOMSCRIPTS，或执行 PYCHECK 体检。");
                }
                if (res.RegistryIssueCount > 0)
                {
                    sb.AppendLine("• 注册表遗留问题：" + res.RegistryIssueCount + " 项 — 运行 PYCHECK 可查看并修复。");
                }
                sb.AppendLine("★ 必须完全退出 AutoCAD Plant 3D 再重新打开，才会刷新「创建新元件 → Plant 3D 参数化图形」列表（只关 Spec Editor 无效）。");
            }
            else
            {
                if (res.ScriptsAndPreviewsOnly)
                {
                    sb.AppendLine("Scripts & Previews Update Completed (no catalog/spec data changed):");
                    sb.AppendLine($"• Updated categorized scripts & thumbnails (.py / 4-size PNG): {res.ScriptsCopied}");
                    sb.AppendLine($"  Target: {res.TargetCpakDir}\\CustomScripts");
                    sb.AppendLine("• Skipped equipment (.peqx), catalogs (.pcat/.acat), specs (.pspc/.pspx), Piping.dcf attach, and native catalogs.");
                }
                else
                {
                sb.AppendLine("One-Click Deployment Completed:");
                sb.AppendLine($"• Copied categorized scripts & thumbnails (.py / _200.png): {res.ScriptsCopied}");
                sb.AppendLine($"  Target: {res.TargetCpakDir}\\CustomScripts");
                sb.AppendLine($"• Registered equipment (.peqx): {res.EquipmentRegistered}");
                sb.AppendLine($"• Copied catalog files (.pcat/.acat): {res.CatalogsCopied} (thumbnails: {res.CatalogThumbDirsCopied} dirs / {res.CatalogThumbFilesCopied} files)");
                if (res.CpakSpecsCopied > 0)
                {
                    sb.AppendLine($"• Copied spec files (.pspc/.pspx) to CPak Common: {res.CpakSpecsCopied}");
                }
                if (!string.IsNullOrEmpty(res.ProjectSpecDir))
                {
                    sb.AppendLine($"• Copied spec files (.pspc/.pspx) to current project: {res.SpecsCopied} (newly attached: {res.SpecsAttached})");
                    sb.AppendLine($"  Spec Sheets: {res.ProjectSpecDir}");
                }
                else
                {
                    sb.AppendLine("• Note: No active Plant 3D project detected; open a project to auto-copy specs.");
                }
                if (res.NativeAppendLogs.Count > 0)
                {
                    sb.AppendLine($"• 已按模板幂等追加至原厂库（{res.NativeAppendLogs.Count} 项，零重复）：");
                    foreach (var line in res.NativeAppendLogs)
                    {
                        sb.AppendLine("  - " + line);
                    }
                }
                }
                if (res.Warnings.Count > 0)
                {
                    sb.AppendLine($"• Warnings ({res.Warnings.Count}):");
                    foreach (var w in res.Warnings)
                    {
                        sb.AppendLine("  - " + w);
                    }
                }
                if (res.RegisterVerified)
                {
                    sb.AppendLine("• PLANTREGISTERCUSTOMSCRIPTS executed; registries were generated by the official command and passed read-back verification.");
                }
                else if (res.RegisterCommandSent)
                {
                    sb.AppendLine("• PLANTREGISTERCUSTOMSCRIPTS registration did not pass: " + (res.RegistryMessage ?? "unknown"));
                    sb.AppendLine("  Check the command line, run PLANTREGISTERCUSTOMSCRIPTS manually, or run PYCHECK to diagnose.");
                }
                if (res.RegistryIssueCount > 0)
                {
                    sb.AppendLine("• Legacy registry issues: " + res.RegistryIssueCount + " - run PYCHECK to inspect and repair.");
                }
                sb.AppendLine("★ Fully exit AutoCAD Plant 3D and reopen it to refresh the Create New Component -> Plant 3D Parametric Shapes list (closing Spec Editor alone is not enough).");
            }

            if (doc != null)
            {
                try
                {
                    doc.Editor.WriteMessage("\n" + sb.ToString() + "\n");
                }
                catch { }
            }

            var resultWin = new DeployResultWindow(res, logPath, sb.ToString());
            UserSettings.ShowModalWindowOnAutoCad(resultWin, topmost: true);
        }

        [CommandMethod("PYROLLBACK", CommandFlags.Modal)]
        public void RollbackOneClickDeploy()
        {
            if (!EnsurePlant3D())
            {
                return;
            }

            var title = LocalizationManager.IsChinese ? "P3dPyPad 还原部署" : "P3dPyPad Rollback Deploy";
            if (!DeploySnapshotStore.HasActiveSnapshot())
            {
                System.Windows.MessageBox.Show(
                    LocalizationManager.IsChinese
                        ? "未找到可还原的部署快照（尚未执行过一键部署，或已还原完成）。"
                        : "No deployment snapshot found to rollback.",
                    title,
                    System.Windows.MessageBoxButton.OK,
                    System.Windows.MessageBoxImage.Information);
                return;
            }

            var confirm = System.Windows.MessageBox.Show(
                LocalizationManager.IsChinese
                    ? "确定要撤回「一键部署」并恢复到部署前的状态吗？\n\n将按快照还原被覆盖的原文件、删除本插件释放的脚本/设备/元件库与等级库，不会影响您原有的任何文件。"
                    : "Rollback One-Click Deployment and restore files to pre-deploy state?\n\nBacked-up original files will be restored and files added by P3dPyPad will be removed without touching your own files.",
                title,
                System.Windows.MessageBoxButton.YesNo,
                System.Windows.MessageBoxImage.Question);
            if (confirm != System.Windows.MessageBoxResult.Yes)
            {
                return;
            }

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            var res = OneClickDeployService.Rollback(doc);
            var msg = LocalizationManager.IsChinese
                ? $"部署还原已完成：\n• 已还原原文件：{res.RestoredFiles} 个\n• 已清理新增文件：{res.DeletedFiles} 个\n• 已清理空目录：{res.RemovedDirs} 个"
                  + (res.FailedCount > 0 ? $"\n• 有 {res.FailedCount} 个文件因被占用未能处理，请关闭 Spec Editor/Plant 3D 后通过卸载向导再次还原。" : "\n• 建议重启 AutoCAD Plant 3D 使缓存刷新生效。")
                : $"Deployment rollback completed:\n• Restored originals: {res.RestoredFiles}\n• Deleted added files: {res.DeletedFiles}\n• Removed empty dirs: {res.RemovedDirs}"
                  + (res.FailedCount > 0 ? $"\n• {res.FailedCount} file(s) were locked. Close Plant 3D/Spec Editor and uninstall or retry." : "\n• Restart AutoCAD Plant 3D to refresh caches.");

            if (doc != null)
            {
                try
                {
                    doc.Editor.WriteMessage("\n" + msg + "\n");
                }
                catch { }
            }

            System.Windows.MessageBox.Show(
                msg,
                title,
                System.Windows.MessageBoxButton.OK,
                res.FailedCount > 0 ? System.Windows.MessageBoxImage.Warning : System.Windows.MessageBoxImage.Information);
        }

        [CommandMethod("PYPACKLOG", CommandFlags.Session)]
        public void PackDiagnosticLogs()
        {
            if (!EnsurePlant3D()) return;

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            var zh = LocalizationManager.IsChinese;
            var title = zh ? "P3dPyPad 打包诊断日志 (PYPACKLOG)" : "P3dPyPad Pack Diagnostic Logs (PYPACKLOG)";

            string selectedDir;
            using (var dlg = new System.Windows.Forms.FolderBrowserDialog())
            {
                dlg.Description = zh
                    ? "请选择诊断日志 ZIP 的保存目录"
                    : "Select the folder to save the diagnostic log ZIP";
                dlg.ShowNewFolderButton = true;
                try
                {
                    var desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                    if (!string.IsNullOrEmpty(desktop) && Directory.Exists(desktop))
                    {
                        dlg.SelectedPath = desktop;
                    }
                }
                catch { }
                if (dlg.ShowDialog() != System.Windows.Forms.DialogResult.OK || string.IsNullOrWhiteSpace(dlg.SelectedPath))
                {
                    try { doc?.Editor.WriteMessage(zh ? "\n[PYPACKLOG] 已取消打包日志。\n" : "\n[PYPACKLOG] Cancelled.\n"); } catch { }
                    return;
                }
                selectedDir = dlg.SelectedPath;
            }

            var res = DiagnosticBundleService.CreateBundle(doc, selectedDir);
            if (!res.Success)
            {
                var errMsg = (zh ? "打包诊断日志失败：" : "Failed to pack diagnostic logs: ") + res.ErrorMessage;
                try { doc?.Editor.WriteMessage("\n[PYPACKLOG] " + errMsg + "\n"); } catch { }
                System.Windows.MessageBox.Show(errMsg, title, System.Windows.MessageBoxButton.OK, System.Windows.MessageBoxImage.Warning);
                return;
            }

            var sizeKb = Math.Max(1, Math.Round(res.ZipSizeBytes / 1024.0));
            var msg = zh
                ? "诊断日志已打包完成（共 " + res.FileCount + " 个文件，约 " + sizeKb + " KB）：\n"
                  + res.ZipPath + "\n\n"
                  + "内容仅含日志、注册表、界面配置与库文件元数据（不含 .dwg 图纸、脚本源码或密码）。\n"
                  + res.SummaryPreview + "\n\n"
                  + "是否立即在资源管理器中打开并定位该压缩包？"
                : "Diagnostic logs packed (" + res.FileCount + " files, ~" + sizeKb + " KB):\n"
                  + res.ZipPath + "\n\n"
                  + "Contains logs, registry, UI config and library metadata only (no .dwg, scripts or credentials).\n"
                  + res.SummaryPreview + "\n\n"
                  + "Open the folder and select this ZIP in Explorer now?";
            try { doc?.Editor.WriteMessage("\n[PYPACKLOG] " + res.ZipPath + " (" + res.FileCount + " files, ~" + sizeKb + " KB)\n"); } catch { }

            if (System.Windows.MessageBox.Show(msg, title, System.Windows.MessageBoxButton.YesNo, System.Windows.MessageBoxImage.Information)
                == System.Windows.MessageBoxResult.Yes)
            {
                try
                {
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo
                    {
                        FileName = "explorer.exe",
                        Arguments = "/select,\"" + res.ZipPath + "\"",
                        UseShellExecute = true
                    });
                }
                catch { }
            }
        }

        [CommandMethod("PYCLEANCACHE", CommandFlags.Session)]
        public void CleanPlant3DCache()
        {
            if (!EnsurePlant3D()) return;

            var zh = LocalizationManager.IsChinese;
            var title = zh ? "P3dPyPad 保守清理缓存 (PYCLEANCACHE)" : "P3dPyPad Safe Cache Cleanup (PYCLEANCACHE)";

            // 仅白名单扫描两类 100% 可再生缓存：
            // 1. %LOCALAPPDATA%\Autodesk\Autodesk AutoCAD Plant 3D *\R*\*\ExternalDataCache
            // 2. 当前版本 CPak Common\CustomScripts 下早于对应 .py 的陈旧 .pyc
            var externalCacheFiles = new List<string>();
            var stalePycFiles = new List<string>();

            try
            {
                var localAutodesk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Autodesk");
                if (Directory.Exists(localAutodesk))
                {
                    foreach (var p3dDir in Directory.EnumerateDirectories(localAutodesk, "Autodesk AutoCAD Plant 3D *"))
                    {
                        foreach (var relDir in Directory.EnumerateDirectories(p3dDir, "R*"))
                        {
                            foreach (var langDir in Directory.EnumerateDirectories(relDir))
                            {
                                var edc = Path.Combine(langDir, "ExternalDataCache");
                                if (!Directory.Exists(edc)) continue;
                                try
                                {
                                    externalCacheFiles.AddRange(Directory.EnumerateFiles(edc, "*", SearchOption.AllDirectories));
                                }
                                catch { }
                            }
                        }
                    }
                }
            }
            catch { }

            var customScriptsDir = OneClickDeployService.GetTargetCustomScriptsDir();
            if (!string.IsNullOrEmpty(customScriptsDir) && Directory.Exists(customScriptsDir))
            {
                try
                {
                    foreach (var pcDir in Directory.EnumerateDirectories(customScriptsDir, "__pycache__", SearchOption.AllDirectories))
                    {
                        var parent = Path.GetDirectoryName(pcDir);
                        if (string.IsNullOrEmpty(parent)) continue;
                        foreach (var pyc in Directory.EnumerateFiles(pcDir, "*.pyc"))
                        {
                            var name = Path.GetFileName(pyc);
                            var dot = name.IndexOf('.');
                            if (dot <= 0) continue;
                            var pyPath = Path.Combine(parent, name.Substring(0, dot) + ".py");
                            if (!File.Exists(pyPath)) continue;
                            try
                            {
                                if (File.GetLastWriteTimeUtc(pyc) < File.GetLastWriteTimeUtc(pyPath))
                                {
                                    stalePycFiles.Add(pyc);
                                }
                            }
                            catch { }
                        }
                    }
                }
                catch { }
            }

            var dcfPath = OneClickDeployService.ResolveCurrentProjectDcfPath(AcadApp.DocumentManager.MdiActiveDocument);
            string dcfPreviewErr;
            string dcfPreviewBak;
            var dupSpecCount = !string.IsNullOrEmpty(dcfPath)
                ? OneClickDeployService.DeduplicateProjectSpecRowsInDcf(dcfPath, null, true, out dcfPreviewBak, out dcfPreviewErr)
                : 0;

            if (externalCacheFiles.Count == 0 && stalePycFiles.Count == 0 && dupSpecCount == 0)
            {
                System.Windows.MessageBox.Show(
                    zh
                        ? "未发现可清理的 ExternalDataCache、陈旧 .pyc 缓存或 Piping.dcf 重复等级库记录。\n等级库下拉框若仍有重复，请完全退出 Plant 3D 后重开刷新。"
                        : "No regenerable ExternalDataCache, stale .pyc files, or duplicate Piping.dcf spec rows found.",
                    title,
                    System.Windows.MessageBoxButton.OK,
                    System.Windows.MessageBoxImage.Information);
                return;
            }

            long totalBytes = 0;
            foreach (var f in externalCacheFiles.Concat(stalePycFiles))
            {
                try { totalBytes += new FileInfo(f).Length; } catch { }
            }
            var sizeMb = totalBytes / (1024.0 * 1024.0);

            var preview = zh
                ? string.Format(
                    "检测到以下可安全清理项：\n" +
                    "• ExternalDataCache 文件：{0} 个\n" +
                    "• 陈旧 __pycache__/*.pyc：{1} 个\n" +
                    "• Piping.dcf 重复等级库记录：{2} 条（仅限 .pspx/.pspc，受引用保护）\n" +
                    "• 预计释放缓存：{3:F2} MB\n\n" +
                    "严格保护、绝不触碰：等级库文件(.pspc/.pspx)、元件库(.pcat/.acat)、图纸(.dwg)、自定义脚本(.py/.csv/.xml/.png) 与工具选项板配置。\n\n" +
                    "是否先备份后执行安全清理（%LOCALAPPDATA%\\P3dPyPad\\cache_backup）？",
                    externalCacheFiles.Count, stalePycFiles.Count, dupSpecCount, sizeMb)
                : string.Format(
                    "Found safe cleanup items:\n" +
                    "• ExternalDataCache files: {0}\n" +
                    "• Stale __pycache__/*.pyc: {1}\n" +
                    "• Duplicate Piping.dcf spec rows: {2} (.pspx/.pspc only, ref-protected)\n" +
                    "• Cache size: {3:F2} MB\n\n" +
                    "Never touched: spec files, catalogs, drawings, custom scripts, or tool palette configs.\n\n" +
                    "Backup first and proceed?",
                    externalCacheFiles.Count, stalePycFiles.Count, dupSpecCount, sizeMb);

            if (System.Windows.MessageBox.Show(preview, title, System.Windows.MessageBoxButton.YesNo, System.Windows.MessageBoxImage.Question)
                != System.Windows.MessageBoxResult.Yes)
            {
                return;
            }

            var backupRoot = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "P3dPyPad", "cache_backup", DateTime.Now.ToString("yyyyMMdd_HHmmss"));
            Directory.CreateDirectory(backupRoot);

            int moved = 0, skipped = 0;
            foreach (var f in externalCacheFiles.Concat(stalePycFiles))
            {
                try
                {
                    var safeName = f.Replace(":", "").Replace("\\", "_").Replace("/", "_");
                    var dst = Path.Combine(backupRoot, safeName);
                    File.Move(f, dst);
                    moved++;
                }
                catch
                {
                    skipped++; // 运行中正被 Plant 3D 占用的文件保守跳过
                }
            }

            int dcfRemoved = 0;
            string dcfBak = string.Empty, dcfErr = string.Empty;
            if (dupSpecCount > 0 && !string.IsNullOrEmpty(dcfPath))
            {
                dcfRemoved = OneClickDeployService.DeduplicateProjectSpecRowsInDcf(dcfPath, backupRoot, false, out dcfBak, out dcfErr);
            }

            var dcfLine = dupSpecCount > 0
                ? (string.IsNullOrEmpty(dcfErr)
                    ? (zh ? string.Format("\n• Piping.dcf 去重：{0} 条重复等级库记录已清理（原文件已备份）。", dcfRemoved)
                          : string.Format("\n• Piping.dcf deduplicated: {0} duplicate spec row(s) removed (backed up).", dcfRemoved))
                    : (zh ? string.Format("\n• Piping.dcf 去重失败（已保守跳过）：{0}", dcfErr)
                          : string.Format("\n• Piping.dcf dedup skipped: {0}", dcfErr)))
                : string.Empty;

            var doneMsg = zh
                ? string.Format(
                    "清理完成：已安全移出 {0} 个缓存文件，跳过 {1} 个（可能正被 Plant 3D 占用）。{2}\n" +
                    "备份位置：{3}\n\n请完全退出并重新打开 AutoCAD Plant 3D（和 Spec Editor）以重建干净视图。",
                    moved, skipped, dcfLine, backupRoot)
                : string.Format(
                    "Done: moved {0} cache file(s), skipped {1} (likely in use).{2}\nBackup: {3}\n\nPlease fully exit and reopen AutoCAD Plant 3D.",
                    moved, skipped, dcfLine, backupRoot);

            System.Windows.MessageBox.Show(doneMsg, title, System.Windows.MessageBoxButton.OK, System.Windows.MessageBoxImage.Information);
        }

        [CommandMethod("PYCHECK", CommandFlags.Modal)]
        public void CheckCustomScriptRegistry()
        {
            if (!EnsurePlant3D())
            {
                return;
            }

            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            var title = LocalizationManager.IsChinese ? "P3dPyPad 脚本注册体检 (PYCHECK)" : "P3dPyPad Script Registry Check (PYCHECK)";
            var csDir = OneClickDeployService.GetTargetCustomScriptsDir();
            if (string.IsNullOrEmpty(csDir))
            {
                System.Windows.MessageBox.Show(
                    LocalizationManager.IsChinese ? "未能定位当前 Plant 3D 的 CPak Common\\CustomScripts 目录。" : "Cannot locate CPak Common\\CustomScripts for the current Plant 3D.",
                    title, System.Windows.MessageBoxButton.OK, System.Windows.MessageBoxImage.Warning);
                return;
            }

            var rep = CustomScriptRegistry.Analyze(csDir);
            var sb = new StringBuilder();
            if (LocalizationManager.IsChinese)
            {
                sb.AppendLine("P3dPyPad 自定义脚本注册体检");
                sb.AppendLine("目录：" + csDir);
                sb.AppendLine("脚本数：" + rep.ScriptCount + "（可注册 " + rep.CatalogCount + "）；ScriptGroup 条目 " + rep.ScriptGroupEntries + "（去重 " + rep.ScriptGroupUnique + "，重复 " + rep.ScriptGroupDuplicates + "）；variants.map " + rep.MapEntries + "；variants.xml 缺 id " + rep.VariantsMissingIds + "；缺 xml " + rep.MissingScriptXml + "；缺缩略图 " + rep.MissingThumbnail + "；__pycache__ .pyc " + rep.StalePycCount);
                if (rep.Issues.Count == 0)
                {
                    sb.AppendLine("✔ 未发现遗留问题。若「创建新元件」仍看不到脚本，请完全退出 AutoCAD Plant 3D 再重新打开。");
                }
                else
                {
                    sb.AppendLine("发现 " + rep.Issues.Count + " 项遗留问题：");
                    foreach (var it in rep.Issues)
                    {
                        sb.AppendLine(" [" + (it.Severity == "error" ? "错误" : "提示") + "] " + it.Message);
                    }
                }
            }
            else
            {
                sb.AppendLine("P3dPyPad Custom Script Registry Check");
                sb.AppendLine("Dir: " + csDir);
                sb.AppendLine("Scripts: " + rep.ScriptCount + " (registrable " + rep.CatalogCount + "); ScriptGroup entries " + rep.ScriptGroupEntries + " (unique " + rep.ScriptGroupUnique + ", dup " + rep.ScriptGroupDuplicates + "); variants.map " + rep.MapEntries + "; variants.xml missing ids " + rep.VariantsMissingIds + "; missing xml " + rep.MissingScriptXml + "; missing thumbs " + rep.MissingThumbnail + "; pycache pyc " + rep.StalePycCount);
                if (rep.Issues.Count == 0)
                {
                    sb.AppendLine("OK: no legacy issue found. If Create New Component still shows no script, fully exit and reopen AutoCAD Plant 3D.");
                }
                else
                {
                    sb.AppendLine(rep.Issues.Count + " legacy issue(s) found:");
                    foreach (var it in rep.Issues)
                    {
                        sb.AppendLine(" [" + (it.Severity == "error" ? "ERROR" : "WARN") + "] " + it.Message);
                    }
                }
            }
            try { doc.Editor.WriteMessage("\n" + sb.ToString() + "\n"); } catch { }

            if (rep.ErrorCount > 0)
            {
                var confirm = System.Windows.MessageBox.Show(
                    sb.ToString() + (LocalizationManager.IsChinese
                        ? "\n是否立即修复注册表？将去掉重复和悬空条目，并补上 variants.xml 的文案 id（<名称>_L）。不删除分类目录里的 .py。\n（改动进入部署快照，可用 PYROLLBACK 还原）"
                        : "\nRepair the registries now? Duplicates and dangling entries are removed, and variants.xml tooltip ids (<name>_L) are written. Scripts inside category folders are kept.\n(backed up in the deploy snapshot; PYROLLBACK can restore)"),
                    title,
                    System.Windows.MessageBoxButton.YesNo,
                    System.Windows.MessageBoxImage.Question);
                if (confirm == System.Windows.MessageBoxResult.Yes)
                {
                    var snap = DeploySnapshotStore.LoadOrCreate();
                    var repair = CustomScriptRegistry.Repair(csDir, snap);
                    snap.Save();
                    var verify = CustomScriptRegistry.VerifyAfterRegister(csDir);
                    var after = CustomScriptRegistry.Analyze(csDir);
                    var doneMsg = LocalizationManager.IsChinese
                        ? "已按磁盘上的脚本修复注册表（未再依赖 PLANTREGISTERCUSTOMSCRIPTS）。\n"
                          + "去掉重复 " + repair.DuplicatesRemoved + " 条、悬空 " + repair.DanglingRemoved + " 条；补 ScriptGroup " + repair.GroupAdded
                          + " 条；校正 variants.map " + repair.MapFixed + " 条；写入文案 id " + repair.TooltipIdsAdded
                          + " 个；校正脚本 xml " + repair.ScriptXmlPatched + " 个，新建 " + repair.ScriptXmlCreated
                          + " 个。\n"
                          + (string.IsNullOrEmpty(repair.Error) ? "" : "写入失败：" + repair.Error + "\n")
                          + (string.IsNullOrEmpty(verify) ? "回读验证通过。" : "回读验证未通过：" + verify)
                          + "\n剩余错误：" + after.ErrorCount + " 项（缩略图 / .pyc 提示不影响列表）。\n\n★ 必须完全退出 AutoCAD Plant 3D 再重新打开，才会看到新的「创建新元件」列表。"
                        : "Registries were rebuilt from the scripts on disk (PLANTREGISTERCUSTOMSCRIPTS was not required).\n"
                          + "Removed duplicates " + repair.DuplicatesRemoved + ", dangling " + repair.DanglingRemoved
                          + "; added ScriptGroup " + repair.GroupAdded + "; fixed variants.map " + repair.MapFixed
                          + "; wrote tooltip ids " + repair.TooltipIdsAdded + "; patched script xml " + repair.ScriptXmlPatched
                          + ", created " + repair.ScriptXmlCreated + ".\n"
                          + (string.IsNullOrEmpty(repair.Error) ? "" : "Write failed: " + repair.Error + "\n")
                          + (string.IsNullOrEmpty(verify) ? "Read-back verification passed." : "Read-back failed: " + verify)
                          + "\nRemaining errors: " + after.ErrorCount + " (thumbnail / .pyc warnings do not hide the list).\n\n★ Fully exit and reopen AutoCAD Plant 3D to see the refreshed Create New Component list.";
                    System.Windows.MessageBox.Show(doneMsg, title, System.Windows.MessageBoxButton.OK, System.Windows.MessageBoxImage.Information);
                    return;
                }
            }
            System.Windows.MessageBox.Show(sb.ToString(), title, System.Windows.MessageBoxButton.OK,
                rep.ErrorCount == 0 ? System.Windows.MessageBoxImage.Information : System.Windows.MessageBoxImage.Warning);
        }

        private static void EnsureRibbon()
        {
            if (!_ribbonAttached)
            {
                try
                {
                    LocalizationManager.EnsureInitialized();
                }
                catch { }
                _ribbonAttached = true;
            }

            try
            {
                RibbonSetup.AttachToComponentManager();
            }
            catch { }
        }
    }
}
