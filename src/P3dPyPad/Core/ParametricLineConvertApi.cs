using System;
using System.Collections;
using System.Collections.Generic;
using System.Collections.Specialized;
using System.Globalization;
using System.IO;
using System.Reflection;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;

namespace P3dPyPad
{
    /// <summary>
    /// Plant 3D 2019-2027 通用参数化管线/桥架转换与翻转反射 API 封装。
    /// 零编译期 Plant 3D DLL 依赖，所有反射异常均解包 TargetInvocationException 并通过 out string error 返回。
    /// 兼容 net472 (C# 7.3) 与 net8.0-windows。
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

        private static Assembly _objectsAsm;
        private static Assembly _pipeUiAsm;
        private static Assembly _dataLinksAsm;
        private static Assembly _dataLinks3dAsm;
        private static Assembly _acpUtilsAsm;

        public static bool EnsureLoaded(out string error)
        {
            error = null;
            _objectsAsm = _objectsAsm ?? FindOrLoadPlantAssembly("PnP3dObjectsMgd");
            _pipeUiAsm = _pipeUiAsm ?? FindOrLoadPlantAssembly("PnP3dPipeUI");
            _dataLinksAsm = _dataLinksAsm ?? FindOrLoadPlantAssembly("PnPDataLinks");
            _dataLinks3dAsm = _dataLinks3dAsm ?? FindOrLoadPlantAssembly("PnP3dDataLinkManager");
            _acpUtilsAsm = _acpUtilsAsm ?? FindOrLoadPlantAssembly("PnP3dACPUtils");

            if (_objectsAsm == null || _pipeUiAsm == null || _dataLinksAsm == null || _dataLinks3dAsm == null)
            {
                var missing = new List<string>();
                if (_objectsAsm == null) missing.Add("PnP3dObjectsMgd");
                if (_pipeUiAsm == null) missing.Add("PnP3dPipeUI");
                if (_dataLinksAsm == null) missing.Add("PnPDataLinks");
                if (_dataLinks3dAsm == null) missing.Add("PnP3dDataLinkManager");
                error = "缺少 Plant 3D 程序集: " + string.Join(", ", missing.ToArray());
                return false;
            }
            return true;
        }

        private static Assembly FindOrLoadPlantAssembly(string simpleName)
        {
            foreach (var loaded in AppDomain.CurrentDomain.GetAssemblies())
            {
                try
                {
                    if (string.Equals(loaded.GetName().Name, simpleName, StringComparison.OrdinalIgnoreCase))
                        return loaded;
                }
                catch { }
            }

            var baseDir = AppDomain.CurrentDomain.BaseDirectory ?? string.Empty;
            var candidates = new[]
            {
                Path.Combine(baseDir, simpleName + ".dll"),
                Path.Combine(baseDir, "PLNT3D", simpleName + ".dll"),
            };
            foreach (var path in candidates)
            {
                if (!File.Exists(path)) continue;
                try { return Assembly.LoadFrom(path); }
                catch { }
            }
            return null;
        }

        private static Type ResolveType(string fullName, params Assembly[] preferred)
        {
            if (preferred != null)
            {
                foreach (var asm in preferred)
                {
                    if (asm == null) continue;
                    var t = asm.GetType(fullName, false);
                    if (t != null) return t;
                }
            }
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                try
                {
                    var t = asm.GetType(fullName, false);
                    if (t != null) return t;
                }
                catch { }
            }
            return null;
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

        internal static void Diag(string message)
        {
            try
            {
                var path = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "p3dpypad_convert_api.log");
                System.IO.File.AppendAllText(path, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " " + message + Environment.NewLine);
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

        /// <summary>
        /// 将几何参数串中的指定参数改写为新值；若原串不含该参数则追加。
        /// </summary>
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

        /// <summary>
        /// 批量改写几何参数串中的多个参数；若原串不含某些参数则追加。
        /// </summary>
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
            if (partSizeProps == null) return string.Empty;
            try
            {
                var t = partSizeProps.GetType();
                var defProp = t.GetProperty("Definition", BindingFlags.Public | BindingFlags.Instance);
                if (defProp != null)
                {
                    var val = Convert.ToString(defProp.GetValue(partSizeProps, null), CultureInfo.InvariantCulture);
                    if (!string.IsNullOrWhiteSpace(val)) return val.Trim();
                }
            }
            catch { }
            return string.Empty;
        }

