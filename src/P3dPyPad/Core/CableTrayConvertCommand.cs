using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;
using Exception = System.Exception;

[assembly: CommandClass(typeof(P3dPyPad.CableTrayConvertCommand))]

namespace P3dPyPad
{
    /// <summary>
    /// 桥架直段手动转换命令 (PYTRAYCONV)：
    /// 真正从 P3dPyPadCableTray.pspc 读取 Nipple (CT_STRAIGHT / CT_STRAIGHT_LONGSPAN) 原生 Plant 3D 构件并插入模型，
    /// 绝不生成假 Solid3d 外壳。
    /// - 零编译期 Plant 3D DLL 依赖，复用 PlantSpecTest 反射通道兼容 2019–2027。
    /// - 默认保留原管（可选删除原管），无损可逆。
    /// </summary>
    public sealed class CableTrayConvertCommand
    {
        private const string SpecFileName = "P3dPyPadCableTray.pspx";
        private const string SpecFallbackFileName = "P3dPyPadCableTray.pspc";

        [CommandMethod("PYTRAYCONV")]
        public void ConvertPipesToCableTrayNipple()
        {
            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            var ed = doc.Editor;
            var db = doc.Database;

            if (!PlantSpecTest.EnsureLoaded())
            {
                ed.WriteMessage("\n[PYTRAYCONV] 无法加载 Plant 3D 程序集（请在 AutoCAD Plant 3D 中运行此命令）。");
                return;
            }

            var specPath = ResolveCableTraySpecPath(doc);
            if (string.IsNullOrEmpty(specPath) || !File.Exists(specPath))
            {
                ed.WriteMessage("\n[PYTRAYCONV] 未找到 P3dPyPadCableTray.pspc（请先执行 PYDEPLOY 或检查当前项目等级库目录）。");
                return;
            }

            // 1. 选择要替换的圆管或指定放置位置
            var selOpts = new PromptSelectionOptions
            {
                MessageForAdding = "\n选择要转换为真实 Nipple 直段桥架的管道 (回车则直接手动选择 Nipple 规格插入): "
            };
            var selRes = ed.GetSelection(selOpts);

            // 2. 打开 P3dPyPadCableTray.pspx（兼容回退 .pspc）并读取 Nipple / Coupling 直段零件
            object repo = null;
            List<object> nippleParts;
            try
            {
                repo = PlantSpecTest.OpenSpecification(specPath);
                nippleParts = PlantSpecTest.SelectParts(repo, "Nipple", 100);
                if (nippleParts == null || nippleParts.Count == 0)
                {
                    nippleParts = PlantSpecTest.SelectParts(repo, "Coupling", 100);
                }
            }
            catch (TargetInvocationException tex)
            {
                var inner = tex.InnerException ?? tex;
                ed.WriteMessage("\n[PYTRAYCONV] 打开 " + Path.GetFileName(specPath) + " 读取 Nipple 失败: " + inner.GetType().Name + ": " + inner.Message);
                return;
            }
            catch (Exception ex)
            {
                ed.WriteMessage("\n[PYTRAYCONV] 打开 " + Path.GetFileName(specPath) + " 读取 Nipple 失败: " + ex.GetType().Name + ": " + ex.Message);
                return;
            }

            if (nippleParts == null || nippleParts.Count == 0)
            {
                ed.WriteMessage("\n[PYTRAYCONV] P3dPyPadCableTray.pspc 中未找到 Nipple 类别零件。");
                return;
            }

            // 按优先选择 CT_STRAIGHT（普通直段）或 CT_STRAIGHT_LONGSPAN（大跨距直段）
            var famOpt = new PromptKeywordOptions("\n选择桥架直段类型 [普通直段(S)/大跨距直段(L)] <S>: ");
            famOpt.Keywords.Add("S", "S", "普通直段(S)");
            famOpt.Keywords.Add("L", "L", "大跨距直段(L)");
            famOpt.Keywords.Default = "S";
            var famRes = ed.GetKeywords(famOpt);
            string preferredTemplate = (famRes.Status == PromptStatus.OK && famRes.StringResult == "L")
                ? "CT_STRAIGHT_LONGSPAN"
                : "CT_STRAIGHT";

            var candidates = nippleParts
                .Where(p => string.Equals(GetStringProp(p, "ContentGeometryTemplate"), preferredTemplate, StringComparison.OrdinalIgnoreCase))
                .ToList();
            if (candidates.Count == 0) candidates = nippleParts;

            // 如果用户未选择管道，直接调用 Plant 3D 原生 InsertInModel 交互插入所选 Nipple
            if (selRes.Status != PromptStatus.OK || selRes.Value == null || selRes.Value.Count == 0)
            {
                var chosen = PromptPickNipplePart(ed, candidates);
                if (chosen == null) return;
                try
                {
                    PlantSpecTest.InsertPartIntoModel(chosen);
                    ed.WriteMessage("\n[PYTRAYCONV] 已启动原生 Plant 3D Nipple 插入: " + FormatPartSummary(chosen));
                }
                catch (Exception ex)
                {
                    ed.WriteMessage("\n[PYTRAYCONV] 调用 InsertInModel 失败: " + ex.Message);
                }
                return;
            }

            // 3. 批量读取选中管道的起终点与 ND，并逐段调用原生 Nipple 放置
            var modeOpt = new PromptKeywordOptions("\n转换后如何处理原管道 [保留原管(K)/删除原管(D)] <K>: ");
            modeOpt.Keywords.Add("K", "K", "保留原管(K)");
            modeOpt.Keywords.Add("D", "D", "删除原管(D)");
            modeOpt.Keywords.Default = "K";
            var modeRes = ed.GetKeywords(modeOpt);
            bool deleteSource = modeRes.Status == PromptStatus.OK && string.Equals(modeRes.StringResult, "D", StringComparison.OrdinalIgnoreCase);

            int placedCount = 0;
            int fallbackInsertCount = 0;
            int skippedCount = 0;
            object firstFallbackPart = null;

            using (var tr = db.TransactionManager.StartTransaction())
            {
                foreach (SelectedObject so in selRes.Value)
                {
                    if (so == null || so.ObjectId.IsNull || so.ObjectId.IsErased) continue;
                    var ent = tr.GetObject(so.ObjectId, deleteSource ? OpenMode.ForWrite : OpenMode.ForRead) as Entity;
                    if (ent == null) continue;

                    if (!TryExtractSegment(ent, out var p1, out var p2, out var pipeNd) || p1.DistanceTo(p2) < 5.0)
                    {
                        skippedCount++;
                        continue;
                    }

                    // 按公称直径 ND 自动匹配最近的 Nipple 规格
                    var matched = MatchByNominalDiameter(candidates, pipeNd);
                    if (matched == null)
                    {
                        skippedCount++;
                        continue;
                    }

                    var length = p1.DistanceTo(p2);
                    var dir = (p2 - p1).GetNormal();
                    var err = string.Empty;
                    if (TryPlaceNativeNipple(db, tr, matched, p1, dir, length, out err))
                    {
                        if (deleteSource)
                        {
                            try { ent.Erase(); } catch { }
                        }
                        placedCount++;
                    }
                    else
                    {
                        if (firstFallbackPart == null) firstFallbackPart = matched;
                        fallbackInsertCount++;
                        ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                            "\n[PYTRAYCONV] 程序化插入 {0} 未直接完成 ({1})",
                            FormatPartSummary(matched), err));
                    }
                }
                tr.Commit();
            }

