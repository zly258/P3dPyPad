using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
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
    /// 选中管道后直接从 P3dPyPadCableTray 读取 Nipple 直段 (CT_STRAIGHT) 原生 Plant 3D 规格零件，
    /// 通过原生 RoutingHelper.SubstitutePipe 对选中管道做“原地组件替换”：
    /// 不新建实体、不进入动态绘制，位置/方向/长度沿用原管道，仅替换零件类型与规格。
    /// - 零编译期 Plant 3D DLL 依赖，复用 PlantSpecTest 反射通道兼容 2019–2027。
    /// - 替换失败自动保留原管并计入失败数，避免数据丢失。
    /// </summary>
    public sealed class CableTrayConvertCommand
    {
        private const string SpecFileName = "P3dPyPadCableTray.pspx";
        private const string SpecFallbackFileName = "P3dPyPadCableTray.pspc";
        private bool _selectAllInModel;
        private bool _solidMode;

        [CommandMethod("PYTRAYGEOM", CommandFlags.UsePickSet)]
        public void ConvertGeometry()
        {
            _solidMode = true;
            try { ConvertPipesToCableTrayNipple(); }
            finally { _solidMode = false; }
        }


        [CommandMethod("PYTRAYCONVTEST")]
        public void ConvertAllPipesToCableTrayTest()
        {
            _selectAllInModel = true;
            try { ConvertPipesToCableTrayNipple(); }
            finally { _selectAllInModel = false; }
        }

        [CommandMethod("PYTRAYCONV")]
        public void ConvertPipesToCableTrayNipple()
        {
            Log("START");
            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            var ed = doc.Editor;
            var db = doc.Database;

            if (!PlantSpecTest.EnsureLoaded())
            {
                ed.WriteMessage("\n[PYTRAYCONV] 无法加载 Plant 3D 程序集（请在 AutoCAD Plant 3D 中运行此命令）。");
                Log("EXIT no-plant");
                return;
            }

            var specPath = ResolveCableTraySpecPath(doc);
            if (string.IsNullOrEmpty(specPath) || !File.Exists(specPath))
            {
                ed.WriteMessage("\n[PYTRAYCONV] 未找到 P3dPyPadCableTray.pspc（请先执行 PYDEPLOY 或检查当前项目等级库目录）。");
                Log("EXIT no-spec");
                return;
            }
            var specName = Path.GetFileNameWithoutExtension(specPath);

            // 1. 优先使用图面预选对象；没有预选再提示选择（便于 Ribbon 按钮与自动化调用）
            var selectedIds = new List<ObjectId>();
            if (_selectAllInModel)
            {
                using (var selTr = db.TransactionManager.StartTransaction())
                {
                    var bt = (BlockTable)selTr.GetObject(db.BlockTableId, OpenMode.ForRead);
                    var ms = (BlockTableRecord)selTr.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForRead);
                    foreach (ObjectId id in ms)
                    {
                        if (!id.IsNull && !id.IsErased) selectedIds.Add(id);
                    }
                    selTr.Commit();
                }
            }
            else
            {
                var selOpts = new PromptSelectionOptions
                {
                    MessageForAdding = "\n选择要直接转换为桥架直段的管道: "
                };
                PromptSelectionResult selRes = ed.SelectImplied();
                if (selRes.Status != PromptStatus.OK || selRes.Value == null || selRes.Value.Count == 0)
                {
                    selRes = ed.GetSelection(selOpts);
                }
                if (selRes.Status == PromptStatus.OK && selRes.Value != null)
                {
                    foreach (SelectedObject so in selRes.Value)
                    {
                        if (so != null && !so.ObjectId.IsNull && !so.ObjectId.IsErased)
                            selectedIds.Add(so.ObjectId);
                    }
                }
            }
            Log("SELECT count=" + selectedIds.Count);

            // 2. 打开 P3dPyPadCableTray.pspx（兼容回退 .pspc）并读取 Nipple / Coupling 直段零件
            object repo = null;
            List<object> trayParts = null;
            try
            {
                repo = PlantSpecTest.OpenSpecification(specPath);
                // 桥架库中 Pipe 类的“槽式电缆桥架直通(C-01)”与 Nipple/Coupling 直段几何完全一致，
                // 且与原管道同为 Pipe 类，原生 substitutePipe 可原地替换并保留原管线；
                // 仅当 Pipe 类为空时才回退到 Nipple / Coupling 类。
                foreach (var typeName in new[] { "Pipe", "Nipple", "Coupling" })
                {
                    trayParts = PlantSpecTest.SelectParts(repo, typeName, 100);
                    if (trayParts != null && trayParts.Count > 0) break;
                }
            }
            catch (TargetInvocationException tex)
            {
                var inner = tex.InnerException ?? tex;
                ed.WriteMessage("\n[PYTRAYCONV] 打开 " + Path.GetFileName(specPath) + " 读取桥架直段失败: " + inner.GetType().Name + ": " + inner.Message);
                return;
            }
            catch (Exception ex)
            {
                ed.WriteMessage("\n[PYTRAYCONV] 打开 " + Path.GetFileName(specPath) + " 读取桥架直段失败: " + ex.GetType().Name + ": " + ex.Message);
                return;
            }

            if (trayParts == null || trayParts.Count == 0)
            {
                ed.WriteMessage("\n[PYTRAYCONV] P3dPyPadCableTray.pspc 中未找到桥架直段零件（Pipe/Nipple/Coupling）。");
                return;
            }

            // 直接使用普通直段 CT_STRAIGHT；如果库中不存在再回退到全部直段候选
            const string preferredTemplate = "CT_STRAIGHT";
            var candidates = trayParts
                .Where(p => string.Equals(GetStringProp(p, "ContentGeometryTemplate"), preferredTemplate, StringComparison.OrdinalIgnoreCase))
                .ToList();
            if (candidates.Count == 0) candidates = trayParts;

            // 未选择管道则直接结束，不再进入手动绘制直段的交互流程
            if (selectedIds.Count == 0)
            {
                ed.WriteMessage("\n[PYTRAYCONV] 未选择管道，已取消。");
                Log("EXIT no-selection");
                return;
            }

            int placedCount = 0;
            int failedCount = 0;
            int skippedCount = 0;
            var specPartCache = new Dictionary<object, object>();

            // 3. 先在只读事务中读取每段管道的 ND/端点，事务结束后再原地替换实体
            //    （避免与原生 substitutePipe 内部打开实体写权限冲突）。
            var segs = new List<KeyValuePair<ObjectId, double>>();
            using (var tr = db.TransactionManager.StartTransaction())
            {
                foreach (var id in selectedIds)
                {
                    if (id.IsNull || id.IsErased) continue;
                    var ent = tr.GetObject(id, OpenMode.ForRead) as Entity;
                    if (ent == null || !ent.Visible || ent.GetType().FullName != "Autodesk.ProcessPower.PnP3dObjects.Pipe") continue;
                    Log("SCAN cls=" + ent.GetType().FullName + " id=" + id);
                    if (!TryExtractSegment(ent, out var p1, out var p2, out var pipeNd) ||
                        p1.DistanceTo(p2) < 5.0)
                    {
                        skippedCount++;
                        continue;
                    }
                    if (!(pipeNd > 0))
                    {
                        // Unlinked DWGs may return 0in even when the cylinder OD survives.
                        // Only infer a width if exactly one catalog ND has this matching OD.
                        var od = ReadOuterDiameter(ent, p1, p2);
                        var matches = candidates.Where(part => od > 0 && Math.Abs(
                            ReadDiameter(GetPartValue(part, "MatchingPipeOd")) - od) < 0.01)
                            .Select(GetNominalDiameter).Where(n => n > 0).Distinct().ToList();
                        if (matches.Count == 1) pipeNd = matches[0];
                        Log("OD=" + od + " matches=" + string.Join(",", matches));
                    }
                    Log("RESOLVED id=" + id + " nd=" + pipeNd);
                    segs.Add(new KeyValuePair<ObjectId, double>(id, pipeNd));
                }
                tr.Commit();
            }

            // 4. 逐段用原生 RoutingHelper.SubstitutePipe 原地替换为 Nipple 桥架直段：
            //    不新建实体、不进入动态绘制，位置/方向/长度沿用原管道。
            try
            {
                using (doc.LockDocument())
                {
                    foreach (var seg in segs)
                    {
                        var matched = MatchByNominalDiameter(candidates, seg.Value);
                        if (matched == null)
                        {
                            ed.WriteMessage("\n[PYTRAYCONV] 无法精确匹配桥架规格，保留原管道 " + seg.Key + " ND=" + seg.Value);
                            skippedCount++;
                            continue;
                        }

                        if (_solidMode)
                        {
                            try
                            {
                                DrawStraight(db, seg.Key, matched);
                                placedCount++;
                            }
                            catch (Exception ex)
                            {
                                failedCount++;
                                Log("GEOMETRY " + ex.Message);
                                ed.WriteMessage("\n[PYTRAYGEOM] " + ex.Message);
                            }
                            continue;
                        }

                        object specPart;
                        if (!specPartCache.TryGetValue(matched, out specPart))
                        {
                            try
                            {
                                specPart = PlantSpecTest.MakeSpecPart(matched);
                            }
                            catch (TargetInvocationException tex)
                            {
                                var inner = tex.InnerException ?? tex;
                                failedCount++;
                                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                                    "\n[PYTRAYCONV] 构造 {0} 规格零件失败，已保留原管道 ({1}: {2})",
                                    FormatPartSummary(matched), inner.GetType().Name, inner.Message));
                                continue;
                            }
                            catch (Exception ex)
                            {
                                failedCount++;
                                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                                    "\n[PYTRAYCONV] 构造 {0} 规格零件失败，已保留原管道 ({1}: {2})",
                                    FormatPartSummary(matched), ex.GetType().Name, ex.Message));
                                continue;
                            }
                            specPartCache[matched] = specPart;
                            Log("SPECPART " + DescribeSpecPart(specPart));
                        }

                        var err = string.Empty;
                        if (PlantSpecTest.SubstitutePipe(seg.Key, specPart, out err))
                        {
                            placedCount++;
                        }
                        else
                        {
                            failedCount++;
                            Log("FAIL object=" + seg.Key.ToString() + " nd=" + seg.Value.ToString("0.###", CultureInfo.InvariantCulture) +
                                " part=" + FormatPartSummary(matched) + " class=" + GetStringProp(matched, "PnPClassName") +
                                " error=" + err);
                            ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                                "\n[PYTRAYCONV] 替换为 {0} 失败，已保留原管道 ({1})",
                                FormatPartSummary(matched), err));
                        }
                    }
                }
            }
            finally
            {
                foreach (var sp in specPartCache.Values)
                {
                    var disposable = sp as IDisposable;
                    if (disposable != null)
                    {
                        try { disposable.Dispose(); } catch { }
                    }
                }
            }

            Log("DONE spec=" + specPath + " selected=" + segs.Count + " placed=" + placedCount +
                " skipped=" + skippedCount + " failed=" + failedCount + " template=" + preferredTemplate);

            if (_solidMode)
            {
                ed.Regen();
                ed.WriteMessage($"\n[PYTRAYGEOM] 生成 {placedCount} 个静态桥架实体，隐藏对应原管，未更改 Plant 连接。跳过 {skippedCount}，失败 {failedCount}。可用 UNDO 撤销。");
                return;
            }
            if (placedCount > 0)
            {
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                    "\n[PYTRAYCONV] 已原地替换 {0} 段管道为桥架直段 ({1})，跳过 {2} 个对象，失败 {3} 个。",
                    placedCount, preferredTemplate, skippedCount, failedCount));
            }
            else
            {
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                    "\n[PYTRAYCONV] 没有成功替换的直段管道（跳过 {0} 个，失败 {1} 个）。", skippedCount, failedCount));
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

        private static string DescribeSpecPart(object specPart)
        {
            if (specPart == null) return "null";
            var sb = new StringBuilder();
            try
            {
                var t = specPart.GetType();
                sb.Append("type=").Append(t.FullName);
                foreach (var name in new[] { "Type", "Spec", "Name", "PartGuid", "PartId", "PortCount", "NominalDiameter", "Domain" })
                {
                    try
                    {
                        var v = t.GetProperty(name, BindingFlags.Public | BindingFlags.Instance)?.GetValue(specPart, null);
                        sb.Append("; ").Append(name).Append('=').Append(v == null ? "null" : Convert.ToString(v, CultureInfo.InvariantCulture));
                    }
                    catch (Exception pex)
                    {
                        sb.Append("; ").Append(name).Append("=<").Append(pex.GetType().Name).Append(": ").Append(pex.Message).Append('>');
                    }
                }
            }
            catch (Exception ex) { sb.Append("; ex=").Append(ex); }
            return sb.ToString();
        }

        private static void Log(string message)
        {
            try
            {
                var path = Path.Combine(Path.GetTempPath(), "p3dpypad_pytrayconv.log");
                File.AppendAllText(path, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " " + message + Environment.NewLine);
            }
            catch { }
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
            if (!(pipeNd > 0)) return null;
            return candidates.FirstOrDefault(p => Math.Abs(GetNominalDiameter(p) - pipeNd) < 0.01);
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
                // PartsRepository.NominalDiameter 结构体：数值在 .Value，单位为 .Units（mm/in）
                var vp = v.GetType().GetProperty("Value");
                double raw = vp != null
                    ? Convert.ToDouble(vp.GetValue(v, null), CultureInfo.InvariantCulture)
                    : Convert.ToDouble(v, CultureInfo.InvariantCulture);
                var up = v.GetType().GetProperty("Units");
                var unit = up == null ? null : Convert.ToString(up.GetValue(v, null), CultureInfo.InvariantCulture);
                if (!string.IsNullOrEmpty(unit) &&
                    (unit.IndexOf("in", StringComparison.OrdinalIgnoreCase) >= 0 || unit.Contains("\"")))
                    raw *= 25.4;
                return raw;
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

        private static double ReadOuterDiameter(Entity pipe, Point3d start, Point3d end)
        {
            foreach (var name in new[] { "OuterDiameter", "OutsideDiameter" })
            {
                var od = ReadDiameter(pipe.GetType().GetProperty(name)?.GetValue(pipe, null));
                if (od > 0) return od;
            }
            // Use extents only on an axis-aligned circular pipe with equal transverse spans.
            var ext = pipe.GeometricExtents;
            var size = (ext.MaxPoint - ext.MinPoint).ToArray();
            var axis = (end - start).GetNormal().ToArray();
            var spans = size.Where((_, i) => Math.Abs(axis[i]) < 1e-8).ToArray();
            return spans.Length == 2 && Math.Abs(spans[0] - spans[1]) < 0.01 ? spans[0] : 0;
        }

        private static void DrawStraight(Database db, ObjectId id, object part)
        {
            var dims = new Dictionary<string, double>(StringComparer.OrdinalIgnoreCase);
            var definition = GetStringProp(part, "ContentGeometryParamDefinition") ?? "";
            Log("GEOMETRY params=" + definition);
            foreach (var token in definition.Split(',', ';'))
            {
                var pair = token.Split('=');
                if (pair.Length == 2 && double.TryParse(pair[1], NumberStyles.Float, CultureInfo.InvariantCulture, out var val))
                    dims[pair[0].Trim()] = val;
            }
            if (!dims.TryGetValue("B", out var width) || !dims.TryGetValue("H", out var height) ||
                !dims.TryGetValue("F", out var wall) || wall <= 0 || width <= 2 * wall || height <= wall)
                throw new InvalidOperationException("CT_STRAIGHT 缺少有效 B/H/F 尺寸，保留原管。");
            using (var tr = db.TransactionManager.StartTransaction())
            {
                var pipe = (Entity)tr.GetObject(id, OpenMode.ForWrite);
                if (!TryExtractSegment(pipe, out var start, out var end, out _))
                    throw new InvalidOperationException("无法读取管段端点");
                var owner = (BlockTableRecord)tr.GetObject(pipe.OwnerId, OpenMode.ForWrite);
                var length = start.DistanceTo(end);
                var x = (end - start).GetNormal();
                var up = Math.Abs(x.Z) > 0.999999 ? Vector3d.XAxis : Vector3d.ZAxis;
                var y = up.CrossProduct(x).GetNormal();
                var z = x.CrossProduct(y);
                var frame = Matrix3d.AlignCoordinateSystem(Point3d.Origin, Vector3d.XAxis, Vector3d.YAxis,
                    Vector3d.ZAxis, start + x * (length / 2), x, y, z);
                using (var tray = new Solid3d())
                using (var voidBox = new Solid3d())
                {
                    tray.SetDatabaseDefaults(db);
                    tray.CreateBox(length, width, height);
                    var closed = dims.TryGetValue("T", out var cover) && cover == 1;
                    voidBox.CreateBox(length + 2, width - 2 * wall, closed ? height - 2 * wall : height);
                    if (!closed) voidBox.TransformBy(Matrix3d.Displacement(Vector3d.ZAxis * wall));
                    tray.BooleanOperation(BooleanOperationType.BoolSubtract, voidBox);
                    tray.TransformBy(frame);
                    tray.LayerId = pipe.LayerId;
                    tray.Color = pipe.Color;
                    owner.AppendEntity(tray);
                    tr.AddNewlyCreatedDBObject(tray, true);
                    tray.CreateExtensionDictionary();
                    var dict = (DBDictionary)tr.GetObject(tray.ExtensionDictionary, OpenMode.ForWrite);
                    var link = new Xrecord { Data = new ResultBuffer(new TypedValue((int)DxfCode.SoftPointerId, id)) };
                    dict.SetAt("P3DPYPAD_SOURCE_PIPE", link);
                    tr.AddNewlyCreatedDBObject(link, true);
                    pipe.Visible = false;
                    Log($"SOLID pipe={pipe.Handle} tray={tray.Handle} L={length} B={width} H={height} F={wall}");
                }
                tr.Commit();
            }
        }

        private static double ReadDiameter(object value)
        {
            if (value == null) return 0;
            var t = value.GetType();
            var raw = t.GetProperty("Value")?.GetValue(value, null) ?? value;
            if (!double.TryParse(Convert.ToString(raw, CultureInfo.InvariantCulture),
                NumberStyles.Float, CultureInfo.InvariantCulture, out var n)) return 0;
            var unit = Convert.ToString(t.GetProperty("Units")?.GetValue(value, null), CultureInfo.InvariantCulture);
            return unit.StartsWith("in", StringComparison.OrdinalIgnoreCase) ? n * 25.4 : n;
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
                    if (v != null) nd = ReadDiameter(v);
                }
                if (nd <= 0)
                {
                    // Plant 管道实体通过 Part.PartSizeProperties.NominalDiameter 暴露公称直径（可能为 in 或 mm）
                    var pspProp = t.GetProperty("PartSizeProperties", BindingFlags.Public | BindingFlags.Instance);
                    Log("ND pspProp=" + (pspProp == null ? "null" : pspProp.PropertyType.FullName));
                    var psp = pspProp == null ? null : pspProp.GetValue(ent, null);
                    Log("ND psp=" + (psp == null ? "null" : psp.GetType().FullName));
                    if (psp != null)
                    {
                        try
                        {
                            var ni = psp.GetType().GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance);
                            Log("ND ni=" + (ni == null ? "null" : ni.PropertyType.FullName));
                            var nv = ni == null ? null : ni.GetValue(psp, null);
                            Log("ND nv=" + (nv == null ? "null" : Convert.ToString(nv, CultureInfo.InvariantCulture)));
                            if (nv != null)
                            {
                                double raw = 0;
                                var valProp = nv.GetType().GetProperty("Value");
                                if (valProp != null)
                                    raw = Convert.ToDouble(valProp.GetValue(nv, null), CultureInfo.InvariantCulture);
                                else
                                    raw = Convert.ToDouble(nv, CultureInfo.InvariantCulture);
                                var unitProp = nv.GetType().GetProperty("Units");
                                var unit = unitProp == null ? null : Convert.ToString(unitProp.GetValue(nv, null), CultureInfo.InvariantCulture);
                                if (!string.IsNullOrEmpty(unit) &&
                                    (unit.IndexOf("in", StringComparison.OrdinalIgnoreCase) >= 0 || unit.Contains("\"")))
                                    raw *= 25.4;
                                nd = raw;
                            }
                        }
                        finally
                        {
                            var d = psp as IDisposable;
                            if (d != null) { try { d.Dispose(); } catch { } }
                        }
                    }
                }
                if (nd <= 0)
                {
                    // Pipe 实体的 PartSizeProperties 可能为 0in，改从其端口读取公称直径
                    foreach (var gp in t.GetMethods().Where(m => m.Name == "GetPorts"))
                    {
                        var args = gp.GetParameters();
                        if (args.Length != 1 || !args[0].ParameterType.IsEnum) continue;
                        var pt = args[0].ParameterType;
                        foreach (var name in new[] { "Static", "All" })
                        {
                            if (!Enum.IsDefined(pt, name)) continue;
                            var ports = gp.Invoke(ent, new[] { Enum.Parse(pt, name) }) as IEnumerable;
                            if (ports == null) continue;
                            foreach (var port in ports)
                            {
                                nd = ReadDiameter(port?.GetType().GetProperty("NominalDiameter")?.GetValue(port, null));
                                if (nd > 0) break;
                            }
                            if (nd > 0) break;
                        }
                        if (nd > 0) break;
                    }
                }
            }
            catch (Exception ex) { Log("ND ex=" + ex.GetType().Name + ": " + ex.Message + (ex.InnerException == null ? "" : " / " + ex.InnerException.Message)); }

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
