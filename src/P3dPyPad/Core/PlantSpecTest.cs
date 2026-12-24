using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;

namespace P3dPyPad
{
    /// <summary>
    /// Plant 3D 等级库/元件库真机闭环测试。
    /// 所有 Plant 类型均通过反射加载，避免在编译期绑定 2019-2027 的年份专用 DLL。
    /// </summary>
    internal static class PlantSpecTest
    {
        private static Assembly _partsAsm;
        private static Assembly _pipeUiAsm;
        private static Assembly _objectsAsm;
        private static Assembly _specUiAsm;
        private static bool _probed;
        private static string _loadError;

        public static string LastError { get; private set; }

        public static bool EnsureLoaded()
        {
            if (_probed) return _partsAsm != null && _pipeUiAsm != null && _objectsAsm != null;
            _probed = true;
            _partsAsm = FindOrLoadPlantAssembly("PnP3dPartsRepository");
            _pipeUiAsm = FindOrLoadPlantAssembly("PnP3dPipeUI");
            _objectsAsm = FindOrLoadPlantAssembly("PnP3dObjectsMgd");
            _specUiAsm = FindOrLoadPlantAssembly("PnP3dSpecUI");
            if (_partsAsm == null || _pipeUiAsm == null || _objectsAsm == null)
            {
                _loadError = "缺少 Plant 3D 程序集: " +
                    (_partsAsm == null ? "PnP3dPartsRepository " : "") +
                    (_pipeUiAsm == null ? "PnP3dPipeUI " : "") +
                    (_objectsAsm == null ? "PnP3dObjectsMgd" : "");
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

        private static Type PartType
        {
            get { return _partsAsm == null ? null : _partsAsm.GetType("Autodesk.ProcessPower.PartsRepository.Part", false); }
        }

        private static Type SpecPartType
        {
            get { return _objectsAsm == null ? null : _objectsAsm.GetType("Autodesk.ProcessPower.PnP3dObjects.SpecPart", false); }
        }

        public static object OpenSpecification(string specFile)
        {
            if (!EnsureLoaded()) throw new InvalidOperationException(_loadError);
            var t = _partsAsm.GetType(
                "Autodesk.ProcessPower.PartsRepository.Specification.PipePartSpecification", false);
            if (t == null) throw new InvalidOperationException("未找到 PipePartSpecification 类型");
            var m = t.GetMethod("OpenSpecification", BindingFlags.Public | BindingFlags.Static,
                null, new[] { typeof(string), typeof(bool) }, null);
            if (m == null) throw new InvalidOperationException("未找到 OpenSpecification(string,bool)");
            return m.Invoke(null, new object[] { specFile, false });
        }

        public static string[] GetAvailablePartTypes(object repository)
        {
            var m = repository.GetType().GetMethod("GetAvailablePartTypes", Type.EmptyTypes);
            var result = m.Invoke(repository, null);
            var list = new List<string>();
            foreach (var item in (IEnumerable)result)
            {
                if (item != null) list.Add(Convert.ToString(item, CultureInfo.InvariantCulture));
            }
            return list.ToArray();
        }

        public static List<object> SelectParts(object repository, string partType, int maxRows)
        {
            var m = repository.GetType().GetMethod("SelectParts",
                new[] { typeof(string), typeof(string) });
            if (m == null) throw new InvalidOperationException("未找到 SelectParts(string,string)");
            var query = m.Invoke(repository, new object[] { partType, string.Empty });
            var next = query.GetType().GetMethod("NextPart", Type.EmptyTypes);
            var list = new List<object>();
            try
            {
                while (list.Count < maxRows)
                {
                    var part = next.Invoke(query, null);
                    if (part == null) break;
                    list.Add(part);
                }
            }
            finally
            {
                var dispose = query as IDisposable;
                if (dispose != null) dispose.Dispose();
            }
            return list;
        }

        public static string GetPartDisplay(object part)
        {
            if (part == null) return string.Empty;
            try
            {
                var size = Convert.ToString(part.GetType().GetProperty("PartFamilyID").GetValue(part, null),
                    CultureInfo.InvariantCulture);
                var guid = Convert.ToString(part.GetType().GetProperty("PartGuid").GetValue(part, null),
                    CultureInfo.InvariantCulture);
                return string.IsNullOrEmpty(size) ? guid : size + " / " + guid;
            }
            catch { return string.Empty; }
        }

        /// <summary>把 PartsRepository.Part 转成原生 AcPp3dSpecPart（与 InsertInModel 内部同一路径）。</summary>
        public static object MakeSpecPart(object repositoryPart)
        {
            if (!EnsureLoaded()) throw new InvalidOperationException(_loadError);
            // Plant 3D 2019–2027 的原生入口是 PnP3dSpecManager.dll 导出的 C++ 函数
            //   ?makePart3dPart@AcPp3dSpecManager@@SAPEAVAcPp3dSpecPart@@PEAX@Z
            // ILSpy 反编译可见 _Module_.AcPp3dSpecManager.makePart3dPart 为 extern，不是托管方法。
            var handle = GCHandle.Alloc(repositoryPart);
            try
            {
                var ptr = NativeMakePart3dPart(GCHandle.ToIntPtr(handle));
                if (ptr == IntPtr.Zero)
                    throw new InvalidOperationException("makePart3dPart 返回空指针");
                var specType = SpecPartType;
                if (specType == null) throw new InvalidOperationException("未找到 SpecPart 类型");
                var ctor = specType.GetConstructor(
                    BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public,
                    null, new[] { typeof(IntPtr), typeof(bool) }, null);
                if (ctor == null) throw new InvalidOperationException("未找到 SpecPart(IntPtr,bool) 构造函数");
                return ctor.Invoke(new object[] { ptr, true });
            }
            finally
            {
                handle.Free();
            }
        }

        [DllImport("PnP3dSpecManager.dll", EntryPoint = "?makePart3dPart@AcPp3dSpecManager@@SAPEAVAcPp3dSpecPart@@PEAX@Z", CallingConvention = CallingConvention.Cdecl)]
        private static extern IntPtr NativeMakePart3dPart(IntPtr gcHandlePtr);

        [StructLayout(LayoutKind.Sequential)]
        private struct NativePoint3d { public double X; public double Y; public double Z; }

        [DllImport("PnP3dPipeUI.dll",
            EntryPoint = "?DropSpecPartToModel@@YA_NPEB_W0000AEAVAcGePoint3d@@@Z",
            CallingConvention = CallingConvention.Cdecl, CharSet = CharSet.Unicode)]
        private static extern bool NativeDropSpecPartToModel(
            string specName, string partType, string partFamilyId, string size, string guid,
            ref NativePoint3d point);

        /// <summary>按规格名/零件类型/族/规格/记录 GUID 直接放置一个 Plant 3D 零件到模型指定点（无交互）。</summary>
        public static bool DropSpecPartToModel(string specName, string partType, string partFamilyId,
            string size, string guid, Point3d point, out string error)
        {
            error = null;
            try
            {
                var pt = new NativePoint3d { X = point.X, Y = point.Y, Z = point.Z };
                var ok = NativeDropSpecPartToModel(
                    specName ?? string.Empty, partType ?? string.Empty, partFamilyId ?? string.Empty,
                    size ?? string.Empty, guid ?? string.Empty, ref pt);
                if (!ok) error = "DropSpecPartToModel 返回 false";
                return ok;
            }
            catch (Exception ex)
            {
                error = ex.GetType().Name + ": " + ex.Message;
                return false;
            }
        }

        public static object CreatePipe(object specPart, Point3d start, Point3d end,
            object connectFirstPortTo, int lineGroupId, out string error)
        {
            error = null;
            try
            {
                var pipePartType = _pipeUiAsm.GetType(
                    "Autodesk.ProcessPower.PnP3dPipeRouting.PipePart", false);
                if (pipePartType == null) throw new InvalidOperationException("未找到 PipePart");
                var ctor = pipePartType.GetConstructor(new[] { SpecPartType });
                if (ctor == null) throw new InvalidOperationException("未找到 PipePart(SpecPart)");
                var pipePart = ctor.Invoke(new[] { specPart });
                var create = pipePartType.GetMethod("CreatePipe", Type.EmptyTypes);
                var pipe = create.Invoke(pipePart, null);
                if (pipe == null) throw new InvalidOperationException("CreatePipe 返回空");

                pipe.GetType().GetProperty("StartPoint").SetValue(pipe, start, null);
                pipe.GetType().GetProperty("EndPoint").SetValue(pipe, end, null);
                var append = pipe.GetType().GetMethod("Append");
                append.Invoke(pipe, new[] { connectFirstPortTo, null, (object)lineGroupId });

                var ids = pipe.GetType().GetProperty("CreatedIds").GetValue(pipe, null) as ObjectId[];
                if (ids == null || ids.Length == 0)
                    throw new InvalidOperationException("Append 未返回任何 CreatedIds");
                return pipe;
            }
            catch (TargetInvocationException ex) when (ex.InnerException != null)
            {
                error = ex.InnerException.GetType().Name + ": " + ex.InnerException.Message;
                return null;
            }
            catch (Exception ex)
            {
                error = ex.GetType().Name + ": " + ex.Message;
                return null;
            }
        }

        public static int InsertPartIntoModel(object repositoryPart)
        {
            if (!EnsureLoaded()) throw new InvalidOperationException(_loadError);
            var helper = FindSpecHelperType();
            if (helper == null) throw new InvalidOperationException("未找到 PnP3dSpecCheckUpdateUtilMgd");
            var m = helper.GetMethod("InsertInModel", new[] { PartType });
            if (m == null) throw new InvalidOperationException("未找到 InsertInModel(Part)");
            m.Invoke(null, new[] { repositoryPart });
            return 0;
        }

        public static void ReloadSpec(string specName)
        {
            var helper = FindSpecHelperType();
            if (helper == null) return;
            var m = helper.GetMethod("ReloadSpec", new[] { typeof(string) });
            if (m != null) m.Invoke(null, new object[] { specName });
        }

        private static Type FindSpecHelperType()
        {
            var name = "Autodesk.ProcessPower.PnP3dSpecUI.PnP3dSpecCheckUpdateUtilMgd";
            foreach (var asm in new[] { _pipeUiAsm, _specUiAsm })
            {
                if (asm == null) continue;
                var t = asm.GetType(name, false);
                if (t != null) return t;
            }
            return null;
        }

        public static ObjectId[] GetModelSpaceIds(Database db)
        {
            var ids = new List<ObjectId>();
            using (var tr = db.TransactionManager.StartTransaction())
            {
                var bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                var ms = (BlockTableRecord)tr.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForRead);
                foreach (var id in ms)
                {
                    ids.Add(id);
                }
                tr.Commit();
            }
            return ids.ToArray();
        }

        public static double[] GetBounds(Database db, ObjectId id)
        {
            using (var tr = db.TransactionManager.StartTransaction())
            {
                var ent = tr.GetObject(id, OpenMode.ForRead) as Entity;
                if (ent == null) return null;
                try
                {
                    var ext = ent.GeometricExtents;
                    return new[] { ext.MinPoint.X, ext.MinPoint.Y, ext.MinPoint.Z,
                                   ext.MaxPoint.X, ext.MaxPoint.Y, ext.MaxPoint.Z };
                }
                catch { return null; }
                finally { tr.Commit(); }
            }
        }

        public static bool PairResolved(object pair)
        {
            if (pair == null) return false;
            try
            {
                return !(bool)pair.GetType().GetProperty("IsUnresolved").GetValue(pair, null);
            }
            catch { return false; }
        }

        public static Point3d? PairPosition(object pair)
        {
            if (pair == null) return null;
            try
            {
                var port = pair.GetType().GetProperty("Port").GetValue(pair, null);
                if (port == null) return null;
                return (Point3d)port.GetType().GetProperty("Position").GetValue(port, null);
            }
            catch { return null; }
        }
    }
}
