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
    /// 桥架直段一键转换命令 (PYTRAYCONV)：
    /// 选中管道后直接从 P3dPyPadCableTray 读取 Nipple 直段 (CT_STRAIGHT) 原生 Plant 3D 构件，
    /// 按原管位置/方向自动放置并删除原管道（无需再输入直段类型、保留/删除选项或手动插入）。
    /// - 零编译期 Plant 3D DLL 依赖，复用 PlantSpecTest 反射通道兼容 2019–2027。
    /// - 只有放置成功的管段才会删除；放置失败自动保留原管并计入失败数，避免数据丢失。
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
            var specName = Path.GetFileNameWithoutExtension(specPath);

            // 1. 选择要替换的圆管或指定放置位置
            var selOpts = new PromptSelectionOptions
            {
                MessageForAdding = "\n选择要直接转换为桥架直段的管道: "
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

            // 直接使用普通直段 CT_STRAIGHT；如果库中不存在再回退到全部 Nipple 候选
            const string preferredTemplate = "CT_STRAIGHT";
            var candidates = nippleParts
                .Where(p => string.Equals(GetStringProp(p, "ContentGeometryTemplate"), preferredTemplate, StringComparison.OrdinalIgnoreCase))
                .ToList();
            if (candidates.Count == 0) candidates = nippleParts;

            // 未选择管道则直接结束，不再进入手动绘制 Nipple 的交互流程
            if (selRes.Status != PromptStatus.OK || selRes.Value == null || selRes.Value.Count == 0)
            {
                ed.WriteMessage("\n[PYTRAYCONV] 未选择管道，已取消。");
                return;
            }

            // 3. 批量读取选中管道的起终点与 ND，逐段调用原生 Nipple 放置；
            //    放置成功后直接删除原管道（替换为桥架直段），无需再询问保留/删除。
            int placedCount = 0;
            int failedCount = 0;
            int skippedCount = 0;

            using (var tr = db.TransactionManager.StartTransaction())
            {
                foreach (SelectedObject so in selRes.Value)
                {
                    if (so == null || so.ObjectId.IsNull || so.ObjectId.IsErased) continue;
                    var ent = tr.GetObject(so.ObjectId, OpenMode.ForWrite) as Entity;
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
                    if (TryPlaceNativeNipple(db, tr, matched, specName, p1, dir, length, out err))
                    {
                        try { ent.Erase(); } catch { }
                        placedCount++;
                    }
                    else
                    {
                        failedCount++;
                        // 放置失败时保留原管道，避免丢失已有管线
                        ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                            "\n[PYTRAYCONV] 放置 {0} 失败，已保留原管道 ({1})",
                            FormatPartSummary(matched), err));
                    }
                }
                tr.Commit();
            }

            if (placedCount > 0)
            {
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                    "\n[PYTRAYCONV] 已直接转换 {0} 段管道为桥架直段 ({1})，原管道已删除，跳过 {2} 个对象，失败 {3} 个。",
                    placedCount, preferredTemplate, skippedCount, failedCount));
            }
            else
            {
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                    "\n[PYTRAYCONV] 没有成功转换的直段管道（跳过 {0} 个，失败 {1} 个）。", skippedCount, failedCount));
            }
        }

        /// <summary>
        /// 直接调用 Plant 3D 原生导出 DropSpecPartToModel 在指定点创建零件（无交互），
        /// 随后按原管方向旋转零件（局部 +X → 管道方向，槽口 +Z 朝上）。
        /// </summary>
        private static bool TryPlaceNativeNipple(
            Database db, Transaction tr, object repoPart, string specName,
            Point3d startPt, Vector3d dir, double length, out string error)
        {
            error = null;
            try
            {
                var partType = GetStringProp(repoPart, "PartType");
                if (string.IsNullOrEmpty(partType)) partType = GetStringProp(repoPart, "PnPClassName");
                if (string.IsNullOrEmpty(partType)) partType = "Nipple";
                var familyId = GetStringProp(repoPart, "PartFamilyID");
                if (string.IsNullOrEmpty(familyId)) familyId = GetStringProp(repoPart, "PartFamilyId");
                var size = GetStringProp(repoPart, "Size");
                if (string.IsNullOrEmpty(size)) size = GetStringProp(repoPart, "PartSizeLongDesc");
                var guid = GetStringProp(repoPart, "PartGuid");

                var ms = (BlockTableRecord)tr.GetObject(db.CurrentSpaceId, OpenMode.ForRead);
                var before = new HashSet<ObjectId>();
                foreach (ObjectId id in ms) before.Add(id);

                if (!PlantSpecTest.DropSpecPartToModel(
                        specName, partType, familyId, size, guid, startPt, out error))
                {
                    if (string.IsNullOrEmpty(error)) error = "DropSpecPartToModel 失败";
                    error += string.Format(CultureInfo.InvariantCulture,
                        " [spec={0}, type={1}, family={2}, size={3}, guid={4}]",
                        specName, partType, familyId, size, guid);
                    return false;
                }

                // 找到刚创建的实体并按管道方向调整朝向
                ObjectId newId = ObjectId.Null;
                foreach (ObjectId id in ms)
                {
                    if (!id.IsNull && !id.IsErased && !before.Contains(id))
                    {
                        newId = id;
                        break;
                    }
                }
                if (!newId.IsNull)
                {
                    try
                    {
                        var ent = tr.GetObject(newId, OpenMode.ForWrite) as Entity;
                        if (ent != null && dir.Length > 1e-9)
                        {
                            var xAxis = dir.GetNormal();
                            var zAxis = Vector3d.ZAxis;
                            if (Math.Abs(xAxis.DotProduct(Vector3d.ZAxis)) > 0.98)
                                zAxis = Vector3d.YAxis;
                            var yAxis = zAxis.CrossProduct(xAxis);
                            if (yAxis.Length > 1e-9)
                            {
                                yAxis = yAxis.GetNormal();
                                zAxis = xAxis.CrossProduct(yAxis).GetNormal();
                                var rot = Matrix3d.AlignCoordinateSystem(
                                    Point3d.Origin, Vector3d.XAxis, Vector3d.YAxis, Vector3d.ZAxis,
                                    Point3d.Origin, xAxis, yAxis, zAxis);
                                ent.TransformBy(Matrix3d.Displacement(startPt.GetAsVector().Negate()));
                                ent.TransformBy(rot);
                                ent.TransformBy(Matrix3d.Displacement(startPt.GetAsVector()));
                            }
                        }
                    }
                    catch { /* 朝向调整失败不影响零件已放置 */ }
                }
                return true;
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

        private static object MatchByNominalDiameter(List<object> candidates, double pipeNd)
        {
            if (candidates.Count == 0) return null;
            if (pipeNd <= 0) return candidates.OrderBy(GetNominalDiameter).First();
            return candidates
                .OrderBy(p => Math.Abs(GetNominalDiameter(p) - pipeNd))
                .First();
        }

        private static object GetPartValue(object part, string name)
        {
            if (part == null) return null;
            try
            {
                var t = part.GetType();
                var prop = t.GetProperty(name, BindingFlags.Public | BindingFlags.Instance | BindingFlags.IgnoreCase);
                if (prop != null)
                {
                    var v = prop.GetValue(part, null);
                    if (v != null) return v;
                }
                // PartsRepository.Part 的数据主要在索引器 part["列名"] 中
                var item = t.GetProperty("Item", new[] { typeof(string) });
                if (item != null)
                {
                    var v = item.GetValue(part, new object[] { name });
                    if (v != null && !(v is DBNull)) return v;
                }
                var m = t.GetMethod("GetPropertyValue", new[] { typeof(string) });
                if (m != null)
                {
                    var v = m.Invoke(part, new object[] { name });
                    if (v != null && !(v is DBNull)) return v;
                }
            }
            catch { }
            return null;
        }

        private static double GetNominalDiameter(object part)
        {
            if (part == null) return 0;
            try
            {
                var v = GetPartValue(part, "NominalDiameter");
                if (v == null) return 0;
                if (v is double d) return d;
                if (v is float f) return f;
                if (v is int i) return i;
                // PartsRepository.NominalDiameter 结构体：数值在 .Value（单位 mm）
                var vp = v.GetType().GetProperty("Value");
                if (vp != null) return Convert.ToDouble(vp.GetValue(v, null), CultureInfo.InvariantCulture);
                return Convert.ToDouble(v, CultureInfo.InvariantCulture);
            }
            catch { }
            return 0;
        }

        private static string GetStringProp(object part, string name)
        {
            if (part == null) return string.Empty;
            try
            {
                var v = GetPartValue(part, name);
                if (v == null || v is DBNull) return string.Empty;
                return Convert.ToString(v, CultureInfo.InvariantCulture) ?? string.Empty;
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
