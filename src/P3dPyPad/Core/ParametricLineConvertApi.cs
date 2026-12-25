using System;
using System.Collections.Generic;
using System.Collections.Specialized;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.ProcessPower.DataLinks;
using Autodesk.ProcessPower.PartsRepository;
using Autodesk.ProcessPower.PlantInstance;
using Autodesk.ProcessPower.PnP3dDataLinks;
using Autodesk.ProcessPower.PnP3dObjects;
using Autodesk.ProcessPower.PnP3dPipeRouting;
using Autodesk.ProcessPower.PnP3dTagUtil;
using Autodesk.ProcessPower.ProjectManager;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;
using Port = Autodesk.ProcessPower.PnP3dObjects.Port;
using PortCollection = Autodesk.ProcessPower.PnP3dObjects.PortCollection;

namespace P3dPyPad
{
    /// <summary>
    /// Plant 3D 2019-2027 通用参数化管线/桥架转换与翻转强类型 SDK 封装。
    /// 直接引用 Plant 3D 托管程序集（Private=false，运行时绑定宿主进程），
    /// 全部原生 DisposableWrapper 均使用 using 在主线程确定性释放，杜绝 GC Finalizer 线程闪退。
    /// </summary>
    internal static class ParametricLineConvertApi
    {
        internal sealed class PortInfo
        {
            public string Name;
            public Point3d Position;
            public Vector3d Direction;
            public string EndType;
            public object RawPort;
        }

        internal sealed class NeighborLink
        {
            public string SelfPortName;
            public Point3d SelfPortPosition;
            public ObjectId NeighborId;
            public string NeighborPortName;
            public Point3d NeighborPortPosition;
            public Vector3d NeighborPortDirection;
            public ObjectId ConnectorId;
            public string ConnectorSelfPortName;
            public string ConnectorNeighborPortName;
        }

        internal sealed class PlacementInfo
        {
            public Point3d Position;
            public Vector3d XAxis;
            public Vector3d ZAxis;
        }

        private static bool _loggedDlmSource;