            if (placedCount > 0)
            {
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                    "\n[PYTRAYCONV] 已通过 Plant 3D 原生 Nipple 转换 {0} 段 ({1})，跳过 {2} 个对象。",
                    placedCount, preferredTemplate, skippedCount));
            }
            else if (firstFallbackPart != null)
            {
                ed.WriteMessage("\n[PYTRAYCONV] 已切换至 Plant 3D 原生 InsertInModel 交互插入对应的 Nipple 构件: " + FormatPartSummary(firstFallbackPart));
                try
                {
                    PlantSpecTest.InsertPartIntoModel(firstFallbackPart);
                }
                catch (Exception ex)
                {
                    ed.WriteMessage("\n[PYTRAYCONV] InsertInModel 失败: " + ex.Message);
                }
            }
            else
            {
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                    "\n[PYTRAYCONV] 未找到可转换的直段管道（跳过 {0} 个对象）。", skippedCount));
            }
        }

        /// <summary>
        /// 使用 Plant 3D 自身 SpecPart + PipePart/PipeInlineAsset 反射在指定位置创建真实 Nipple 实体
        /// </summary>
        private static bool TryPlaceNativeNipple(
            Database db, Transaction tr, object repoPart, Point3d startPt, Vector3d dir, double length, out string error)
        {
            error = null;
            try
            {
                var specPart = PlantSpecTest.MakeSpecPart(repoPart);
                if (specPart == null)
                {
                    error = "MakeSpecPart 返回空";
                    return false;
                }

                // 尝试使用 PlantSpecTest.CreatePipe 相同的 SpecPart -> PipeInlineAsset 通道
                var objectsAsm = AppDomain.CurrentDomain.GetAssemblies()
                    .FirstOrDefault(a => string.Equals(a.GetName().Name, "PnP3dObjectsMgd", StringComparison.OrdinalIgnoreCase));
                var partAdderType = objectsAsm?.GetType("Autodesk.ProcessPower.PnP3dObjects.PipingObjectAdder", false);
                if (partAdderType != null)
                {
                    // 优先尝试 Add(SpecPart, Point3d, Vector3d) 等常见公开重载
                    var ctor = partAdderType.GetConstructor(new[] { typeof(Database) })
                        ?? partAdderType.GetConstructor(Type.EmptyTypes);
                    if (ctor != null)
                    {
                        var adder = ctor.GetParameters().Length == 1
                            ? ctor.Invoke(new object[] { db })
                            : ctor.Invoke(null);
                        var addMethod = partAdderType.GetMethods(BindingFlags.Public | BindingFlags.Instance)
                            .FirstOrDefault(m => m.Name == "Add" &&
                                m.GetParameters().Length >= 2 &&
                                m.GetParameters()[0].ParameterType.Name == "SpecPart");
                        if (addMethod != null)
                        {
                            var ps = addMethod.GetParameters();
                            object result;
                            if (ps.Length == 2)
                                result = addMethod.Invoke(adder, new[] { specPart, (object)startPt });
                            else if (ps.Length == 3 && ps[2].ParameterType == typeof(Vector3d))
                                result = addMethod.Invoke(adder, new[] { specPart, (object)startPt, (object)dir });
                            else
                            {
                                error = "Add 重载参数不匹配 (" + ps.Length + ")";
                                return false;
                            }
                            if (result is ObjectId oid && !oid.IsNull)
                            {
                                return true;
                            }
                        }
                    }
                }

                error = "未命中可用的 PipingObjectAdder.Add 重载";
                return false;
            }
            catch (TargetInvocationException ex) when (ex.InnerException != null)
            {
                error = ex.InnerException.GetType().Name + ": " + ex.InnerException.Message;
                return false;
            }
            catch (Exception ex)
            {
                error = ex.GetType().Name + ": " + ex.Message;
                return false;
            }
        }

        /// <summary>
        /// 校验等级库副本是否可用（跳过 0 字节或损坏的残留文件）：
        /// - .pspc 必须是 SQLite 数据库（"SQLite format 3\0" 文件头）；
        /// - .pspx 是 OPC/ZIP 包（"PK" 文件头），OpenSpecification 优先读取它。
        /// </summary>
        private static bool IsUsableSpecFile(string path)
        {
            try
            {
                var fi = new FileInfo(path);
                if (!fi.Exists || fi.Length < 512) return false;
                var header = new byte[16];
                using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                {
                    if (fs.Read(header, 0, header.Length) < 4) return false;
                }
                if (path.EndsWith(".pspx", StringComparison.OrdinalIgnoreCase))
                {
                    // OPC/ZIP 规格包：PK\x03\x04
                    return header[0] == 0x50 && header[1] == 0x4B && header[2] == 0x03 && header[3] == 0x04;
                }
                if (fi.Length < 1024) return false;
                const string magic = "SQLite format 3\0";
                for (int i = 0; i < magic.Length; i++)
                {
                    if (header[i] != (byte)magic[i]) return false;
                }
                return true;
            }
            catch
            {
                return false;
            }
        }

        private static string ResolveCableTraySpecPath(Document doc)
        {
            // 优先使用 .pspx 规格包（PipePartSpecification.OpenSpecification 按规格包加载最稳定），
            // 全部目录都没有可用 .pspx 时才退回直接读 .pspc。
            var names = new[] { SpecFileName, SpecFallbackFileName };
            var dirs = new List<string>();
            object pipingPart;
            var projSpecDir = OneClickDeployService.ResolveCurrentProjectSpecDir(doc, out pipingPart);
            if (!string.IsNullOrEmpty(projSpecDir)) dirs.Add(projSpecDir);

            var cpak = OneClickDeployService.ResolveTargetCpakDir();
            if (!string.IsNullOrEmpty(cpak)) dirs.Add(cpak);

            var asmDir = Path.GetDirectoryName(typeof(CableTrayConvertCommand).Assembly.Location) ?? string.Empty;
            var bundleParent = Directory.GetParent(asmDir)?.FullName ?? string.Empty;
            if (!string.IsNullOrEmpty(bundleParent)) dirs.Add(Path.Combine(bundleParent, "specs"));

            foreach (var n in names)
            {
                foreach (var dir in dirs)
                {
                    if (string.IsNullOrEmpty(dir)) continue;
                    var p = Path.Combine(dir, n);
                    if (IsUsableSpecFile(p)) return p;
                }
            }
            return string.Empty;
        }

        private static object PromptPickNipplePart(Editor ed, List<object> candidates)
        {
            var sorted = candidates.OrderBy(GetNominalDiameter).ToList();
            ed.WriteMessage("\n可选 Nipple 桥架直段规格:");
            for (int i = 0; i < sorted.Count; i++)
            {
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture, "\n  [{0}] {1}", i + 1, FormatPartSummary(sorted[i])));
            }
            var iOpt = new PromptIntegerOptions(
                string.Format(CultureInfo.InvariantCulture, "\n输入编号 (1-{0}) <1>: ", sorted.Count))
            {
                LowerLimit = 1,
                UpperLimit = sorted.Count,
                DefaultValue = 1,
                UseDefaultValue = true
            };
            var res = ed.GetInteger(iOpt);
            if (res.Status != PromptStatus.OK) return null;
            return sorted[res.Value - 1];
        }

        private static object MatchByNominalDiameter(List<object> candidates, double pipeNd)
        {
            if (candidates.Count == 0) return null;
            if (pipeNd <= 0) return candidates.OrderBy(GetNominalDiameter).First();
            return candidates
                .OrderBy(p => Math.Abs(GetNominalDiameter(p) - pipeNd))
                .First();
        }

        private static double GetNominalDiameter(object part)
        {
            if (part == null) return 0;
            try
            {
                var prop = part.GetType().GetProperty("NominalDiameter");
                if (prop != null)
                {
                    var v = prop.GetValue(part, null);
                    if (v != null) return Convert.ToDouble(v, CultureInfo.InvariantCulture);
                }
                var m = part.GetType().GetMethod("GetPropertyValue", new[] { typeof(string) });
                if (m != null)
                {
                    var v = m.Invoke(part, new object[] { "NominalDiameter" });
                    if (v != null) return Convert.ToDouble(v, CultureInfo.InvariantCulture);
                }
            }
            catch { }
            return 0;
        }

        private static string GetStringProp(object part, string name)
        {
            if (part == null) return string.Empty;
            try
            {
                var prop = part.GetType().GetProperty(name);
                if (prop != null) return Convert.ToString(prop.GetValue(part, null), CultureInfo.InvariantCulture) ?? string.Empty;
                var m = part.GetType().GetMethod("GetPropertyValue", new[] { typeof(string) });
                if (m != null) return Convert.ToString(m.Invoke(part, new object[] { name }), CultureInfo.InvariantCulture) ?? string.Empty;
            }
            catch { }
            return string.Empty;
        }

        private static string FormatPartSummary(object part)
        {
            var desc = GetStringProp(part, "PartSizeLongDesc");
            if (string.IsNullOrEmpty(desc)) desc = GetStringProp(part, "ShortDescription");
            var nd = GetNominalDiameter(part);
            return string.IsNullOrEmpty(desc)
                ? string.Format(CultureInfo.InvariantCulture, "ND{0:0}", nd)
                : desc;
        }

        private static bool TryExtractSegment(Entity ent, out Point3d p1, out Point3d p2, out double nd)
        {
            p1 = Point3d.Origin;
            p2 = Point3d.Origin;
            nd = 0;

            try
            {
                var t = ent.GetType();
                var ndProp = t.GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance);
                if (ndProp != null)
                {
                    var v = ndProp.GetValue(ent, null);
                    if (v != null) nd = Convert.ToDouble(v, CultureInfo.InvariantCulture);
                }
            }
            catch { }

            if (ent is Curve curve)
            {
                try
                {
                    p1 = curve.StartPoint;
                    p2 = curve.EndPoint;
                    return true;
                }
                catch { }
            }

            try
            {
                var t = ent.GetType();
                var spProp = t.GetProperty("StartPoint", BindingFlags.Public | BindingFlags.Instance);
                var epProp = t.GetProperty("EndPoint", BindingFlags.Public | BindingFlags.Instance);
                if (spProp != null && epProp != null &&
                    spProp.PropertyType == typeof(Point3d) && epProp.PropertyType == typeof(Point3d))
                {
                    p1 = (Point3d)spProp.GetValue(ent, null);
                    p2 = (Point3d)epProp.GetValue(ent, null);
                    return true;
                }

                var sPortProp = t.GetProperty("StartPort", BindingFlags.Public | BindingFlags.Instance);
                var ePortProp = t.GetProperty("EndPort", BindingFlags.Public | BindingFlags.Instance);
                if (sPortProp != null && ePortProp != null)
                {
                    var sp = sPortProp.GetValue(ent, null);
                    var ep = ePortProp.GetValue(ent, null);
                    var pos1 = sp?.GetType().GetProperty("Position")?.GetValue(sp, null);
                    var pos2 = ep?.GetType().GetProperty("Position")?.GetValue(ep, null);
                    if (pos1 is Point3d pt1 && pos2 is Point3d pt2)
                    {
                        p1 = pt1;
                        p2 = pt2;
                        return true;
                    }
                }
            }
            catch { }

            return false;
        }
    }
}
