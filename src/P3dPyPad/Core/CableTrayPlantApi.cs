using System;
using System.Collections.Generic;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;

namespace P3dPyPad
{
    /// <summary>
    /// Plant 3D 2019-2027 桥架直段转换 (PYTRAYCONV) 与弯通翻转 (PYTRAYFLIP) 兼容门面。
    /// 所有反射实现均委托至 ParametricLineConvertApi，保留既有类型与方法签名以确保零破坏性变更。
    /// </summary>
    internal static class CableTrayPlantApi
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
        }

        internal sealed class PlacementInfo
        {
            public Point3d Position;
            public Vector3d XAxis;
            public Vector3d ZAxis;
        }

        public static bool EnsureLoaded(out string error)
        {
            return ParametricLineConvertApi.EnsureLoaded(out error);
        }

        public static string UnwrapError(Exception ex)
        {
            return ParametricLineConvertApi.UnwrapError(ex);
        }

        public static void SafeDispose(object obj)
        {
            ParametricLineConvertApi.SafeDispose(obj);
        }

        public static string WithLength(string definition, double length)
        {
            return ParametricLineConvertApi.WithLength(definition, length);
        }

        public static string WithParam(string definition, string paramName, string paramValue)
        {
            return ParametricLineConvertApi.WithParam(definition, paramName, paramValue);
        }

        public static string GetPartDefinition(object partSizeProps)
        {
            return ParametricLineConvertApi.GetPartDefinition(partSizeProps);
        }

        public static bool SetPartDefinition(object partSizeProps, string definition, out string error)
        {
            return ParametricLineConvertApi.SetPartDefinition(partSizeProps, definition, out error);
        }

        public static object GetPropValue(object partSizeProps, string propName)
        {
            return ParametricLineConvertApi.GetPropValue(partSizeProps, propName);
        }

        public static object GetPartProps(Entity ent)
        {
            return ParametricLineConvertApi.GetPartProps(ent);
        }

        public static string GetPartTemplate(Database db, Entity ent)
        {
            return ParametricLineConvertApi.GetPartTemplate(db, ent);
        }

        public static string GetPartSpecName(Database db, Entity ent)
        {
            return ParametricLineConvertApi.GetPartSpecName(db, ent);
        }

        public static List<string> GetPortEndTypes(Entity ent)
        {
            return ParametricLineConvertApi.GetPortEndTypes(ent);
        }

        public static List<PortInfo> GetStaticPorts(Entity ent)
        {
            return ToLocalPorts(ParametricLineConvertApi.GetStaticPorts(ent));
        }

        public static List<PortInfo> GetStaticPorts(Database db, ObjectId id)
        {
            return ToLocalPorts(ParametricLineConvertApi.GetStaticPorts(db, id));
        }

        public static bool TryGetNeighbor(ObjectId selfId, PortInfo selfPort, out NeighborLink link, out string error)
        {
            link = null;
            ParametricLineConvertApi.NeighborLink innerLink;
            var ok = ParametricLineConvertApi.TryGetNeighbor(selfId, ToApiPort(selfPort), out innerLink, out error);
            if (ok && innerLink != null)
            {
                link = ToLocalNeighbor(innerLink);
            }
            return ok;
        }

        public static List<NeighborLink> GetConnectedNeighbors(Database db, ObjectId partId, out List<PortInfo> selfPorts, out string error)
        {
            List<ParametricLineConvertApi.PortInfo> innerPorts;
            var innerNeighbors = ParametricLineConvertApi.GetConnectedNeighbors(db, partId, out innerPorts, out error);
            selfPorts = ToLocalPorts(innerPorts);
            return ToLocalNeighbors(innerNeighbors);
        }

        public static int GetLineGroupId(ObjectId objId)
        {
            return ParametricLineConvertApi.GetLineGroupId(objId);
        }

        public static bool TryReadPlacement(Entity ent, out PlacementInfo placement, out string error)
        {
            placement = null;
            ParametricLineConvertApi.PlacementInfo innerPlacement;
            var ok = ParametricLineConvertApi.TryReadPlacement(ent, out innerPlacement, out error);
            if (ok && innerPlacement != null)
            {
                placement = new PlacementInfo
                {
                    Position = innerPlacement.Position,
                    XAxis = innerPlacement.XAxis,
                    ZAxis = innerPlacement.ZAxis
                };
            }
            return ok;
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
            return ParametricLineConvertApi.TryInsertInlineAsset(db, partSizeProps, position, xAxis, zAxis, lineGroupId, out newId, out error);
        }

        public static bool TryUpdateParametricLength(ObjectId partId, double length, out string error)
        {
            return ParametricLineConvertApi.TryUpdateParametricLength(partId, length, out error);
        }

        public static bool TryErasePlantPart(Database db, ObjectId partId, out string error)
        {
            return ParametricLineConvertApi.TryErasePlantPart(db, partId, out error);
        }

        public static bool TryConnectPorts(Database db, ObjectId newPartId, NeighborLink neighbor, int lineGroupId, out string error)
        {
            return ParametricLineConvertApi.TryConnectPorts(db, newPartId, ToApiNeighbor(neighbor), lineGroupId, out error);
        }

        public static bool PortsMatchEndpoints(IList<PortInfo> ports, Point3d p1, Point3d p2, double tol)
        {
            return ParametricLineConvertApi.PortsMatchEndpoints(ToApiPorts(ports), p1, p2, tol);
        }

        private static PortInfo ToLocalPort(ParametricLineConvertApi.PortInfo p)
        {
            if (p == null) return null;
            return new PortInfo
            {
                Name = p.Name,
                Position = p.Position,
                Direction = p.Direction,
                EndType = p.EndType,
                RawPort = p.RawPort
            };
        }

        private static List<PortInfo> ToLocalPorts(IList<ParametricLineConvertApi.PortInfo> ports)
        {
            var result = new List<PortInfo>();
            if (ports == null) return result;
            for (int i = 0; i < ports.Count; i++)
            {
                var lp = ToLocalPort(ports[i]);
                if (lp != null) result.Add(lp);
            }
            return result;
        }

        private static ParametricLineConvertApi.PortInfo ToApiPort(PortInfo p)
        {
            if (p == null) return null;
            return new ParametricLineConvertApi.PortInfo
            {
                Name = p.Name,
                Position = p.Position,
                Direction = p.Direction,
                EndType = p.EndType,
                RawPort = p.RawPort
            };
        }

        private static List<ParametricLineConvertApi.PortInfo> ToApiPorts(IList<PortInfo> ports)
        {
            var result = new List<ParametricLineConvertApi.PortInfo>();
            if (ports == null) return result;
            for (int i = 0; i < ports.Count; i++)
            {
                var ap = ToApiPort(ports[i]);
                if (ap != null) result.Add(ap);
            }
            return result;
        }

        private static NeighborLink ToLocalNeighbor(ParametricLineConvertApi.NeighborLink n)
        {
            if (n == null) return null;
            return new NeighborLink
            {
                SelfPortName = n.SelfPortName,
                SelfPortPosition = n.SelfPortPosition,
                NeighborId = n.NeighborId,
                NeighborPortName = n.NeighborPortName,
                NeighborPortPosition = n.NeighborPortPosition,
                NeighborPortDirection = n.NeighborPortDirection
            };
        }

        private static List<NeighborLink> ToLocalNeighbors(IList<ParametricLineConvertApi.NeighborLink> neighbors)
        {
            var result = new List<NeighborLink>();
            if (neighbors == null) return result;
            for (int i = 0; i < neighbors.Count; i++)
            {
                var ln = ToLocalNeighbor(neighbors[i]);
                if (ln != null) result.Add(ln);
            }
            return result;
        }

        private static ParametricLineConvertApi.NeighborLink ToApiNeighbor(NeighborLink n)
        {
            if (n == null) return null;
            return new ParametricLineConvertApi.NeighborLink
            {
                SelfPortName = n.SelfPortName,
                SelfPortPosition = n.SelfPortPosition,
                NeighborId = n.NeighborId,
                NeighborPortName = n.NeighborPortName,
                NeighborPortPosition = n.NeighborPortPosition,
                NeighborPortDirection = n.NeighborPortDirection
            };
        }
    }
}