        public static bool EnsureLoaded(out string error)
        {
            error = null;
            try
            {
                // 触发核心 Plant 3D 程序集类型解析；若在纯 AutoCAD（非 Plant 3D）下运行将在此安全拦截
                if (typeof(PipeInlineAsset) == null || typeof(DataLinksManager) == null || typeof(DataLinksManager3d) == null)
                {
                    error = "缺少 Plant 3D 核心程序集";
                    return false;
                }
                return true;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        public static string UnwrapError(Exception ex)
        {
            if (ex == null) return string.Empty;
            var cur = ex;
            while (cur is TargetInvocationException && cur.InnerException != null)
            {
                cur = cur.InnerException;
            }
            return cur.GetType().Name + ": " + cur.Message;
        }

        public static void SafeDispose(object obj)
        {
            var d = obj as IDisposable;
            if (d != null)
            {
                try { d.Dispose(); } catch { }
            }
        }

        private static void DisposePorts(IEnumerable<PortInfo> ports)
        {
            if (ports == null) return;
            foreach (var p in ports)
            {
                if (p != null && p.RawPort != null)
                {
                    SafeDispose(p.RawPort);
                    p.RawPort = null;
                }
            }
        }

        internal static void Diag(string message)
        {
            try
            {
                var path = Path.Combine(Path.GetTempPath(), "p3dpypad_convert_api.log");
                File.AppendAllText(path, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " " + message + Environment.NewLine);
            }
            catch { }
        }

        /// <summary>
        /// 将几何参数串（如 L=2000,B=50,H=25,F=1.2,T=0）中的 L 参数改写为目标长度；
        /// 若原串不含 L 则追加。
        /// </summary>
        public static string WithLength(string definition, double length)
        {
            return WithParam(definition, "L", length.ToString("0.###", CultureInfo.InvariantCulture));
        }

        public static string WithParam(string definition, string paramName, string paramValue)
        {
            if (string.IsNullOrWhiteSpace(paramName))
            {
                return definition ?? string.Empty;
            }
            var updates = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            updates[paramName.Trim()] = paramValue ?? string.Empty;
            return WithParams(definition, updates);
        }

        public static string WithParams(string definition, IDictionary<string, string> updates)
        {
            if (updates == null || updates.Count == 0)
            {
                return definition ?? string.Empty;
            }

            var remaining = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (var kv in updates)
            {
                if (!string.IsNullOrWhiteSpace(kv.Key))
                {
                    remaining[kv.Key.Trim()] = kv.Value ?? string.Empty;
                }
            }

            var result = new List<string>();
            if (!string.IsNullOrWhiteSpace(definition))
            {
                var parts = definition.Split(new[] { ',', ';' });
                var replaced = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                for (int i = 0; i < parts.Length; i++)
                {
                    var token = parts[i].Trim();
                    if (token.Length == 0) continue;
                    var eq = token.IndexOf('=');
                    if (eq > 0)
                    {
                        var key = token.Substring(0, eq).Trim();
                        string newVal;
                        if (remaining.TryGetValue(key, out newVal))
                        {
                            if (replaced.Add(key))
                            {
                                result.Add(key + "=" + newVal);
                            }
                            continue;
                        }
                    }
                    result.Add(token);
                }
                foreach (var kv in remaining)
                {
                    if (!replaced.Contains(kv.Key))
                    {
                        result.Add(kv.Key + "=" + kv.Value);
                    }
                }
            }
            else
            {
                foreach (var kv in remaining)
                {
                    result.Add(kv.Key + "=" + kv.Value);
                }
            }
            return string.Join(",", result.ToArray());
        }

        public static string GetPartDefinition(object partSizeProps)
        {
            var psp = partSizeProps as PartSizeProperties;
            if (psp == null) return string.Empty;
            try
            {
                var val = psp.Definition;
                return string.IsNullOrWhiteSpace(val) ? string.Empty : val.Trim();
            }
            catch { return string.Empty; }
        }

        public static bool SetPartDefinition(object partSizeProps, string definition, out string error)
        {
            error = null;
            var psp = partSizeProps as PartSizeProperties;
            if (psp == null)
            {
                error = "PartSizeProperties 为空或类型不匹配";
                return false;
            }
            try
            {
                psp.Definition = definition;
                try { psp.SetPropValue("ContentGeometryParamDefinition", definition); } catch { }
                return true;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        public static object GetPropValue(object partSizeProps, string propName)
        {
            if (partSizeProps == null || string.IsNullOrEmpty(propName)) return null;
            try
            {
                // AutoCAD 2026 (.NET 8) 下调用 PartSizeProperties.PropValue() 会触发原生 AcPpValue 拷贝构造闪退；
                // 统一使用强类型 CLR 属性访问。
                var psp = partSizeProps as PartSizeProperties;
                if (psp != null)
                {
                    if (string.Equals(propName, "NominalDiameter", StringComparison.OrdinalIgnoreCase)) return psp.NominalDiameter;
                    if (string.Equals(propName, "Name", StringComparison.OrdinalIgnoreCase)) return psp.Name;
                    if (string.Equals(propName, "Type", StringComparison.OrdinalIgnoreCase)) return psp.Type;
                    if (string.Equals(propName, "Spec", StringComparison.OrdinalIgnoreCase)) return psp.Spec;
                    if (string.Equals(propName, "Definition", StringComparison.OrdinalIgnoreCase)) return psp.Definition;
                }
                var prop = partSizeProps.GetType().GetProperty(propName, BindingFlags.Public | BindingFlags.Instance | BindingFlags.IgnoreCase);
                return prop == null ? null : prop.GetValue(partSizeProps, null);
            }
            catch { return null; }
        }

        public static object GetPartProps(Entity ent)
        {
            var part = ent as Autodesk.ProcessPower.PnP3dObjects.Part;
            if (part == null) return null;
            try { return part.PartSizeProperties; }
            catch { return null; }
        }

        public static string GetObjectClassName(Database db, ObjectId id)
        {
            if (db == null || id.IsNull) return string.Empty;
            try
            {
                var dlm = GetDataLinksManager(db);
                return dlm == null ? string.Empty : (dlm.GetObjectClassname(id) ?? string.Empty);
            }
            catch { return string.Empty; }
        }

        public static string GetPartTemplate(Database db, Entity ent)
        {
            var t = GetEntityPropertyText(db, ent, "ContentGeometryTemplate");
            if (!string.IsNullOrEmpty(t)) return t;

            // 改用强类型 CLR 属性 Name 或 SymbolId 对应的块名识别，避免调用易触发 AV 的 PropValue()
            var part = ent as Autodesk.ProcessPower.PnP3dObjects.Part;
            if (part != null)
            {
                try
                {
                    using (var psp = part.PartSizeProperties)
                    {
                        if (psp != null && !string.IsNullOrWhiteSpace(psp.Name))
                        {
                            return psp.Name.Trim();
                        }
                    }
                }
                catch { }
            }

            var inlineAsset = ent as InlineAsset;
            if (db != null && inlineAsset != null && !inlineAsset.SymbolId.IsNull)
            {
                try
                {
                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        var btr = tr.GetObject(inlineAsset.SymbolId, OpenMode.ForRead, false) as BlockTableRecord;
                        if (btr != null && !string.IsNullOrWhiteSpace(btr.Name))
                        {
                            tr.Commit();
                            return btr.Name.Trim();
                        }
                        tr.Commit();
                    }
                }
                catch { }
            }
            return string.Empty;
        }

        public static string GetPartSpecName(Database db, Entity ent)
        {
            return GetEntityPropertyText(db, ent, "Spec");
        }

        public static List<string> GetPortEndTypes(Entity ent)
        {
            var result = new List<string>();
            if (ent == null) return result;
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var ports = GetStaticPorts(ent);
            for (int i = 0; i < ports.Count; i++)
            {
                var endType = ports[i].EndType;
                if (!string.IsNullOrWhiteSpace(endType))
                {
                    var trimmed = endType.Trim();
                    if (seen.Add(trimmed)) result.Add(trimmed);
                }
            }
            return result;
        }

        private static string GetEntityPropertyText(Database db, Entity ent, string propName)
        {
            if (ent == null || string.IsNullOrEmpty(propName)) return string.Empty;

            if (db != null && !ent.ObjectId.IsNull)
            {
                try
                {
                    var dlm = GetDataLinksManager(db);
                    if (dlm != null)
                    {
                        var names = new StringCollection { propName };
                        var vals = dlm.GetProperties(ent.ObjectId, names, true);
                        if (vals != null && vals.Count > 0 && !string.IsNullOrWhiteSpace(vals[0]))
                        {
                            return vals[0].Trim();
                        }
                    }
                }
                catch { }
            }

            var part = ent as Autodesk.ProcessPower.PnP3dObjects.Part;
            if (part != null)
            {
                try
                {
                    using (var psp = part.PartSizeProperties)
                    {
                        var val = GetPropValue(psp, propName);
                        var text = val == null ? null : Convert.ToString(val, CultureInfo.InvariantCulture);
                        if (!string.IsNullOrWhiteSpace(text)) return text.Trim();
                    }
                }
                catch { }
            }
            return string.Empty;
        }

        public static List<PortInfo> GetStaticPorts(Entity ent)
        {
            return GetPortsInternal(ent, PortType.Static, false);
        }

        public static List<PortInfo> GetStaticPorts(Database db, ObjectId id)
        {
            var result = new List<PortInfo>();
            if (db == null || id.IsNull || id.IsErased) return result;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(id, OpenMode.ForRead) as Entity;
                    if (ent != null)
                    {
                        result = GetPortsInternal(ent, PortType.Static, false);
                    }
                    tr.Commit();
                }
            }
            catch { }
            return result;
        }

        private static List<PortInfo> GetPortsInternal(Entity ent, PortType portType, bool keepRawPort)
        {
            var result = new List<PortInfo>();
            var part = ent as Autodesk.ProcessPower.PnP3dObjects.Part;
            if (part == null) return result;
            PortCollection ports = null;
            try
            {
                ports = part.GetPorts(portType);
                if (ports == null) return result;
                foreach (Port port in ports)
                {
                    if (port == null) continue;
                    var info = ReadPortInfo(port, keepRawPort);
                    if (info != null)
                    {
                        result.Add(info);
                    }
                    else
                    {
                        SafeDispose(port);
                    }
                }
            }
            catch { }
            finally
            {
                SafeDispose(ports);
            }
            return result;
        }

        private static List<PortInfo> GetAllPorts(Entity ent, bool keepRawPort)
        {
            var result = GetPortsInternal(ent, PortType.Static, keepRawPort);
            if (result.Count > 0 || ent == null) return result;
            return GetPortsInternal(ent, PortType.All, keepRawPort);
        }

        private static PortInfo FindPortByName(Entity ent, string portName, bool keepRawPort)
        {
            if (ent == null || string.IsNullOrEmpty(portName)) return null;
            var ports = GetPortsInternal(ent, PortType.Static, keepRawPort);
            PortInfo found = null;
            for (int i = 0; i < ports.Count; i++)
            {
                if (found == null && string.Equals(ports[i].Name, portName, StringComparison.OrdinalIgnoreCase))
                {
                    found = ports[i];
                }
                else if (keepRawPort && ports[i].RawPort != null)
                {
                    SafeDispose(ports[i].RawPort);
                    ports[i].RawPort = null;
                }
            }
            return found;
        }

        private static PortInfo ReadPortInfo(Port port, bool keepRawPort)
        {
            if (port == null) return null;
            try
            {
                return new PortInfo
                {
                    Name = port.Name ?? string.Empty,
                    Position = port.Position,
                    Direction = port.Direction,
                    EndType = port.EndType ?? string.Empty,
                    RawPort = keepRawPort ? port : null
                };
            }
            finally
            {
                if (!keepRawPort)
                {
                    SafeDispose(port);
                }
            }
        }

        public static bool TryGetNeighbor(ObjectId selfId, PortInfo selfPort, out NeighborLink link, out string error)
        {
            link = null;
            error = null;
            var rawPort = selfPort == null ? null : selfPort.RawPort as Port;
            if (selfId.IsNull || rawPort == null) return false;

            try
            {
                using (var cm = new ConnectionManager())
                using (var pair = CreatePair(selfId, rawPort, false))
                using (var other = cm.GetConnectedPairAt(pair))
                {
                    if (other == null || other.IsUnresolved) return false;
                    var neighborId = other.ObjectId;
                    if (neighborId.IsNull || neighborId.IsErased || neighborId == selfId) return false;

                    PortInfo neighborPort;
                    using (var otherPort = other.Port)
                    {
                        neighborPort = ReadPortInfo(otherPort, false);
                    }
                    if (neighborPort == null) return false;

                    ObjectId connectorId = ObjectId.Null;
                    string connectorSelfPortName = string.Empty;
                    string connectorNbPortName = string.Empty;
                    try
                    {
                        var doc = AcadApp.DocumentManager.MdiActiveDocument;
                        var db = doc == null ? null : doc.Database;
                        if (db != null)
                        {
                            bool isConnector = false;
                            using (var tr = db.TransactionManager.StartTransaction())
                            {
                                var nbEnt = tr.GetObject(neighborId, OpenMode.ForRead, false) as Entity;
                                isConnector = nbEnt is Connector;
                                tr.Commit();
                            }
                            if (isConnector)
                            {
                                connectorId = neighborId;
                                connectorSelfPortName = neighborPort.Name;
                                ObjectId resolvedNbId;
                                PortInfo resolvedNbPort;
                                string resolvedConnNbPortName;
                                if (TryResolveAcrossConnector(cm, selfId, connectorId, out resolvedNbId, out resolvedNbPort, out resolvedConnNbPortName))
                                {
                                    neighborId = resolvedNbId;
                                    neighborPort = resolvedNbPort;
                                    connectorNbPortName = resolvedConnNbPortName;
                                }
                                else
                                {
                                    return false;
                                }
                            }
                        }
                    }
                    catch { }

                    link = new NeighborLink
                    {
                        SelfPortName = selfPort.Name,
                        SelfPortPosition = selfPort.Position,
                        NeighborId = neighborId,
                        NeighborPortName = neighborPort.Name,
                        NeighborPortPosition = neighborPort.Position,
                        NeighborPortDirection = neighborPort.Direction,
                        ConnectorId = connectorId,
                        ConnectorSelfPortName = connectorSelfPortName,
                        ConnectorNeighborPortName = connectorNbPortName
                    };
                    return true;
                }
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        private static bool TryResolveAcrossConnector(
            ConnectionManager cm,
            ObjectId selfId,
            ObjectId connectorId,
            out ObjectId neighborId,
            out PortInfo neighborPort,
            out string connectorNbPortName)
        {
            neighborId = ObjectId.Null;
            neighborPort = null;
            connectorNbPortName = string.Empty;
            ConnectionCollection conns = null;
            try
            {
                conns = cm.GetConnections(connectorId);
                if (conns == null) return false;
                bool found = false;
                foreach (Connection c in conns)
                {
                    if (c == null) continue;
                    try
                    {
                        var oid1 = c.ObjectId1;
                        var oid2 = c.ObjectId2;
                        if (oid1 == connectorId && oid2 != selfId && !oid2.IsNull && !oid2.IsErased)
                        {
                            using (var p2 = c.Port2)
                            using (var p1 = c.Port1)
                            {
                                var nbP = ReadPortInfo(p2, false);
                                if (nbP != null)
                                {
                                    neighborId = oid2;
                                    neighborPort = nbP;
                                    connectorNbPortName = p1 == null ? string.Empty : (p1.Name ?? string.Empty);
                                    found = true;
                                }
                            }
                        }
                        else if (oid2 == connectorId && oid1 != selfId && !oid1.IsNull && !oid1.IsErased)
                        {
                            using (var p1 = c.Port1)
                            using (var p2 = c.Port2)
                            {
                                var nbP = ReadPortInfo(p1, false);
                                if (nbP != null)
                                {
                                    neighborId = oid1;
                                    neighborPort = nbP;
                                    connectorNbPortName = p2 == null ? string.Empty : (p2.Name ?? string.Empty);
                                    found = true;
                                }
                            }
                        }
                    }
                    finally
                    {
                        SafeDispose(c);
                    }
                }
                return found;
            }
            catch { return false; }
            finally
            {
                SafeDispose(conns);
            }
        }

        public static List<NeighborLink> GetConnectedNeighbors(Database db, ObjectId partId, out List<PortInfo> selfPorts, out string error)
        {
            var neighbors = new List<NeighborLink>();
            selfPorts = new List<PortInfo>();
            error = null;
            if (db == null || partId.IsNull || partId.IsErased) return neighbors;

            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(partId, OpenMode.ForRead) as Entity;
                    if (ent != null)
                    {
                        selfPorts = GetPortsInternal(ent, PortType.Static, true);
                        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                        foreach (var port in selfPorts)
                        {
                            NeighborLink link;
                            string subErr;
                            if (TryGetNeighbor(partId, port, out link, out subErr) && link != null)
                            {
                                var key = link.NeighborId.Handle.Value.ToString(CultureInfo.InvariantCulture) + "|" + link.NeighborPortName;
                                if (seen.Add(key))
                                {
                                    neighbors.Add(link);
                                }
                            }
                        }
                    }
                    tr.Commit();
                }
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
            }
            finally
            {
                DisposePorts(selfPorts);
            }
            return neighbors;
        }

        public static int GetLineGroupId(ObjectId objId)
        {
            if (objId.IsNull) return -1;
            try
            {
                return PnP3dTagFormat.lineGroupIdFromObjId(objId);
            }
            catch
            {
                return -1;
            }
        }

        public static bool TryReadPlacement(Entity ent, out PlacementInfo placement, out string error)
        {
            placement = null;
            error = null;
            if (ent == null)
            {
                error = "实体为空";
                return false;
            }
            try
            {
                var inlineAsset = ent as InlineAsset;
                if (inlineAsset != null)
                {
                    var xVec = inlineAsset.XAxis;
                    var zVec = inlineAsset.ZAxis;
                    if (xVec.Length > 1e-6 && zVec.Length > 1e-6)
                    {
                        placement = new PlacementInfo
                        {
                            Position = inlineAsset.Position,
                            XAxis = xVec.GetNormal(),
                            ZAxis = zVec.GetNormal()
                        };
                        return true;
                    }
                }

                var ecs = ent.Ecs;
                var origin = Point3d.Origin.TransformBy(ecs);
                var xAxis = Vector3d.XAxis.TransformBy(ecs);
                var zAxis = Vector3d.ZAxis.TransformBy(ecs);
                if (xAxis.Length > 1e-6 && zAxis.Length > 1e-6)
                {
                    placement = new PlacementInfo
                    {
                        Position = origin,
                        XAxis = xAxis.GetNormal(),
                        ZAxis = zAxis.GetNormal()
                    };
                    return true;
                }

                error = "无法读取实体的 Position/XAxis/ZAxis 摆放姿态";
                return false;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        public static bool TryInsertInlineAsset(
            Database db,
            object partSizeProps,
            Point3d position,
            Vector3d xAxis,
            Vector3d zAxis,
            int lineGroupId,
            out ObjectId newId,
            out string error)
        {
            newId = ObjectId.Null;
            error = null;
            var psp = partSizeProps as PartSizeProperties;
            if (db == null) { error = "Database 为空"; return false; }
            if (psp == null) { error = "PartSizeProperties 为空或类型不匹配"; return false; }
            if (xAxis.Length < 1e-6) { error = "XAxis 长度为 0"; return false; }

            PipeInlineAsset asset = null;
            bool suppressAssetDispose = false;
            try
            {
                var xNorm = xAxis.GetNormal();
                var zSeed = zAxis.Length > 1e-6 ? zAxis.GetNormal() : Vector3d.ZAxis;
                if (Math.Abs(xNorm.DotProduct(zSeed)) > 0.999)
                {
                    zSeed = Math.Abs(xNorm.DotProduct(Vector3d.ZAxis)) > 0.999 ? Vector3d.XAxis : Vector3d.ZAxis;
                }
                var yNorm = zSeed.CrossProduct(xNorm).GetNormal();
                var zOrtho = xNorm.CrossProduct(yNorm).GetNormal();

                var contentMgr = ContentManager.GetContentManager();
                if (contentMgr == null) { error = "ContentManager.GetContentManager() 返回空"; return false; }
                var symbolId = contentMgr.GetSymbol(psp, db);
                if (symbolId.IsNull) { error = "ContentManager.GetSymbol 返回空 ObjectId"; return false; }

                asset = new PipeInlineAsset
                {
                    SymbolId = symbolId,
                    Position = position
                };
                if (!asset.SetOrientation(xNorm, zOrtho))
                {
                    error = "PipeInlineAsset.SetOrientation 返回 false";
                    return false;
                }

                var dlm = GetDataLinksManager(db);
                if (dlm == null) { error = "无法获取 DataLinksManager"; return false; }
                var dlm3d = DataLinksManager3d.Get3dManager(dlm);
                if (dlm3d == null) { error = "无法获取 DataLinksManager3d"; return false; }

                var beforeIds = new HashSet<ObjectId>(PlantSpecTest.GetModelSpaceIds(db));
                using (var adder = new PipingObjectAdder(dlm3d, db))
                {
                    if (lineGroupId >= 0) adder.LineGroupId = lineGroupId;

                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        try
                        {
                            adder.Add(psp, asset);
                        }
                        catch
                        {
                            // PipingObjectAdder.Add 在 appendEntity 成功但 linkEntity 失败时，内部已调用
                            // AcDbObject.erase + AcDbObject.close；禁止托管 Dispose/Finalizer 重复 close。
                            if (!asset.ObjectId.IsNull)
                            {
                                suppressAssetDispose = true;
                                GC.SuppressFinalize(asset);
                            }
                            throw;
                        }

                        // PipingObjectAdder.Add 成功 appendEntity 后会分配非空 ObjectId 但不关闭原生对象，
                        // 必须交由 Transaction 在主线程安全关闭并释放托管包装，彻底杜绝 GC Finalizer 闪退。
                        if (!asset.ObjectId.IsNull)
                        {
                            newId = asset.ObjectId;
                            try { tr.AddNewlyCreatedDBObject(asset, true); } catch { }
                        }
                        tr.Commit();
                    }
                }

                if (newId.IsNull)
                {
                    var afterIds = PlantSpecTest.GetModelSpaceIds(db);
                    for (int i = afterIds.Length - 1; i >= 0; i--)
                    {
                        if (!beforeIds.Contains(afterIds[i]) && !afterIds[i].IsNull && !afterIds[i].IsErased)
                        {
                            newId = afterIds[i];
                            break;
                        }
                    }
                }

                if (newId.IsNull)
                {
                    error = "PipingObjectAdder.Add 后未能获取新实体 ObjectId";
                    return false;
                }
                return true;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
            finally
            {
                if (asset != null && !suppressAssetDispose)
                {
                    SafeDispose(asset);
                }
            }
        }

        public static bool TryUpdateParametricLength(ObjectId partId, double length, out string error)
        {
            var updates = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                ["L"] = length.ToString("0.###", CultureInfo.InvariantCulture)
            };
            return TryUpdateParametricParams(partId, updates, out error);
        }

        public static bool TryUpdateParametricParams(ObjectId partId, IDictionary<string, string> paramValues, out string error)
        {
            error = null;
            if (paramValues == null || paramValues.Count == 0) return true;
            try
            {
                using (var pp = new ParametricPart(partId))
                {
                    var paramList = pp.Parameters;
                    if (paramList == null) { error = "ParametricPart.Parameters 为空"; return false; }

                    int updatedCount = 0;
                    foreach (var item in paramList)
                    {
                        if (item == null || string.IsNullOrEmpty(item.Name)) continue;
                        string newVal;
                        if (paramValues.TryGetValue(item.Name, out newVal))
                        {
                            item.Value = newVal;
                            updatedCount++;
                        }
                    }
                    if (updatedCount == 0)
                    {
                        error = "ParametricPart.Parameters 中未找到匹配参数";
                        return false;
                    }
                    if (!pp.UpdateEntity(partId, paramList))
                    {
                        error = "ParametricPart.UpdateEntity 返回 false";
                        return false;
                    }
                    return true;
                }
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        public static bool TryDisconnectAndErase(Database db, ObjectId partId, out string error)
        {
            return TryErasePlantPart(db, partId, out error);
        }

        public static bool TryEraseEntity(Database db, ObjectId partId, out string error)
        {
            return TryErasePlantPart(db, partId, out error);
        }

        public static bool TryDisconnectAllPorts(Database db, ObjectId partId, bool eraseOrphanedConnectors, out string error)
        {
            error = null;
            if (db == null || partId.IsNull || partId.IsErased) return true;
            var pairs = new List<Pair>();
            List<PortInfo> ports = null;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(partId, OpenMode.ForRead, false) as Entity;
                    if (ent == null || ent.IsErased) { tr.Commit(); return true; }
                    ports = GetPortsInternal(ent, PortType.Static, true);
                    foreach (var p in ports)
                    {
                        var rp = p.RawPort as Port;
                        if (rp != null) pairs.Add(CreatePair(partId, rp, false));
                    }
                    tr.Commit();
                }

                var touchedConnectors = new List<ObjectId>();
                using (var cm = new ConnectionManager())
                {
                    foreach (var pair in pairs)
                    {
                        ObjectId connId;
                        if (TryDisconnectSinglePair(cm, pair, out connId) && !connId.IsNull && !touchedConnectors.Contains(connId))
                        {
                            touchedConnectors.Add(connId);
                        }
                    }

                    if (eraseOrphanedConnectors && touchedConnectors.Count > 0)
                    {
                        foreach (var connId in touchedConnectors)
                        {
                            TryDisconnectAndEraseConnector(db, cm, connId);
                        }
                    }
                }
                return true;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
            finally
            {
                foreach (var pair in pairs) SafeDispose(pair);
                DisposePorts(ports);
            }
        }

        private static bool TryDisconnectSinglePair(ConnectionManager cm, Pair pair, out ObjectId connectedEntityId)
        {
            connectedEntityId = ObjectId.Null;
            if (cm == null || pair == null) return false;
            if (!CheckIsConnected(cm, pair)) return false;

            var selfObjId = pair.ObjectId;
            try
            {
                using (var otherPair = cm.GetConnectedPairAt(pair))
                {
                    if (otherPair != null) connectedEntityId = otherPair.ObjectId;
                }
            }
            catch { }

            if (!selfObjId.IsNull && !connectedEntityId.IsNull)
            {
                try
                {
                    cm.Disconnect(selfObjId, connectedEntityId);
                    bool stillConn = CheckIsConnected(cm, pair);
                    Diag("DISC_IDS " + selfObjId + " <-> " + connectedEntityId + " stillConnected=" + stillConn);
                    return !stillConn;
                }
                catch (Exception ex)
                {
                    Diag("DISC_IDS_ERR " + selfObjId + " <-> " + connectedEntityId + ": " + UnwrapError(ex));
                }
            }
            return false;
        }

        private static void TryDisconnectAndEraseConnector(Database db, ConnectionManager cm, ObjectId connectorId)
        {
            if (db == null || cm == null || connectorId.IsNull || connectorId.IsErased) return;
            var pairs = new List<Pair>();
            List<PortInfo> ports = null;
            try
            {
                bool isConnector = false;
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(connectorId, OpenMode.ForRead, false) as Entity;
                    if (ent is Connector && !ent.IsErased)
                    {
                        isConnector = true;
                        ports = GetAllPorts(ent, true);
                        foreach (var p in ports)
                        {
                            var rp = p.RawPort as Port;
                            if (rp != null) pairs.Add(CreatePair(connectorId, rp, false));
                        }
                    }
                    tr.Commit();
                }
                if (!isConnector) return;

                foreach (var cPair in pairs)
                {
                    ObjectId unused;
                    TryDisconnectSinglePair(cm, cPair, out unused);
                }

                if (!connectorId.IsErased)
                {
                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        var ent = tr.GetObject(connectorId, OpenMode.ForWrite, false) as Entity;
                        if (ent != null && !ent.IsErased) ent.Erase();
                        tr.Commit();
                    }
                }
                TryUnlinkPart(db, connectorId);
            }
            catch { }
            finally
            {
                foreach (var p in pairs) SafeDispose(p);
                DisposePorts(ports);
            }
        }

        public static bool TryHotSwapOnConnector(
            Database db,
            ObjectId oldPartId,
            ObjectId newPartId,
            NeighborLink neighbor,
            out string error)
        {
            error = null;
            if (db == null || oldPartId.IsNull || newPartId.IsNull || neighbor == null ||
                neighbor.ConnectorId.IsNull || neighbor.ConnectorId.IsErased)
            {
                error = "热切换参数无效或旧 Connector 已不存在";
                return false;
            }
            PortInfo newPort = null;
            List<PortInfo> connPorts = null;
            var candidatePairs = new List<KeyValuePair<PortInfo, Pair>>();
            try
            {
                using (var cm = new ConnectionManager())
                {
                    ObjectId connId = neighbor.ConnectorId;
                    string newPortName = null;
                    string freedConnPortName = neighbor.ConnectorSelfPortName;

                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                        if (newEnt == null || newEnt.IsErased) { error = "新零件不存在或已删除"; return false; }
                        var newPorts = GetStaticPorts(newEnt);
                        double bestDist = double.MaxValue;
                        foreach (var p in newPorts)
                        {
                            var d = p.Position.DistanceTo(neighbor.SelfPortPosition);
                            if (d <= 1.0 && d < bestDist)
                            {
                                bestDist = d;
                                newPortName = p.Name;
                            }
                        }
                        tr.Commit();
                    }
                    if (string.IsNullOrEmpty(newPortName))
                    {
                        error = "新零件上未找到与旧连接点重合的静态端口";
                        return false;
                    }

                    if (!oldPartId.IsErased)
                    {
                        try { cm.Disconnect(oldPartId, connId); } catch { }
                    }

                    if (connId.IsErased)
                    {
                        error = "断开旧管后旧 Connector 已被系统自动回收";
                        Diag("HOTSWAP_CONN_ERASED conn=" + connId);
                        return false;
                    }

                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                        var connEnt = tr.GetObject(connId, OpenMode.ForRead, false) as Entity;
                        if (newEnt == null || connEnt == null || newEnt.IsErased || connEnt.IsErased)
                        {
                            error = "热切换时新零件或旧 Connector 已失效";
                            tr.Commit();
                            return false;
                        }
                        newPort = FindPortByName(newEnt, newPortName, true);
                        connPorts = GetAllPorts(connEnt, true);
                        tr.Commit();
                    }

                    if (newPort == null || !(newPort.RawPort is Port) || connPorts == null || connPorts.Count == 0)
                    {
                        error = "热切换时未能获取新件或 Connector 端口";
                        return false;
                    }

                    using (var newPair = CreatePair(newPartId, (Port)newPort.RawPort, false))
                    {
                        foreach (var cp in connPorts)
                        {
                            var cpRaw = cp.RawPort as Port;
                            if (cpRaw == null) continue;
                            var cpPair = CreatePair(connId, cpRaw, false);
                            if (CheckIsConnected(cm, cpPair))
                            {
                                SafeDispose(cpPair);
                                continue;
                            }
                            var item = new KeyValuePair<PortInfo, Pair>(cp, cpPair);
                            if (!string.IsNullOrEmpty(freedConnPortName) &&
                                string.Equals(cp.Name, freedConnPortName, StringComparison.OrdinalIgnoreCase))
                            {
                                candidatePairs.Insert(0, item);
                            }
                            else
                            {
                                candidatePairs.Add(item);
                            }
                        }

                        if (candidatePairs.Count == 0)
                        {
                            error = "旧 Connector 上无空闲端口";
                            return false;
                        }

                        bool connectedAny = false;
                        foreach (var cand in candidatePairs)
                        {
                            var cpInfo = cand.Key;
                            var cpPair = cand.Value;
                            if (!cm.CanConnect(newPair, cpPair)) continue;

                            cm.Connect(newPair, cpPair);
                            int newCntAfter = GetConnectionCount(cm, newPartId);
                            if (newCntAfter == 0)
                            {
                                cm.Connect(cpPair, newPair);
                                newCntAfter = GetConnectionCount(cm, newPartId);
                            }
                            if (newCntAfter == 0 && cpInfo.RawPort is Port)
                            {
                                using (var newPairPp = CreatePair(newPartId, (Port)newPort.RawPort, true))
                                using (var cpPairPp = CreatePair(connId, (Port)cpInfo.RawPort, true))
                                {
                                    cm.Connect(newPairPp, cpPairPp);
                                }
                            }
                            connectedAny = true;
                            break;
                        }

                        if (!connectedAny)
                        {
                            error = string.Format(CultureInfo.InvariantCulture,
                                "ConnectionManager.CanConnect(newSleeve:{0}/{1}, oldConnector:free={2}) 全部返回 false",
                                newPortName, newPort.EndType, candidatePairs.Count);
                            return false;
                        }
                    }

                    if (VerifySinglePortConnected(db, cm, newPartId, newPortName))
                    {
                        return true;
                    }

                    int postNewCnt = GetConnectionCount(cm, newPartId);
                    int postConnCnt = GetConnectionCount(cm, connId);
                    error = string.Format(CultureInfo.InvariantCulture,
                        "热切换提交后 IsConnected/GetConnections 校验未通过 (postNewCnt={0}, postConnCnt={1})",
                        postNewCnt, postConnCnt);
                    return false;
                }
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                Diag("HOTSWAP_ERR new=" + newPartId + " " + error);
                return false;
            }
            finally
            {
                foreach (var kv in candidatePairs) SafeDispose(kv.Value);
                if (newPort != null) SafeDispose(newPort.RawPort);
                DisposePorts(connPorts);
            }
        }