        public static bool SetPartDefinition(object partSizeProps, string definition, out string error)
        {
            error = null;
            if (partSizeProps == null)
            {
                error = "PartSizeProperties 为空";
                return false;
            }
            try
            {
                var t = partSizeProps.GetType();
                bool wroteAny = false;
                var defProp = t.GetProperty("Definition", BindingFlags.Public | BindingFlags.Instance);
                if (defProp != null && defProp.CanWrite)
                {
                    defProp.SetValue(partSizeProps, definition, null);
                    wroteAny = true;
                }

                try
                {
                    var setMethod = t.GetMethod("SetPropValue", BindingFlags.Public | BindingFlags.Instance,
                        null, new[] { typeof(string), typeof(object) }, null);
                    if (setMethod != null)
                    {
                        setMethod.Invoke(partSizeProps, new object[] { "ContentGeometryParamDefinition", definition });
                        wroteAny = true;
                    }
                }
                catch { }

                if (!wroteAny)
                {
                    error = "无法写入 PartSizeProperties.Definition";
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

        public static object GetPropValue(object partSizeProps, string propName)
        {
            if (partSizeProps == null || string.IsNullOrEmpty(propName)) return null;
            try
            {
                var m = partSizeProps.GetType().GetMethod("PropValue", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(string) }, null);
                if (m != null)
                {
                    return m.Invoke(partSizeProps, new object[] { propName });
                }
            }
            catch { }
            return null;
        }

        public static object GetPartProps(Entity ent)
        {
            if (ent == null) return null;
            try
            {
                var prop = ent.GetType().GetProperty("PartSizeProperties", BindingFlags.Public | BindingFlags.Instance);
                return prop == null ? null : prop.GetValue(ent, null);
            }
            catch
            {
                return null;
            }
        }

        public static string GetObjectClassName(Database db, ObjectId id)
        {
            if (db == null || id.IsNull) return string.Empty;
            try
            {
                string err;
                if (!EnsureLoaded(out err)) return string.Empty;
                var dlm = GetDataLinksManager(db);
                if (dlm == null) return string.Empty;
                var gc = dlm.GetType().GetMethod("GetObjectClassname", BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(ObjectId) }, null);
                if (gc == null) return string.Empty;
                return Convert.ToString(gc.Invoke(dlm, new object[] { id }), CultureInfo.InvariantCulture) ?? string.Empty;
            }
            catch { return string.Empty; }
        }

        public static string GetPartTemplate(Database db, Entity ent)
        {
            var t = GetEntityPropertyText(db, ent, "ContentGeometryTemplate");
            if (!string.IsNullOrEmpty(t)) return t;

            // AutoCAD 2026 (.NET 8) 下不可调用 PartSizeProperties.PropValue()（原生 AcPpValue 闪退）；
            // 改用强类型 CLR 属性 Name（通常即为脚本模板名）或 SymbolId 对应的块名识别
            object psp = null;
            try
            {
                psp = GetPartProps(ent);
                if (psp != null)
                {
                    var nameProp = psp.GetType().GetProperty("Name", BindingFlags.Public | BindingFlags.Instance);
                    var nameVal = nameProp == null ? null : Convert.ToString(nameProp.GetValue(psp, null), CultureInfo.InvariantCulture);
                    if (!string.IsNullOrWhiteSpace(nameVal)) return nameVal.Trim();
                }
            }
            catch { }
            finally
            {
                SafeDispose(psp);
            }

            if (db != null && ent != null)
            {
                try
                {
                    var symProp = ent.GetType().GetProperty("SymbolId", BindingFlags.Public | BindingFlags.Instance);
                    var symVal = symProp == null ? null : symProp.GetValue(ent, null);
                    if (symVal is ObjectId && !((ObjectId)symVal).IsNull)
                    {
                        using (var tr = db.TransactionManager.StartTransaction())
                        {
                            var btr = tr.GetObject((ObjectId)symVal, OpenMode.ForRead, false) as BlockTableRecord;
                            if (btr != null && !string.IsNullOrWhiteSpace(btr.Name))
                            {
                                tr.Commit();
                                return btr.Name.Trim();
                            }
                            tr.Commit();
                        }
                    }
                }
                catch { }
            }
            return string.Empty;
        }

        /// <summary>
        /// 读取实体所属等级库名称（Spec），先查 PartSizeProperties，再回退 DataLinksManager.GetProperties。
        /// </summary>
        public static string GetPartSpecName(Database db, Entity ent)
        {
            return GetEntityPropertyText(db, ent, "Spec");
        }

        /// <summary>
        /// 读取实体所有静态端口的 EndType（去重、忽略空值）。
        /// </summary>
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
                    if (seen.Add(trimmed))
                    {
                        result.Add(trimmed);
                    }
                }
            }
            return result;
        }

        private static string GetEntityPropertyText(Database db, Entity ent, string propName)
        {
            if (ent == null || string.IsNullOrEmpty(propName)) return string.Empty;

            // 优先使用 DataLinksManager 纯托管属性查询：规避 AutoCAD 2026 (.NET 8) 下
            // PartSizeProperties.PropValue() 触发原生 AcPpValue 拷贝构造 AccessViolationException 闪退
            if (db != null && !ent.ObjectId.IsNull)
            {
                try
                {
                    string err;
                    if (EnsureLoaded(out err))
                    {
                        var dlm = GetDataLinksManager(db);
                        if (dlm != null)
                        {
                            var names = new StringCollection();
                            names.Add(propName);
                            var getProps = dlm.GetType().GetMethod("GetProperties", BindingFlags.Public | BindingFlags.Instance,
                                null, new[] { typeof(ObjectId), typeof(StringCollection), typeof(bool) }, null);
                            if (getProps != null)
                            {
                                var vals = getProps.Invoke(dlm, new object[] { ent.ObjectId, names, true }) as StringCollection;
                                if (vals != null && vals.Count > 0 && !string.IsNullOrWhiteSpace(vals[0]))
                                {
                                    return vals[0].Trim();
                                }
                            }
                        }
                    }
                }
                catch { }
            }

            // 兜底仅读取强类型 CLR 属性，不再调用易触发原生 AV 闪退的 PartSizeProperties.PropValue
            object psp = null;
            try
            {
                psp = GetPartProps(ent);
                if (psp != null)
                {
                    var prop = psp.GetType().GetProperty(propName, BindingFlags.Public | BindingFlags.Instance | BindingFlags.IgnoreCase);
                    if (prop != null)
                    {
                        var pv = Convert.ToString(prop.GetValue(psp, null), CultureInfo.InvariantCulture);
                        if (!string.IsNullOrWhiteSpace(pv)) return pv.Trim();
                    }
                }
            }
            catch { }
            finally
            {
                SafeDispose(psp);
            }
            return string.Empty;
        }

        public static List<PortInfo> GetStaticPorts(Entity ent)
        {
            var result = new List<PortInfo>();
            if (ent == null) return result;
            try
            {
                var t = ent.GetType();
                MethodInfo getPorts = null;
                foreach (var m in t.GetMethods(BindingFlags.Public | BindingFlags.Instance))
                {
                    if (m.Name != "GetPorts") continue;
                    var ps = m.GetParameters();
                    if (ps.Length == 1 && ps[0].ParameterType.IsEnum)
                    {
                        getPorts = m;
                        break;
                    }
                }
                if (getPorts == null) return result;

                var portTypeEnum = getPorts.GetParameters()[0].ParameterType;
                object staticVal = Enum.IsDefined(portTypeEnum, "Static")
                    ? Enum.Parse(portTypeEnum, "Static")
                    : Enum.ToObject(portTypeEnum, 0);

                var ports = getPorts.Invoke(ent, new[] { staticVal }) as IEnumerable;
                if (ports == null) return result;

                foreach (var port in ports)
                {
                    if (port == null) continue;
                    var info = ReadPortInfo(port);
                    if (info != null) result.Add(info);
                }
            }
            catch { }
            return result;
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
                        result = GetStaticPorts(ent);
                    }
                    tr.Commit();
                }
            }
            catch { }
            return result;
        }

        private static PortInfo ReadPortInfo(object port)
        {
            if (port == null) return null;
            var pt = port.GetType();
            var posObj = pt.GetProperty("Position", BindingFlags.Public | BindingFlags.Instance)?.GetValue(port, null);
            var dirObj = pt.GetProperty("Direction", BindingFlags.Public | BindingFlags.Instance)?.GetValue(port, null);
            if (!(posObj is Point3d)) return null;

            var nameObj = pt.GetProperty("Name", BindingFlags.Public | BindingFlags.Instance)?.GetValue(port, null);
            var endObj = pt.GetProperty("EndType", BindingFlags.Public | BindingFlags.Instance)?.GetValue(port, null);

            return new PortInfo
            {
                Name = Convert.ToString(nameObj, CultureInfo.InvariantCulture) ?? string.Empty,
                Position = (Point3d)posObj,
                Direction = dirObj is Vector3d ? (Vector3d)dirObj : Vector3d.XAxis,
                EndType = Convert.ToString(endObj, CultureInfo.InvariantCulture) ?? string.Empty,
                RawPort = port
            };
        }

        public static bool TryGetNeighbor(ObjectId selfId, PortInfo selfPort, out NeighborLink link, out string error)
        {
            link = null;
            error = null;
            if (selfId.IsNull || selfPort == null || selfPort.RawPort == null)
            {
                return false;
            }
            try
            {
                if (!EnsureLoaded(out error)) return false;
                var pair = CreatePair(selfId, selfPort.RawPort, out error);
                if (pair == null) return false;

                var cm = CreateConnectionManager(out error);
                if (cm == null) return false;

                var getConn = cm.GetType().GetMethod("GetConnectedPairAt", BindingFlags.Public | BindingFlags.Instance);
                if (getConn == null)
                {
                    error = "未找到 ConnectionManager.GetConnectedPairAt";
                    return false;
                }

                var other = getConn.Invoke(cm, new[] { pair });
                if (other == null) return false;

                var otherType = other.GetType();
                var unresProp = otherType.GetProperty("IsUnresolved", BindingFlags.Public | BindingFlags.Instance);
                if (unresProp != null)
                {
                    var isUnresolved = unresProp.GetValue(other, null);
                    if (isUnresolved is bool && (bool)isUnresolved) return false;
                }

                var oidObj = otherType.GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.GetValue(other, null);
                if (!(oidObj is ObjectId)) return false;
                var neighborId = (ObjectId)oidObj;
                if (neighborId.IsNull || neighborId.IsErased || neighborId == selfId) return false;

                var neighborPortObj = otherType.GetProperty("Port", BindingFlags.Public | BindingFlags.Instance)?.GetValue(other, null);
                var neighborPort = ReadPortInfo(neighborPortObj);
                if (neighborPort == null) return false;

                // Plant 3D 连接链是 零件--Connection--Connector--Connection--零件（或直接 Connection 到对端）。
                // GetConnectedPairAt 可能返回中间 Connector 实体：沿 Connection 链找到真正对端零件并保留 ConnectorId。
                ObjectId connectorId = ObjectId.Null;
                string connectorSelfPortName = string.Empty;
                string connectorNbPortName = string.Empty;
                try
                {
                    var doc = Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument;
                    var db = doc == null ? null : doc.Database;
                    if (db != null)
                    {
                        Entity nbEnt = null;
                        using (var tr = db.TransactionManager.StartTransaction())
                        {
                            nbEnt = tr.GetObject(neighborId, OpenMode.ForRead, false) as Entity;
                            tr.Commit();
                        }
                        if (nbEnt != null && nbEnt.GetType().FullName.IndexOf("Connector", StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            connectorId = neighborId;
                            connectorSelfPortName = neighborPort.Name;
                            var resolved = ResolveAcrossConnector(cm, selfId, connectorId);
                            if (resolved != null)
                            {
                                var nbEntityId = (ObjectId)resolved[0];
                                var nbPortObj = resolved[1];
                                var connNbPortObj = resolved.Count > 2 ? resolved[2] : null;
                                var nbPort = ReadPortInfo(nbPortObj);
                                var connNbPort = ReadPortInfo(connNbPortObj);
                                if (connNbPort != null) connectorNbPortName = connNbPort.Name;
                                if (!nbEntityId.IsNull && !nbEntityId.IsErased && nbPort != null)
                                {
                                    neighborId = nbEntityId;
                                    neighborPort = nbPort;
                                }
                                else
                                {
                                    return false;
                                }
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
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        private static List<object> ResolveAcrossConnector(object cm, ObjectId selfId, ObjectId connectorId)
        {
            // 返回 [对端零件 ObjectId, 对端零件上的 Port 对象]
            try
            {
                var cmType = cm.GetType();
                var getConns = cmType.GetMethod("GetConnections", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(ObjectId) }, null);
                if (getConns == null) return null;
                var conns = getConns.Invoke(cm, new object[] { connectorId }) as IEnumerable;
                if (conns == null) return null;
                List<object> candidate = null;
                foreach (var c in conns)
                {
                    if (c == null) continue;
                    var ct = c.GetType();
                    var id1 = ct.GetProperty("ObjectId1", BindingFlags.Public | BindingFlags.Instance)?.GetValue(c, null);
                    var id2 = ct.GetProperty("ObjectId2", BindingFlags.Public | BindingFlags.Instance)?.GetValue(c, null);
                    var p1 = ct.GetProperty("Port1", BindingFlags.Public | BindingFlags.Instance)?.GetValue(c, null);
                    var p2 = ct.GetProperty("Port2", BindingFlags.Public | BindingFlags.Instance)?.GetValue(c, null);
                    if (id1 is ObjectId && id2 is ObjectId)
                    {
                        var oid1 = (ObjectId)id1;
                        var oid2 = (ObjectId)id2;
                        bool firstIsConnector = oid1 == connectorId;
                        bool secondIsConnector = oid2 == connectorId;
                        if (firstIsConnector && oid2 != selfId && !oid2.IsNull && !oid2.IsErased && p2 != null)
                            candidate = new List<object> { oid2, p2, p1 };
                        else if (secondIsConnector && oid1 != selfId && !oid1.IsNull && !oid1.IsErased && p1 != null)
                            candidate = new List<object> { oid1, p1, p2 };
                    }
                }
                return candidate;
            }
            catch { return null; }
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
                        selfPorts = GetStaticPorts(ent);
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
            return neighbors;
        }

        public static int GetLineGroupId(ObjectId objId)
        {
            if (objId.IsNull) return -1;
            try
            {
                string err;
                if (!EnsureLoaded(out err)) return -1;
                var tagType = ResolveType("Autodesk.ProcessPower.PnP3dTagUtil.PnP3dTagFormat", _pipeUiAsm, _objectsAsm);
                if (tagType == null) return -1;
                var m = tagType.GetMethod("lineGroupIdFromObjId", BindingFlags.Public | BindingFlags.Static,
                    null, new[] { typeof(ObjectId) }, null);
                if (m == null) return -1;
                var val = m.Invoke(null, new object[] { objId });
                return val == null ? -1 : Convert.ToInt32(val, CultureInfo.InvariantCulture);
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
                var t = ent.GetType();
                var posObj = t.GetProperty("Position", BindingFlags.Public | BindingFlags.Instance)?.GetValue(ent, null);
                var xObj = t.GetProperty("XAxis", BindingFlags.Public | BindingFlags.Instance)?.GetValue(ent, null);
                var zObj = t.GetProperty("ZAxis", BindingFlags.Public | BindingFlags.Instance)?.GetValue(ent, null);

                if (posObj is Point3d && xObj is Vector3d && zObj is Vector3d)
                {
                    var xVec = (Vector3d)xObj;
                    var zVec = (Vector3d)zObj;
                    if (xVec.Length > 1e-6 && zVec.Length > 1e-6)
                    {
                        placement = new PlacementInfo
                        {
                            Position = (Point3d)posObj,
                            XAxis = xVec.GetNormal(),
                            ZAxis = zVec.GetNormal()
                        };
                        return true;
                    }
                }

                // 兜底：通过 Ecs (Matrix3d) 提取原点与 X/Z 轴（避免编译期访问 Matrix3d.CoordinateSystem）
                var ecsObj = t.GetProperty("Ecs", BindingFlags.Public | BindingFlags.Instance)?.GetValue(ent, null);
                if (ecsObj is Matrix3d)
                {
                    var ecs = (Matrix3d)ecsObj;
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
            object adder = null;
            try
            {
                if (!EnsureLoaded(out error)) return false;
                if (db == null) { error = "Database 为空"; return false; }
                if (partSizeProps == null) { error = "PartSizeProperties 为空"; return false; }
                if (xAxis.Length < 1e-6) { error = "XAxis 长度为 0"; return false; }

                var xNorm = xAxis.GetNormal();
                var zSeed = zAxis.Length > 1e-6 ? zAxis.GetNormal() : Vector3d.ZAxis;
                if (Math.Abs(xNorm.DotProduct(zSeed)) > 0.999)
                {
                    zSeed = Math.Abs(xNorm.DotProduct(Vector3d.ZAxis)) > 0.999 ? Vector3d.XAxis : Vector3d.ZAxis;
                }
                var yNorm = zSeed.CrossProduct(xNorm).GetNormal();
                var zOrtho = xNorm.CrossProduct(yNorm).GetNormal();

                // 1. ContentManager.GetContentManager().GetSymbol(partSizeProps, db)
                var cmType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.ContentManager", _objectsAsm);
                if (cmType == null) { error = "未找到 ContentManager"; return false; }
                var getCm = cmType.GetMethod("GetContentManager", BindingFlags.Public | BindingFlags.Static, null, Type.EmptyTypes, null);
                if (getCm == null) { error = "未找到 ContentManager.GetContentManager()"; return false; }
                var cm = getCm.Invoke(null, null);
                if (cm == null) { error = "ContentManager.GetContentManager() 返回空"; return false; }

                MethodInfo getSymbol = null;
                foreach (var m in cmType.GetMethods(BindingFlags.Public | BindingFlags.Instance))
                {
                    if (m.Name != "GetSymbol") continue;
                    var ps = m.GetParameters();
                    if (ps.Length == 2 && ps[0].ParameterType.IsInstanceOfType(partSizeProps) && ps[1].ParameterType == typeof(Database))
                    {
                        getSymbol = m;
                        break;
                    }
                }
                if (getSymbol == null) { error = "未找到 ContentManager.GetSymbol(PartSizeProperties, Database)"; return false; }

                var symObj = getSymbol.Invoke(cm, new object[] { partSizeProps, db });
                if (!(symObj is ObjectId) || ((ObjectId)symObj).IsNull)
                {
                    error = "ContentManager.GetSymbol 返回空 ObjectId";
                    return false;
                }
                var symbolId = (ObjectId)symObj;

                // 2. new PipeInlineAsset() -> SymbolId / Position / SetOrientation
                var assetType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.PipeInlineAsset", _objectsAsm);
                if (assetType == null) { error = "未找到 PipeInlineAsset"; return false; }
                var asset = Activator.CreateInstance(assetType);
                assetType.GetProperty("SymbolId", BindingFlags.Public | BindingFlags.Instance)?.SetValue(asset, symbolId, null);
                assetType.GetProperty("Position", BindingFlags.Public | BindingFlags.Instance)?.SetValue(asset, position, null);

                var setOrient = assetType.GetMethod("SetOrientation", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(Vector3d), typeof(Vector3d) }, null);
                if (setOrient != null)
                {
                    var okOrient = setOrient.Invoke(asset, new object[] { xNorm, zOrtho });
                    if (okOrient is bool && !(bool)okOrient)
                    {
                        error = "PipeInlineAsset.SetOrientation 返回 false";
                        SafeDispose(asset);
                        return false;
                    }
                }

                // 3. DataLinksManager -> DataLinksManager3d -> PipingObjectAdder.Add(part, asset)
                var dlm = GetDataLinksManager(db);
                if (dlm == null) { error = "无法获取 DataLinksManager"; SafeDispose(asset); return false; }
                var dlm3d = GetDataLinksManager3d(dlm);
                if (dlm3d == null) { error = "无法获取 DataLinksManager3d"; SafeDispose(asset); return false; }

                var adderType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.PipingObjectAdder", _objectsAsm);
                if (adderType == null) { error = "未找到 PipingObjectAdder"; SafeDispose(asset); return false; }

                ConstructorInfo adderCtor = null;
                foreach (var c in adderType.GetConstructors(BindingFlags.Public | BindingFlags.Instance))
                {
                    var ps = c.GetParameters();
                    if (ps.Length == 2 && ps[0].ParameterType.IsInstanceOfType(dlm3d) && ps[1].ParameterType == typeof(Database))
                    {
                        adderCtor = c;
                        break;
                    }
                }
                if (adderCtor == null) { error = "未找到 PipingObjectAdder(DataLinksManager3d, Database)"; SafeDispose(asset); return false; }

                var beforeIds = new HashSet<ObjectId>(PlantSpecTest.GetModelSpaceIds(db));
                adder = adderCtor.Invoke(new object[] { dlm3d, db });
                if (lineGroupId >= 0)
                {
                    try
                    {
                        adderType.GetProperty("LineGroupId", BindingFlags.Public | BindingFlags.Instance)?.SetValue(adder, lineGroupId, null);
                    }
                    catch { }
                }

                MethodInfo addMethod = null;
                foreach (var m in adderType.GetMethods(BindingFlags.Public | BindingFlags.Instance))
                {
                    if (m.Name != "Add") continue;
                    var ps = m.GetParameters();
                    if (ps.Length == 2 && ps[0].ParameterType.IsInstanceOfType(partSizeProps) && ps[1].ParameterType.IsInstanceOfType(asset))
                    {
                        addMethod = m;
                        break;
                    }
                }
                if (addMethod == null) { error = "未找到 PipingObjectAdder.Add(PartSizeProperties, PipeInlineAsset)"; SafeDispose(asset); return false; }

                using (var tr = db.TransactionManager.StartTransaction())
                {
                    addMethod.Invoke(adder, new object[] { partSizeProps, asset });
                    var dbObj = asset as DBObject;
                    if (dbObj != null && dbObj.ObjectId.IsNull)
                    {
                        try { tr.AddNewlyCreatedDBObject(dbObj, true); } catch { }
                    }
                    tr.Commit();
                }

                var entAsset = asset as Entity;
                if (entAsset != null && !entAsset.ObjectId.IsNull)
                {
                    newId = entAsset.ObjectId;
                }
                else
                {
                    var oidVal = assetType.GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.GetValue(asset, null);
                    if (oidVal is ObjectId) newId = (ObjectId)oidVal;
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
                SafeDispose(adder);
            }
        }

        public static bool TryUpdateParametricLength(ObjectId partId, double length, out string error)
        {
            var updates = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            updates["L"] = length.ToString("0.###", CultureInfo.InvariantCulture);
            return TryUpdateParametricParams(partId, updates, out error);
        }

        public static bool TryUpdateParametricParams(ObjectId partId, IDictionary<string, string> paramValues, out string error)
        {
            error = null;
            if (paramValues == null || paramValues.Count == 0)
            {
                return true;
            }
            object pp = null;
            try
            {
                if (!EnsureLoaded(out error)) return false;
                var ppType = ResolveType("Autodesk.ProcessPower.PnP3dPipeRouting.ParametricPart", _pipeUiAsm, _objectsAsm);
                if (ppType == null) { error = "未找到 ParametricPart"; return false; }
                var ctor = ppType.GetConstructor(BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(ObjectId) }, null);
                if (ctor == null) { error = "未找到 ParametricPart(ObjectId)"; return false; }

                pp = ctor.Invoke(new object[] { partId });
                var paramsProp = ppType.GetProperty("Parameters", BindingFlags.Public | BindingFlags.Instance);
                var paramList = paramsProp == null ? null : paramsProp.GetValue(pp, null);
                var enumerable = paramList as IEnumerable;
                if (enumerable == null) { error = "ParametricPart.Parameters 为空"; return false; }

                int updatedCount = 0;
                foreach (var item in enumerable)
                {
                    if (item == null) continue;
                    var it = item.GetType();
                    var name = Convert.ToString(it.GetProperty("Name", BindingFlags.Public | BindingFlags.Instance)?.GetValue(item, null), CultureInfo.InvariantCulture);
                    if (string.IsNullOrEmpty(name)) continue;
                    string newVal;
                    if (paramValues.TryGetValue(name, out newVal))
                    {
                        it.GetProperty("Value", BindingFlags.Public | BindingFlags.Instance)?.SetValue(item, newVal, null);
                        updatedCount++;
                    }
                }
                if (updatedCount == 0)
                {
                    error = "ParametricPart.Parameters 中未找到匹配参数";
                    return false;
                }

                MethodInfo updateMethod = null;
                foreach (var m in ppType.GetMethods(BindingFlags.Public | BindingFlags.Instance))
                {
                    if (m.Name != "UpdateEntity") continue;
                    var ps = m.GetParameters();
                    if (ps.Length == 2 && ps[0].ParameterType == typeof(ObjectId) && ps[1].ParameterType.IsInstanceOfType(paramList))
                    {
                        updateMethod = m;
                        break;
                    }
                }
                if (updateMethod == null) { error = "未找到 ParametricPart.UpdateEntity(ObjectId, ParameterList)"; return false; }

                var ok = updateMethod.Invoke(pp, new object[] { partId, paramList });
                if (ok is bool && !(bool)ok)
                {
                    error = "ParametricPart.UpdateEntity 返回 false";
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
                SafeDispose(pp);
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
            try
            {
                if (!EnsureLoaded(out error)) return false;
                var cm = CreateConnectionManager(out error);
                if (cm == null) return false;

                var touchedConnectors = new List<ObjectId>();
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(partId, OpenMode.ForWrite, false) as Entity;
                    if (ent == null || ent.IsErased) { tr.Commit(); return true; }
                    var ports = GetStaticPorts(ent);
                    foreach (var p in ports)
                    {
                        string pairErr;
                        var pair = CreatePair(partId, p.RawPort, out pairErr);
                        if (pair == null) continue;
                        ObjectId connId;
                        if (TryDisconnectSinglePair(tr, cm, pair, out connId) && !connId.IsNull && !touchedConnectors.Contains(connId))
                        {
                            touchedConnectors.Add(connId);
                        }
                    }
                    tr.Commit();
                }

                if (eraseOrphanedConnectors && touchedConnectors.Count > 0)
                {
                    foreach (var connId in touchedConnectors)
                    {
                        TryDisconnectAndEraseConnector(db, cm, connId);
                    }
                }
                return true;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        private static bool TryDisconnectSinglePair(Transaction tr, object cm, object pair, out ObjectId connectedEntityId)
        {
            connectedEntityId = ObjectId.Null;
            if (cm == null || pair == null) return false;
            var cmType = cm.GetType();
            var pairType = pair.GetType();
            var isConnected = cmType.GetMethod("IsConnected", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType }, null);
            if (!CheckIsConnected(cm, isConnected, pair)) return false;

            ObjectId selfObjId = ObjectId.Null;
            var selfOidProp = pairType.GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.GetValue(pair, null);
            if (selfOidProp is ObjectId) selfObjId = (ObjectId)selfOidProp;

            object otherPair = null;
            try
            {
                var getConn = cmType.GetMethod("GetConnectedPairAt", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType }, null);
                if (getConn != null) otherPair = getConn.Invoke(cm, new[] { pair });
                if (otherPair != null)
                {
                    var oidObj = otherPair.GetType().GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.GetValue(otherPair, null);
                    if (oidObj is ObjectId) connectedEntityId = (ObjectId)oidObj;
                    if (!connectedEntityId.IsNull && !connectedEntityId.IsErased)
                    {
                        try { tr.GetObject(connectedEntityId, OpenMode.ForWrite, false); } catch { }
                    }
                }
            }
            catch { }

            // AutoCAD Plant 3D 实际仅提供 ConnectionManager.Disconnect(ObjectId, ObjectId)（无 Pair 重载）
            var discIds = cmType.GetMethod("Disconnect", BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(ObjectId), typeof(ObjectId) }, null);
            if (discIds != null && !selfObjId.IsNull && !connectedEntityId.IsNull)
            {
                try
                {
                    discIds.Invoke(cm, new object[] { selfObjId, connectedEntityId });
                    bool stillConn = CheckIsConnected(cm, isConnected, pair);
                    Diag("DISC_IDS " + selfObjId + " <-> " + connectedEntityId + " stillConnected=" + stillConn);
                    return !stillConn;
                }
                catch (Exception ex)
                {
                    Diag("DISC_IDS_ERR " + selfObjId + " <-> " + connectedEntityId + ": " + UnwrapError(ex));
                }
            }

            var disc2 = cmType.GetMethod("Disconnect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType, pairType }, null);
            if (disc2 != null && otherPair != null)
            {
                try
                {
                    disc2.Invoke(cm, new[] { pair, otherPair });
                    return true;
                }
                catch { }
            }

            var disc1 = cmType.GetMethod("Disconnect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType }, null);
            if (disc1 != null)
            {
                try
                {
                    disc1.Invoke(cm, new[] { pair });
                    return true;
                }
                catch { }
            }
            return false;
        }

        private static void TryDisconnectAndEraseConnector(Database db, object cm, ObjectId connectorId)
        {
            if (db == null || cm == null || connectorId.IsNull || connectorId.IsErased) return;
            try
            {
                bool isConnector = false;
                var pairs = new List<object>();
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(connectorId, OpenMode.ForRead, false) as Entity;
                    if (ent != null && !ent.IsErased && ent.GetType().FullName.IndexOf("Connector", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        isConnector = true;
                        var ports = GetAllPorts(ent);
                        foreach (var p in ports)
                        {
                            string pErr;
                            var cPair = CreatePair(connectorId, p.RawPort, out pErr);
                            if (cPair != null) pairs.Add(cPair);
                        }
                    }
                    tr.Commit();
                }
                if (!isConnector) return;

                // 事务外先断开连接，避免 ForWrite 写锁冲突
                foreach (var cPair in pairs)
                {
                    ObjectId unused;
                    TryDisconnectSinglePair(null, cm, cPair, out unused);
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
        }

        /// <summary>
        /// 在不删除现有存活 Connector 的前提下，将旧零件在指定 Connector 上的连接热切换给新零件：
        /// 1) 事务1：ForWrite 断开 oldPartId 与 connectorId（此时 connectorId 另一端仍连着邻居，不会被自动删除）；
        /// 2) 事务2：ForWrite 将 newPartId 对应端口连到 connectorId 的空闲端口；
        /// 3) 提交后校验 newPartId 端口 IsConnected &amp;&amp; GetConnections &gt; 0。
        /// </summary>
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
            try
            {
                if (!EnsureLoaded(out error)) return false;
                var cm = CreateConnectionManager(out error);
                if (cm == null) return false;

                ObjectId connId = neighbor.ConnectorId;
                string newPortName = null;
                string freedConnPortName = neighbor.ConnectorSelfPortName;

                // 1. 定位新件上与旧接口重合的静态端口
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

                // 2. 在事务外断开 oldPartId 与 connId 的连接（避免 ForWrite 写锁冲突；保留 connId 及另一端邻居连接）
                if (!oldPartId.IsErased)
                {
                    var discIds = cm.GetType().GetMethod("Disconnect", BindingFlags.Public | BindingFlags.Instance,
                        null, new[] { typeof(ObjectId), typeof(ObjectId) }, null);
                    if (discIds != null)
                    {
                        try { discIds.Invoke(cm, new object[] { oldPartId, connId }); } catch { }
                    }
                    else
                    {
                        using (var tr = db.TransactionManager.StartTransaction())
                        {
                            var oldEnt = tr.GetObject(oldPartId, OpenMode.ForRead, false) as Entity;
                            if (oldEnt != null && !oldEnt.IsErased)
                            {
                                var oldPorts = GetStaticPorts(oldEnt);
                                PortInfo oldPort = null;
                                double bestDist = double.MaxValue;
                                foreach (var p in oldPorts)
                                {
                                    var d = p.Position.DistanceTo(neighbor.SelfPortPosition);
                                    if (d <= 1.0 && d < bestDist) { bestDist = d; oldPort = p; }
                                }
                                if (oldPort != null)
                                {
                                    string pErr;
                                    var oldPair = CreatePair(oldPartId, oldPort.RawPort, false, out pErr);
                                    if (oldPair != null)
                                    {
                                        ObjectId discOther;
                                        TryDisconnectSinglePair(tr, cm, oldPair, out discOther);
                                    }
                                }
                            }
                            tr.Commit();
                        }
                    }
                }

                if (connId.IsErased)
                {
                    error = "断开旧管后旧 Connector 已被系统自动回收";
                    Diag("HOTSWAP_CONN_ERASED conn=" + connId);
                    return false;
                }

                // 3. 只读事务读取新件与旧 Connector 的端口（随后立即关闭事务，彻底释放对象锁）
                PortInfo newPort = null;
                List<PortInfo> connPorts = null;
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

                    newPort = FindPortByName(newEnt, newPortName);
                    connPorts = GetAllPorts(connEnt);
                    tr.Commit();
                }

                if (newPort == null || connPorts == null || connPorts.Count == 0)
                {
                    error = "热切换时未能获取新件或 Connector 端口";
                    return false;
                }

                // 4. 在事务外调用 ConnectionManager.Connect（底层 C++ 会自行 acdbOpenObject(kForWrite)，
                //    若外层事务已 ForWrite 打开实体，Connect 会遇 eWasOpenForWrite 并静默失败）
                var newPair = CreatePair(newPartId, newPort.RawPort, false, out error);
                if (newPair == null) return false;

                var cmType = cm.GetType();
                var pairType = newPair.GetType();
                var isConnected = cmType.GetMethod("IsConnected", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType }, null);
                var canConnect = cmType.GetMethod("CanConnect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType, pairType }, null);
                var connect = cmType.GetMethod("Connect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType, pairType }, null);
                if (connect == null) { error = "未找到 ConnectionManager.Connect(Pair, Pair)"; return false; }

                // 优先找 freedConnPortName 对应的空闲端口，否则遍历全部空闲端口
                var candidates = new List<KeyValuePair<PortInfo, object>>();
                foreach (var cp in connPorts)
                {
                    string cpErr;
                    var cpPair = CreatePair(connId, cp.RawPort, false, out cpErr);
                    if (cpPair == null || CheckIsConnected(cm, isConnected, cpPair)) continue;
                    var item = new KeyValuePair<PortInfo, object>(cp, cpPair);
                    if (!string.IsNullOrEmpty(freedConnPortName) &&
                        string.Equals(cp.Name, freedConnPortName, StringComparison.OrdinalIgnoreCase))
                    {
                        candidates.Insert(0, item);
                    }
                    else
                    {
                        candidates.Add(item);
                    }
                }

                if (candidates.Count == 0)
                {
                    error = "旧 Connector 上无空闲端口";
                    return false;
                }

                bool connectedAny = false;
                foreach (var cand in candidates)
                {
                    var cpInfo = cand.Key;
                    var cpPair = cand.Value;
                    double portDist = cpInfo == null ? -1.0 : newPort.Position.DistanceTo(cpInfo.Position);
                    double dot = (cpInfo == null || newPort.Direction.Length < 1e-6 || cpInfo.Direction.Length < 1e-6)
                        ? 0.0
                        : newPort.Direction.GetNormal().DotProduct(cpInfo.Direction.GetNormal());
                    int connCntBefore = GetConnectionCount(cm, connId);
                    int newCntBefore = GetConnectionCount(cm, newPartId);
                    bool can = canConnect == null || Convert.ToBoolean(canConnect.Invoke(cm, new[] { newPair, cpPair }), CultureInfo.InvariantCulture);
                    if (!can)
                    {
                        Diag(string.Format(CultureInfo.InvariantCulture,
                            "HOTSWAP_CAN_FALSE new={0}({1}) pos={2:0.#},{3:0.#},{4:0.#} dir={5:0.##},{6:0.##},{7:0.##} vs cp={8}({9}) dist={10:0.###} dot={11:0.###}",
                            newPortName, newPort.EndType, newPort.Position.X, newPort.Position.Y, newPort.Position.Z,
                            newPort.Direction.X, newPort.Direction.Y, newPort.Direction.Z,
                            cpInfo == null ? "?" : cpInfo.Name, cpInfo == null ? "?" : cpInfo.EndType, portDist, dot));
                        continue;
                    }
                    connect.Invoke(cm, new[] { newPair, cpPair });
                    int newCntAfter = GetConnectionCount(cm, newPartId);
                    if (newCntAfter == 0)
                    {
                        connect.Invoke(cm, new[] { cpPair, newPair });
                        newCntAfter = GetConnectionCount(cm, newPartId);
                    }
                    if (newCntAfter == 0)
                    {
                        string pe1, pe2;
                        var newPairPp = CreatePair(newPartId, newPort.RawPort, true, out pe1);
                        var cpPairPp = CreatePair(connId, cpInfo.RawPort, true, out pe2);
                        if (newPairPp != null && cpPairPp != null)
                        {
                            connect.Invoke(cm, new[] { newPairPp, cpPairPp });
                            newCntAfter = GetConnectionCount(cm, newPartId);
                        }
                    }
                    if (newCntAfter == 0)
                    {
                        Diag(string.Format(CultureInfo.InvariantCulture,
                            "HOTSWAP_TRY_CONNECT_FAIL new={0}({1}) vs cp={2}({3}) dist={4:0.###} dot={5:0.###} connCnt={6}->{7} newCnt={8}->{9}",
                            newPortName, newPort.EndType,
                            cpInfo == null ? "?" : cpInfo.Name, cpInfo == null ? "?" : cpInfo.EndType,
                            portDist, dot, connCntBefore, GetConnectionCount(cm, connId), newCntBefore, newCntAfter));
                    }
                    connectedAny = true;
                    break;
                }

                if (!connectedAny)
                {
                    error = string.Format(CultureInfo.InvariantCulture,
                        "ConnectionManager.CanConnect(newSleeve:{0}/{1}, oldConnector:free={2}) 全部返回 false",
                        newPortName, newPort.EndType, candidates.Count);
                    return false;
                }

                // 5. 校验新件端口已真正连通
                if (VerifySinglePortConnected(db, cm, newPartId, newPortName))
                {
                    return true;
                }

                int postNewCnt = GetConnectionCount(cm, newPartId);
                int postConnCnt = GetConnectionCount(cm, connId);
                error = string.Format(CultureInfo.InvariantCulture,
                    "热切换提交后 IsConnected/GetConnections 校验未通过 (postNewCnt={0}, postConnCnt={1})",
                    postNewCnt, postConnCnt);
                Diag("HOTSWAP_VERIFY_FAIL old=" + DescribePartIdentity(db, oldPartId) + " | new=" + DescribePartIdentity(db, newPartId) +
                    " conn=" + connId + " postNewCnt=" + postNewCnt + " postConnCnt=" + postConnCnt);
                return false;
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                Diag("HOTSWAP_ERR new=" + newPartId + " " + error);
                return false;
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
                string loadErr;
                EnsureLoaded(out loadErr);

                // 0. 先通过 ConnectionManager.Disconnect 断开相连端口；
                //    preserveConnectors=true 时保留仍连着邻居的存活 Connector 供后续 A1 复用，
                //    且避免直接 Erase 连带删除旧 Connector（也不使用易报 eCannotBeErasedByCaller 的 RoutingHelper.DisconnectPart）。
                string discErr;
                TryDisconnectAllPorts(db, partId, !preserveConnectors, out discErr);

                // 1. 直接擦除实体（ForWrite + Erase()）
                if (EraseEntityDirect(db, partId, errs)) { TryUnlinkPart(db, partId); return true; }

                // 2. 回退：先解除 DataLinks 数据行再擦除
                TryUnlinkPart(db, partId);
                if (EraseEntityDirect(db, partId, errs)) return true;

                // 3. 回退：先 DisconnectPart 再擦除
                try
                {
                    var rhType = ResolveType("Autodesk.ProcessPower.PnP3dPipeRouting.RoutingHelper", _pipeUiAsm, _objectsAsm);
                    var disc = rhType == null ? null : rhType.GetMethod("DisconnectPart", BindingFlags.Public | BindingFlags.Static,
                        null, new[] { typeof(ObjectId), typeof(bool) }, null);
                    if (disc != null) disc.Invoke(null, new object[] { partId, false });
                }
                catch { }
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
                var unlink = dlm == null ? null : dlm.GetType().GetMethod("Unlink", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(ObjectId), typeof(bool) }, null);
                if (unlink != null) unlink.Invoke(dlm, new object[] { partId, true });
            }
            catch { }
        }

        /// <summary>
        /// 在 Plant 3D 中为两个相邻零件端口建立真实有效的连接（Part &lt;-&gt; Connector &lt;-&gt; Part）。
        /// 策略顺序：
        /// 1) 路径 A1：复用邻居端口上仍存活且另一端空置的旧 Connector；
        /// 2) 路径 A2（主路径）：清理残留旧 Connector 后，显式新建 Buttweld Connector + PipingObjectAdder.Add
        ///    + 新事务 ForWrite 双端 ConnectionManager.Connect(partPair, connectorPair)；
        /// 3) 路径 B（回退）：事务外调用 RoutingHelper.Connect(pair1, pair2, false, false, false, lineGroupId, null/"Buttweld", Tolerance.Global)。
        /// 每条路径提交后均严格校验双端 IsConnected 与 GetConnections &gt; 0，失败自动清理孤立 Connector。
        /// </summary>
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
                if (!EnsureLoaded(out error)) return false;
                var cm = CreateConnectionManager(out error);
                if (cm == null) return false;

                string newPortName;
                string nbPortName;
                Point3d jointPos;
                Vector3d jointDir;
                object nomDiaObj;
                string specName;
                if (!LocateMatchingPorts(db, newPartId, neighbor, out newPortName, out nbPortName, out jointPos, out jointDir, out nomDiaObj, out specName, out error))
                {
                    return false;
                }

                if (VerifyPortPairConnected(db, cm, newPartId, newPortName, neighbor.NeighborId, nbPortName))
                {
                    return true;
                }

                // 路径 A1：复用存活且另一端空置的旧 Connector
                string reuseErr;
                if (TryReuseLiveConnector(db, cm, newPartId, newPortName, neighbor.NeighborId, nbPortName, out reuseErr))
                {
                    Diag("CONNECT_OK_REUSE new=" + newPartId + " -> nb=" + neighbor.NeighborId);
                    error = null;
                    return true;
                }

                // 清理两端残留旧连接/孤立 Connector，保证两端口自由
                EnsurePortFree(db, cm, newPartId, newPortName);
                EnsurePortFree(db, cm, neighbor.NeighborId, nbPortName);

                // 路径 A2（主路径）：事务外调用 Plant 原生 RoutingHelper.Connect（先 jointName=null，再 "Buttweld"）
                string rhErr;
                if (TryConnectViaRoutingHelper(db, cm, newPartId, newPortName, neighbor.NeighborId, nbPortName, lineGroupId, out rhErr))
                {
                    error = null;
                    return true;
                }

                // 路径 B（回退）：手工新建 Buttweld Connector + ConnectionManager.Connect(part, connector) x 2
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
            out object nomDiaObj,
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
                var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                if (newEnt == null || newEnt.IsErased) { error = "新零件不存在或已删除"; return false; }
                var nbEnt = tr.GetObject(neighbor.NeighborId, OpenMode.ForRead, false) as Entity;
                if (nbEnt == null || nbEnt.IsErased) { error = "邻接零件不存在或已删除"; return false; }

                var newPsp = GetPartProps(newEnt);
                var nbPsp = GetPartProps(nbEnt);
                if (newPsp == null) { error = "新零件 PartSizeProperties 为空"; return false; }
                if (nbPsp == null) { error = "邻接零件 PartSizeProperties 为空"; return false; }

                nomDiaObj = ReadNominalDiameterObject(newPsp) ?? ReadNominalDiameterObject(nbPsp);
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
            object cm,
            ObjectId newPartId,
            string newPortName,
            ObjectId nbId,
            string nbPortName,
            out string error)
        {
            error = null;
            try
            {
                ObjectId existingConnId = ObjectId.Null;
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var nbEnt = tr.GetObject(nbId, OpenMode.ForRead, false) as Entity;
                    if (nbEnt == null || nbEnt.IsErased) { tr.Commit(); return false; }
                    var nbPort = FindPortByName(nbEnt, nbPortName);
                    if (nbPort == null) { tr.Commit(); return false; }
                    var nbPair = CreatePair(nbId, nbPort.RawPort, out error);
                    if (nbPair == null) { tr.Commit(); return false; }

                    var cmType = cm.GetType();
                    var pairType = nbPair.GetType();
                    var isConnected = cmType.GetMethod("IsConnected", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType }, null);
                    if (!CheckIsConnected(cm, isConnected, nbPair)) { tr.Commit(); return false; }

                    var getConn = cmType.GetMethod("GetConnectedPairAt", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType }, null);
                    var other = getConn == null ? null : getConn.Invoke(cm, new[] { nbPair });
                    if (other != null)
                    {
                        var oidObj = other.GetType().GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.GetValue(other, null);
                        if (oidObj is ObjectId)
                        {
                            var candId = (ObjectId)oidObj;
                            if (!candId.IsNull && !candId.IsErased)
                            {
                                var candEnt = tr.GetObject(candId, OpenMode.ForRead, false) as Entity;
                                if (candEnt != null && candEnt.GetType().FullName.IndexOf("Connector", StringComparison.OrdinalIgnoreCase) >= 0)
                                {
                                    existingConnId = candId;
                                }
                            }
                        }
                    }
                    tr.Commit();
                }

                if (existingConnId.IsNull) return false;

                PortInfo newPort = null;
                List<PortInfo> connPorts = null;
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                    var connEnt = tr.GetObject(existingConnId, OpenMode.ForRead, false) as Entity;
                    if (newEnt == null || connEnt == null || newEnt.IsErased || connEnt.IsErased) { tr.Commit(); return false; }

                    newPort = FindPortByName(newEnt, newPortName);
                    connPorts = GetAllPorts(connEnt);
                    tr.Commit();
                }

                if (newPort == null || connPorts == null || connPorts.Count < 2) return false;

                var cmType2 = cm.GetType();
                var newPair = CreatePair(newPartId, newPort.RawPort, false, out error);
                if (newPair == null) return false;
                var pairType2 = newPair.GetType();
                var isConnected2 = cmType2.GetMethod("IsConnected", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType2 }, null);
                var canConnect = cmType2.GetMethod("CanConnect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType2, pairType2 }, null);
                var connect = cmType2.GetMethod("Connect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType2, pairType2 }, null);
                if (connect == null) return false;

                object freeConnPair = null;
                foreach (var cp in connPorts)
                {
                    string cpErr;
                    var cpPair = CreatePair(existingConnId, cp.RawPort, false, out cpErr);
                    if (cpPair != null && !CheckIsConnected(cm, isConnected2, cpPair))
                    {
                        freeConnPair = cpPair;
                        break;
                    }
                }
                if (freeConnPair == null) return false;

                bool can = canConnect == null || Convert.ToBoolean(canConnect.Invoke(cm, new[] { newPair, freeConnPair }), CultureInfo.InvariantCulture);
                if (!can) return false;

                // 事务外调用 Connect，避免 eWasOpenForWrite 静默失败
                connect.Invoke(cm, new[] { newPair, freeConnPair });

                return VerifyPortPairConnected(db, cm, newPartId, newPortName, nbId, nbPortName);
            }
            catch (Exception ex)
            {
                error = UnwrapError(ex);
                return false;
            }
        }

        private static void EnsurePortFree(Database db, object cm, ObjectId partId, string portName)
        {
            if (db == null || cm == null || partId.IsNull || partId.IsErased) return;
            try
            {
                ObjectId oldConnId = ObjectId.Null;
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(partId, OpenMode.ForWrite, false) as Entity;
                    if (ent == null || ent.IsErased) { tr.Commit(); return; }
                    var port = FindPortByName(ent, portName);
                    if (port != null)
                    {
                        string pErr;
                        var pair = CreatePair(partId, port.RawPort, out pErr);
                        if (pair != null)
                        {
                            TryDisconnectSinglePair(tr, cm, pair, out oldConnId);
                        }
                    }
                    tr.Commit();
                }
                if (!oldConnId.IsNull && !oldConnId.IsErased)
                {
                    TryDisconnectAndEraseConnector(db, cm, oldConnId);
                }
            }
            catch { }
        }

        private static bool TryConnectViaNewConnector(
            Database db,
            object cm,
            ObjectId newPartId,
            string newPortName,
            ObjectId nbId,
            string nbPortName,
            Point3d jointPos,
            Vector3d jointDir,
            object nomDiaObj,
            string specName,
            int lineGroupId,
            out string error)
        {
            error = null;
            ObjectId connId = ObjectId.Null;
            try
            {
                if (!TryCreateButtweldConnector(db, jointPos, jointDir, nomDiaObj, specName, lineGroupId, out connId, out error))
                {
                    return false;
                }

                PortInfo newPort = null;
                PortInfo nbPort = null;
                List<PortInfo> connPorts = null;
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

                    newPort = FindPortByName(newEnt, newPortName);
                    nbPort = FindPortByName(nbEnt, nbPortName);
                    connPorts = GetAllPorts(connEnt);
                    tr.Commit();
                }

                if (newPort == null || nbPort == null)
                {
                    error = "未能获取新件或邻接件的实时端口对象";
                    return false;
                }
                if (connPorts == null || connPorts.Count < 2)
                {
                    error = "新建 Connector 端口数不足 2（实际=" + (connPorts == null ? 0 : connPorts.Count) + "）";
                    return false;
                }

                PortInfo connPortForNew = connPorts[0];
                PortInfo connPortForNb = connPorts[1];
                if (connPorts[0].Direction.Length > 1e-6 && newPort.Direction.Length > 1e-6 &&
                    connPorts[1].Direction.Length > 1e-6)
                {
                    double dot0 = connPorts[0].Direction.GetNormal().DotProduct(newPort.Direction.GetNormal());
                    double dot1 = connPorts[1].Direction.GetNormal().DotProduct(newPort.Direction.GetNormal());
                    if (dot1 < dot0)
                    {
                        connPortForNew = connPorts[1];
                        connPortForNb = connPorts[0];
                    }
                }

                var newPair = CreatePair(newPartId, newPort.RawPort, false, out error);
                if (newPair == null) return false;
                var nbPair = CreatePair(nbId, nbPort.RawPort, false, out error);
                if (nbPair == null) return false;
                var connPair1 = CreatePair(connId, connPortForNew.RawPort, false, out error);
                if (connPair1 == null) return false;
                var connPair2 = CreatePair(connId, connPortForNb.RawPort, false, out error);
                if (connPair2 == null) return false;

                var cmType = cm.GetType();
                var pairType = newPair.GetType();
                var canConnect = cmType.GetMethod("CanConnect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType, pairType }, null);
                var connect = cmType.GetMethod("Connect", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType, pairType }, null);
                if (connect == null) { error = "未找到 ConnectionManager.Connect(Pair, Pair)"; return false; }

                bool can1 = canConnect == null || Convert.ToBoolean(canConnect.Invoke(cm, new[] { newPair, connPair1 }), CultureInfo.InvariantCulture);
                bool can2 = canConnect == null || Convert.ToBoolean(canConnect.Invoke(cm, new[] { nbPair, connPair2 }), CultureInfo.InvariantCulture);
                if (!can1 || !can2)
                {
                    var alt1 = canConnect == null || Convert.ToBoolean(canConnect.Invoke(cm, new[] { newPair, connPair2 }), CultureInfo.InvariantCulture);
                    var alt2 = canConnect == null || Convert.ToBoolean(canConnect.Invoke(cm, new[] { nbPair, connPair1 }), CultureInfo.InvariantCulture);
                    if (alt1 && alt2)
                    {
                        var tmp = connPair1;
                        connPair1 = connPair2;
                        connPair2 = tmp;
                    }
                    else
                    {
                        error = "ConnectionManager.CanConnect(part, connector) 返回 false (can1=" + can1 + ", can2=" + can2 + ")";
                        return false;
                    }
                }

                // 事务外调用 Connect，避免 eWasOpenForWrite 静默失败
                connect.Invoke(cm, new[] { newPair, connPair1 });
                connect.Invoke(cm, new[] { nbPair, connPair2 });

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
        }

        private static bool TryCreateButtweldConnector(
            Database db,
            Point3d position,
            Vector3d xDirection,
            object nomDiaObj,
            string specName,
            int lineGroupId,
            out ObjectId connectorId,
            out string error)
        {
            connectorId = ObjectId.Null;
            error = null;
            object adder = null;
            var beforeConnectors = SnapshotModelSpaceConnectors(db);
            try
            {
                var connType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.Connector", _objectsAsm);
                var nonSpecType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.NonSpecPart", _objectsAsm);
                var pspCollType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.PartSizePropertiesCollection", _objectsAsm);
                var weldSubType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.WeldSubPart", _objectsAsm);
                if (connType == null || nonSpecType == null || pspCollType == null)
                {
                    error = "缺少 Connector/NonSpecPart/PartSizePropertiesCollection 类型";
                    return false;
                }

                var dlm = GetDataLinksManager(db);
                var dlm3d = GetDataLinksManager3d(dlm);
                if (dlm3d == null) { error = "无法获取 DataLinksManager3d"; return false; }

                // 按 Autodesk CreatePipeline SDK 与 NonSpecPart.AddPropValue 完整填充必需字段
                var psp = Activator.CreateInstance(nonSpecType);
                nonSpecType.GetProperty("Name", BindingFlags.Public | BindingFlags.Instance)?.SetValue(psp, "Buttweld", null);
                nonSpecType.GetProperty("Type", BindingFlags.Public | BindingFlags.Instance)?.SetValue(psp, "Buttweld", null);
                if (nomDiaObj != null)
                {
                    try { nonSpecType.GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance)?.SetValue(psp, nomDiaObj, null); } catch { }
                    try
                    {
                        var ndType = nomDiaObj.GetType();
                        var ndVal = ndType.GetProperty("Value", BindingFlags.Public | BindingFlags.Instance)?.GetValue(nomDiaObj, null);
                        var ndUnits = ndType.GetProperty("Units", BindingFlags.Public | BindingFlags.Instance)?.GetValue(nomDiaObj, null);
                        if (ndVal != null) TryAddOrSetPropValue(psp, "NominalDiameter", Convert.ToDouble(ndVal, CultureInfo.InvariantCulture));
                        var unitStr = ndUnits == null ? "mm" : ndUnits.ToString();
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
                    try { nonSpecType.GetProperty("Spec", BindingFlags.Public | BindingFlags.Instance)?.SetValue(psp, specName, null); } catch { }
                }
                TryAddOrSetPropValue(psp, "PartSizeLongDesc", "Buttweld");
                TryAddOrSetPropValue(psp, "ShortDescription", "Buttweld");
                TryAddOrSetPropValue(psp, "Shop_Field", "Field");

                var pspColl = Activator.CreateInstance(pspCollType);
                var collAdd = pspCollType.GetMethod("Add", BindingFlags.Public | BindingFlags.Instance);
                if (collAdd != null) collAdd.Invoke(pspColl, new[] { psp });

                var adderType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.PipingObjectAdder", _objectsAsm);
                if (adderType == null) { error = "未找到 PipingObjectAdder"; return false; }
                ConstructorInfo adderCtor = null;
                foreach (var c in adderType.GetConstructors(BindingFlags.Public | BindingFlags.Instance))
                {
                    var ps = c.GetParameters();
                    if (ps.Length == 2 && ps[0].ParameterType.IsInstanceOfType(dlm3d) && ps[1].ParameterType == typeof(Database))
                    {
                        adderCtor = c;
                        break;
                    }
                }
                if (adderCtor == null) { error = "未找到 PipingObjectAdder(DataLinksManager3d, Database)"; return false; }
                adder = adderCtor.Invoke(new object[] { dlm3d, db });
                if (lineGroupId >= 0)
                {
                    try { adderType.GetProperty("LineGroupId", BindingFlags.Public | BindingFlags.Instance)?.SetValue(adder, lineGroupId, null); } catch { }
                }

                // 收集所有支持 Connector 的 Add 重载，优先 3 参 Add(string jointType, PartSizePropertiesCollection, Connector)
                var addCandidates = new List<KeyValuePair<MethodInfo, Func<object, object[]>>>();
                foreach (var m in adderType.GetMethods(BindingFlags.Public | BindingFlags.Instance))
                {
                    if (m.Name != "Add") continue;
                    var ps = m.GetParameters();
                    if (ps.Length == 3 && ps[0].ParameterType == typeof(string) &&
                        ps[1].ParameterType.IsInstanceOfType(pspColl) && ps[2].ParameterType.IsAssignableFrom(connType))
                    {
                        addCandidates.Insert(0, new KeyValuePair<MethodInfo, Func<object, object[]>>(m, cObj => new object[] { "Buttweld", pspColl, cObj }));
                    }
                    else if (ps.Length == 3 && ps[0].ParameterType.IsAssignableFrom(connType) &&
                        ps[1].ParameterType == typeof(string) && ps[2].ParameterType.IsInstanceOfType(pspColl))
                    {
                        addCandidates.Insert(0, new KeyValuePair<MethodInfo, Func<object, object[]>>(m, cObj => new object[] { cObj, "Buttweld", pspColl }));
                    }
                    else if (ps.Length == 2 && ps[0].ParameterType.IsInstanceOfType(pspColl) && ps[1].ParameterType.IsAssignableFrom(connType))
                    {
                        addCandidates.Add(new KeyValuePair<MethodInfo, Func<object, object[]>>(m, cObj => new[] { pspColl, cObj }));
                    }
                    else if (ps.Length == 2 && ps[0].ParameterType.IsInstanceOfType(psp) && ps[1].ParameterType.IsAssignableFrom(connType))
                    {
                        addCandidates.Add(new KeyValuePair<MethodInfo, Func<object, object[]>>(m, cObj => new[] { psp, cObj }));
                    }
                }
                if (addCandidates.Count == 0)
                {
                    error = "未找到 PipingObjectAdder.Add(..., Connector) 重载";
                    return false;
                }

                var lastErrs = new List<string>();
                foreach (var cand in addCandidates)
                {
                    object conn = null;
                    bool addedToDb = false;
                    try
                    {
                        conn = BuildButtweldConnectorInstance(connType, weldSubType, position, xDirection, nomDiaObj, specName);
                        using (var tr = db.TransactionManager.StartTransaction())
                        {
                            cand.Key.Invoke(adder, cand.Value(conn));
                            var dbObj = conn as DBObject;
                            if (dbObj != null && dbObj.ObjectId.IsNull)
                            {
                                try { tr.AddNewlyCreatedDBObject(dbObj, true); } catch { }
                            }
                            tr.Commit();
                            addedToDb = true;
                        }

                        var entConn = conn as Entity;
                        if (entConn != null && !entConn.ObjectId.IsNull)
                        {
                            connectorId = entConn.ObjectId;
                        }
                        else
                        {
                            var oidVal = connType.GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.GetValue(conn, null);
                            if (oidVal is ObjectId) connectorId = (ObjectId)oidVal;
                        }

                        if (!connectorId.IsNull && !connectorId.IsErased)
                        {
                            return true;
                        }
                        lastErrs.Add(FormatMethodSig(cand.Key) + "->null ObjectId");
                    }
                    catch (Exception addEx)
                    {
                        lastErrs.Add(FormatMethodSig(cand.Key) + "->" + UnwrapError(addEx));
                    }
                    finally
                    {
                        if (!addedToDb) SafeDispose(conn);
                    }
                }

                error = string.Join(" | ", lastErrs.ToArray());
                Diag("ADD_CONN_FAIL " + error);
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
                SafeDispose(adder);
            }
        }

        private static object BuildButtweldConnectorInstance(
            Type connType,
            Type weldSubType,
            Point3d position,
            Vector3d xDirection,
            object nomDiaObj,
            string specName)
        {
            var conn = Activator.CreateInstance(connType);
            try { connType.GetProperty("SlopeTolerance", BindingFlags.Public | BindingFlags.Instance)?.SetValue(conn, 0.1, null); } catch { }
            try { connType.GetProperty("OffsetTolerance", BindingFlags.Public | BindingFlags.Instance)?.SetValue(conn, 0.0, null); } catch { }
            connType.GetProperty("Position", BindingFlags.Public | BindingFlags.Instance)?.SetValue(conn, position, null);

            var xNorm = xDirection.Length > 1e-6 ? xDirection.GetNormal() : Vector3d.XAxis;
            var upRef = Math.Abs(xNorm.DotProduct(Vector3d.ZAxis)) > 0.99 ? Vector3d.XAxis : Vector3d.ZAxis;
            var yNorm = upRef.CrossProduct(xNorm).GetNormal();
            var zNorm = xNorm.CrossProduct(yNorm).GetNormal();
            var setOrient = connType.GetMethod("SetOrientation", BindingFlags.Public | BindingFlags.Instance,
                null, new[] { typeof(Vector3d), typeof(Vector3d) }, null);
            if (setOrient != null) setOrient.Invoke(conn, new object[] { xNorm, zNorm });

            if (weldSubType != null)
            {
                var weldSub = Activator.CreateInstance(weldSubType);
                try { weldSubType.GetProperty("Width", BindingFlags.Public | BindingFlags.Instance)?.SetValue(weldSub, 0.0, null); } catch { }
                var subPsp = weldSubType.GetProperty("PartSizeProperties", BindingFlags.Public | BindingFlags.Instance)?.GetValue(weldSub, null);
                if (subPsp != null)
                {
                    var st = subPsp.GetType();
                    try { st.GetProperty("Type", BindingFlags.Public | BindingFlags.Instance)?.SetValue(subPsp, "Buttweld", null); } catch { }
                    if (nomDiaObj != null)
                    {
                        try { st.GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance)?.SetValue(subPsp, nomDiaObj, null); } catch { }
                    }
                    if (!string.IsNullOrEmpty(specName))
                    {
                        try { st.GetProperty("Spec", BindingFlags.Public | BindingFlags.Instance)?.SetValue(subPsp, specName, null); } catch { }
                    }
                }
                var addSub = connType.GetMethod("AddSubPart", BindingFlags.Public | BindingFlags.Instance);
                if (addSub != null) addSub.Invoke(conn, new[] { weldSub });
            }
            return conn;
        }

        private static string FormatMethodSig(MethodInfo m)
        {
            if (m == null) return "";
            var ps = m.GetParameters();
            var names = new string[ps.Length];
            for (int i = 0; i < ps.Length; i++) names[i] = ps[i].ParameterType.Name;
            return m.Name + "(" + string.Join(",", names) + ")";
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
                        if (ent != null && ent.GetType().FullName.IndexOf("Connector", StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            ids.Add(id);
                        }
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
                string cmErr;
                var cm = CreateConnectionManager(out cmErr);
                var current = SnapshotModelSpaceConnectors(db);
                foreach (var id in current)
                {
                    if (!beforeConnectors.Contains(id) && !id.IsNull && !id.IsErased)
                    {
                        if (cm != null)
                        {
                            TryDisconnectAndEraseConnector(db, cm, id);
                        }
                        else
                        {
                            var errs = new List<string>();
                            if (EraseEntityDirect(db, id, errs)) TryUnlinkPart(db, id);
                        }
                    }
                }
            }
            catch { }
        }

        private static bool TryConnectViaRoutingHelper(
            Database db,
            object cm,
            ObjectId newPartId,
            string newPortName,
            ObjectId nbId,
            string nbPortName,
            int lineGroupId,
            out string error)
        {
            error = null;
            try
            {
                object pair1 = null;
                object pair2 = null;
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var newEnt = tr.GetObject(newPartId, OpenMode.ForRead, false) as Entity;
                    var nbEnt = tr.GetObject(nbId, OpenMode.ForRead, false) as Entity;
                    var p1 = FindPortByName(newEnt, newPortName);
                    var p2 = FindPortByName(nbEnt, nbPortName);
                    if (p1 == null || p2 == null)
                    {
                        error = "RoutingHelper 回退时未能读取端口";
                        return false;
                    }
                    pair1 = CreatePair(newPartId, p1.RawPort, out error);
                    pair2 = pair1 == null ? null : CreatePair(nbId, p2.RawPort, out error);
                    tr.Commit();
                }
                if (pair1 == null || pair2 == null) return false;

                var rhType = ResolveType("Autodesk.ProcessPower.PnP3dPipeRouting.RoutingHelper", _pipeUiAsm, _objectsAsm);
                if (rhType == null) { error = "未找到 RoutingHelper"; return false; }

                MethodInfo rhConnect = null;
                foreach (var m in rhType.GetMethods(BindingFlags.Public | BindingFlags.Static))
                {
                    if (m.Name != "Connect") continue;
                    var ps = m.GetParameters();
                    if (ps.Length == 8 &&
                        ps[0].ParameterType.IsInstanceOfType(pair1) &&
                        ps[1].ParameterType.IsInstanceOfType(pair2) &&
                        ps[2].ParameterType == typeof(bool) &&
                        ps[3].ParameterType == typeof(bool) &&
                        ps[4].ParameterType == typeof(bool) &&
                        ps[5].ParameterType == typeof(int) &&
                        ps[6].ParameterType == typeof(string) &&
                        ps[7].ParameterType == typeof(Tolerance))
                    {
                        rhConnect = m;
                        break;
                    }
                }
                if (rhConnect == null) { error = "未找到 RoutingHelper.Connect 8参重载"; return false; }

                foreach (var jointName in new string[] { null, "Buttweld" })
                {
                    var beforeConnectors = SnapshotModelSpaceConnectors(db);
                    try
                    {
                        rhConnect.Invoke(null, new object[]
                        {
                            pair1,
                            pair2,
                            false,
                            false,
                            false,
                            lineGroupId,
                            jointName,
                            Tolerance.Global
                        });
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
        }

        public static bool VerifyPortPairConnected(
            Database db,
            object cm,
            ObjectId partA,
            string portNameA,
            ObjectId partB,
            string portNameB)
        {
            if (db == null || cm == null || partA.IsNull || partB.IsNull || partA.IsErased || partB.IsErased)
                return false;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var entA = tr.GetObject(partA, OpenMode.ForRead, false) as Entity;
                    var entB = tr.GetObject(partB, OpenMode.ForRead, false) as Entity;
                    var pA = FindPortByName(entA, portNameA);
                    var pB = FindPortByName(entB, portNameB);
                    if (pA == null || pB == null) { tr.Commit(); return false; }
                    string e1;
                    string e2;
                    var pairA = CreatePair(partA, pA.RawPort, out e1);
                    var pairB = CreatePair(partB, pB.RawPort, out e2);
                    if (pairA == null || pairB == null) { tr.Commit(); return false; }

                    var cmType = cm.GetType();
                    var pairType = pairA.GetType();
                    var isConnected = cmType.GetMethod("IsConnected", BindingFlags.Public | BindingFlags.Instance, null, new[] { pairType }, null);
                    bool okA = CheckIsConnected(cm, isConnected, pairA);
                    bool okB = CheckIsConnected(cm, isConnected, pairB);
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
            catch
            {
                return false;
            }
        }

        public static bool VerifySinglePortConnected(Database db, object cm, ObjectId partId, string portName)
        {
            if (db == null || cm == null || partId.IsNull || partId.IsErased || string.IsNullOrEmpty(portName))
                return false;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var ent = tr.GetObject(partId, OpenMode.ForRead, false) as Entity;
                    var p = FindPortByName(ent, portName);
                    if (p == null) { tr.Commit(); return false; }
                    string err;
                    var pair = CreatePair(partId, p.RawPort, out err);
                    if (pair == null) { tr.Commit(); return false; }
                    var isConnected = cm.GetType().GetMethod("IsConnected", BindingFlags.Public | BindingFlags.Instance, null, new[] { pair.GetType() }, null);
                    bool ok = CheckIsConnected(cm, isConnected, pair);
                    int cnt = GetConnectionCount(cm, partId);
                    tr.Commit();
                    return ok && cnt > 0;
                }
            }
            catch
            {
                return false;
            }
        }

        public static string DescribePartIdentity(Database db, ObjectId id)
        {
            var sb = new System.Text.StringBuilder();
            sb.Append("id=").Append(id);
            try
            {
                var dlm = GetDataLinksManager(db);
                if (dlm != null)
                {
                    var dt = dlm.GetType();
                    var gc = dt.GetMethod("GetObjectClassname", BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(ObjectId) }, null);
                    if (gc != null) { try { sb.Append(" class=").Append(Convert.ToString(gc.Invoke(dlm, new object[] { id }))); } catch (Exception e) { sb.Append(" classERR=").Append(UnwrapError(e)); } }
                    var fr = dt.GetMethod("FindAcPpRowId", BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(ObjectId) }, null);
                    if (fr != null) { try { sb.Append(" row=").Append(Convert.ToString(fr.Invoke(dlm, new object[] { id }))); } catch (Exception e) { sb.Append(" rowERR=").Append(UnwrapError(e)); } }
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
                        var psp = GetPartProps(ent);
                        if (psp != null)
                        {
                            var pt = psp.GetType();
                            foreach (var pn in new[] { "Name", "Type", "Spec", "Definition" })
                            {
                                try { sb.Append(" ").Append(pn).Append("=").Append(Convert.ToString(pt.GetProperty(pn, BindingFlags.Public | BindingFlags.Instance)?.GetValue(psp, null))); } catch { }
                            }
                        }
                        else sb.Append(" psp=null");
                    }
                    tr.Commit();
                }
            }
            catch (Exception e) { sb.Append(" entERR=").Append(UnwrapError(e)); }
            return sb.ToString();
        }

        public static int GetConnectionCount(object cm, ObjectId partId)
        {
            if (cm == null || partId.IsNull || partId.IsErased) return 0;
            try
            {
                var getConns = cm.GetType().GetMethod("GetConnections", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(ObjectId) }, null);
                if (getConns == null) return 0;
                var conns = getConns.Invoke(cm, new object[] { partId }) as IEnumerable;
                if (conns == null) return 0;
                int count = 0;
                foreach (object item in conns)
                {
                    if (item != null) count++;
                }
                return count;
            }
            catch { return 0; }
        }

        public static void SaveDataLinksChanges(Database db)
        {
            if (db == null) return;
            try
            {
                string err;
                if (!EnsureLoaded(out err)) return;
                var dlm = GetDataLinksManager(db);
                var save = dlm == null ? null : dlm.GetType().GetMethod("SavePnPDatabaseChanges", BindingFlags.Public | BindingFlags.Instance, null, Type.EmptyTypes, null);
                if (save != null)
                {
                    save.Invoke(dlm, null);
                }
            }
            catch { }
        }

        private static List<PortInfo> GetAllPorts(Entity ent)
        {
            var result = GetStaticPorts(ent);
            if (result.Count > 0 || ent == null) return result;
            try
            {
                var t = ent.GetType();
                foreach (var m in t.GetMethods(BindingFlags.Public | BindingFlags.Instance))
                {
                    if (m.Name != "GetPorts") continue;
                    var ps = m.GetParameters();
                    if (ps.Length == 1 && ps[0].ParameterType.IsEnum)
                    {
                        var portTypeEnum = ps[0].ParameterType;
                        object allVal = Enum.IsDefined(portTypeEnum, "All")
                            ? Enum.Parse(portTypeEnum, "All")
                            : Enum.ToObject(portTypeEnum, 0);
                        var ports = m.Invoke(ent, new[] { allVal }) as IEnumerable;
                        if (ports != null)
                        {
                            foreach (var port in ports)
                            {
                                var info = ReadPortInfo(port);
                                if (info != null) result.Add(info);
                            }
                        }
                        break;
                    }
                }
            }
            catch { }
            return result;
        }

        private static PortInfo FindPortByName(Entity ent, string portName)
        {
            if (ent == null || string.IsNullOrEmpty(portName)) return null;
            var ports = GetStaticPorts(ent);
            for (int i = 0; i < ports.Count; i++)
            {
                if (string.Equals(ports[i].Name, portName, StringComparison.OrdinalIgnoreCase))
                    return ports[i];
            }
            return null;
        }

        private static object ReadNominalDiameterObject(object psp)
        {
            if (psp == null) return null;
            try
            {
                return psp.GetType().GetProperty("NominalDiameter", BindingFlags.Public | BindingFlags.Instance)?.GetValue(psp, null);
            }
            catch { return null; }
        }

        private static void TryAddOrSetPropValue(object psp, string propName, object value)
        {
            if (psp == null || string.IsNullOrEmpty(propName)) return;
            try
            {
                var addM = psp.GetType().GetMethod("AddPropValue", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(string), typeof(object) }, null);
                if (addM != null)
                {
                    addM.Invoke(psp, new[] { propName, value });
                    return;
                }
            }
            catch { }
            TrySetPropValue(psp, propName, value);
        }

        private static void TrySetPropValue(object psp, string propName, object value)
        {
            if (psp == null || string.IsNullOrEmpty(propName)) return;
            try
            {
                var m = psp.GetType().GetMethod("SetPropValue", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(string), typeof(object) }, null);
                if (m != null) m.Invoke(psp, new[] { propName, value });
            }
            catch { }
        }

        public static int TryReconnectNeighbors(
            Database db,
            ObjectId newPartId,
            IList<NeighborLink> neighbors,
            int lineGroupId,
            out List<string> warnings)
        {
            warnings = new List<string>();
            if (neighbors == null || neighbors.Count == 0)
            {
                return 0;
            }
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

        private static bool CheckIsConnected(object cm, MethodInfo isConnected, object pair)
        {
            if (cm == null || pair == null) return false;
            try
            {
                if (isConnected != null)
                {
                    var res = isConnected.Invoke(cm, new[] { pair });
                    if (res is bool && (bool)res) return true;
                }
            }
            catch (Exception ex)
            {
                Diag("CHECK_ISCONNECTED_ERR " + UnwrapError(ex));
            }
            // IsConnected(Pair) 在部分 Plant 3D 版本/自定义零件上不可靠；回退用 GetConnectedPairAt 判断
            try
            {
                var cmType = cm.GetType();
                var pairType = pair.GetType();
                var getConn = cmType.GetMethod("GetConnectedPairAt", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { pairType }, null);
                if (getConn != null)
                {
                    var other = getConn.Invoke(cm, new[] { pair });
                    if (other != null)
                    {
                        var ot = other.GetType();
                        var unres = ot.GetProperty("IsUnresolved", BindingFlags.Public | BindingFlags.Instance)?.GetValue(other, null);
                        var oid = ot.GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.GetValue(other, null);
                        if (oid is ObjectId && !((ObjectId)oid).IsNull && !(unres is bool && (bool)unres))
                        {
                            return true;
                        }
                    }
                }
            }
            catch { }
            return false;
        }

        private static object CreatePair(ObjectId objId, object port, out string error)
        {
            return CreatePair(objId, port, false, out error);
        }

        private static object CreatePair(ObjectId objId, object port, bool withPpObjectId, out string error)
        {
            error = null;
            var pairType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.Pair", _objectsAsm);
            if (pairType == null) { error = "未找到 Pair 类型"; return null; }
            var pair = Activator.CreateInstance(pairType);
            pairType.GetProperty("ObjectId", BindingFlags.Public | BindingFlags.Instance)?.SetValue(pair, objId, null);
            pairType.GetProperty("Port", BindingFlags.Public | BindingFlags.Instance)?.SetValue(pair, port, null);
            if (withPpObjectId)
            {
                try
                {
                    var doc = Autodesk.AutoCAD.ApplicationServices.Application.DocumentManager.MdiActiveDocument;
                    var db = doc == null ? null : doc.Database;
                    if (db != null)
                    {
                        var dlm = GetDataLinksManager(db);
                        if (dlm != null)
                        {
                            var makePp = dlm.GetType().GetMethod("MakeAcPpObjectId", BindingFlags.Public | BindingFlags.Instance,
                                null, new[] { typeof(ObjectId) }, null);
                            if (makePp != null)
                            {
                                var pp = makePp.Invoke(dlm, new object[] { objId });
                                if (pp != null)
                                {
                                    var ppProp = pairType.GetProperty("PpObjectId", BindingFlags.Public | BindingFlags.Instance);
                                    if (ppProp != null && ppProp.CanWrite) ppProp.SetValue(pair, pp, null);
                                }
                            }
                        }
                    }
                }
                catch { }
            }
            return pair;
        }

        private static object CreateConnectionManager(out string error)
        {
            error = null;
            var cmType = ResolveType("Autodesk.ProcessPower.PnP3dObjects.ConnectionManager", _objectsAsm);
            if (cmType == null) { error = "未找到 ConnectionManager 类型"; return null; }
            return Activator.CreateInstance(cmType);
        }

        private static bool _loggedDlmSource;

        private static object GetDataLinksManager(Database db)
        {
            // 首选当前 Plant 3D 项目的 Piping DataLinksManager（PlantApplication.CurrentProject.ProjectParts["Piping"].DataLinksManager）。
            // DataLinksManager.GetManager(db) 在项目图纸中可能返回独立的空 DWG 本地库（行号从 100 起，
            // 与 PLANTPIPEADD 写入项目 Piping.dcf 的实体隔离），导致新插入零件缺 Spec/无法与旧零件建连、
            // RoutingHelper.Connect 报 InvalidSpecPartException、PipingObjectAdder.Add(Connector) 报 UnableToLinkException。
            try
            {
                var plantAppType = ResolveType("Autodesk.ProcessPower.PlantInstance.PlantApplication");
                if (plantAppType != null)
                {
                    var curProj = plantAppType.GetProperty("CurrentProject", BindingFlags.Public | BindingFlags.Static)?.GetValue(null, null);
                    if (curProj != null)
                    {
                        var partsObj = curProj.GetType().GetProperty("ProjectParts", BindingFlags.Public | BindingFlags.Instance)?.GetValue(curProj, null);
                        if (partsObj != null)
                        {
                            object pipingPart = null;
                            var getItem = partsObj.GetType().GetMethod("get_Item", BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(string) }, null);
                            if (getItem != null)
                            {
                                try { pipingPart = getItem.Invoke(partsObj, new object[] { "Piping" }); } catch { }
                            }
                            if (pipingPart == null)
                            {
                                var enumerable = partsObj as IEnumerable;
                                if (enumerable != null)
                                {
                                    foreach (var item in enumerable)
                                    {
                                        if (item != null && item.GetType().Name.IndexOf("Piping", StringComparison.OrdinalIgnoreCase) >= 0)
                                        {
                                            pipingPart = item;
                                            break;
                                        }
                                    }
                                }
                            }
                            if (pipingPart != null)
                            {
                                var projDlm = pipingPart.GetType().GetProperty("DataLinksManager", BindingFlags.Public | BindingFlags.Instance)?.GetValue(pipingPart, null);
                                if (projDlm != null)
                                {
                                    if (!_loggedDlmSource)
                                    {
                                        _loggedDlmSource = true;
                                        Diag("DLM_SOURCE=Project.Piping");
                                    }
                                    return projDlm;
                                }
                            }
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                Diag("DLM_PROJECT_ERR " + UnwrapError(ex));
            }

            // 回退：非项目独立图纸使用 DataLinksManager.GetManager(db)
            var dlmType = ResolveType("Autodesk.ProcessPower.DataLinks.DataLinksManager", _dataLinksAsm);
            if (dlmType == null) return null;
            var m = dlmType.GetMethod("GetManager", BindingFlags.Public | BindingFlags.Static,
                null, new[] { typeof(Database) }, null);
            var dbDlm = m == null ? null : m.Invoke(null, new object[] { db });
            if (dbDlm != null && !_loggedDlmSource)
            {
                _loggedDlmSource = true;
                Diag("DLM_SOURCE=Database");
            }
            return dbDlm;
        }

        private static object GetDataLinksManager3d(object dlm)
        {
            if (dlm == null) return null;
            var dlm3dType = ResolveType("Autodesk.ProcessPower.PnP3dDataLinks.DataLinksManager3d", _dataLinks3dAsm);
            if (dlm3dType == null) return null;
            MethodInfo m = null;
            foreach (var cand in dlm3dType.GetMethods(BindingFlags.Public | BindingFlags.Static))
            {
                if (cand.Name != "Get3dManager") continue;
                var ps = cand.GetParameters();
                if (ps.Length == 1 && ps[0].ParameterType.IsInstanceOfType(dlm))
                {
                    m = cand;
                    break;
                }
            }
            return m == null ? null : m.Invoke(null, new[] { dlm });
        }
    }
}
