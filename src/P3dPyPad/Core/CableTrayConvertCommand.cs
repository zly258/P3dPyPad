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
    /// 桥架直段转换 (PYTRAYCONV / PYTRAYGEOM) 与弯通原地翻转 (PYTRAYFLIP) 命令：
    /// - PYTRAYCONV：读取选中圆管的起止点、方向、长度、线组与两端邻接端口，从 P3dPyPadCableTray
    ///   构造 Sleeve(Custom) 桥架直段并写入实际长度 L，先插入并校验端口长度成功后再断开/删除原圆管，
    ///   最后通过 Pair 重连两端相邻零件；失败时自动回滚新件并保留原管。
    /// - PYTRAYFLIP：选中对称桥架弯通，绕两端口外法向角平分轴旋转 180° 插入新弯通、校验端口重合后
    ///   删除原弯通并重连两端端口（等价 FLIPTRAYBEND）。
    /// - PYTRAYGEOM：静态 Solid3d 槽体兜底命令（隐藏原管、不改 Plant 连接）。
    /// - 零编译期 Plant 3D DLL 依赖，全反射兼容 AutoCAD Plant 3D 2019–2027。
    /// </summary>
    public sealed class CableTrayConvertCommand
    {
        private const string SpecFileName = "P3dPyPadCableTray.pspx";
        private const string SpecFallbackFileName = "P3dPyPadCableTray.pspc";
        private bool _selectAllInModel;
        private bool _solidMode;
        private static readonly List<string> _logBuf = new List<string>();
        private static bool _bufferingLogs;

        private sealed class PipeSegmentInfo
        {
            public ObjectId Id;
            public Point3d Start;
            public Point3d End;
            public double NominalDiameter;
        }

        private sealed class ConvertedPipeRecord
        {
            public PipeSegmentInfo Segment;
            public ObjectId NewId;
            public int LineGroupId;
            public List<ParametricLineConvertApi.NeighborLink> Neighbors;
            public double Length;
        }

        private sealed class ElbowPlanRecord
        {
            public ObjectId OldId;
            public ObjectId NewId;
            public string OldTemplate;
            public string TargetTemplate;
            public Point3d P1;
            public Point3d P2;
            public Point3d NewPos;
            public Vector3d NewX;
            public Vector3d NewZ;
            public double Arm;
            public double NominalDiameter;
            public bool IsVertical;
            public int LineGroupId;
            public List<ParametricLineConvertApi.NeighborLink> Neighbors;
        }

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

        [CommandMethod("PYTRAYCONV", CommandFlags.UsePickSet)]
        public void ConvertPipesToCableTrayNipple()
        {
            BeginLogBuffer();
            Log("PYTRAYCONV START solidMode=" + _solidMode);
            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) { FlushLogBuffer(); return; }
            var ed = doc.Editor;
            var db = doc.Database;

            string apiErr;
            if (!PlantSpecTest.EnsureLoaded() || !CableTrayPlantApi.EnsureLoaded(out apiErr))
            {
                ed.WriteMessage("\n[PYTRAYCONV] 无法加载 Plant 3D 程序集（请在 AutoCAD Plant 3D 中运行此命令）。");
                Log("PYTRAYCONV EXIT no-plant");
                FlushLogBuffer();
                return;
            }

            var specPath = ResolveCableTraySpecPath(doc);
            if (string.IsNullOrEmpty(specPath) || !File.Exists(specPath))
            {
                ed.WriteMessage("\n[PYTRAYCONV] 未找到 P3dPyPadCableTray.pspx/.pspc（请先执行 PYDEPLOY 或检查当前项目等级库目录）。");
                Log("PYTRAYCONV EXIT no-spec");
                FlushLogBuffer();
                return;
            }

            // 1. 打开 P3dPyPadCableTray.pspx（兼容回退 .pspc）并读取 Sleeve / Coupling 直段零件（整个连续会话只打开一次）
            object repo = null;
            List<object> trayParts = null;
            int totalPlaced = 0;
            int totalOrientedElbows = 0;
            int totalFailed = 0;
            int totalSkipped = 0;
            const string preferredTemplate = "CT_STRAIGHT";

            try
            {
                try
                {
                    repo = PlantSpecTest.OpenSpecification(specPath);
                    foreach (var typeName in new[] { "Sleeve", "Coupling" })
                    {
                        trayParts = PlantSpecTest.SelectParts(repo, typeName, 100);
                        if (trayParts != null && trayParts.Count > 0) break;
                    }
                }
                catch (Exception ex)
                {
                    var msg = CableTrayPlantApi.UnwrapError(ex);
                    ed.WriteMessage("\n[PYTRAYCONV] 打开 " + Path.GetFileName(specPath) + " 读取桥架直段失败: " + msg);
                    Log("PYTRAYCONV EXIT open-spec-fail " + msg);
                    return;
                }

                if (trayParts == null || trayParts.Count == 0)
                {
                    var metaInfo = string.Empty;
                    try
                    {
                        var fi = new FileInfo(specPath);
                        if (fi.Exists)
                        {
                            metaInfo = string.Format(
                                CultureInfo.InvariantCulture,
                                " [路径={0}, 大小={1} B, 修改时间={2:yyyy-MM-dd HH:mm:ss}]",
                                specPath, fi.Length, fi.LastWriteTime);
                        }
                    }
                    catch { }
                    ed.WriteMessage(
                        "\n[PYTRAYCONV] " + Path.GetFileName(specPath)
                        + " 中未找到桥架直段零件（Sleeve/Coupling）。"
                        + metaInfo
                        + " 当前可能加载了旧版桥架库，请安装新版插件后重新执行 PYDEPLOY（勾选 P3dPyPadCableTray），并完全退出重启 AutoCAD Plant 3D。");
                    Log("PYTRAYCONV EXIT no-parts" + metaInfo);
                    return;
                }

                // 优先筛选 CT_STRAIGHT；库中不存在则回退全部候选
                var candidates = trayParts
                    .Where(p => string.Equals(GetStringProp(p, "ContentGeometryTemplate"), preferredTemplate, StringComparison.OrdinalIgnoreCase))
                    .ToList();
                if (candidates.Count == 0) candidates = trayParts;

                var elbowParts = (!_solidMode && repo != null) ? PlantSpecTest.SelectParts(repo, "Elbow", 500) : null;
                bool allowImplied = true;

                // 2. 连续交互循环：处理完一批后继续提示选择下一批，按 ESC 或空回车退出（PYTRAYCONVTEST 单轮退出）
                while (true)
                {
                    bool cancelled;
                    var selectedIds = CollectSelectedIdsForLoop(
                        ed, db, _selectAllInModel, allowImplied,
                        "\n选择要转换为桥架直段的圆管(可框选含弯通一键矫正，按 ESC 退出): ",
                        out cancelled);
                    allowImplied = false;
                    Log("PYTRAYCONV SELECT count=" + selectedIds.Count + " cancelled=" + cancelled);
                    if (cancelled || selectedIds.Count == 0)
                    {
                        if (totalPlaced == 0 && totalOrientedElbows == 0)
                        {
                            ed.WriteMessage("\n[PYTRAYCONV] 已退出。");
                        }
                        break;
                    }

                    int placedCount = 0;
                    int orientedElbowsCount = 0;
                    int failedCount = 0;
                    int skippedCount = 0;

                    // 3. 在只读事务中筛选 Pipe 直管与 2 端口桥架弯通（框选整段桥架时一并智能矫正弯通）
                    var segs = new List<PipeSegmentInfo>();
                    var selectedElbowIds = new List<ObjectId>();
                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        foreach (var id in selectedIds)
                        {
                            if (id.IsNull || id.IsErased) continue;
                            var ent = tr.GetObject(id, OpenMode.ForRead) as Entity;
                            if (ent == null || !ent.Visible) continue;
                            var fullName = ent.GetType().FullName ?? string.Empty;
                            if (fullName == "Autodesk.ProcessPower.PnP3dObjects.Pipe")
                            {
                                Point3d p1;
                                Point3d p2;
                                double pipeNd;
                                if (!TryExtractSegment(ent, out p1, out p2, out pipeNd) || p1.DistanceTo(p2) < 5.0)
                                {
                                    skippedCount++;
                                    continue;
                                }
                                if (!(pipeNd > 0))
                                {
                                    var od = ReadOuterDiameter(ent, p1, p2);
                                    var matches = candidates.Where(part => od > 0 && Math.Abs(
                                        ReadDiameter(GetPartValue(part, "MatchingPipeOd")) - od) < 0.01)
                                        .Select(GetNominalDiameter).Where(n => n > 0).Distinct().ToList();
                                    if (matches.Count == 1) pipeNd = matches[0];
                                }
                                segs.Add(new PipeSegmentInfo
                                {
                                    Id = id,
                                    Start = p1,
                                    End = p2,
                                    NominalDiameter = pipeNd
                                });
                            }
                            else if (!_solidMode && fullName.IndexOf("PipeInlineAsset", StringComparison.OrdinalIgnoreCase) >= 0)
                            {
                                var ports = CableTrayPlantApi.GetStaticPorts(ent);
                                if (ports.Count == 2)
                                {
                                    var tpl = CableTrayPlantApi.GetPartTemplate(db, ent);
                                    if ((!string.IsNullOrEmpty(tpl) && tpl.IndexOf("ELBOW", StringComparison.OrdinalIgnoreCase) >= 0) ||
                                        string.Equals(ParametricLineConvertApi.GetObjectClassName(db, id), "Elbow", StringComparison.OrdinalIgnoreCase))
                                    {
                                        selectedElbowIds.Add(id);
                                    }
                                }
                            }
                        }
                        tr.Commit();
                    }

                    // 4. 连续链统一四阶段批量替换管线（直段 + 弯通合并单轮替换，不再先连旧弯通再拆旧弯通）
                    using (doc.LockDocument())
                    {
                        var convertedPipes = new List<ConvertedPipeRecord>();
                        var plannedElbows = new List<ElbowPlanRecord>();
                        var convertedElbows = new List<ElbowPlanRecord>();
                        var oldToNew = new Dictionary<ObjectId, ObjectId>();
                        var chainPartIds = new HashSet<ObjectId>();
                        int defaultLineGroupId = -1;

                        // Phase 1a: 快照所有待转直管的邻接与线组
                        var pipeSnapshots = new List<ConvertedPipeRecord>();
                        foreach (var seg in segs)
                        {
                            if (_solidMode)
                            {
                                try
                                {
                                    var matchedSolid = MatchByNominalDiameter(candidates, seg.NominalDiameter);
                                    if (matchedSolid == null)
                                    {
                                        ed.WriteMessage("\n[PYTRAYCONV] 无法精确匹配桥架规格，保留原管道 " + seg.Id +
                                            " ND=" + seg.NominalDiameter.ToString("0.###", CultureInfo.InvariantCulture));
                                        skippedCount++;
                                        continue;
                                    }
                                    DrawStraight(db, seg.Id, matchedSolid);
                                    placedCount++;
                                }
                                catch (Exception ex)
                                {
                                    failedCount++;
                                    var msg = ParametricLineConvertApi.UnwrapError(ex);
                                    Log("FAIL pipe=" + seg.Id + " nd=" + seg.NominalDiameter.ToString("0.###", CultureInfo.InvariantCulture) + " err=" + msg);
                                    ed.WriteMessage("\n[PYTRAYCONV] 转换管道 " + seg.Id + " 失败，已保留原管 (" + msg + ")");
                                }
                                continue;
                            }

                            List<ParametricLineConvertApi.PortInfo> unusedPorts;
                            string nbErr;
                            var neighbors = ParametricLineConvertApi.GetConnectedNeighbors(db, seg.Id, out unusedPorts, out nbErr);
                            var lineGroupId = ParametricLineConvertApi.GetLineGroupId(seg.Id);
                            if (defaultLineGroupId < 0 && lineGroupId >= 0) defaultLineGroupId = lineGroupId;
                            pipeSnapshots.Add(new ConvertedPipeRecord
                            {
                                Segment = seg,
                                NewId = ObjectId.Null,
                                LineGroupId = lineGroupId,
                                Neighbors = neighbors,
                                Length = seg.Start.DistanceTo(seg.End)
                            });
                        }

                        // Phase 1b: 规划所有需要智能矫正的 90° 弯通（水平朝上 / 立面 V_UP & V_DOWN）并快照邻接
                        if (!_solidMode && selectedElbowIds.Count > 0 && elbowParts != null)
                        {
                            foreach (var eid in selectedElbowIds)
                            {
                                chainPartIds.Add(eid);
                                var plan = BuildElbowOrientPlan(db, eid);
                                if (plan != null)
                                {
                                    if (defaultLineGroupId < 0 && plan.LineGroupId >= 0) defaultLineGroupId = plan.LineGroupId;
                                    plannedElbows.Add(plan);
                                }
                            }
                        }

                        // Phase 1c: 按物理拓扑连续性对直段与弯通排序
                        if (!_solidMode)
                        {
                            OrderSnapshotsByTopologyChain(pipeSnapshots, plannedElbows);
                        }

                        // Phase 2a: 按连续链顺序插入所有新 Sleeve 直段
                        foreach (var snap in pipeSnapshots)
                        {
                            var seg = snap.Segment;
                            try
                            {
                                var matched = MatchByNominalDiameter(candidates, seg.NominalDiameter);
                                if (matched == null)
                                {
                                    ed.WriteMessage("\n[PYTRAYCONV] 无法精确匹配桥架规格，保留原管道 " + seg.Id +
                                        " ND=" + seg.NominalDiameter.ToString("0.###", CultureInfo.InvariantCulture));
                                    skippedCount++;
                                    continue;
                                }

                                var length = snap.Length;
                                var dir = (seg.End - seg.Start).GetNormal();
                                var zAxis = Math.Abs(dir.DotProduct(Vector3d.ZAxis)) > 0.999
                                    ? ResolveVerticalTrayZAxis(db, snap.Neighbors)
                                    : Vector3d.ZAxis;
                                Log("PIPE id=" + seg.Id + " L=" + length.ToString("0.###", CultureInfo.InvariantCulture) +
                                    " lineGroup=" + snap.LineGroupId + " neighbors=" + snap.Neighbors.Count);

                                ObjectId newId = ObjectId.Null;
                                object specPart = null;
                                try
                                {
                                    specPart = PlantSpecTest.MakeSpecPart(matched);
                                    Log("SPECPART " + DescribeSpecPart(specPart));

                                    var rawDef = ParametricLineConvertApi.GetPartDefinition(specPart);
                                    if (string.IsNullOrEmpty(rawDef))
                                    {
                                        rawDef = GetStringProp(matched, "ContentGeometryParamDefinition");
                                    }
                                    var newDef = ParametricLineConvertApi.WithLength(rawDef, length);
                                    string defErr;
                                    if (!ParametricLineConvertApi.SetPartDefinition(specPart, newDef, out defErr))
                                    {
                                        throw new InvalidOperationException("写入直段长度参数失败: " + defErr);
                                    }
                                    Log("DEF raw=" + rawDef + " -> new=" + newDef);

                                    string insErr;
                                    if (!ParametricLineConvertApi.TryInsertInlineAsset(db, specPart, seg.Start, dir, zAxis, snap.LineGroupId, out newId, out insErr))
                                    {
                                        throw new InvalidOperationException("插入 Sleeve 直段失败: " + insErr);
                                    }

                                    var newPorts = ParametricLineConvertApi.GetStaticPorts(db, newId);
                                    if (!ParametricLineConvertApi.PortsMatchEndpoints(newPorts, seg.Start, seg.End, 1.0))
                                    {
                                        string updErr;
                                        Log("LEN_MISMATCH retry ParametricPart id=" + newId + " ports=" + newPorts.Count);
                                        ParametricLineConvertApi.TryUpdateParametricLength(newId, length, out updErr);
                                        if (!string.IsNullOrEmpty(updErr)) Log("PARAM_UPDATE warn=" + updErr);
                                        newPorts = ParametricLineConvertApi.GetStaticPorts(db, newId);
                                        if (!ParametricLineConvertApi.PortsMatchEndpoints(newPorts, seg.Start, seg.End, 1.0))
                                        {
                                            string rbErr;
                                            ParametricLineConvertApi.TryErasePlantPart(db, newId, out rbErr);
                                            throw new InvalidOperationException("新 Sleeve 端口未落在原管起止点（容差 1.0mm），已回滚并保留原管");
                                        }
                                    }
                                }
                                finally
                                {
                                    ParametricLineConvertApi.SafeDispose(specPart);
                                }

                                snap.NewId = newId;
                                oldToNew[seg.Id] = newId;
                                convertedPipes.Add(snap);
                            }
                            catch (Exception ex)
                            {
                                failedCount++;
                                var msg = ParametricLineConvertApi.UnwrapError(ex);
                                Log("FAIL pipe=" + seg.Id + " nd=" + seg.NominalDiameter.ToString("0.###", CultureInfo.InvariantCulture) + " err=" + msg);
                                ed.WriteMessage("\n[PYTRAYCONV] 转换管道 " + seg.Id + " 失败，已保留原管 (" + msg + ")");
                            }
                        }

                        // Phase 2b: 按连续链顺序插入所有待矫正的新弯通
                        if (elbowParts != null && elbowParts.Count > 0)
                        {
                            foreach (var plan in plannedElbows)
                            {
                                try
                                {
                                    var matched = elbowParts.FirstOrDefault(p =>
                                        string.Equals(GetStringProp(p, "ContentGeometryTemplate"), plan.TargetTemplate, StringComparison.OrdinalIgnoreCase) &&
                                        (!(plan.NominalDiameter > 0) || Math.Abs(GetNominalDiameter(p) - plan.NominalDiameter) < 0.01));
                                    if (matched == null)
                                    {
                                        Log("ELBOW_SMART_NOMATCH id=" + plan.OldId + " target=" + plan.TargetTemplate + " nd=" + plan.NominalDiameter.ToString("0.###", CultureInfo.InvariantCulture));
                                        continue;
                                    }

                                    ObjectId newId = ObjectId.Null;
                                    object freshSpecPart = null;
                                    try
                                    {
                                        freshSpecPart = PlantSpecTest.MakeSpecPart(matched);
                                        var rawDef = ParametricLineConvertApi.GetPartDefinition(freshSpecPart);
                                        if (string.IsNullOrEmpty(rawDef)) rawDef = GetStringProp(matched, "ContentGeometryParamDefinition");

                                        if (plan.IsVertical)
                                        {
                                            double hVal;
                                            if (TryParseParamDouble(rawDef, "H", out hVal) && hVal > 0)
                                            {
                                                double targetL = plan.Arm + hVal * 0.5;
                                                string defErr;
                                                ParametricLineConvertApi.SetPartDefinition(freshSpecPart, ParametricLineConvertApi.WithLength(rawDef, targetL), out defErr);
                                            }
                                        }
                                        else
                                        {
                                            double bVal, lVal;
                                            if (TryParseParamDouble(rawDef, "B", out bVal) && bVal > 0 &&
                                                (!TryParseParamDouble(rawDef, "L", out lVal) || Math.Abs((lVal - bVal * 0.5) - plan.Arm) > 0.5))
                                            {
                                                double targetL = plan.Arm + bVal * 0.5;
                                                string defErr;
                                                ParametricLineConvertApi.SetPartDefinition(freshSpecPart, ParametricLineConvertApi.WithLength(rawDef, targetL), out defErr);
                                            }
                                        }

                                        string insErr;
                                        if (!CableTrayPlantApi.TryInsertInlineAsset(db, freshSpecPart, plan.NewPos, plan.NewX, plan.NewZ, plan.LineGroupId, out newId, out insErr))
                                        {
                                            throw new InvalidOperationException("插入矫正弯通失败: " + insErr);
                                        }
                                    }
                                    finally
                                    {
                                        CableTrayPlantApi.SafeDispose(freshSpecPart);
                                    }

                                    var newPorts = CableTrayPlantApi.GetStaticPorts(db, newId);
                                    if (newPorts.Count != 2 || !CableTrayPlantApi.PortsMatchEndpoints(newPorts, plan.P1, plan.P2, 0.5))
                                    {
                                        string rbErr;
                                        CableTrayPlantApi.TryErasePlantPart(db, newId, out rbErr);
                                        throw new InvalidOperationException("矫正弯通(" + plan.TargetTemplate + ")端口与原端口不重合（容差 0.5mm），已回滚保留原弯通");
                                    }

                                    plan.NewId = newId;
                                    oldToNew[plan.OldId] = newId;
                                    convertedElbows.Add(plan);
                                }
                                catch (Exception ex)
                                {
                                    failedCount++;
                                    var msg = CableTrayPlantApi.UnwrapError(ex);
                                    Log("ELBOW_SMART_FAIL id=" + plan.OldId + " err=" + msg);
                                    ed.WriteMessage("\n[PYTRAYCONV] 矫正弯通 " + plan.OldId + " 失败，已保留原弯通 (" + msg + ")");
                                }
                            }
                        }

                        // Phase 3: 统一断开并删除已成功替换的旧圆管与旧弯通及其旧 Connector
                        var erasedPipes = new List<ConvertedPipeRecord>();
                        foreach (var rec in convertedPipes)
                        {
                            string eraseErr;
                            if (!ParametricLineConvertApi.TryErasePlantPart(db, rec.Segment.Id, false, out eraseErr))
                            {
                                string rbErr;
                                bool rolledBack = ParametricLineConvertApi.TryErasePlantPart(db, rec.NewId, false, out rbErr);
                                oldToNew.Remove(rec.Segment.Id);
                                failedCount++;
                                Log("ERASE_FAIL pipe=" + rec.Segment.Id + " err=" + eraseErr + " rollback=" + rolledBack +
                                    (string.IsNullOrEmpty(rbErr) ? "" : " rbErr=" + rbErr));
                                ed.WriteMessage("\n[PYTRAYCONV] 删除原圆管失败（" + eraseErr + "），已回滚新 Sleeve 并保留原圆管");
                                continue;
                            }
                            erasedPipes.Add(rec);
                        }

                        var erasedElbows = new List<ElbowPlanRecord>();
                        foreach (var plan in convertedElbows)
                        {
                            string eraseErr;
                            if (!ParametricLineConvertApi.TryErasePlantPart(db, plan.OldId, false, out eraseErr))
                            {
                                string rbErr;
                                CableTrayPlantApi.TryErasePlantPart(db, plan.NewId, out rbErr);
                                oldToNew.Remove(plan.OldId);
                                failedCount++;
                                Log("ELBOW_ERASE_FAIL id=" + plan.OldId + " err=" + eraseErr);
                                ed.WriteMessage("\n[PYTRAYCONV] 删除旧弯通失败（" + eraseErr + "），已回滚保留原弯通");
                                continue;
                            }
                            erasedElbows.Add(plan);
                        }

                        // Phase 4: 基于统一 oldToNew 映射与无向边去重，按连续链顺序一次性建连
                        var connectedEdges = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                        foreach (var rec in erasedPipes)
                        {
                            chainPartIds.Add(rec.NewId);
                            int reconnected = 0;
                            int attempted = 0;
                            foreach (var nb in rec.Neighbors)
                            {
                                ObjectId targetNbId = nb.NeighborId;
                                string targetNbPortName = nb.NeighborPortName;
                                ObjectId mappedId;
                                if (oldToNew.TryGetValue(nb.NeighborId, out mappedId))
                                {
                                    targetNbId = mappedId;
                                    targetNbPortName = string.Empty;
                                }
                                if (targetNbId.IsNull || targetNbId.IsErased || targetNbId == rec.NewId) continue;
                                chainPartIds.Add(targetNbId);

                                long h1 = rec.NewId.Handle.Value;
                                long h2 = targetNbId.Handle.Value;
                                long lo = h1 < h2 ? h1 : h2;
                                long hi = h1 < h2 ? h2 : h1;
                                var pos = nb.NeighborPortPosition;
                                string edgeKey = string.Format(CultureInfo.InvariantCulture, "{0}|{1}|{2:0}|{3:0}|{4:0}",
                                    lo, hi, Math.Round(pos.X), Math.Round(pos.Y), Math.Round(pos.Z));
                                if (!connectedEdges.Add(edgeKey)) continue;

                                attempted++;
                                var mappedLink = new ParametricLineConvertApi.NeighborLink
                                {
                                    SelfPortName = nb.SelfPortName,
                                    SelfPortPosition = nb.SelfPortPosition,
                                    NeighborId = targetNbId,
                                    NeighborPortName = targetNbPortName,
                                    NeighborPortPosition = nb.NeighborPortPosition,
                                    NeighborPortDirection = nb.NeighborPortDirection,
                                    ConnectorId = ObjectId.Null,
                                    ConnectorSelfPortName = string.Empty,
                                    ConnectorNeighborPortName = string.Empty
                                };

                                string connErr;
                                if (ParametricLineConvertApi.TryConnectPorts(db, rec.NewId, mappedLink, rec.LineGroupId, out connErr))
                                {
                                    reconnected++;
                                }
                                else
                                {
                                    Log("RECONNECT_WARN new=" + rec.NewId + " nb=" + targetNbId + " port=" + targetNbPortName + " err=" + connErr);
                                    ed.WriteMessage("\n[PYTRAYCONV] 直段已生成，但端口重连未完成 (" + targetNbPortName + "): " + connErr);
                                }
                            }

                            placedCount++;
                            Log("OK pipe=" + rec.Segment.Id + " -> sleeve=" + rec.NewId + " L=" + rec.Length.ToString("0.###", CultureInfo.InvariantCulture) +
                                " reconnected=" + reconnected + "/" + attempted);
                        }

                        foreach (var plan in erasedElbows)
                        {
                            chainPartIds.Add(plan.NewId);
                            int reconnected = 0;
                            int attempted = 0;
                            foreach (var nb in plan.Neighbors)
                            {
                                ObjectId targetNbId = nb.NeighborId;
                                string targetNbPortName = nb.NeighborPortName;
                                ObjectId mappedId;
                                if (oldToNew.TryGetValue(nb.NeighborId, out mappedId))
                                {
                                    targetNbId = mappedId;
                                    targetNbPortName = string.Empty;
                                }
                                if (targetNbId.IsNull || targetNbId.IsErased || targetNbId == plan.NewId) continue;
                                chainPartIds.Add(targetNbId);

                                long h1 = plan.NewId.Handle.Value;
                                long h2 = targetNbId.Handle.Value;
                                long lo = h1 < h2 ? h1 : h2;
                                long hi = h1 < h2 ? h2 : h1;
                                var pos = nb.NeighborPortPosition;
                                string edgeKey = string.Format(CultureInfo.InvariantCulture, "{0}|{1}|{2:0}|{3:0}|{4:0}",
                                    lo, hi, Math.Round(pos.X), Math.Round(pos.Y), Math.Round(pos.Z));
                                if (!connectedEdges.Add(edgeKey)) continue;

                                attempted++;
                                var mappedLink = new ParametricLineConvertApi.NeighborLink
                                {
                                    SelfPortName = nb.SelfPortName,
                                    SelfPortPosition = nb.SelfPortPosition,
                                    NeighborId = targetNbId,
                                    NeighborPortName = targetNbPortName,
                                    NeighborPortPosition = nb.NeighborPortPosition,
                                    NeighborPortDirection = nb.NeighborPortDirection,
                                    ConnectorId = ObjectId.Null,
                                    ConnectorSelfPortName = string.Empty,
                                    ConnectorNeighborPortName = string.Empty
                                };

                                string connErr;
                                if (ParametricLineConvertApi.TryConnectPorts(db, plan.NewId, mappedLink, plan.LineGroupId, out connErr))
                                {
                                    reconnected++;
                                }
                                else
                                {
                                    Log("ELBOW_RECONNECT_WARN new=" + plan.NewId + " nb=" + targetNbId + " err=" + connErr);
                                    ed.WriteMessage("\n[PYTRAYCONV] 弯通已矫正为 " + plan.TargetTemplate + "，但端口重连未完成: " + connErr);
                                }
                            }

                            orientedElbowsCount++;
                            Log("ELBOW_SMART_OK old=" + plan.OldId + "(" + plan.OldTemplate + ") -> new=" + plan.NewId + "(" + plan.TargetTemplate + ") reconnected=" + reconnected + "/" + attempted);
                        }

                        // Phase 5: 全链端口连通性实证自检与自动补连
                        if (!_solidMode && chainPartIds.Count >= 2)
                        {
                            int repairedCount;
                            int stillOpenCount;
                            ParametricLineConvertApi.AuditAndRepairConnections(
                                db, chainPartIds, defaultLineGroupId, out repairedCount, out stillOpenCount, Log);
                            if (repairedCount > 0 || stillOpenCount > 0)
                            {
                                Log("AUDIT_SUMMARY repaired=" + repairedCount + " stillDisconnected=" + stillOpenCount);
                            }
                        }

                        foreach (var pid in chainPartIds)
                        {
                            RefreshEntityGraphics(db, pid);
                        }
                    }

                    totalPlaced += placedCount;
                    totalOrientedElbows += orientedElbowsCount;
                    totalFailed += failedCount;
                    totalSkipped += skippedCount;

                    if (_solidMode)
                    {
                        ed.WriteMessage("\n[PYTRAYGEOM] 本批生成 " + placedCount + " 个静态桥架实体（跳过 " + skippedCount + "，失败 " + failedCount + "）。");
                    }
                    else if (placedCount > 0 || orientedElbowsCount > 0)
                    {
                        try { AcadApp.UpdateScreen(); } catch { }
                        ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                            "\n[PYTRAYCONV] 本批已转换 {0} 段直段、智能矫正 {1} 个弯通（跳过 {2}，失败 {3}）。继续选择下一批或按 ESC 退出。",
                            placedCount, orientedElbowsCount, skippedCount, failedCount));
                    }
                    else
                    {
                        ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                            "\n[PYTRAYCONV] 本批没有需要转换的直段或待矫正弯通（跳过 {0}，失败 {1}）。继续选择或按 ESC 退出。",
                            skippedCount, failedCount));
                    }

                    if (_selectAllInModel) break;
                }
            }
            finally
            {
                CableTrayPlantApi.SafeDispose(repo);
                FlushLogBuffer();
            }

            Log("PYTRAYCONV DONE spec=" + specPath + " placed=" + totalPlaced +
                " elbows=" + totalOrientedElbows + " skipped=" + totalSkipped + " failed=" + totalFailed + " template=" + preferredTemplate);

            if (!_solidMode && (totalPlaced > 0 || totalOrientedElbows > 0))
            {
                try { AcadApp.UpdateScreen(); } catch { }
                // 退出命令循环、释放文档锁后异步刷新一次，彻底清除 Plant 3D 断开标记覆盖层（蓝色水滴）
                try { doc.SendStringToExecute("_.REGEN ", true, false, false); } catch { }
                ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                    "\n[PYTRAYCONV] 累计转换 {0} 段桥架直段，智能矫正 {1} 个弯通（跳过 {2}，失败 {3}）。",
                    totalPlaced, totalOrientedElbows, totalSkipped, totalFailed));
            }
        }

        [CommandMethod("PYTRAYFLIP", CommandFlags.UsePickSet)]
        public void FlipCableTrayElbows()
        {
            Log("PYTRAYFLIP START");
            var doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            var ed = doc.Editor;
            var db = doc.Database;

            string apiErr;
            if (!PlantSpecTest.EnsureLoaded() || !CableTrayPlantApi.EnsureLoaded(out apiErr))
            {
                ed.WriteMessage("\n[PYTRAYFLIP] 无法加载 Plant 3D 程序集（请在 AutoCAD Plant 3D 中运行此命令）。");
                Log("PYTRAYFLIP EXIT no-plant");
                return;
            }

            int totalFlipped = 0;
            int totalSkipped = 0;
            int totalFailed = 0;
            object specRepo = null;
            bool forceFlip = false;
            bool allowImplied = true;

            try
            {
                var flipSpecPath = ResolveCableTraySpecPath(doc);
                if (!string.IsNullOrEmpty(flipSpecPath) && File.Exists(flipSpecPath))
                {
                    try { specRepo = PlantSpecTest.OpenSpecification(flipSpecPath); } catch { }
                }

                // 连续交互循环：默认按前后桥架朝向智能判断是否需要翻转（不把原本正确的弯通翻错），
                // 可输入 F 切换强制翻转；处理完一批后继续提示选择下一批，按 ESC 退出。
                while (true)
                {
                    bool cancelled;
                    string prompt = forceFlip
                        ? "\n[强制翻转] 选择要翻转 180° 的桥架弯通 [智能模式(S)] (按 ESC 退出): "
                        : "\n[智能矫正] 选择要翻转/矫正的桥架弯通(已对齐自动跳过) [强制翻转(F)] (按 ESC 退出): ";
                    var selectedIds = CollectSelectedIdsForLoop(
                        ed, db, false, allowImplied, prompt, out cancelled,
                        forceFlip ? "Smart" : "Force",
                        forceFlip ? "S" : "F",
                        forceFlip ? "智能模式(S)" : "强制翻转(F)",
                        out bool toggledKeyword);
                    allowImplied = false;
                    if (toggledKeyword)
                    {
                        forceFlip = !forceFlip;
                        ed.WriteMessage(forceFlip
                            ? "\n[PYTRAYFLIP] 已切换为【强制翻转】模式（无视当前朝向，强制旋转 180°）。"
                            : "\n[PYTRAYFLIP] 已切换为【智能矫正】模式（判断前后朝向，已对齐的弯通自动跳过）。");
                        continue;
                    }
                    Log("PYTRAYFLIP SELECT count=" + selectedIds.Count + " cancelled=" + cancelled + " force=" + forceFlip);
                    if (cancelled || selectedIds.Count == 0)
                    {
                        if (totalFlipped == 0) ed.WriteMessage("\n[PYTRAYFLIP] 已退出。");
                        break;
                    }

                    int flippedCount = 0;
                    int skippedCount = 0;
                    int failedCount = 0;

                    using (doc.LockDocument())
                    {
                        foreach (var id in selectedIds)
                        {
                            object partProps = null;
                            try
                            {
                                List<CableTrayPlantApi.PortInfo> ports = null;
                                CableTrayPlantApi.PlacementInfo placement = null;
                                string template = string.Empty;
                                bool validEntity = false;

                                using (var tr = db.TransactionManager.StartTransaction())
                                {
                                    var ent = tr.GetObject(id, OpenMode.ForRead) as Entity;
                                    if (ent != null && !ent.IsErased && ent.Visible)
                                    {
                                        var entTypeName = ent.GetType().FullName ?? string.Empty;
                                        if (entTypeName.IndexOf("PipeInlineAsset", StringComparison.OrdinalIgnoreCase) < 0)
                                        {
                                            tr.Commit();
                                            skippedCount++;
                                            continue;
                                        }
                                        ports = CableTrayPlantApi.GetStaticPorts(ent);
                                        if (ports.Count == 2)
                                        {
                                            template = CableTrayPlantApi.GetPartTemplate(db, ent);
                                            var objCls = ParametricLineConvertApi.GetObjectClassName(db, id);
                                            Log("FLIP_INSPECT id=" + id + " template=" + template + " class=" + objCls);
                                            bool isElbow = (!string.IsNullOrEmpty(template) &&
                                                template.IndexOf("ELBOW", StringComparison.OrdinalIgnoreCase) >= 0)
                                                || string.Equals(objCls, "Elbow", StringComparison.OrdinalIgnoreCase);
                                            if (isElbow)
                                            {
                                                string placeErr;
                                                if (CableTrayPlantApi.TryReadPlacement(ent, out placement, out placeErr))
                                                {
                                                    partProps = CableTrayPlantApi.GetPartProps(ent);
                                                    if (partProps != null)
                                                    {
                                                        validEntity = true;
                                                    }
                                                    else
                                                    {
                                                        Log("FLIP_FAIL id=" + id + " PartSizeProperties is null");
                                                    }
                                                }
                                                else
                                                {
                                                    Log("FLIP_FAIL id=" + id + " placement=" + placeErr);
                                                }
                                            }
                                        }
                                    }
                                    tr.Commit();
                                }

                                if (!validEntity)
                                {
                                    skippedCount++;
                                    continue;
                                }

                                var p1 = ports[0].Position;
                                var p2 = ports[1].Position;
                                var d1 = ports[0].Direction.GetNormal();
                                var d2 = ports[1].Direction.GetNormal();

                                // 智能模式下：立面 90° 弯通优先按前后端口直接判断是否已匹配 V_UP / V_DOWN，避免盲目 180° 翻转出错
                                bool isVertical90 = (Math.Abs(d1.Z) < 0.1 && Math.Abs(d2.Z) > 0.9) || (Math.Abs(d2.Z) < 0.1 && Math.Abs(d1.Z) > 0.9);
                                if (!forceFlip && isVertical90 && specRepo != null)
                                {
                                    var vPlan = BuildElbowOrientPlan(db, id);
                                    if (vPlan == null)
                                    {
                                        ed.WriteMessage("\n[PYTRAYFLIP] 立面弯通已与前后桥架对齐，无需翻转，已跳过。");
                                        Log("FLIP_SKIP already-aligned-vertical id=" + id + " template=" + template);
                                        skippedCount++;
                                        continue;
                                    }
                                    int subFail = 0;
                                    int vFixed = SmartOrientElbows(db, ed, specRepo, new List<ObjectId> { id }, ref subFail);
                                    flippedCount += vFixed;
                                    failedCount += subFail;
                                    continue;
                                }

                                var sum = d1 + d2;
                                if (sum.Length < 1e-6)
                                {
                                    ed.WriteMessage("\n[PYTRAYFLIP] 弯通两端口方向共线相反，无法计算角平分翻转轴，已跳过。");
                                    skippedCount++;
                                    continue;
                                }

                                var axis = sum.GetNormal();
                                var mid = new Point3d((p1.X + p2.X) * 0.5, (p1.Y + p2.Y) * 0.5, (p1.Z + p2.Z) * 0.5);
                                var rot = Matrix3d.Rotation(Math.PI, axis, mid);

                                // 对称性校验：翻转 180° 后两端口位置与外法向必须互换重合
                                var p1Prime = p1.TransformBy(rot);
                                var p2Prime = p2.TransformBy(rot);
                                var d1Prime = d1.TransformBy(rot).GetNormal();
                                var d2Prime = d2.TransformBy(rot).GetNormal();
                                if (p1Prime.DistanceTo(p2) >= 0.5 ||
                                    p2Prime.DistanceTo(p1) >= 0.5 ||
                                    d1Prime.DotProduct(d2) <= 0.99 ||
                                    d2Prime.DotProduct(d1) <= 0.99)
                                {
                                    ed.WriteMessage("\n[PYTRAYFLIP] 弯通两端不对称，无法原地翻转，已跳过。");
                                    Log("FLIP_SKIP asymmetric id=" + id + " template=" + template);
                                    skippedCount++;
                                    continue;
                                }

                                // 记录两端邻接与线组
                                List<ParametricLineConvertApi.PortInfo> unusedSelfPorts;
                                string nbErr;
                                var neighbors = ParametricLineConvertApi.GetConnectedNeighbors(db, id, out unusedSelfPorts, out nbErr);
                                var lineGroupId = CableTrayPlantApi.GetLineGroupId(id);

                                // 计算翻转后新摆放姿态
                                var newPos = placement.Position.TransformBy(rot);
                                var newX = placement.XAxis.TransformBy(rot).GetNormal();
                                var newZ = placement.ZAxis.TransformBy(rot).GetNormal();

                                // 智能模式下：结合前后相邻桥架直段的 ZAxis（或水平默认 +Z）判断是否确实需要翻转，防止把已正确的弯通翻错
                                if (!forceFlip)
                                {
                                    var expectedZ = ResolveExpectedElbowZAxis(db, ports, neighbors);
                                    double curAlign = placement.ZAxis.DotProduct(expectedZ);
                                    double newAlign = newZ.DotProduct(expectedZ);
                                    if (curAlign > 0.85 || newAlign <= curAlign + 0.1)
                                    {
                                        ed.WriteMessage("\n[PYTRAYFLIP] 弯通已与前后桥架方向一致（无需翻转），已跳过。");
                                        Log(string.Format(CultureInfo.InvariantCulture,
                                            "FLIP_SKIP aligned id={0} curAlign={1:0.###} newAlign={2:0.###}", id, curAlign, newAlign));
                                        skippedCount++;
                                        continue;
                                    }
                                }

                                ObjectId newId = ObjectId.Null;
                                string insErr = null;
                                Log("FLIP_INSERT id=" + id + " template=" + template + " lineGroup=" + lineGroupId);

                                object freshSpecPart = null;
                                bool inserted = false;
                                try
                                {
                                    if (specRepo != null)
                                    {
                                        freshSpecPart = BuildFreshElbowSpecPart(specRepo, partProps, template);
                                    }
                                    if (freshSpecPart != null)
                                    {
                                        inserted = CableTrayPlantApi.TryInsertInlineAsset(db, freshSpecPart, newPos, newX, newZ, lineGroupId, out newId, out insErr);
                                        if (!inserted) Log("FLIP_INSERT_SPEC_FAIL id=" + id + " err=" + insErr + "，回退原弯通属性");
                                    }
                                    else
                                    {
                                        Log("FLIP_SPECPART_NOT_FOUND id=" + id + " template=" + template);
                                    }
                                }
                                catch (Exception specEx)
                                {
                                    Log("FLIP_SPECPART_EX id=" + id + " err=" + CableTrayPlantApi.UnwrapError(specEx));
                                }
                                finally
                                {
                                    CableTrayPlantApi.SafeDispose(freshSpecPart);
                                }
                                if (!inserted && !CableTrayPlantApi.TryInsertInlineAsset(db, partProps, newPos, newX, newZ, lineGroupId, out newId, out insErr))
                                {
                                    throw new InvalidOperationException("插入翻转后的弯通失败: " + insErr);
                                }

                                var newPorts = CableTrayPlantApi.GetStaticPorts(db, newId);
                                if (newPorts.Count != 2 || !CableTrayPlantApi.PortsMatchEndpoints(newPorts, p1, p2, 0.5))
                                {
                                    string rbErr;
                                    CableTrayPlantApi.TryErasePlantPart(db, newId, out rbErr);
                                    throw new InvalidOperationException("翻转后新弯通端口与原端口不重合（容差 0.5mm），已回滚并保留原弯通");
                                }

                                string eraseErr;
                                if (!ParametricLineConvertApi.TryErasePlantPart(db, id, false, out eraseErr))
                                {
                                    string rbErr;
                                    bool rolledBack = CableTrayPlantApi.TryErasePlantPart(db, newId, out rbErr);
                                    Log("FLIP_ERASE_FAIL id=" + id + " err=" + eraseErr + " rollback=" + rolledBack +
                                        (string.IsNullOrEmpty(rbErr) ? "" : " rbErr=" + rbErr));
                                    throw new InvalidOperationException("删除原弯通失败（" + eraseErr + "），已回滚新弯通并保留原弯通");
                                }

                                int reconnected = 0;
                                for (int ni = 0; ni < neighbors.Count; ni++)
                                {
                                    var nb = neighbors[ni];
                                    nb.ConnectorId = ObjectId.Null;
                                    string connErr;
                                    if (ParametricLineConvertApi.TryConnectPorts(db, newId, nb, lineGroupId, out connErr))
                                    {
                                        reconnected++;
                                        RefreshEntityGraphics(db, nb.NeighborId);
                                    }
                                    else
                                    {
                                        Log("FLIP_RECONNECT_WARN new=" + newId + " nb=" + nb.NeighborId + " port=" + nb.NeighborPortName + " err=" + connErr);
                                        ed.WriteMessage("\n[PYTRAYFLIP] 弯通已翻转，但端口重连未完成 (" + nb.NeighborPortName + "): " + connErr);
                                    }
                                }

                                RefreshEntityGraphics(db, newId);
                                flippedCount++;
                                Log("FLIP_OK old=" + id + " -> new=" + newId + " template=" + template + " reconnected=" + reconnected + "/" + neighbors.Count);
                            }
                            catch (Exception ex)
                            {
                                failedCount++;
                                var msg = CableTrayPlantApi.UnwrapError(ex);
                                Log("FLIP_FAIL id=" + id + " err=" + msg);
                                ed.WriteMessage("\n[PYTRAYFLIP] 翻转弯通 " + id + " 失败，已保留原弯通 (" + msg + ")");
                            }
                            finally
                            {
                                CableTrayPlantApi.SafeDispose(partProps);
                            }
                        }
                    }

                    totalFlipped += flippedCount;
                    totalSkipped += skippedCount;
                    totalFailed += failedCount;

                    if (flippedCount > 0)
                    {
                        try { AcadApp.UpdateScreen(); } catch { }
                    }
                    ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                        "\n[PYTRAYFLIP] 本批已翻转/矫正 {0} 个弯通，跳过 {1} 个，失败 {2} 个。继续选择下一批或按 ESC 退出。",
                        flippedCount, skippedCount, failedCount));
                }
            }
            finally
            {
                CableTrayPlantApi.SafeDispose(specRepo);
            }
            if (totalFlipped > 0)
            {
                try { AcadApp.UpdateScreen(); } catch { }
                try { doc.SendStringToExecute("_.REGEN ", true, false, false); } catch { }
            }

            Log("PYTRAYFLIP DONE flipped=" + totalFlipped + " skipped=" + totalSkipped + " failed=" + totalFailed);
            ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                "\n[PYTRAYFLIP] 累计翻转/矫正 {0} 个桥架弯通，跳过 {1} 个，失败 {2} 个。",
                totalFlipped, totalSkipped, totalFailed));
        }

        /// <summary>
        /// 结合弯通两端口及前后相邻桥架直段的摆放姿态推导期望的局部 ZAxis（槽口朝向）：
        /// 优先读取前后已转换桥架直段（PipeInlineAsset）的 ZAxis 均值；若无相邻桥架直段且为水平弯通，默认期望朝上 (+Z)。
        /// </summary>
        private static Vector3d ResolveExpectedElbowZAxis(
            Database db,
            List<CableTrayPlantApi.PortInfo> elbowPorts,
            List<ParametricLineConvertApi.NeighborLink> neighbors)
        {
            if (db != null && neighbors != null && neighbors.Count > 0)
            {
                Vector3d sumZ = new Vector3d(0, 0, 0);
                int count = 0;
                try
                {
                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        foreach (var nb in neighbors)
                        {
                            if (nb == null || nb.NeighborId.IsNull || nb.NeighborId.IsErased) continue;
                            var ent = tr.GetObject(nb.NeighborId, OpenMode.ForRead, false) as Entity;
                            if (ent == null || ent.IsErased) continue;
                            var typeName = ent.GetType().FullName ?? string.Empty;
                            if (typeName.IndexOf("PipeInlineAsset", StringComparison.OrdinalIgnoreCase) < 0) continue;
                            CableTrayPlantApi.PlacementInfo nbPlace;
                            string err;
                            if (CableTrayPlantApi.TryReadPlacement(ent, out nbPlace, out err) && nbPlace != null && nbPlace.ZAxis.Length > 0.5)
                            {
                                sumZ += nbPlace.ZAxis.GetNormal();
                                count++;
                            }
                        }
                        tr.Commit();
                    }
                }
                catch { }
                if (count > 0 && sumZ.Length > 0.5)
                {
                    return sumZ.GetNormal();
                }
            }
            return Vector3d.ZAxis;
        }

        /// <summary>
        /// 为竖直桥架直段（±Z）从相邻弯通的水平端口方向推导局部 ZAxis（U型槽口法向），
        /// 保证立管槽口与上下立面弯通（CT_ELBOW_V_UP / CT_ELBOW_V_DOWN）100% 对齐不扭转。
        /// 优先取较低端（底弯）的水平外法向；若无相邻水平端口则回退 XAxis。
        /// </summary>
        private static Vector3d ResolveVerticalTrayZAxis(Database db, List<ParametricLineConvertApi.NeighborLink> neighbors)
        {
            if (db == null || neighbors == null || neighbors.Count == 0) return Vector3d.XAxis;
            Vector3d bestDir = Vector3d.XAxis;
            double bestZ = double.MaxValue;
            bool found = false;
            foreach (var nb in neighbors)
            {
                if (nb == null || nb.NeighborId.IsNull || nb.NeighborId.IsErased) continue;
                var nbPorts = ParametricLineConvertApi.GetStaticPorts(db, nb.NeighborId);
                foreach (var p in nbPorts)
                {
                    if (Math.Abs(p.Direction.Z) < 0.1)
                    {
                        var horiz = new Vector3d(p.Direction.X, p.Direction.Y, 0.0);
                        if (horiz.Length > 0.5 && p.Position.Z < bestZ)
                        {
                            bestZ = p.Position.Z;
                            bestDir = horiz.GetNormal();
                            found = true;
                        }
                    }
                }
            }
            return found ? bestDir : Vector3d.XAxis;
        }

        /// <summary>
        /// 在主线程同步标记新实体图形脏状态并刷入 AutoCAD 3D 视口缓存，避免删掉同位置旧零件后
        /// 新直段/新弯通暂时不可见、必须手动执行 REGEN 才显示的问题。
        /// </summary>
        private static void RefreshEntityGraphics(Database db, ObjectId id)
        {
            if (db == null || id.IsNull || id.IsErased) return;
            try
            {
                var doc = AcadApp.DocumentManager.MdiActiveDocument;
                var appTm = doc != null && doc.Database == db ? doc.TransactionManager : null;
                using (var drawTr = db.TransactionManager.StartTransaction())
                {
                    var newEnt = drawTr.GetObject(id, OpenMode.ForWrite, false) as Entity;
                    if (newEnt != null && !newEnt.IsErased)
                    {
                        newEnt.RecordGraphicsModified(true);
                        newEnt.Draw();
                    }
                    if (appTm != null) appTm.QueueForGraphicsFlush();
                    drawTr.Commit();
                }
                if (appTm != null) appTm.FlushGraphics();
            }
            catch { }
        }

        private static string NormalizeTemplateName(string liveTemplate)
        {
            if (string.IsNullOrEmpty(liveTemplate)) return string.Empty;
            var tpl = liveTemplate.Trim();
            if (tpl.StartsWith("Plant3DCatalogItem_", StringComparison.OrdinalIgnoreCase))
                tpl = tpl.Substring("Plant3DCatalogItem_".Length);
            return System.Text.RegularExpressions.Regex.Replace(tpl, "_[0-9a-fA-F]{16}$", string.Empty);
        }

        private static bool TryParseParamDouble(string definition, string key, out double value)
        {
            value = 0;
            if (string.IsNullOrEmpty(definition) || string.IsNullOrEmpty(key)) return false;
            foreach (var token in definition.Split(',', ';'))
            {
                var eq = token.IndexOf('=');
                if (eq <= 0) continue;
                if (string.Equals(token.Substring(0, eq).Trim(), key, StringComparison.OrdinalIgnoreCase))
                {
                    return double.TryParse(token.Substring(eq + 1).Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out value);
                }
            }
            return false;
        }

        /// <summary>
        /// 分析单个 90° 桥架弯通是否需要智能矫正，返回替换计划；已朝上合规的弯通返回 null。
        /// </summary>
        private static ElbowPlanRecord BuildElbowOrientPlan(Database db, ObjectId id)
        {
            if (db == null || id.IsNull || id.IsErased) return null;
            try
            {
                List<CableTrayPlantApi.PortInfo> ports = null;
                CableTrayPlantApi.PlacementInfo placement = null;
                string liveTpl = string.Empty;
                double nd = 0;
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(id, OpenMode.ForRead, false) as Entity;
                    if (ent != null && !ent.IsErased && ent.Visible)
                    {
                        ports = CableTrayPlantApi.GetStaticPorts(ent);
                        if (ports.Count == 2)
                        {
                            liveTpl = CableTrayPlantApi.GetPartTemplate(db, ent);
                            string placeErr;
                            CableTrayPlantApi.TryReadPlacement(ent, out placement, out placeErr);
                            object psp = null;
                            try
                            {
                                psp = CableTrayPlantApi.GetPartProps(ent);
                                if (psp != null)
                                {
                                    var ndProp = psp.GetType().GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance);
                                    if (ndProp != null) nd = ReadDiameter(ndProp.GetValue(psp, null));
                                }
                            }
                            finally
                            {
                                CableTrayPlantApi.SafeDispose(psp);
                            }
                        }
                    }
                    tr.Commit();
                }

                if (ports == null || ports.Count != 2 || placement == null) return null;
                var p1 = ports[0].Position;
                var p2 = ports[1].Position;
                var d1 = ports[0].Direction.GetNormal();
                var d2 = ports[1].Direction.GetNormal();
                if (Math.Abs(d1.DotProduct(d2)) > 0.15) return null;

                double arm1 = (p1 - p2).DotProduct(d1);
                double arm2 = (p2 - p1).DotProduct(d2);
                if (arm1 < 10.0 || Math.Abs(arm1 - arm2) > 1.0) return null;
                var vertex = p1 - d1 * arm1;
                if (vertex.DistanceTo(p2 - d2 * arm2) > 1.0) return null;

                var normTpl = NormalizeTemplateName(liveTpl);
                bool d1Horiz = Math.Abs(d1.Z) < 0.1;
                bool d2Horiz = Math.Abs(d2.Z) < 0.1;
                bool d1Vert = Math.Abs(d1.Z) > 0.9;
                bool d2Vert = Math.Abs(d2.Z) > 0.9;

                string targetTpl;
                Point3d newPos;
                Vector3d newX;
                Vector3d newZ;
                bool isVerticalElbow = false;

                if (d1Horiz && d2Horiz)
                {
                    if ((string.Equals(normTpl, "CT_ELBOW_H90", StringComparison.OrdinalIgnoreCase) ||
                         string.Equals(normTpl, "CT_ELBOW_H90_R", StringComparison.OrdinalIgnoreCase)) &&
                        placement.ZAxis.Z > 0.9)
                    {
                        return null;
                    }
                    targetTpl = "CT_ELBOW_H90";
                    var cross = d1.CrossProduct(d2);
                    var xDir = cross.Z >= 0 ? d1 : d2;
                    newX = new Vector3d(xDir.X, xDir.Y, 0.0).GetNormal();
                    newZ = Vector3d.ZAxis;
                    newPos = vertex;
                }
                else if ((d1Horiz && d2Vert) || (d2Horiz && d1Vert))
                {
                    var dh = d1Horiz ? new Vector3d(d1.X, d1.Y, 0.0).GetNormal() : new Vector3d(d2.X, d2.Y, 0.0).GetNormal();
                    var dv = d1Vert ? d1 : d2;
                    targetTpl = dv.Z > 0 ? "CT_ELBOW_V_UP" : "CT_ELBOW_V_DOWN";
                    newX = -dh;
                    newZ = Vector3d.ZAxis;
                    newPos = vertex + dh * arm1;
                    isVerticalElbow = true;

                    if (string.Equals(normTpl, targetTpl, StringComparison.OrdinalIgnoreCase) &&
                        placement.ZAxis.Z > 0.9 &&
                        placement.XAxis.DotProduct(newX) > 0.9)
                    {
                        return null;
                    }
                }
                else
                {
                    return null;
                }

                List<ParametricLineConvertApi.PortInfo> unusedSelfPorts;
                string nbErr;
                var neighbors = ParametricLineConvertApi.GetConnectedNeighbors(db, id, out unusedSelfPorts, out nbErr);
                var lineGroupId = CableTrayPlantApi.GetLineGroupId(id);

                return new ElbowPlanRecord
                {
                    OldId = id,
                    NewId = ObjectId.Null,
                    OldTemplate = normTpl,
                    TargetTemplate = targetTpl,
                    P1 = p1,
                    P2 = p2,
                    NewPos = newPos,
                    NewX = newX,
                    NewZ = newZ,
                    Arm = arm1,
                    NominalDiameter = nd,
                    IsVertical = isVerticalElbow,
                    LineGroupId = lineGroupId,
                    Neighbors = neighbors
                };
            }
            catch
            {
                return null;
            }
        }

        /// <summary>
        /// 按物理邻接图对直段与弯通做连续链 BFS 排序（优先从开口端头度 <= 1 的节点出发），
        /// 保证批量插入、删除与建连按桥架实际走向顺序推进。
        /// </summary>
        private static void OrderSnapshotsByTopologyChain(List<ConvertedPipeRecord> pipes, List<ElbowPlanRecord> elbows)
        {
            if (pipes == null) return;
            var adj = new Dictionary<ObjectId, List<ObjectId>>();
            Action<ObjectId, ObjectId> addEdge = (u, v) =>
            {
                if (u.IsNull || v.IsNull || u == v) return;
                List<ObjectId> list;
                if (!adj.TryGetValue(u, out list)) { list = new List<ObjectId>(); adj[u] = list; }
                if (!list.Contains(v)) list.Add(v);
                if (!adj.TryGetValue(v, out list)) { list = new List<ObjectId>(); adj[v] = list; }
                if (!list.Contains(u)) list.Add(u);
            };

            var allNodes = new List<ObjectId>();
            var nodeSet = new HashSet<ObjectId>();
            foreach (var p in pipes)
            {
                if (nodeSet.Add(p.Segment.Id)) allNodes.Add(p.Segment.Id);
                if (p.Neighbors != null)
                {
                    foreach (var nb in p.Neighbors) addEdge(p.Segment.Id, nb.NeighborId);
                }
            }
            if (elbows != null)
            {
                foreach (var e in elbows)
                {
                    if (nodeSet.Add(e.OldId)) allNodes.Add(e.OldId);
                    if (e.Neighbors != null)
                    {
                        foreach (var nb in e.Neighbors) addEdge(e.OldId, nb.NeighborId);
                    }
                }
            }

            var orderIndex = new Dictionary<ObjectId, int>();
            var visited = new HashSet<ObjectId>();
            int seq = 0;

            // 先从端头（邻居数 <= 1）开始遍历整条连续链路，再处理闭合环路
            var startNodes = new List<ObjectId>();
            foreach (var n in allNodes)
            {
                List<ObjectId> nbs;
                int deg = adj.TryGetValue(n, out nbs) ? nbs.Count : 0;
                if (deg <= 1) startNodes.Add(n);
            }
            foreach (var n in allNodes)
            {
                if (!startNodes.Contains(n)) startNodes.Add(n);
            }

            var queue = new Queue<ObjectId>();
            foreach (var start in startNodes)
            {
                if (!visited.Add(start)) continue;
                queue.Enqueue(start);
                while (queue.Count > 0)
                {
                    var cur = queue.Dequeue();
                    orderIndex[cur] = seq++;
                    List<ObjectId> nbs;
                    if (!adj.TryGetValue(cur, out nbs)) continue;
                    foreach (var next in nbs)
                    {
                        if (visited.Add(next)) queue.Enqueue(next);
                    }
                }
            }

            pipes.Sort((a, b) =>
            {
                int ia = orderIndex.ContainsKey(a.Segment.Id) ? orderIndex[a.Segment.Id] : int.MaxValue;
                int ib = orderIndex.ContainsKey(b.Segment.Id) ? orderIndex[b.Segment.Id] : int.MaxValue;
                return ia.CompareTo(ib);
            });
            if (elbows != null)
            {
                elbows.Sort((a, b) =>
                {
                    int ia = orderIndex.ContainsKey(a.OldId) ? orderIndex[a.OldId] : int.MaxValue;
                    int ib = orderIndex.ContainsKey(b.OldId) ? orderIndex[b.OldId] : int.MaxValue;
                    return ia.CompareTo(ib);
                });
            }
        }

        /// <summary>
        /// 智能矫正选中的 90° 桥架弯通（保留供独立调用）。
        /// </summary>
        private static int SmartOrientElbows(Database db, Editor ed, object repo, List<ObjectId> elbowIds, ref int failedCount)
        {
            if (repo == null || elbowIds == null || elbowIds.Count == 0) return 0;
            var elbowParts = PlantSpecTest.SelectParts(repo, "Elbow", 500);
            if (elbowParts == null || elbowParts.Count == 0) return 0;

            int fixedCount = 0;
            foreach (var id in elbowIds)
            {
                if (id.IsNull || id.IsErased) continue;
                try
                {
                    List<CableTrayPlantApi.PortInfo> ports = null;
                    CableTrayPlantApi.PlacementInfo placement = null;
                    string liveTpl = string.Empty;
                    double nd = 0;
                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        var ent = tr.GetObject(id, OpenMode.ForRead, false) as Entity;
                        if (ent != null && !ent.IsErased && ent.Visible)
                        {
                            ports = CableTrayPlantApi.GetStaticPorts(ent);
                            if (ports.Count == 2)
                            {
                                liveTpl = CableTrayPlantApi.GetPartTemplate(db, ent);
                                string placeErr;
                                CableTrayPlantApi.TryReadPlacement(ent, out placement, out placeErr);
                                object psp = null;
                                try
                                {
                                    psp = CableTrayPlantApi.GetPartProps(ent);
                                    if (psp != null)
                                    {
                                        var ndProp = psp.GetType().GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance);
                                        if (ndProp != null) nd = ReadDiameter(ndProp.GetValue(psp, null));
                                    }
                                }
                                finally
                                {
                                    CableTrayPlantApi.SafeDispose(psp);
                                }
                            }
                        }
                        tr.Commit();
                    }

                    if (ports == null || ports.Count != 2 || placement == null) continue;
                    var p1 = ports[0].Position;
                    var p2 = ports[1].Position;
                    var d1 = ports[0].Direction.GetNormal();
                    var d2 = ports[1].Direction.GetNormal();
                    if (Math.Abs(d1.DotProduct(d2)) > 0.15) continue; // 仅处理 90° 弯通

                    double arm1 = (p1 - p2).DotProduct(d1);
                    double arm2 = (p2 - p1).DotProduct(d2);
                    if (arm1 < 10.0 || Math.Abs(arm1 - arm2) > 1.0) continue;
                    var vertex = p1 - d1 * arm1;
                    if (vertex.DistanceTo(p2 - d2 * arm2) > 1.0) continue;

                    var normTpl = NormalizeTemplateName(liveTpl);
                    bool d1Horiz = Math.Abs(d1.Z) < 0.1;
                    bool d2Horiz = Math.Abs(d2.Z) < 0.1;
                    bool d1Vert = Math.Abs(d1.Z) > 0.9;
                    bool d2Vert = Math.Abs(d2.Z) > 0.9;

                    string targetTpl = null;
                    Point3d newPos = Point3d.Origin;
                    Vector3d newX = Vector3d.XAxis;
                    Vector3d newZ = Vector3d.ZAxis;
                    bool isVerticalElbow = false;

                    if (d1Horiz && d2Horiz)
                    {
                        // 水平 90° 弯通：已朝上则跳过
                        if ((string.Equals(normTpl, "CT_ELBOW_H90", StringComparison.OrdinalIgnoreCase) ||
                             string.Equals(normTpl, "CT_ELBOW_H90_R", StringComparison.OrdinalIgnoreCase)) &&
                            placement.ZAxis.Z > 0.9)
                        {
                            continue;
                        }
                        targetTpl = "CT_ELBOW_H90";
                        var cross = d1.CrossProduct(d2);
                        var xDir = cross.Z >= 0 ? d1 : d2;
                        newX = new Vector3d(xDir.X, xDir.Y, 0.0).GetNormal();
                        newZ = Vector3d.ZAxis;
                        newPos = vertex;
                    }
                    else if ((d1Horiz && d2Vert) || (d2Horiz && d1Vert))
                    {
                        // 立面 90° 弯通：底弯选 CT_ELBOW_V_UP，顶弯选 CT_ELBOW_V_DOWN
                        var dh = d1Horiz ? new Vector3d(d1.X, d1.Y, 0.0).GetNormal() : new Vector3d(d2.X, d2.Y, 0.0).GetNormal();
                        var dv = d1Vert ? d1 : d2;
                        targetTpl = dv.Z > 0 ? "CT_ELBOW_V_UP" : "CT_ELBOW_V_DOWN";
                        newX = -dh;
                        newZ = Vector3d.ZAxis;
                        newPos = vertex + dh * arm1;
                        isVerticalElbow = true;

                        if (string.Equals(normTpl, targetTpl, StringComparison.OrdinalIgnoreCase) &&
                            placement.ZAxis.Z > 0.9 &&
                            placement.XAxis.DotProduct(newX) > 0.9)
                        {
                            continue;
                        }
                    }
                    else
                    {
                        continue;
                    }

                    var matched = elbowParts.FirstOrDefault(p =>
                        string.Equals(GetStringProp(p, "ContentGeometryTemplate"), targetTpl, StringComparison.OrdinalIgnoreCase) &&
                        (!(nd > 0) || Math.Abs(GetNominalDiameter(p) - nd) < 0.01));
                    if (matched == null)
                    {
                        Log("ELBOW_SMART_NOMATCH id=" + id + " target=" + targetTpl + " nd=" + nd.ToString("0.###", CultureInfo.InvariantCulture));
                        continue;
                    }

                    List<ParametricLineConvertApi.PortInfo> unusedSelfPorts;
                    string nbErr;
                    var neighbors = ParametricLineConvertApi.GetConnectedNeighbors(db, id, out unusedSelfPorts, out nbErr);
                    var lineGroupId = CableTrayPlantApi.GetLineGroupId(id);

                    ObjectId newId = ObjectId.Null;
                    object freshSpecPart = null;
                    try
                    {
                        freshSpecPart = PlantSpecTest.MakeSpecPart(matched);
                        var rawDef = ParametricLineConvertApi.GetPartDefinition(freshSpecPart);
                        if (string.IsNullOrEmpty(rawDef)) rawDef = GetStringProp(matched, "ContentGeometryParamDefinition");

                        if (isVerticalElbow)
                        {
                            double hVal;
                            if (TryParseParamDouble(rawDef, "H", out hVal) && hVal > 0)
                            {
                                double targetL = arm1 + hVal * 0.5;
                                string defErr;
                                ParametricLineConvertApi.SetPartDefinition(freshSpecPart, ParametricLineConvertApi.WithLength(rawDef, targetL), out defErr);
                            }
                        }
                        else
                        {
                            double bVal, lVal;
                            if (TryParseParamDouble(rawDef, "B", out bVal) && bVal > 0 &&
                                (!TryParseParamDouble(rawDef, "L", out lVal) || Math.Abs((lVal - bVal * 0.5) - arm1) > 0.5))
                            {
                                double targetL = arm1 + bVal * 0.5;
                                string defErr;
                                ParametricLineConvertApi.SetPartDefinition(freshSpecPart, ParametricLineConvertApi.WithLength(rawDef, targetL), out defErr);
                            }
                        }

                        string insErr;
                        if (!CableTrayPlantApi.TryInsertInlineAsset(db, freshSpecPart, newPos, newX, newZ, lineGroupId, out newId, out insErr))
                        {
                            throw new InvalidOperationException("插入矫正弯通失败: " + insErr);
                        }
                    }
                    finally
                    {
                        CableTrayPlantApi.SafeDispose(freshSpecPart);
                    }

                    var newPorts = CableTrayPlantApi.GetStaticPorts(db, newId);
                    if (newPorts.Count != 2 || !CableTrayPlantApi.PortsMatchEndpoints(newPorts, p1, p2, 0.5))
                    {
                        string rbErr;
                        CableTrayPlantApi.TryErasePlantPart(db, newId, out rbErr);
                        throw new InvalidOperationException("矫正弯通(" + targetTpl + ")端口与原端口不重合（容差 0.5mm），已回滚保留原弯通");
                    }

                    string eraseErr;
                    if (!ParametricLineConvertApi.TryErasePlantPart(db, id, false, out eraseErr))
                    {
                        string rbErr;
                        CableTrayPlantApi.TryErasePlantPart(db, newId, out rbErr);
                        throw new InvalidOperationException("删除旧弯通失败（" + eraseErr + "），已回滚");
                    }

                    int reconnected = 0;
                    for (int ni = 0; ni < neighbors.Count; ni++)
                    {
                        var nb = neighbors[ni];
                        nb.ConnectorId = ObjectId.Null;
                        string connErr;
                        if (ParametricLineConvertApi.TryConnectPorts(db, newId, nb, lineGroupId, out connErr))
                        {
                            reconnected++;
                            RefreshEntityGraphics(db, nb.NeighborId);
                        }
                        else
                        {
                            ed.WriteMessage("\n[PYTRAYCONV] 弯通已矫正为 " + targetTpl + "，但端口重连未完成 (" + nb.NeighborPortName + "): " + connErr);
                        }
                    }

                    // 标记新弯通图形已更新并同步刷入 3D 视口缓存，避免删掉同位置旧弯通后弯通暂时不可见
                    RefreshEntityGraphics(db, newId);

                    fixedCount++;
                    Log("ELBOW_SMART_OK old=" + id + "(" + normTpl + ") -> new=" + newId + "(" + targetTpl + ") reconnected=" + reconnected + "/" + neighbors.Count);
                }
                catch (Exception ex)
                {
                    failedCount++;
                    var msg = CableTrayPlantApi.UnwrapError(ex);
                    Log("ELBOW_SMART_FAIL id=" + id + " err=" + msg);
                    ed.WriteMessage("\n[PYTRAYCONV] 矫正弯通 " + id + " 失败，已保留原弯通 (" + msg + ")");
                }
            }
            return fixedCount;
        }

        /// <summary>
        /// 依据图面既有弯通的实例名（Plant3DCatalogItem_&lt;模板&gt;_&lt;16位hash&gt;）还原等级库几何模板名，
        /// 并按公称直径从等级库 Elbow 中取出对应零件，转成可直接插入的 SpecPart。
        /// </summary>
        private static object BuildFreshElbowSpecPart(object repo, object livePartProps, string liveTemplate)
        {
            if (repo == null || string.IsNullOrEmpty(liveTemplate)) return null;
            var tpl = liveTemplate.Trim();
            if (tpl.StartsWith("Plant3DCatalogItem_", StringComparison.OrdinalIgnoreCase))
                tpl = tpl.Substring("Plant3DCatalogItem_".Length);
            tpl = System.Text.RegularExpressions.Regex.Replace(tpl, "_[0-9a-fA-F]{16}$", string.Empty);

            double nd = 0;
            if (livePartProps != null)
            {
                // AutoCAD 2026 (.NET 8) 下不可调用 PartSizeProperties.PropValue()（触发原生 AcPpValue 拷贝构造闪退），
                // 改用强类型 CLR 属性 NominalDiameter 读取公称直径。
                var ndProp = livePartProps.GetType().GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance);
                if (ndProp != null) nd = ReadDiameter(ndProp.GetValue(livePartProps, null));
            }
            var parts = PlantSpecTest.SelectParts(repo, "Elbow", 500);
            if (parts == null) return null;
            var matched = parts.FirstOrDefault(p =>
                string.Equals(GetStringProp(p, "ContentGeometryTemplate"), tpl, StringComparison.OrdinalIgnoreCase) &&
                (!(nd > 0) || Math.Abs(GetNominalDiameter(p) - nd) < 0.01));
            Log("FLIP_SPEC_MATCH tpl=" + tpl + " nd=" + nd.ToString("0.###", CultureInfo.InvariantCulture) + " found=" + (matched != null));
            return matched == null ? null : PlantSpecTest.MakeSpecPart(matched);
        }

        private static List<ObjectId> CollectSelectedIdsForLoop(
            Editor ed,
            Database db,
            bool selectAllInModel,
            bool allowImplied,
            string promptMessage,
            out bool cancelled)
        {
            bool unusedKw;
            return CollectSelectedIdsForLoop(ed, db, selectAllInModel, allowImplied, promptMessage, out cancelled, null, null, null, out unusedKw);
        }

        private static List<ObjectId> CollectSelectedIdsForLoop(
            Editor ed,
            Database db,
            bool selectAllInModel,
            bool allowImplied,
            string promptMessage,
            out bool cancelled,
            string kwGlobal,
            string kwLocal,
            string kwDisplay,
            out bool keywordTriggered)
        {
            cancelled = false;
            keywordTriggered = false;
            var selectedIds = new List<ObjectId>();
            if (selectAllInModel)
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
                return selectedIds;
            }

            if (allowImplied)
            {
                PromptSelectionResult implied = ed.SelectImplied();
                if (implied.Status == PromptStatus.OK && implied.Value != null && implied.Value.Count > 0)
                {
                    foreach (SelectedObject so in implied.Value)
                    {
                        if (so != null && !so.ObjectId.IsNull && !so.ObjectId.IsErased)
                            selectedIds.Add(so.ObjectId);
                    }
                    // 清空预选集，避免下一轮循环重复选中同一批对象
                    try { ed.SetImpliedSelection(Array.Empty<ObjectId>()); } catch { }
                    return selectedIds;
                }
            }

            var selOpts = new PromptSelectionOptions
            {
                MessageForAdding = promptMessage
            };
            bool kwHit = false;
            if (!string.IsNullOrEmpty(kwGlobal) && !string.IsNullOrEmpty(kwLocal))
            {
                selOpts.Keywords.Add(kwGlobal, kwLocal, kwDisplay ?? kwLocal);
                selOpts.KeywordInput += (s, e) =>
                {
                    if (string.Equals(e.Input, kwGlobal, StringComparison.OrdinalIgnoreCase) ||
                        string.Equals(e.Input, kwLocal, StringComparison.OrdinalIgnoreCase))
                    {
                        kwHit = true;
                    }
                };
            }

            PromptSelectionResult selRes = ed.GetSelection(selOpts);
            if (kwHit)
            {
                keywordTriggered = true;
                return selectedIds;
            }
            if (selRes.Status == PromptStatus.Cancel)
            {
                cancelled = true;
                return selectedIds;
            }
            if (selRes.Status == PromptStatus.OK && selRes.Value != null)
            {
                foreach (SelectedObject so in selRes.Value)
                {
                    if (so != null && !so.ObjectId.IsNull && !so.ObjectId.IsErased)
                        selectedIds.Add(so.ObjectId);
                }
            }
            return selectedIds;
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

        private static void BeginLogBuffer()
        {
            _logBuf.Clear();
            _bufferingLogs = true;
        }

        private static void FlushLogBuffer()
        {
            _bufferingLogs = false;
            if (_logBuf.Count == 0) return;
            try
            {
                var path = Path.Combine(Path.GetTempPath(), "p3dpypad_pytrayconv.log");
                File.AppendAllText(path, string.Join(Environment.NewLine, _logBuf.ToArray()) + Environment.NewLine);
            }
            catch { }
            finally
            {
                _logBuf.Clear();
            }
        }

        private static void Log(string message)
        {
            var line = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " " + message;
            if (_bufferingLogs)
            {
                _logBuf.Add(line);
                return;
            }
            try
            {
                var path = Path.Combine(Path.GetTempPath(), "p3dpypad_pytrayconv.log");
                File.AppendAllText(path, line + Environment.NewLine);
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

        /// <summary>
        /// 原生替换后，在模型空间按两端口位置（容差 1.0mm）定位新生成的直段实体。
        /// </summary>
        private static ObjectId FindSubstitutedSleeve(Database db, Point3d start, Point3d end)
        {
            try
            {
                var ids = PlantSpecTest.GetModelSpaceIds(db);
                for (int i = ids.Length - 1; i >= 0; i--)
                {
                    var id = ids[i];
                    if (id.IsNull || id.IsErased) continue;
                    try
                    {
                        var ports = ParametricLineConvertApi.GetStaticPorts(db, id);
                        if (ports != null && ports.Count == 2 &&
                            ParametricLineConvertApi.PortsMatchEndpoints(ports, start, end, 1.0))
                        {
                            return id;
                        }
                    }
                    catch { }
                }
            }
            catch { }
            return ObjectId.Null;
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
                if (v is double) return (double)v;
                if (v is float) return (float)v;
                if (v is int) return (int)v;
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
                double val;
                if (pair.Length == 2 && double.TryParse(pair[1], NumberStyles.Float, CultureInfo.InvariantCulture, out val))
                    dims[pair[0].Trim()] = val;
            }
            double width;
            double height;
            double wall;
            if (!dims.TryGetValue("B", out width) || !dims.TryGetValue("H", out height) ||
                !dims.TryGetValue("F", out wall) || wall <= 0 || width <= 2 * wall || height <= wall)
                throw new InvalidOperationException("CT_STRAIGHT 缺少有效 B/H/F 尺寸，保留原管。");
            using (var tr = db.TransactionManager.StartTransaction())
            {
                var pipe = (Entity)tr.GetObject(id, OpenMode.ForWrite);
                Point3d start;
                Point3d end;
                double unusedNd;
                if (!TryExtractSegment(pipe, out start, out end, out unusedNd))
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
                    double cover;
                    var closed = dims.TryGetValue("T", out cover) && cover == 1;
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
                    Log("SOLID pipe=" + pipe.Handle + " tray=" + tray.Handle + " L=" + length + " B=" + width + " H=" + height + " F=" + wall);
                }
                tr.Commit();
            }
        }

        private static double ReadDiameter(object value)
        {
            if (value == null) return 0;
            var t = value.GetType();
            var raw = t.GetProperty("Value")?.GetValue(value, null) ?? value;
            double n;
            if (!double.TryParse(Convert.ToString(raw, CultureInfo.InvariantCulture),
                NumberStyles.Float, CultureInfo.InvariantCulture, out n)) return 0;
            var unit = Convert.ToString(t.GetProperty("Units")?.GetValue(value, null), CultureInfo.InvariantCulture) ?? string.Empty;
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
                    var pspProp = t.GetProperty("PartSizeProperties", BindingFlags.Public | BindingFlags.Instance);
                    var psp = pspProp == null ? null : pspProp.GetValue(ent, null);
                    if (psp != null)
                    {
                        try
                        {
                            var ni = psp.GetType().GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance);
                            var nv = ni == null ? null : ni.GetValue(psp, null);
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
                            CableTrayPlantApi.SafeDispose(psp);
                        }
                    }
                }
                if (nd <= 0)
                {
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
                            try
                            {
                                foreach (var port in ports)
                                {
                                    try
                                    {
                                        if (nd <= 0)
                                        {
                                            nd = ReadDiameter(port?.GetType().GetProperty("NominalDiameter")?.GetValue(port, null));
                                        }
                                    }
                                    finally
                                    {
                                        CableTrayPlantApi.SafeDispose(port);
                                    }
                                }
                            }
                            finally
                            {
                                CableTrayPlantApi.SafeDispose(ports);
                            }
                            if (nd > 0) break;
                        }
                        if (nd > 0) break;
                    }
                }
            }
            catch (Exception ex) { Log("ND ex=" + CableTrayPlantApi.UnwrapError(ex)); }

            var curve = ent as Curve;
            if (curve != null)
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
                    try
                    {
                        var pos1 = sp?.GetType().GetProperty("Position")?.GetValue(sp, null);
                        var pos2 = ep?.GetType().GetProperty("Position")?.GetValue(ep, null);
                        if (pos1 is Point3d && pos2 is Point3d)
                        {
                            p1 = (Point3d)pos1;
                            p2 = (Point3d)pos2;
                            return true;
                        }
                    }
                    finally
                    {
                        CableTrayPlantApi.SafeDispose(sp);
                        CableTrayPlantApi.SafeDispose(ep);
                    }
                }
            }
            catch { }

            return false;
        }
    }
}