        public static bool TryErasePlantPart(Database db, ObjectId partId, out string error)
        {
            return TryErasePlantPart(db, partId, true, out error);
        }

        public static bool TryErasePlantPart(Database db, ObjectId partId, bool preserveConnectors, out string error)
        {
            error = null;
            if (db == null || partId.IsNull) return false;
            var errs = new List<string>();
            try
            {
                string discErr;
                TryDisconnectAllPorts(db, partId, !preserveConnectors, out discErr);

                if (EraseEntityDirect(db, partId, errs)) { TryUnlinkPart(db, partId); return true; }

                TryUnlinkPart(db, partId);
                if (EraseEntityDirect(db, partId, errs)) return true;

                try { RoutingHelper.DisconnectPart(partId, false); } catch { }
                if (EraseEntityDirect(db, partId, errs)) { TryUnlinkPart(db, partId); return true; }

                error = string.Join(" | ", errs.ToArray());
                return false;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        private static bool EraseEntityDirect(Database db, ObjectId partId, List<string> errs)
        {
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var obj = tr.GetObject(partId, OpenMode.ForWrite, false);
                    if (obj == null) { errs.Add("GetObject 返回 null"); return false; }
                    if (!obj.IsErased) obj.Erase();
                    tr.Commit();
                }
                return true;
            }
            catch (Exception ex)
            {
                errs.Add(UnwrapError(ex));
                return false;
            }
        }

        private static void TryUnlinkPart(Database db, ObjectId partId)
        {
            try
            {
                var dlm = GetDataLinksManager(db);
                if (dlm != null) dlm.Unlink(partId, true);
            }
            catch { }
        }

        public static bool TryConnectPorts(Database db, ObjectId newPartId, NeighborLink neighbor, int lineGroupId, out string error)
        {
            error = null;
            if (db == null || newPartId.IsNull || neighbor == null || neighbor.NeighborId.IsNull)
            {
                error = "端口连接参数无效";
                return false;
            }
            if (newPartId == neighbor.NeighborId)
            {
                error = "不能将零件连接到自身";
                return false;
            }
            try
            {
                using (var cm = new ConnectionManager())
                {
                    string newPortName;
                    string nbPortName;
                    Point3d jointPos;
                    Vector3d jointDir;
                    NominalDiameter? nomDiaObj;
                    string specName;
                    if (!LocateMatchingPorts(db, newPartId, neighbor, out newPortName, out nbPortName, out jointPos, out jointDir, out nomDiaObj, out specName, out error))
                    {
                        return false;
                    }

                    if (VerifyPortPairConnected(db, cm, newPartId, newPortName, neighbor.NeighborId, nbPortName))
                    {
                        return true;
                    }

                    string reuseErr;
                    if (TryReuseLiveConnector(db, cm, newPartId, newPortName, neighbor.NeighborId, nbPortName, out reuseErr))
                    {
                        Diag("CONNECT_OK_REUSE new=" + newPartId + " -> nb=" + neighbor.NeighborId);
                        error = null;
                        return true;
                    }

                    EnsurePortFree(db, cm, newPartId, newPortName);
                    EnsurePortFree(db, cm, neighbor.NeighborId, nbPortName);

                    string rhErr;
                    if (TryConnectViaRoutingHelper(db, cm, newPartId, newPortName, neighbor.NeighborId, nbPortName, lineGroupId, out rhErr))
                    {
                        error = null;
                        return true;
                    }

                    string connErr;
                    if (TryConnectViaNewConnector(db, cm, newPartId, newPortName, neighbor.NeighborId, nbPortName, jointPos, jointDir, nomDiaObj, specName, lineGroupId, out connErr))
                    {
                        error = null;
                        return true;
                    }

                    error = "Connector建连失败(" + connErr + ")；RoutingHelper回退失败(" + rhErr + ")";
                    Diag("CONNECT_FAIL new=" + newPartId + " -> nb=" + neighbor.NeighborId + " " + error);
                    return false;
                }
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        private static bool LocateMatchingPorts(
            Database db,
            ObjectId newPartId,
            NeighborLink neighbor,
            out string newPortName,
            out string nbPortName,
            out Point3d jointPos,
            out Vector3d jointDir,
            out NominalDiameter? nomDiaObj,
            out string specName,
            out string error)
        {
            newPortName = null;
            nbPortName = null;
            jointPos = neighbor.NeighborPortPosition;
            jointDir = Vector3d.XAxis;
            nomDiaObj = null;
            specName = string.Empty;
            error = null;

            using (var tr = db.TransactionManager.StartTransaction())
            {
                var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Autodesk.ProcessPower.PnP3dObjects.Part;
                if (newEnt == null || newEnt.IsErased) { error = "新零件不存在或已删除"; return false; }
                var nbEnt = tr.GetObject(neighbor.NeighborId, OpenMode.ForRead, false) as Autodesk.ProcessPower.PnP3dObjects.Part;
                if (nbEnt == null || nbEnt.IsErased) { error = "邻接零件不存在或已删除"; return false; }

                using (var newPsp = newEnt.PartSizeProperties)
                using (var nbPsp = nbEnt.PartSizeProperties)
                {
                    if (newPsp == null) { error = "新零件 PartSizeProperties 为空"; return false; }
                    if (nbPsp == null) { error = "邻接零件 PartSizeProperties 为空"; return false; }
                    var nd1 = newPsp.NominalDiameter;
                    nomDiaObj = nd1.Value > 0 ? nd1 : nbPsp.NominalDiameter;
                }

                specName = GetPartSpecName(db, newEnt);
                if (string.IsNullOrEmpty(specName)) specName = GetPartSpecName(db, nbEnt);

                var newPorts = GetStaticPorts(newEnt);
                PortInfo matchedNewPort = null;
                double bestNewDist = double.MaxValue;
                foreach (var p in newPorts)
                {
                    var d = p.Position.DistanceTo(neighbor.NeighborPortPosition);
                    if (d <= 1.0 && d < bestNewDist) { bestNewDist = d; matchedNewPort = p; }
                }
                if (matchedNewPort == null) { error = "新零件上未找到距邻接端口 <=1.0mm 的静态端口"; return false; }

                PortInfo freshNeighborPort = null;
                var nbPorts = GetStaticPorts(nbEnt);
                if (!string.IsNullOrEmpty(neighbor.NeighborPortName))
                {
                    foreach (var p in nbPorts)
                    {
                        if (string.Equals(p.Name, neighbor.NeighborPortName, StringComparison.OrdinalIgnoreCase) &&
                            p.Position.DistanceTo(matchedNewPort.Position) <= 1.0)
                        {
                            freshNeighborPort = p;
                            break;
                        }
                    }
                }
                if (freshNeighborPort == null)
                {
                    double bestNbDist = double.MaxValue;
                    foreach (var p in nbPorts)
                    {
                        var d = p.Position.DistanceTo(matchedNewPort.Position);
                        if (d <= 1.0 && d < bestNbDist) { bestNbDist = d; freshNeighborPort = p; }
                    }
                }
                if (freshNeighborPort == null) { error = "未能重新定位邻接零件端口 " + neighbor.NeighborPortName; return false; }

                newPortName = matchedNewPort.Name;
                nbPortName = freshNeighborPort.Name;
                jointPos = matchedNewPort.Position;
                jointDir = matchedNewPort.Direction.Length > 1e-6 ? matchedNewPort.Direction.GetNormal() : Vector3d.XAxis;
                tr.Commit();
                return true;
            }
        }

        private static bool TryReuseLiveConnector(
            Database db,
            ConnectionManager cm,
            ObjectId newPartId,
            string newPortName,
            ObjectId nbId,
            string nbPortName,
            out string error)
        {
            error = null;
            PortInfo newPort = null;
            List<PortInfo> connPorts = null;
            Pair freeConnPair = null;
            try
            {
                ObjectId existingConnId = ObjectId.Null;
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var nbEnt = tr.GetObject(nbId, OpenMode.ForRead, false) as Entity;
                    if (nbEnt == null || nbEnt.IsErased) { tr.Commit(); return false; }
                    var nbPort = FindPortByName(nbEnt, nbPortName, true);
                    if (nbPort == null || !(nbPort.RawPort is Port)) { tr.Commit(); return false; }
                    try
                    {
                        using (var nbPair = CreatePair(nbId, (Port)nbPort.RawPort, false))
                        {
                            if (!CheckIsConnected(cm, nbPair)) { tr.Commit(); return false; }
                            using (var other = cm.GetConnectedPairAt(nbPair))
                            {
                                if (other != null && !other.ObjectId.IsNull && !other.ObjectId.IsErased)
                                {
                                    var candEnt = tr.GetObject(other.ObjectId, OpenMode.ForRead, false) as Entity;
                                    if (candEnt is Connector) existingConnId = other.ObjectId;
                                }
                            }
                        }
                        tr.Commit();
                    }
                    finally
                    {
                        SafeDispose(nbPort.RawPort);
                    }
                }

                if (existingConnId.IsNull) return false;

                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                    var connEnt = tr.GetObject(existingConnId, OpenMode.ForRead, false) as Entity;
                    if (newEnt == null || connEnt == null || newEnt.IsErased || connEnt.IsErased) { tr.Commit(); return false; }

                    newPort = FindPortByName(newEnt, newPortName, true);
                    connPorts = GetAllPorts(connEnt, true);
                    tr.Commit();
                }

                if (newPort == null || !(newPort.RawPort is Port) || connPorts == null || connPorts.Count < 2) return false;

                using (var newPair = CreatePair(newPartId, (Port)newPort.RawPort, false))
                {
                    foreach (var cp in connPorts)
                    {
                        var cpRaw = cp.RawPort as Port;
                        if (cpRaw == null) continue;
                        var cpPair = CreatePair(existingConnId, cpRaw, false);
                        if (!CheckIsConnected(cm, cpPair))
                        {
                            freeConnPair = cpPair;
                            break;
                        }
                        SafeDispose(cpPair);
                    }
                    if (freeConnPair == null) return false;
                    if (!cm.CanConnect(newPair, freeConnPair)) return false;

                    cm.Connect(newPair, freeConnPair);
                }

                return VerifyPortPairConnected(db, cm, newPartId, newPortName, nbId, nbPortName);
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
            finally
            {
                SafeDispose(freeConnPair);
                if (newPort != null) SafeDispose(newPort.RawPort);
                DisposePorts(connPorts);
            }
        }

        private static void EnsurePortFree(Database db, ConnectionManager cm, ObjectId partId, string portName)
        {
            if (db == null || cm == null || partId.IsNull || partId.IsErased) return;
            Pair pair = null;
            PortInfo port = null;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(partId, OpenMode.ForRead, false) as Entity;
                    if (ent == null || ent.IsErased) { tr.Commit(); return; }
                    port = FindPortByName(ent, portName, true);
                    if (port != null && port.RawPort is Port)
                    {
                        pair = CreatePair(partId, (Port)port.RawPort, false);
                    }
                    tr.Commit();
                }

                ObjectId oldConnId = ObjectId.Null;
                if (pair != null)
                {
                    TryDisconnectSinglePair(cm, pair, out oldConnId);
                }
                if (!oldConnId.IsNull && !oldConnId.IsErased)
                {
                    TryDisconnectAndEraseConnector(db, cm, oldConnId);
                }
            }
            catch { }
            finally
            {
                SafeDispose(pair);
                if (port != null) SafeDispose(port.RawPort);
            }
        }

        private static bool TryConnectViaNewConnector(
            Database db,
            ConnectionManager cm,
            ObjectId newPartId,
            string newPortName,
            ObjectId nbId,
            string nbPortName,
            Point3d jointPos,
            Vector3d jointDir,
            NominalDiameter? nomDiaObj,
            string specName,
            int lineGroupId,
            out string error)
        {
            error = null;
            ObjectId connId = ObjectId.Null;
            PortInfo newPort = null;
            PortInfo nbPort = null;
            List<PortInfo> connPorts = null;
            try
            {
                if (!TryCreateButtweldConnector(db, jointPos, jointDir, nomDiaObj, specName, lineGroupId, out connId, out error))
                {
                    return false;
                }

                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                    var nbEnt = tr.GetObject(nbId, OpenMode.ForRead, false) as Entity;
                    var connEnt = tr.GetObject(connId, OpenMode.ForRead, false) as Entity;
                    if (newEnt == null || nbEnt == null || connEnt == null)
                    {
                        error = "打开待连接实体或新建 Connector 失败";
                        tr.Commit();
                        return false;
                    }

                    newPort = FindPortByName(newEnt, newPortName, true);
                    nbPort = FindPortByName(nbEnt, nbPortName, true);
                    connPorts = GetAllPorts(connEnt, true);
                    tr.Commit();
                }

                if (newPort == null || !(newPort.RawPort is Port) || nbPort == null || !(nbPort.RawPort is Port))
                {
                    error = "未能获取新件或邻接件的实时端口对象";
                    return false;
                }
                if (connPorts == null || connPorts.Count < 2 || !(connPorts[0].RawPort is Port) || !(connPorts[1].RawPort is Port))
                {
                    error = "新建 Connector 端口数不足 2（实际=" + (connPorts == null ? 0 : connPorts.Count) + "）";
                    return false;
                }

                PortInfo connPortForNew = connPorts[0];
                PortInfo connPortForNb = connPorts[1];
                if (connPorts[0].Direction.Length > 1e-6 && newPort.Direction.Length > 1e-6 && connPorts[1].Direction.Length > 1e-6)
                {
                    double dot0 = connPorts[0].Direction.GetNormal().DotProduct(newPort.Direction.GetNormal());
                    double dot1 = connPorts[1].Direction.GetNormal().DotProduct(newPort.Direction.GetNormal());
                    if (dot1 < dot0)
                    {
                        connPortForNew = connPorts[1];
                        connPortForNb = connPorts[0];
                    }
                }

                using (var newPair = CreatePair(newPartId, (Port)newPort.RawPort, false))
                using (var nbPair = CreatePair(nbId, (Port)nbPort.RawPort, false))
                using (var connPair1 = CreatePair(connId, (Port)connPortForNew.RawPort, false))
                using (var connPair2 = CreatePair(connId, (Port)connPortForNb.RawPort, false))
                {
                    Pair targetForNew = connPair1;
                    Pair targetForNb = connPair2;
                    bool can1 = cm.CanConnect(newPair, targetForNew);
                    bool can2 = cm.CanConnect(nbPair, targetForNb);
                    if (!can1 || !can2)
                    {
                        if (cm.CanConnect(newPair, connPair2) && cm.CanConnect(nbPair, connPair1))
                        {
                            targetForNew = connPair2;
                            targetForNb = connPair1;
                        }
                        else
                        {
                            error = "ConnectionManager.CanConnect(part, connector) 返回 false (can1=" + can1 + ", can2=" + can2 + ")";
                            return false;
                        }
                    }

                    cm.Connect(newPair, targetForNew);
                    cm.Connect(nbPair, targetForNb);
                }

                if (VerifyPortPairConnected(db, cm, newPartId, newPortName, nbId, nbPortName))
                {
                    return true;
                }

                error = "Connect 提交后 IsConnected/GetConnections 校验仍为 false";
                TryDisconnectAndEraseConnector(db, cm, connId);
                return false;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                if (!connId.IsNull && !connId.IsErased)
                {
                    TryDisconnectAndEraseConnector(db, cm, connId);
                }
                return false;
            }
            finally
            {
                if (newPort != null) SafeDispose(newPort.RawPort);
                if (nbPort != null) SafeDispose(nbPort.RawPort);
                DisposePorts(connPorts);
            }
        }

        private static bool TryCreateButtweldConnector(
            Database db,
            Point3d position,
            Vector3d xDirection,
            NominalDiameter? nomDiaObj,
            string specName,
            int lineGroupId,
            out ObjectId connectorId,
            out string error)
        {
            connectorId = ObjectId.Null;
            error = null;
            var beforeConnectors = SnapshotModelSpaceConnectors(db);
            Connector conn = null;
            bool suppressConnDispose = false;
            try
            {
                var dlm = GetDataLinksManager(db);
                var dlm3d = dlm == null ? null : DataLinksManager3d.Get3dManager(dlm);
                if (dlm3d == null) { error = "无法获取 DataLinksManager3d"; return false; }

                using (var psp = new NonSpecPart())
                using (var pspColl = new PartSizePropertiesCollection())
                using (var adder = new PipingObjectAdder(dlm3d, db))
                {
                    psp.Name = "Buttweld";
                    psp.Type = "Buttweld";
                    if (nomDiaObj.HasValue && nomDiaObj.Value.Value > 0)
                    {
                        var ndVal = nomDiaObj.Value;
                        try { psp.NominalDiameter = ndVal; } catch { }
                        try
                        {
                            TryAddOrSetPropValue(psp, "NominalDiameter", ndVal.Value);
                            var unitStr = ndVal.Units.ToString();
                            if (string.IsNullOrWhiteSpace(unitStr) || string.Equals(unitStr, "Undefined", StringComparison.OrdinalIgnoreCase))
                            {
                                unitStr = "mm";
                            }
                            TryAddOrSetPropValue(psp, "NominalUnit", unitStr);
                        }
                        catch { }
                    }
                    if (!string.IsNullOrEmpty(specName))
                    {
                        try { psp.Spec = specName; } catch { }
                    }
                    TryAddOrSetPropValue(psp, "PartSizeLongDesc", "Buttweld");
                    TryAddOrSetPropValue(psp, "ShortDescription", "Buttweld");
                    TryAddOrSetPropValue(psp, "Shop_Field", "Field");

                    pspColl.Add(psp);
                    if (lineGroupId >= 0) adder.LineGroupId = lineGroupId;

                    conn = BuildButtweldConnectorInstance(position, xDirection, nomDiaObj, specName);
                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        try
                        {
                            adder.Add("Buttweld", pspColl, conn);
                        }
                        catch
                        {
                            if (!conn.ObjectId.IsNull)
                            {
                                suppressConnDispose = true;
                                GC.SuppressFinalize(conn);
                            }
                            throw;
                        }

                        if (!conn.ObjectId.IsNull)
                        {
                            connectorId = conn.ObjectId;
                            try { tr.AddNewlyCreatedDBObject(conn, true); } catch { }
                        }
                        tr.Commit();
                    }

                    if (!connectorId.IsNull && !connectorId.IsErased)
                    {
                        return true;
                    }
                }

                error = "PipingObjectAdder.Add(Buttweld, Connector) 返回空 ObjectId";
                CleanupNewConnectors(db, beforeConnectors);
                return false;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                Diag("ADD_CONN_EX " + error);
                CleanupNewConnectors(db, beforeConnectors);
                return false;
            }
            finally
            {
                if (conn != null && !suppressConnDispose) SafeDispose(conn);
            }
        }

        private static Connector BuildButtweldConnectorInstance(
            Point3d position,
            Vector3d xDirection,
            NominalDiameter? nomDiaObj,
            string specName)
        {
            var conn = new Connector();
            try { conn.SlopeTolerance = 0.1; } catch { }
            try { conn.OffsetTolerance = 0.0; } catch { }
            conn.Position = position;

            var xNorm = xDirection.Length > 1e-6 ? xDirection.GetNormal() : Vector3d.XAxis;
            var upRef = Math.Abs(xNorm.DotProduct(Vector3d.ZAxis)) > 0.99 ? Vector3d.XAxis : Vector3d.ZAxis;
            var yNorm = upRef.CrossProduct(xNorm).GetNormal();
            var zNorm = xNorm.CrossProduct(yNorm).GetNormal();
            conn.SetOrientation(xNorm, zNorm);

            var weldSub = new WeldSubPart();
            try { weldSub.Width = 0.0; } catch { }
            using (var subPsp = weldSub.PartSizeProperties)
            {
                if (subPsp != null)
                {
                    try { subPsp.Type = "Buttweld"; } catch { }
                    if (nomDiaObj.HasValue && nomDiaObj.Value.Value > 0)
                    {
                        try { subPsp.NominalDiameter = nomDiaObj.Value; } catch { }
                    }
                    if (!string.IsNullOrEmpty(specName))
                    {
                        try { subPsp.Spec = specName; } catch { }
                    }
                }
            }
            conn.AddSubPart(weldSub);
            return conn;
        }

        private static HashSet<ObjectId> SnapshotModelSpaceConnectors(Database db)
        {
            var ids = new HashSet<ObjectId>();
            if (db == null) return ids;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                    var ms = (BlockTableRecord)tr.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForRead);
                    foreach (ObjectId id in ms)
                    {
                        if (id.IsNull || id.IsErased) continue;
                        var ent = tr.GetObject(id, OpenMode.ForRead, false) as Entity;
                        if (ent is Connector) ids.Add(id);
                    }
                    tr.Commit();
                }
            }
            catch { }
            return ids;
        }

        private static void CleanupNewConnectors(Database db, HashSet<ObjectId> beforeConnectors)
        {
            if (db == null || beforeConnectors == null) return;
            try
            {
                using (var cm = new ConnectionManager())
                {
                    var current = SnapshotModelSpaceConnectors(db);
                    foreach (var id in current)
                    {
                        if (!beforeConnectors.Contains(id) && !id.IsNull && !id.IsErased)
                        {
                            TryDisconnectAndEraseConnector(db, cm, id);
                        }
                    }
                }
            }
            catch { }
        }

        private static bool TryConnectViaRoutingHelper(
            Database db,
            ConnectionManager cm,
            ObjectId newPartId,
            string newPortName,
            ObjectId nbId,
            string nbPortName,
            int lineGroupId,
            out string error)
        {
            error = null;
            PortInfo p1 = null;
            PortInfo p2 = null;
            Pair pair1 = null;
            Pair pair2 = null;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                    var nbEnt = tr.GetObject(nbId, OpenMode.ForRead, false) as Entity;
                    p1 = FindPortByName(newEnt, newPortName, true);
                    p2 = FindPortByName(nbEnt, nbPortName, true);
                    if (p1 == null || !(p1.RawPort is Port) || p2 == null || !(p2.RawPort is Port))
                    {
                        error = "RoutingHelper 回退时未能读取端口";
                        return false;
                    }
                    pair1 = CreatePair(newPartId, (Port)p1.RawPort, false);
                    pair2 = CreatePair(nbId, (Port)p2.RawPort, false);
                    tr.Commit();
                }

                foreach (var jointName in new string[] { null, "Buttweld" })
                {
                    var beforeConnectors = SnapshotModelSpaceConnectors(db);
                    try
                    {
                        RoutingHelper.Connect(pair1, pair2, false, false, false, lineGroupId, jointName, Tolerance.Global);
                        if (VerifyPortPairConnected(db, cm, newPartId, newPortName, nbId, nbPortName))
                        {
                            error = null;
                            return true;
                        }
                        CleanupNewConnectors(db, beforeConnectors);
                    }
                    catch (Exception rhEx)
                    {
                        error = UnwrapError(rhEx);
                        CleanupNewConnectors(db, beforeConnectors);
                    }
                }

                if (string.IsNullOrEmpty(error)) error = "RoutingHelper.Connect 调用后 IsConnected 仍为 false";
                return false;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
            finally
            {
                SafeDispose(pair2);
                SafeDispose(pair1);
                if (p1 != null) SafeDispose(p1.RawPort);
                if (p2 != null) SafeDispose(p2.RawPort);
            }
        }

        public static bool VerifyPortPairConnected(
            Database db,
            object cmObj,
            ObjectId partA,
            string portNameA,
            ObjectId partB,
            string portNameB)
        {
            var cm = cmObj as ConnectionManager;
            if (db == null || cm == null || partA.IsNull || partB.IsNull || partA.IsErased || partB.IsErased)
                return false;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var entA = tr.GetObject(partA, OpenMode.ForRead, false) as Entity;
                    var entB = tr.GetObject(partB, OpenMode.ForRead, false) as Entity;
                    var pA = FindPortByName(entA, portNameA, true);
                    var pB = FindPortByName(entB, portNameB, true);
                    if (pA == null || !(pA.RawPort is Port) || pB == null || !(pB.RawPort is Port))
                    {
                        if (pA != null) SafeDispose(pA.RawPort);
                        if (pB != null) SafeDispose(pB.RawPort);
                        tr.Commit();
                        return false;
                    }
                    try
                    {
                        using (var pairA = CreatePair(partA, (Port)pA.RawPort, false))
                        using (var pairB = CreatePair(partB, (Port)pB.RawPort, false))
                        {
                            bool okA = CheckIsConnected(cm, pairA);
                            bool okB = CheckIsConnected(cm, pairB);
                            int cntA = GetConnectionCount(cm, partA);
                            int cntB = GetConnectionCount(cm, partB);
                            tr.Commit();
                            bool passed = okA && okB && cntA > 0 && cntB > 0;
                            if (!passed)
                            {
                                Diag("VERIFY_FAIL A=" + okA + "/" + cntA + " B=" + okB + "/" + cntB);
                            }
                            return passed;
                        }
                    }
                    finally
                    {
                        SafeDispose(pA.RawPort);
                        SafeDispose(pB.RawPort);
                    }
                }
            }
            catch
            {
                return false;
            }
        }

        public static bool VerifySinglePortConnected(Database db, object cmObj, ObjectId partId, string portName)
        {
            var cm = cmObj as ConnectionManager;
            if (db == null || cm == null || partId.IsNull || partId.IsErased || string.IsNullOrEmpty(portName))
                return false;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(partId, OpenMode.ForRead, false) as Entity;
                    var p = FindPortByName(ent, portName, true);
                    if (p == null || !(p.RawPort is Port)) { tr.Commit(); return false; }
                    try
                    {
                        using (var pair = CreatePair(partId, (Port)p.RawPort, false))
                        {
                            bool ok = CheckIsConnected(cm, pair);
                            int cnt = GetConnectionCount(cm, partId);
                            tr.Commit();
                            return ok && cnt > 0;
                        }
                    }
                    finally
                    {
                        SafeDispose(p.RawPort);
                    }
                }
            }
            catch
            {
                return false;
            }
        }

        private sealed class OpenPortEndpoint
        {
            public ObjectId PartId;
            public string PortName;
            public Point3d Position;
            public Vector3d Direction;
            public int LineGroupId;
        }

        /// <summary>
        /// 对本次转换涉及的所有存活零件（直段 + 新/旧弯通）执行全端口连通性实证自检：
        /// 若发现任意两个不同零件的静态端口空间重合（<=1.0mm）但未连通，自动补连并复验。
        /// </summary>
        public static void AuditAndRepairConnections(
            Database db,
            IEnumerable<ObjectId> partIds,
            int defaultLineGroupId,
            out int repairedCount,
            out int stillDisconnectedCount,
            Action<string> log = null)
        {
            repairedCount = 0;
            stillDisconnectedCount = 0;
            if (db == null || partIds == null) return;

            var uniqueIds = new List<ObjectId>();
            var seenIds = new HashSet<ObjectId>();
            foreach (var id in partIds)
            {
                if (!id.IsNull && !id.IsErased && seenIds.Add(id))
                {
                    uniqueIds.Add(id);
                }
            }
            if (uniqueIds.Count < 2) return;

            var openEndpoints = new List<OpenPortEndpoint>();
            using (var cm = new ConnectionManager())
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    foreach (var id in uniqueIds)
                    {
                        var ent = tr.GetObject(id, OpenMode.ForRead, false) as Entity;
                        if (ent == null || ent.IsErased) continue;
                        var ports = GetPortsInternal(ent, PortType.Static, true);
                        try
                        {
                            foreach (var p in ports)
                            {
                                var raw = p.RawPort as Port;
                                if (raw == null) continue;
                                using (var pair = CreatePair(id, raw, false))
                                {
                                    if (!CheckIsConnected(cm, pair))
                                    {
                                        int lg = GetLineGroupId(id);
                                        openEndpoints.Add(new OpenPortEndpoint
                                        {
                                            PartId = id,
                                            PortName = p.Name,
                                            Position = p.Position,
                                            Direction = p.Direction,
                                            LineGroupId = lg >= 0 ? lg : defaultLineGroupId
                                        });
                                    }
                                }
                            }
                        }
                        finally
                        {
                            DisposePorts(ports);
                        }
                    }
                    tr.Commit();
                }
            }

            if (openEndpoints.Count < 2) return;

            var matched = new bool[openEndpoints.Count];
            for (int i = 0; i < openEndpoints.Count; i++)
            {
                if (matched[i]) continue;
                var a = openEndpoints[i];
                int bestIdx = -1;
                double bestDist = 1.001;
                for (int j = i + 1; j < openEndpoints.Count; j++)
                {
                    if (matched[j]) continue;
                    var b = openEndpoints[j];
                    if (a.PartId == b.PartId) continue;
                    double d = a.Position.DistanceTo(b.Position);
                    if (d <= bestDist)
                    {
                        bestDist = d;
                        bestIdx = j;
                    }
                }
                if (bestIdx < 0) continue;

                matched[i] = true;
                matched[bestIdx] = true;
                var target = openEndpoints[bestIdx];
                var link = new NeighborLink
                {
                    SelfPortName = a.PortName,
                    SelfPortPosition = a.Position,
                    NeighborId = target.PartId,
                    NeighborPortName = target.PortName,
                    NeighborPortPosition = target.Position,
                    NeighborPortDirection = target.Direction,
                    ConnectorId = ObjectId.Null,
                    ConnectorSelfPortName = string.Empty,
                    ConnectorNeighborPortName = string.Empty
                };

                string connErr;
                int lg = a.LineGroupId >= 0 ? a.LineGroupId : (target.LineGroupId >= 0 ? target.LineGroupId : defaultLineGroupId);
                if (TryConnectPorts(db, a.PartId, link, lg, out connErr))
                {
                    repairedCount++;
                    if (log != null)
                    {
                        log(string.Format(CultureInfo.InvariantCulture,
                            "AUDIT_REPAIR_OK {0}:{1} <-> {2}:{3} dist={4:0.###}",
                            a.PartId, a.PortName, target.PartId, target.PortName, bestDist));
                    }
                }
                else
                {
                    stillDisconnectedCount++;
                    if (log != null)
                    {
                        log(string.Format(CultureInfo.InvariantCulture,
                            "AUDIT_REPAIR_FAIL {0}:{1} <-> {2}:{3} dist={4:0.###} err={5}",
                            a.PartId, a.PortName, target.PartId, target.PortName, bestDist, connErr));
                    }
                }
            }
        }

        public static string DescribePartIdentity(Database db, ObjectId id)
        {
            var sb = new StringBuilder();
            sb.Append("id=").Append(id);
            try
            {
                var dlm = GetDataLinksManager(db);
                if (dlm != null)
                {
                    try { sb.Append(" class=").Append(dlm.GetObjectClassname(id)); } catch (Exception e) { sb.Append(" classERR=").Append(UnwrapError(e)); }
                    try { sb.Append(" row=").Append(dlm.FindAcPpRowId(id)); } catch (Exception e) { sb.Append(" rowERR=").Append(UnwrapError(e)); }
                }
            }
            catch (Exception e) { sb.Append(" dlmERR=").Append(UnwrapError(e)); }
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(id, OpenMode.ForRead, false) as Entity;
                    if (ent != null)
                    {
                        sb.Append(" entity=").Append(ent.GetType().FullName);
                        var part = ent as Autodesk.ProcessPower.PnP3dObjects.Part;
                        if (part != null)
                        {
                            using (var psp = part.PartSizeProperties)
                            {
                                if (psp != null)
                                {
                                    sb.Append(" Name=").Append(psp.Name);
                                    sb.Append(" Type=").Append(psp.Type);
                                    sb.Append(" Spec=").Append(psp.Spec);
                                    sb.Append(" Definition=").Append(psp.Definition);
                                }
                                else sb.Append(" psp=null");
                            }
                        }
                    }
                    tr.Commit();
                }
            }
            catch (Exception e) { sb.Append(" entERR=").Append(UnwrapError(e)); }
            return sb.ToString();
        }

        public static int GetConnectionCount(object cmObj, ObjectId partId)
        {
            var cm = cmObj as ConnectionManager;
            if (cm == null || partId.IsNull || partId.IsErased) return 0;
            ConnectionCollection conns = null;
            try
            {
                conns = cm.GetConnections(partId);
                if (conns == null) return 0;
                int count = 0;
                foreach (Connection item in conns)
                {
                    if (item != null)
                    {
                        count++;
                        SafeDispose(item);
                    }
                }
                return count;
            }
            catch { return 0; }
            finally
            {
                SafeDispose(conns);
            }
        }

        public static void SaveDataLinksChanges(Database db)
        {
            // Plant 3D 项目图纸的数据行变更随 AutoCAD 事务与 DWG 保存自动同步；
            // 此处不强行调 AcceptChanges()，以保持 UNDO 回滚时图面与 DataLinks 一致。
        }

        private static void TryAddOrSetPropValue(NonSpecPart psp, string propName, object value)
        {
            if (psp == null || string.IsNullOrEmpty(propName)) return;
            try
            {
                psp.AddPropValue(propName, value);
                return;
            }
            catch { }
            try { psp.SetPropValue(propName, value); } catch { }
        }

        public static int TryReconnectNeighbors(
            Database db,
            ObjectId newPartId,
            IList<NeighborLink> neighbors,
            int lineGroupId,
            out List<string> warnings)
        {
            warnings = new List<string>();
            if (neighbors == null || neighbors.Count == 0) return 0;
            int reconnected = 0;
            for (int i = 0; i < neighbors.Count; i++)
            {
                var nb = neighbors[i];
                string connErr;
                if (TryConnectPorts(db, newPartId, nb, lineGroupId, out connErr))
                {
                    reconnected++;
                }
                else
                {
                    warnings.Add("(" + nb.NeighborPortName + "): " + connErr);
                }
            }
            return reconnected;
        }

        public static bool PortsMatchEndpoints(IList<PortInfo> ports, Point3d p1, Point3d p2, double tol)
        {
            if (ports == null || ports.Count < 2) return false;
            for (int i = 0; i < ports.Count; i++)
            {
                for (int j = i + 1; j < ports.Count; j++)
                {
                    var a = ports[i].Position;
                    var b = ports[j].Position;
                    if ((a.DistanceTo(p1) <= tol && b.DistanceTo(p2) <= tol) ||
                        (a.DistanceTo(p2) <= tol && b.DistanceTo(p1) <= tol))
                    {
                        return true;
                    }
                }
            }
            return false;
        }

        public static bool PortsMatchPositions(IList<PortInfo> ports, IList<Point3d> targetPositions, double tol)
        {
            if (ports == null || targetPositions == null || targetPositions.Count == 0) return false;
            if (ports.Count < targetPositions.Count) return false;

            var used = new bool[ports.Count];
            for (int t = 0; t < targetPositions.Count; t++)
            {
                var target = targetPositions[t];
                int bestIdx = -1;
                double bestDist = double.MaxValue;
                for (int p = 0; p < ports.Count; p++)
                {
                    if (used[p]) continue;
                    var d = ports[p].Position.DistanceTo(target);
                    if (d <= tol && d < bestDist)
                    {
                        bestDist = d;
                        bestIdx = p;
                    }
                }
                if (bestIdx < 0) return false;
                used[bestIdx] = true;
            }
            return true;
        }

        private static bool CheckIsConnected(ConnectionManager cm, Pair pair)
        {
            if (cm == null || pair == null) return false;
            try
            {
                if (cm.IsConnected(pair)) return true;
            }
            catch (Exception ex)
            {
                Diag("CHECK_ISCONNECTED_ERR " + UnwrapError(ex));
            }
            try
            {
                using (var other = cm.GetConnectedPairAt(pair))
                {
                    if (other != null && !other.ObjectId.IsNull && !other.IsUnresolved)
                    {
                        return true;
                    }
                }
            }
            catch { }
            return false;
        }

        private static Pair CreatePair(ObjectId objId, Port port, bool withPpObjectId)
        {
            var pair = new Pair
            {
                ObjectId = objId,
                Port = port
            };
            if (withPpObjectId)
            {
                try
                {
                    var doc = AcadApp.DocumentManager.MdiActiveDocument;
                    var db = doc == null ? null : doc.Database;
                    if (db != null)
                    {
                        var dlm = GetDataLinksManager(db);
                        if (dlm != null)
                        {
                            pair.PpObjectId = dlm.MakeAcPpObjectId(objId);
                        }
                    }
                }
                catch { }
            }
            return pair;
        }

        private static DataLinksManager GetDataLinksManager(Database db)
        {
            // 首选当前 Plant 3D 项目的 Piping DataLinksManager，避免独立空 DWG 库与项目 Piping.dcf 隔离
            try
            {
                var curProj = PlantApplication.CurrentProject;
                if (curProj != null && curProj.ProjectParts != null)
                {
                    var pipingPart = curProj.ProjectParts["Piping"];
                    if (pipingPart != null && pipingPart.DataLinksManager != null)
                    {
                        if (!_loggedDlmSource)
                        {
                            _loggedDlmSource = true;
                            Diag("DLM_SOURCE=Project.Piping");
                        }
                        return pipingPart.DataLinksManager;
                    }
                }
            }
            catch (Exception ex)
            {
                Diag("DLM_PROJECT_ERR " + UnwrapError(ex));
            }

            var dbDlm = db == null ? null : DataLinksManager.GetManager(db);
            if (dbDlm != null && !_loggedDlmSource)
            {
                _loggedDlmSource = true;
                Diag("DLM_SOURCE=Database");
            }
            return dbDlm;
        }
    }
}
