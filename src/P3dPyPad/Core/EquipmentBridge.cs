using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;

namespace P3dPyPad
{
    /// <summary>
    /// AutoCAD Plant 3D 2019–2026 跨版本设备原生 API 反射桥接层。
    /// 不在编译期强绑定特定年份的 PnP3dPipeUI.dll / PnP3dObjectsMgd.dll，
    /// 运行时动态加载当前宿主 Plant 3D 的原生设备服务，确保 .NET 4.7.2 与 .NET 8 全版本通用。
    /// </summary>
    internal static class EquipmentBridge
    {
        private static readonly HashSet<string> CommonPropertyNames = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "Tag",
            "LongDescription",
            "LongDescriptionSize",
            "LongDescriptionFamily",
            "ShortDescription",
            "Material",
            "MaterialCode",
            "Manufacturer",
            "DesignStandard",
            "DesignPressure",
            "DesignTemp",
            "OperatingPressure",
            "OperatingTemp",
            "Weight",
            "WeightUnit",
            "Comment",
            "Description",
            "PartCategory"
        };

        private static Assembly _pipeUiAsm;
        private static Assembly _objectsAsm;
        private static Type _equipmentHelperType;
        private static Type _equipmentType;
        private static Type _equipmentEntityType;
        private static bool _probed;

        public static bool IsAvailable
        {
            get
            {
                EnsureLoaded();
                return _equipmentHelperType != null && _equipmentType != null;
            }
        }

        private static void EnsureLoaded()
        {
            if (_probed) return;
            _probed = true;

            try
            {
                _pipeUiAsm = FindOrLoadPlantAssembly("PnP3dPipeUI");
                _objectsAsm = FindOrLoadPlantAssembly("PnP3dObjectsMgd");

                if (_pipeUiAsm != null)
                {
                    _equipmentHelperType = _pipeUiAsm.GetType("Autodesk.ProcessPower.PnP3dEquipment.EquipmentHelper", false);
                    _equipmentType = _pipeUiAsm.GetType("Autodesk.ProcessPower.PnP3dEquipment.EquipmentType", false);
                }

                if (_objectsAsm != null)
                {
                    _equipmentEntityType = _objectsAsm.GetType("Autodesk.ProcessPower.PnP3dObjects.Equipment", false);
                }
            }
            catch
            {
            }
        }

        private static Assembly FindOrLoadPlantAssembly(string simpleName)
        {
            foreach (var loaded in AppDomain.CurrentDomain.GetAssemblies())
            {
                try
                {
                    if (string.Equals(loaded.GetName().Name, simpleName, StringComparison.OrdinalIgnoreCase))
                    {
                        return loaded;
                    }
                }
                catch
                {
                }
            }

            var plntDir = Path.Combine(AppDomain.CurrentDomain.BaseDirectory ?? string.Empty, "PLNT3D");
            var path = Path.Combine(plntDir, simpleName + ".dll");
            if (File.Exists(path))
            {
                try
                {
                    return Assembly.LoadFrom(path);
                }
                catch
                {
                }
            }

            return null;
        }

        private static IDisposable CreateHelperInstance(out object helper)
        {
            helper = null;
            EnsureLoaded();
            if (_equipmentHelperType == null) return null;

            try
            {
                helper = Activator.CreateInstance(_equipmentHelperType);
                return helper as IDisposable;
            }
            catch
            {
                return null;
            }
        }

        public static string TryGetEquipmentPackageFolder()
        {
            try
            {
                using (CreateHelperInstance(out var helper))
                {
                    if (helper == null) return null;
                    var prop = _equipmentHelperType.GetProperty("EquipmentPackageFolder");
                    var val = prop?.GetValue(helper, null) as string;
                    if (!string.IsNullOrEmpty(val) && Directory.Exists(val))
                    {
                        return val;
                    }
                }
            }
            catch
            {
            }
            return null;
        }

        /// <summary>最近一次模板加载失败的原始异常信息（供无人值守测试定位）。</summary>
        public static string LastTemplateLoadError { get; private set; }

        /// <summary>
        /// 基于选定的 .peqx 模板构建“创建设备”会话，并尽可能结合当前 Plant 3D 项目上下文初始化位号与工程特性。
        /// </summary>
        public static EquipmentEditSession CreateSessionFromTemplate(EquipmentTemplateItem template)
        {
            LastTemplateLoadError = null;
            if (template == null) return null;

            var session = new EquipmentEditSession
            {
                Mode = EquipmentDialogMode.Create,
                Template = template,
                EquipmentName = template.Name,
                DisplayName = template.DisplayName,
                CategoryDisplayName = template.CategoryDisplayName,
                LengthUnit = string.IsNullOrEmpty(template.LengthUnit) ? "mm" : template.LengthUnit
            };

            object nativeEq = null;
            try
            {
                using (CreateHelperInstance(out var helper))
                {
                    if (helper == null)
                    {
                        LastTemplateLoadError = "EquipmentHelper 实例创建失败";
                    }
                    else if (_equipmentType == null)
                    {
                        LastTemplateLoadError = "未找到 EquipmentType 类型";
                    }
                    else
                    {
                        var getFromPkg = _equipmentType.GetMethod("GetFromPackage", BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(string) }, null);
                        if (getFromPkg == null)
                        {
                            LastTemplateLoadError = "EquipmentType.GetFromPackage(string) 不存在";
                        }
                        else
                        {
                            nativeEq = getFromPkg.Invoke(null, new object[] { template.FilePath });
                            if (nativeEq == null)
                            {
                                LastTemplateLoadError = string.Format(
                                    "GetFromPackage 返回 null（模板 {0}，文件存在={1}）",
                                    template.FilePath, File.Exists(template.FilePath));
                            }
                        }

                        if (nativeEq != null)
                        {
                            var makeForProj = _equipmentHelperType.GetMethod("MakeEquipmentForProject", new[] { _equipmentType });
                            if (makeForProj != null)
                            {
                                var projEq = makeForProj.Invoke(helper, new[] { nativeEq });
                                if (projEq != null) nativeEq = projEq;
                            }

                            var initTag = _equipmentHelperType.GetMethod("InitTagRelatedProperties", new[] { _equipmentType });
                            initTag?.Invoke(helper, new[] { nativeEq });
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                LastTemplateLoadError = ex is TargetInvocationException tie && tie.InnerException != null
                    ? tie.InnerException.Message
                    : ex.Message;
                nativeEq = null;
            }

            if (nativeEq != null)
            {
                session.NativeEquipmentType = nativeEq;
                PopulateSessionFromNativeEquipment(session, nativeEq, template);
                // 原生对象的参数值在部分模板上只是占位值（例如球罐 D_SPHERE 变成 800），
                // 以 .peqx 里声明的默认值为准覆盖，确保创建设备与模板/脚本尺寸一致。
                //
                // 但这条覆盖只对**自定义模板（脚本以 mm 手写）**成立。
                // Plant 3D 自带的英制模板（如 SumpPump/CAPD1a、CentrifugalPump/CAPS1a
                // 的 LengthUnit="in"）在 GetFromPackage 后，原生参数已经是按宿主单位
                // 换算好的值；若再用 peqx 里的英寸原始值覆盖，会把 20in 写成 20mm，
                // 甚至让个别内置泵参数非法而创建失败（CAPD1a 失败即属此类）。
                // 因此内置模板一律保留原生参数，只有在用户确实改过参数时才回写。
                if (template.IsCustom)
                {
                    ApplyTemplateDefaultParameters(session, template);
                }
            }
            else
            {
                // 离线/兜底模式：直接使用 .peqx XML 解析出的默认参数与管嘴
                session.Parameters = template.DefaultParameters.Select(p => p.Clone()).ToList();
                session.Nozzles = template.DefaultNozzles.Select(n => n.Clone()).ToList();
                session.Properties = BuildFallbackProperties(template);
            }

            return session;
        }

        /// <summary>
        /// 从图面选取（或使用预选的）Plant 3D Equipment 实体并读取其完整参数、位号、工程特性与管嘴。
        /// </summary>
        public static bool TrySelectAndLoadEquipmentForEdit(
            Document doc,
            IEnumerable<EquipmentTemplateItem> templateCache,
            out EquipmentEditSession session,
            out string errorMessage)
        {
            session = null;
            errorMessage = null;

            if (doc == null)
            {
                errorMessage = LocalizationManager.T("EqErrNoDoc", "没有打开的图形文档。", "No active drawing document.");
                return false;
            }

            EnsureLoaded();
            if (!IsAvailable)
            {
                errorMessage = LocalizationManager.T("EqErrNoPlantApi", "当前环境未加载 Plant 3D 设备模块 (PnP3dPipeUI.dll)。", "Plant 3D equipment API is not available.");
                return false;
            }

            var targetId = FindPreselectedEquipmentId(doc);
            if (targetId.IsNull)
            {
                var peo = new PromptEntityOptions("\n" + LocalizationManager.T("EqPromptSelect", "请选择要编辑的 Plant 3D 设备: ", "Select a Plant 3D equipment to edit: "));
                peo.SetRejectMessage("\n" + LocalizationManager.T("EqPromptReject", "所选图元不是 Plant 3D 设备，请重新选择。", "Selected entity is not a Plant 3D equipment."));
                var per = doc.Editor.GetEntity(peo);
                if (per.Status != PromptStatus.OK)
                {
                    return false;
                }
                targetId = per.ObjectId;
            }

            if (!IsEquipmentEntity(doc.Database, targetId))
            {
                errorMessage = LocalizationManager.T("EqErrNotEquipment", "所选对象不是 Plant 3D 设备实体。", "Selected object is not a Plant 3D equipment entity.");
                return false;
            }

            return TryLoadEquipmentById(doc, targetId, templateCache, out session, out errorMessage);
        }

        public static bool TryLoadEquipmentById(
            Document doc,
            ObjectId targetId,
            IEnumerable<EquipmentTemplateItem> templateCache,
            out EquipmentEditSession session,
            out string errorMessage)
        {
            session = null;
            errorMessage = null;

            try
            {
                object nativeEq = null;
                using (CreateHelperInstance(out var helper))
                {
                    if (helper == null)
                    {
                        errorMessage = LocalizationManager.T("EqErrHelperFail", "无法初始化 Plant 3D EquipmentHelper。", "Failed to initialize EquipmentHelper.");
                        return false;
                    }

                    var retrieve = _equipmentHelperType.GetMethod("RetrieveEquipmentFromInstance", new[] { typeof(ObjectId) });
                    if (retrieve == null)
                    {
                        errorMessage = "RetrieveEquipmentFromInstance API not found.";
                        return false;
                    }

                    using (doc.LockDocument())
                    {
                        nativeEq = retrieve.Invoke(helper, new object[] { targetId });
                    }
                }

                if (nativeEq == null)
                {
                    errorMessage = LocalizationManager.T("EqErrRetrieveNull", "无法读取该设备的参数化定义（可能是纯块转换或损坏的设备实体）。", "Failed to retrieve equipment definition from selected instance.");
                    return false;
                }

                var eqName = GetStringProp(nativeEq, "Name");
                var eqDisp = GetStringProp(nativeEq, "DisplayName");
                var partType = GetStringProp(nativeEq, "PartType");
                var lengthUnit = GetStringProp(nativeEq, "LengthUnit");
                var template = EquipmentCatalogService.FindTemplateByName(eqName, templateCache);

                session = new EquipmentEditSession
                {
                    Mode = EquipmentDialogMode.Edit,
                    TargetObjectId = targetId,
                    NativeEquipmentType = nativeEq,
                    Template = template,
                    EquipmentName = eqName,
                    DisplayName = !string.IsNullOrWhiteSpace(eqDisp) ? eqDisp : (template?.DisplayName ?? eqName),
                    CategoryDisplayName = template?.CategoryDisplayName ?? EquipmentCatalogService.GetCategoryDisplayName(partType),
                    LengthUnit = string.IsNullOrEmpty(lengthUnit) ? "mm" : lengthUnit
                };

                PopulateSessionFromNativeEquipment(session, nativeEq, template);
                return true;
            }
            catch (TargetInvocationException tex)
            {
                errorMessage = tex.InnerException?.Message ?? tex.Message;
                return false;
            }
            catch (Exception ex)
            {
                errorMessage = ex.Message;
                return false;
            }
        }

        private static EquipmentEditSession _pendingSession;
        private static Action<bool, ObjectId, string> _pendingCallback;

        /// <summary>
        /// 注册待放置的设备会话与完成回调，供文档命令上下文中的 PYEQPLACE 消费，
        /// 避免在非模态 WPF 按钮事件中直接启动 EntityJig 导致视图中键平移与透明缩放失效。
        /// </summary>
        public static void SetPendingPlacement(EquipmentEditSession session, Action<bool, ObjectId, string> onCompleted)
        {
            _pendingSession = session;
            _pendingCallback = onCompleted;
        }

        /// <summary>
        /// 在 AutoCAD 标准文档命令上下文中执行待放置设备的 3D 拖拽与旋转交互。
        /// </summary>
        public static void ExecutePendingPlacement(Document doc)
        {
            var session = _pendingSession;
            var callback = _pendingCallback;
            _pendingSession = null;
            _pendingCallback = null;

            if (doc == null || session == null)
            {
                return;
            }

            try
            {
                Autodesk.AutoCAD.ApplicationServices.Application.MainWindow?.Focus();
            }
            catch
            {
                // 忽略焦点切换异常
            }

            var ok = PlaceNewEquipment(doc, session, out var createdId, out var errorMessage);
            callback?.Invoke(ok, createdId, errorMessage);
        }

        /// <summary>
        /// 在图面上带 3D 实时预览（平移 Jig + 旋转 Jig）交互式定位并创建原生 Plant 3D 设备实体。
        /// </summary>
        public static bool PlaceNewEquipment(Document doc, EquipmentEditSession session, out ObjectId createdId, out string errorMessage)
        {
            return PlaceNewEquipmentCore(doc, session, null, 0.0, true, out createdId, out errorMessage);
        }

        /// <summary>
        /// 无人值守创建设备：不进入拖拽/旋转 Jig，直接放到指定点与角度。
        /// 用于 PYE QTEST 批量验证"设备脚本能否真正在 Plant 3D 中创建出来"。
        /// </summary>
        public static bool PlaceNewEquipmentAt(
            Document doc,
            EquipmentEditSession session,
            Point3d location,
            double rotationDegrees,
            out ObjectId createdId,
            out string errorMessage)
        {
            return PlaceNewEquipmentCore(doc, session, location, rotationDegrees, false, out createdId, out errorMessage);
        }

        private static bool PlaceNewEquipmentCore(
            Document doc,
            EquipmentEditSession session,
            Point3d? location,
            double rotationDegrees,
            bool interactive,
            out ObjectId createdId,
            out string errorMessage)
        {
            createdId = ObjectId.Null;
            errorMessage = null;

            if (doc == null || session == null)
            {
                errorMessage = LocalizationManager.T("EqErrNoDoc", "没有打开的图形文档。", "No active drawing document.");
                return false;
            }

            if (session.NativeEquipmentType == null)
            {
                errorMessage = LocalizationManager.T("EqErrNoNative", "当前设备模板未成功加载原生 EquipmentType，无法在 Plant 3D 中创建。", "Native EquipmentType is not loaded.");
                return false;
            }

            try
            {
                WriteSessionBackToNativeEquipment(session);

                using (doc.LockDocument())
                using (CreateHelperInstance(out var helper))
                {
                    if (helper == null)
                    {
                        errorMessage = "EquipmentHelper unavailable.";
                        return false;
                    }

                    var createMethod = _equipmentHelperType.GetMethods(BindingFlags.Public | BindingFlags.Instance)
                        .FirstOrDefault(m => m.Name == "CreateEquipmentEntity" && m.GetParameters().Length == 6);
                    if (createMethod == null)
                    {
                        errorMessage = "CreateEquipmentEntity API not found.";
                        return false;
                    }

                    var dwgName = GetSnapshotBlockName(session.NativeEquipmentType, doc.Name);
                    var dwgScale = 1.0;
                    var invokeArgs = new object[]
                    {
                        session.NativeEquipmentType,
                        dwgName,
                        dwgScale,
                        doc.Database,
                        null,
                        null
                    };

                    var eqEntity = createMethod.Invoke(helper, invokeArgs) as Entity;
                    if (eqEntity == null)
                    {
                        errorMessage = LocalizationManager.T("EqErrCreateNull", "Plant 3D 未能生成设备实体，请检查脚本是否已注册 (PLANTREGISTERCUSTOMSCRIPTS) 且参数合法。", "Failed to create equipment entity. Ensure the custom script is registered.");
                        return false;
                    }

                    var equipPart = invokeArgs[4];
                    var nozzleParts = invokeArgs[5];

                    if (!interactive)
                    {
                        // 无人值守：直接落到指定点，不做拖拽/旋转预览。
                        var target = location ?? Point3d.Origin;
                        var rad = rotationDegrees * Math.PI / 180.0;
                        if (Math.Abs(rad) > 1e-9)
                        {
                            eqEntity.TransformBy(Matrix3d.Rotation(rad, Vector3d.ZAxis, Point3d.Origin));
                        }
                        if (target.DistanceTo(Point3d.Origin) > 1e-9)
                        {
                            eqEntity.TransformBy(Matrix3d.Displacement(target - Point3d.Origin));
                        }
                    }
                    else
                    {
                        // 预设初始旋转角与标高偏移
                        var initRad = session.RotationDegrees * Math.PI / 180.0;
                        if (Math.Abs(initRad) > 1e-6)
                        {
                            eqEntity.TransformBy(Matrix3d.Rotation(initRad, Vector3d.ZAxis, Point3d.Origin));
                        }
                        if (Math.Abs(session.Elevation) > 1e-6)
                        {
                            eqEntity.TransformBy(Matrix3d.Displacement(new Vector3d(0, 0, session.Elevation)));
                        }

                        // 阶段一：3D 实体跟随光标平移预览 Jig
                        var movePrompt = "\n" + LocalizationManager.T("EqPromptBasePoint", "指定设备放置点: ", "Specify equipment insertion point: ");
                        var moveJig = new EquipmentMoveJig(eqEntity, session.Elevation, movePrompt);
                        var moveRes = doc.Editor.Drag(moveJig);
                        if (moveRes.Status != PromptStatus.OK)
                        {
                            eqEntity.Dispose();
                            return false;
                        }

                        // 阶段二：3D 实体实时旋转预览 Jig（支持直接回车保留当前角度）
                        var rotPrompt = "\n" + string.Format(
                            LocalizationManager.T("EqPromptAngle", "指定旋转角度 <回车保持 {0:0.##}°>: ", "Specify rotation angle <Enter to keep {0:0.##}°>: "),
                            session.RotationDegrees);
                        var rotJig = new EquipmentRotateJig(eqEntity, moveJig.CurrentPoint, rotPrompt);
                        var rotRes = doc.Editor.Drag(rotJig);
                        if (rotRes.Status == PromptStatus.Cancel && !rotJig.AcceptedDefault)
                        {
                            eqEntity.Dispose();
                            return false;
                        }
                    }

                    using (var tr = doc.Database.TransactionManager.StartTransaction())
                    {
                        var bt = (BlockTable)tr.GetObject(doc.Database.BlockTableId, OpenMode.ForRead);
                        var ms = (BlockTableRecord)tr.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForWrite);
                        createdId = ms.AppendEntity(eqEntity);
                        tr.AddNewlyCreatedDBObject(eqEntity, true);
                        tr.Commit();
                    }

                    TryLinkNewEquipmentToDataManager(helper, doc.Database, createdId, session.NativeEquipmentType, equipPart, nozzleParts);
                    doc.Editor.Regen();
                    return true;
                }
            }
            catch (TargetInvocationException tex)
            {
                errorMessage = tex.InnerException?.Message ?? tex.Message;
                return false;
            }
            catch (Exception ex)
            {
                errorMessage = ex.Message;
                return false;
            }
        }

        private sealed class EquipmentMoveJig : EntityJig
        {
            private readonly double _elevation;
            private readonly string _prompt;
            private Point3d _lastPoint;
            private Point3d _currentPoint;

            public Point3d CurrentPoint => _currentPoint;

            public EquipmentMoveJig(Entity entity, double elevation, string prompt)
                : base(entity)
            {
                _elevation = elevation;
                _prompt = prompt;
                _lastPoint = new Point3d(0, 0, elevation);
                _currentPoint = _lastPoint;
            }

            protected override SamplerStatus Sampler(JigPrompts prompts)
            {
                var opts = new JigPromptPointOptions(_prompt)
                {
                    UserInputControls = UserInputControls.Accept3dCoordinates | UserInputControls.NoZeroResponseAccepted
                };
                var res = prompts.AcquirePoint(opts);
                if (res.Status != PromptStatus.OK)
                {
                    return SamplerStatus.Cancel;
                }

                var next = new Point3d(res.Value.X, res.Value.Y, res.Value.Z + _elevation);
                if (next.DistanceTo(_currentPoint) < 1e-4)
                {
                    return SamplerStatus.NoChange;
                }

                _currentPoint = next;
                return SamplerStatus.OK;
            }

            protected override bool Update()
            {
                var delta = _currentPoint - _lastPoint;
                if (delta.Length > 1e-6)
                {
                    Entity.TransformBy(Matrix3d.Displacement(delta));
                    _lastPoint = _currentPoint;
                }
                return true;
            }
        }

        private sealed class EquipmentRotateJig : EntityJig
        {
            private readonly Point3d _basePoint;
            private readonly string _prompt;
            private double _lastAngle;
            private double _currentAngle;

            public bool AcceptedDefault { get; private set; }

            public EquipmentRotateJig(Entity entity, Point3d basePoint, string prompt)
                : base(entity)
            {
                _basePoint = basePoint;
                _prompt = prompt;
                _lastAngle = 0.0;
                _currentAngle = 0.0;
            }

            protected override SamplerStatus Sampler(JigPrompts prompts)
            {
                var opts = new JigPromptAngleOptions(_prompt)
                {
                    BasePoint = _basePoint,
                    UseBasePoint = true,
                    UserInputControls = UserInputControls.NullResponseAccepted | UserInputControls.Accept3dCoordinates
                };
                var res = prompts.AcquireAngle(opts);
                if (res.Status == PromptStatus.None)
                {
                    AcceptedDefault = true;
                    return SamplerStatus.Cancel;
                }
                if (res.Status != PromptStatus.OK)
                {
                    return SamplerStatus.Cancel;
                }

                if (Math.Abs(res.Value - _currentAngle) < 1e-4)
                {
                    return SamplerStatus.NoChange;
                }

                _currentAngle = res.Value;
                return SamplerStatus.OK;
            }

            protected override bool Update()
            {
                var delta = _currentAngle - _lastAngle;
                if (Math.Abs(delta) > 1e-6)
                {
                    Entity.TransformBy(Matrix3d.Rotation(delta, Vector3d.ZAxis, _basePoint));
                    _lastAngle = _currentAngle;
                }
                return true;
            }
        }

        /// <summary>
        /// 原地更新图面中已有设备的尺寸参数、位号与工程特性（保留 ObjectId 与管嘴连接）。
        /// </summary>
        public static bool ApplyEditToEquipment(Document doc, EquipmentEditSession session, out string errorMessage)
        {
            errorMessage = null;
            if (doc == null || session == null || session.TargetObjectId.IsNull || session.NativeEquipmentType == null)
            {
                errorMessage = LocalizationManager.T("EqErrInvalidSession", "当前编辑会话无效。", "Invalid equipment edit session.");
                return false;
            }

            try
            {
                WriteSessionBackToNativeEquipment(session);

                using (doc.LockDocument())
                using (CreateHelperInstance(out var helper))
                {
                    if (helper == null)
                    {
                        errorMessage = "EquipmentHelper unavailable.";
                        return false;
                    }

                    var updateMethod = _equipmentHelperType.GetMethod(
                        "UpdateEquipmentEntity",
                        new[] { typeof(ObjectId), _equipmentType, typeof(string), typeof(double) });
                    if (updateMethod == null)
                    {
                        errorMessage = "UpdateEquipmentEntity API not found.";
                        return false;
                    }

                    var ok = (bool)updateMethod.Invoke(helper, new object[]
                    {
                        session.TargetObjectId,
                        session.NativeEquipmentType,
                        GetSnapshotBlockName(session.NativeEquipmentType, doc.Name),
                        1.0
                    });

                    if (!ok)
                    {
                        errorMessage = LocalizationManager.T("EqErrUpdateFail", "设备更新未生效，请检查参数值是否合法。", "Equipment update returned false.");
                        return false;
                    }

                    doc.Editor.Regen();
                    return true;
                }
            }
            catch (TargetInvocationException tex)
            {
                errorMessage = tex.InnerException?.Message ?? tex.Message;
                return false;
            }
            catch (Exception ex)
            {
                errorMessage = ex.Message;
                return false;
            }
        }

        private static void TryLinkNewEquipmentToDataManager(
            object helper,
            Database db,
            ObjectId equipId,
            object nativeEq,
            object equipPart,
            object nozzleParts)
        {
            try
            {
                // 优先调用 saveBlob / UpdateEquipmentEntity 让 Plant 3D 完成内部数据链接与标高/属性落盘
                var updateMethod = _equipmentHelperType.GetMethod(
                    "UpdateEquipmentEntity",
                    new[] { typeof(ObjectId), _equipmentType, typeof(string), typeof(double) });
                if (updateMethod != null && !equipId.IsNull)
                {
                    var dlm = _equipmentHelperType.GetProperty("DLManager")?.GetValue(helper, null);
                    if (dlm != null && equipPart != null)
                    {
                        // 尝试 AddToDatabase(ObjectId, PartSizeProperties) 或 AcceptChanges
                        var addToDb = dlm.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
                            .FirstOrDefault(m => m.Name == "AcceptChanges" && m.GetParameters().Length == 0);
                        addToDb?.Invoke(dlm, null);
                    }
                    updateMethod.Invoke(helper, new object[]
                    {
                        equipId,
                        nativeEq,
                        GetSnapshotBlockName(nativeEq, db?.Filename),
                        1.0
                    });
                }
            }
            catch
            {
            }
        }

        /// <summary>
        /// 决定传给 CreateEquipmentEntity / 数据管理器的"快照图形 DWG"参数。
        ///
        /// Type=C 参数化设备由 Plant 3D 直接按脚本生成几何，官方创建路径不会读快照图形。
        /// 若把当前图形名当作快照 DWG 传入，原生 API 会先清空 blockID 再尝试读该文件；
        /// 未保存图形或读不到时它不抛异常、直接返回 null，表现为"未能生成设备实体"。
        ///
        /// 因此：参数化设备**只在当前图形文件真实存在于磁盘**时才传 DWG 名，
        /// 否则传 null 走纯脚本建模。注意不能无条件传 null——部分宿主版本的创建路径
        /// 需要这个参数才能正确初始化脚本上下文，无条件置空同样会改变生成的几何。
        /// </summary>
        private static string GetSnapshotBlockName(object nativeEq, string fallbackDwgName)
        {
            if (nativeEq == null)
            {
                return fallbackDwgName;
            }

            bool isParametric;
            try
            {
                var method = nativeEq.GetType().GetMethod(
                    "IsParametricEquipment",
                    BindingFlags.Public | BindingFlags.Instance);
                if (method == null || method.ReturnType != typeof(bool))
                {
                    // 拿不到判定就保持旧行为，不冒险改变调用约定。
                    return fallbackDwgName;
                }
                isParametric = (bool)method.Invoke(nativeEq, null);
            }
            catch
            {
                return fallbackDwgName;
            }

            if (!isParametric)
            {
                return fallbackDwgName;
            }

            // 参数化设备：图形已存盘且文件存在才传，避免原生 API 读不到而返回 null。
            if (!string.IsNullOrWhiteSpace(fallbackDwgName) && File.Exists(fallbackDwgName))
            {
                return fallbackDwgName;
            }
            return null;
        }

        private static ObjectId FindPreselectedEquipmentId(Document doc)
        {
            try
            {
                var implied = doc.Editor.SelectImplied();
                if (implied.Status == PromptStatus.OK && implied.Value != null && implied.Value.Count > 0)
                {
                    foreach (SelectedObject so in implied.Value)
                    {
                        if (so != null && IsEquipmentEntity(doc.Database, so.ObjectId))
                        {
                            return so.ObjectId;
                        }
                    }
                }
            }
            catch
            {
            }
            return ObjectId.Null;
        }

        private static bool IsEquipmentEntity(Database db, ObjectId id)
        {
            if (db == null || id.IsNull || !id.IsValid || id.IsErased) return false;
            try
            {
                using (var tr = db.TransactionManager.StartTransaction())
                {
                    var obj = tr.GetObject(id, OpenMode.ForRead);
                    if (obj == null) return false;
                    if (_equipmentEntityType != null && _equipmentEntityType.IsInstanceOfType(obj))
                    {
                        return true;
                    }
                    var typeName = obj.GetType().FullName ?? string.Empty;
                    return typeName.IndexOf("Equipment", StringComparison.OrdinalIgnoreCase) >= 0;
                }
            }
            catch
            {
                return false;
            }
        }

        private static void PopulateSessionFromNativeEquipment(EquipmentEditSession session, object nativeEq, EquipmentTemplateItem template)
        {
            session.EquipmentTag = GetStringProp(nativeEq, "EquipmentTag");
            session.Elevation = GetDoubleProp(nativeEq, "Elevation");

            var pyTooltips = template != null
                ? EquipmentCatalogService.LoadScriptParamTooltips(template.ScriptPath)
                : new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);

            var unit = string.IsNullOrEmpty(session.LengthUnit) ? "mm" : session.LengthUnit;

            // 1. 主参数
            var paramsList = new List<EquipmentParamItem>();
            var nativeParams = GetProp(nativeEq, "Parameters") as IEnumerable;
            if (nativeParams != null)
            {
                foreach (var p in nativeParams)
                {
                    var item = ConvertNativeParam(p, string.Empty, -1, unit, pyTooltips);
                    if (item != null) paramsList.Add(item);
                }
            }

            // 2. 分组参数 (Categories)
            var nativeCats = GetProp(nativeEq, "Categories") as IEnumerable;
            if (nativeCats != null)
            {
                var catIdx = 0;
                foreach (var cat in nativeCats)
                {
                    var catDisp = GetStringProp(cat, "DisplayName");
                    var catName = !string.IsNullOrWhiteSpace(catDisp) ? catDisp : GetStringProp(cat, "Name");
                    var cParams = GetProp(cat, "Parameters") as IEnumerable;
                    if (cParams != null)
                    {
                        foreach (var p in cParams)
                        {
                            var item = ConvertNativeParam(p, catName, catIdx, unit, pyTooltips);
                            if (item != null) paramsList.Add(item);
                        }
                    }
                    catIdx++;
                }
            }

            session.Parameters = paramsList;

            // 3. 工程特性 (PartProperties)
            var propList = new List<EquipmentPropertyItem>();
            var nativeProps = GetProp(nativeEq, "PartProperties") as IEnumerable;
            if (nativeProps != null)
            {
                foreach (var pr in nativeProps)
                {
                    var pname = GetStringProp(pr, "Name");
                    if (string.IsNullOrWhiteSpace(pname)) continue;
                    if (pname.StartsWith(".", StringComparison.Ordinal)) continue;

                    var disp = GetStringProp(pr, "DisplayName");
                    var val = GetStringProp(pr, "Value");
                    var defVal = GetStringProp(pr, "DefaultValue");

                    propList.Add(new EquipmentPropertyItem
                    {
                        Name = pname,
                        DisplayName = string.IsNullOrWhiteSpace(disp) ? pname : disp,
                        Value = val,
                        DefaultValue = defVal,
                        IsCommon = CommonPropertyNames.Contains(pname),
                        IsReadOnly = string.Equals(pname, "PartType", StringComparison.OrdinalIgnoreCase)
                            || string.Equals(pname, "PartSubType", StringComparison.OrdinalIgnoreCase)
                    });
                }
            }

            // 常用工程特性置顶排序
            propList.Sort((a, b) =>
            {
                var c = b.IsCommon.CompareTo(a.IsCommon);
                if (c != 0) return c;
                return string.Compare(a.LabelText, b.LabelText, StringComparison.CurrentCultureIgnoreCase);
            });
            session.Properties = propList;

            // 4. 管嘴 (Nozzles)
            var nozzleList = new List<EquipmentNozzleItem>();
            var nativeNozzles = GetProp(nativeEq, "Nozzles") as IEnumerable;
            if (nativeNozzles != null)
            {
                var idx = 1;
                foreach (var nz in nativeNozzles)
                {
                    var nTag = GetStringProp(nz, "NozzleTag");
                    var nName = GetStringProp(nz, "Name");
                    var pName = GetStringProp(nz, "PortName");
                    var pIdx = GetIntProp(nz, "PortIndex");
                    var ndObj = GetProp(nz, "NozzleSize");
                    var ndStr = ndObj != null ? ndObj.ToString() : string.Empty;

                    nozzleList.Add(new EquipmentNozzleItem
                    {
                        PortIndex = pIdx > 0 ? pIdx : idx,
                        PortName = string.IsNullOrEmpty(pName) ? ("S" + idx) : pName,
                        Name = string.IsNullOrEmpty(nName) ? ("Nozzle " + idx) : nName,
                        NozzleTag = !string.IsNullOrWhiteSpace(nTag) ? nTag : (string.IsNullOrEmpty(nName) ? ("Nozzle " + idx) : nName),
                        NominalSize = ndStr,
                        PressureClass = GetStringProp(nz, "PressureClass"),
                        Facing = GetStringProp(nz, "Facing"),
                        EndType = !string.IsNullOrEmpty(GetStringProp(nz, "NozzleEndType"))
                            ? GetStringProp(nz, "NozzleEndType")
                            : GetStringProp(nz, "EndType"),
                        LongDescription = GetStringProp(nz, "LongDescription")
                    });
                    idx++;
                }
            }
            session.Nozzles = nozzleList;
        }

        private static void WriteSessionBackToNativeEquipment(EquipmentEditSession session)
        {
            var nativeEq = session.NativeEquipmentType;
            if (nativeEq == null) return;

            SetProp(nativeEq, "EquipmentTag", session.EquipmentTag ?? string.Empty);
            SetProp(nativeEq, "Elevation", session.Elevation);

            // 回写主参数。
            //
            // 关键：凡是"来自 .peqx 模板声明值"的参数必须无条件写回原生对象。
            // 原生 EquipmentType 里这些参数的 Value 往往是 Plant 3D 模板自带的占位值，
            // 与脚本/模板声明的尺寸并不一致；不写回就等于让 CreateEquipmentEntity
            // 拿错尺寸建模——这正是"脚本测试外形正确、创建设备外形错误"的根因。
            //
            // 早期版本写成"只回写 Value != DefaultValue"，而 ApplyTemplateDefaultParameters
            // 又把两者设成相等，于是回写被整段跳过，bug 就藏在这里。
            var mainMap = session.Parameters
                .Where(p => p.CategoryIndex < 0)
                .ToDictionary(p => p.Name, p => p, StringComparer.OrdinalIgnoreCase);
            var nativeParams = GetProp(nativeEq, "Parameters") as IEnumerable;
            if (nativeParams != null)
            {
                foreach (var p in nativeParams)
                {
                    var pname = GetStringProp(p, "Name");
                    if (!string.IsNullOrEmpty(pname) && mainMap.TryGetValue(pname, out var item)
                        && ShouldWriteBackParam(item))
                    {
                        SetProp(p, "Value", NormalizeParamValue(item));
                    }
                }
            }

            // 回写分组参数
            var nativeCats = GetProp(nativeEq, "Categories") as IEnumerable;
            if (nativeCats != null)
            {
                var catIdx = 0;
                foreach (var cat in nativeCats)
                {
                    var catMap = session.Parameters
                        .Where(p => p.CategoryIndex == catIdx)
                        .ToDictionary(p => p.Name, p => p, StringComparer.OrdinalIgnoreCase);
                    var cParams = GetProp(cat, "Parameters") as IEnumerable;
                    if (cParams != null)
                    {
                        foreach (var p in cParams)
                        {
                            var pname = GetStringProp(p, "Name");
                            if (!string.IsNullOrEmpty(pname) && catMap.TryGetValue(pname, out var item)
                                && ShouldWriteBackParam(item))
                            {
                                SetProp(p, "Value", NormalizeParamValue(item));
                            }
                        }
                    }
                    catIdx++;
                }
            }

            // 回写工程特性
            var propMap = session.Properties
                .Where(p => !p.IsReadOnly)
                .ToDictionary(p => p.Name, p => p.Value ?? string.Empty, StringComparer.OrdinalIgnoreCase);
            var nativeProps = GetProp(nativeEq, "PartProperties") as IEnumerable;
            if (nativeProps != null)
            {
                foreach (var pr in nativeProps)
                {
                    var pname = GetStringProp(pr, "Name");
                    if (!string.IsNullOrEmpty(pname) && propMap.TryGetValue(pname, out var newVal))
                    {
                        SetProp(pr, "Value", newVal);
                    }
                }
            }

            // 回写管嘴位号
            var nativeNozzles = GetProp(nativeEq, "Nozzles") as IEnumerable;
            if (nativeNozzles != null)
            {
                var idx = 0;
                foreach (var nz in nativeNozzles)
                {
                    if (idx < session.Nozzles.Count)
                    {
                        SetProp(nz, "NozzleTag", session.Nozzles[idx].NozzleTag ?? string.Empty);
                    }
                    idx++;
                }
            }
        }

        /// <summary>
        /// 用 .peqx 模板里声明的参数默认值覆盖会话参数的 Value，**但保留原生 DefaultValue 不动**。
        ///
        /// 这里只改 Value 是有意为之：
        /// - 原生 EquipmentType 的参数值在个别模板上不可靠（创建出来的实体明显偏小），
        ///   所以创建时要按模板 XML 的值回写，保证"看到多大就创建多大"；
        /// - 但 DefaultValue 必须保持原生值，它是 WriteSessionBackToNativeEquipment
        ///   判断"用户是否真的改过参数"的基准。
        ///
        /// 早期版本把 DefaultValue 也一起改成了模板值，结果 Value == DefaultValue 恒成立，
        /// 回写分支被整段跳过，原生对象拿不到模板尺寸——表现为"脚本测试外形正确、
        /// 创建设备外形错误"。不要把 DefaultValue 卷进来。
        /// </summary>
        private static void ApplyTemplateDefaultParameters(EquipmentEditSession session, EquipmentTemplateItem template)
        {
            if (session == null || template == null || template.DefaultParameters == null || template.DefaultParameters.Count == 0)
            {
                return;
            }

            var byName = new Dictionary<string, EquipmentParamItem>(StringComparer.OrdinalIgnoreCase);
            foreach (var p in session.Parameters)
            {
                if (!string.IsNullOrEmpty(p.Name))
                {
                    byName[p.Name] = p;
                }
            }

            foreach (var def in template.DefaultParameters)
            {
                if (def == null || string.IsNullOrEmpty(def.Name))
                {
                    continue;
                }
                if (string.IsNullOrEmpty(def.DefaultValue))
                {
                    continue;
                }
                EquipmentParamItem target;
                if (byName.TryGetValue(def.Name, out target))
                {
                    // 只覆盖 Value；DefaultValue 保持原生值，作为"用户是否改过"的基准。
                    if (target.NativeDefaultValue == null)
                    {
                        target.NativeDefaultValue = target.DefaultValue;
                    }
                    target.Value = def.DefaultValue;
                    target.FromTemplate = true;
                }
                else
                {
                    // 原生对象里没有这个参数：以模板项为准整条补进来。
                    var item = def.Clone();
                    if (item.NativeDefaultValue == null)
                    {
                        item.NativeDefaultValue = item.DefaultValue;
                    }
                    item.FromTemplate = true;
                    session.Parameters.Add(item);
                    byName[item.Name] = item;
                }
            }
        }

        /// <summary>
        /// 判断某个会话参数是否需要写回原生 EquipmentType。
        ///
        /// 两种情况都要写：
        /// 1. 值来自 .peqx 模板声明（FromTemplate）——原生对象的占位值不可信，必须以模板为准；
        /// 2. 用户确实改过（相对原生默认值）——尊重用户在对话框里的输入。
        /// 其余情况（既非模板值、也与原生默认值相同）保持原生对象原样。
        /// </summary>
        private static bool ShouldWriteBackParam(EquipmentParamItem item)
        {
            if (item == null || string.IsNullOrWhiteSpace(item.Name))
            {
                return false;
            }
            if (item.FromTemplate)
            {
                return true;
            }
            return item.IsModifiedFromNative;
        }

        /// <summary>
        /// 把参数值规范成原生 API 可稳定解析的字符串。
        ///
        /// 长度/角度类参数统一用 InvariantCulture 输出数字，避免当前区域设置的小数逗号
        /// 被 Plant 3D 当成千位分隔符，导致 8000 被解析成 800 这类"尺寸缩水"。
        /// </summary>
        private static string NormalizeParamValue(EquipmentParamItem item)
        {
            var raw = item.Value;
            if (string.IsNullOrWhiteSpace(raw))
            {
                return raw ?? string.Empty;
            }

            var ptype = item.ParamType ?? string.Empty;
            var isNumeric = string.Equals(ptype, "d", StringComparison.OrdinalIgnoreCase)
                || string.Equals(ptype, "d0", StringComparison.OrdinalIgnoreCase)
                || string.Equals(ptype, "a", StringComparison.OrdinalIgnoreCase);

            var text = raw.Trim();
            if (!isNumeric)
            {
                return text;
            }

            var parsed = TryParseInvariantNumber(text, out var number);
            if (!parsed)
            {
                return text;
            }
            // 用常规格式（不用科学计数法）输出，保留必要精度。
            return number.ToString("0.#################", CultureInfo.InvariantCulture);
        }

        /// <summary>按 InvariantCulture 解析数字，并兼容千位分隔符与全角字符。</summary>
        private static bool TryParseInvariantNumber(string text, out double number)
        {
            number = 0.0;
            if (string.IsNullOrWhiteSpace(text))
            {
                return false;
            }

            var cleaned = text.Trim().Replace(',', '\u0000');
            if (double.TryParse(cleaned.Replace("\u0000", string.Empty), NumberStyles.Float, CultureInfo.InvariantCulture, out number))
            {
                return true;
            }
            return double.TryParse(text.Trim(), NumberStyles.Float, CultureInfo.CurrentCulture, out number);
        }

        private static EquipmentParamItem ConvertNativeParam(
            object p,
            string groupName,
            int categoryIndex,
            string lengthUnit,
            Dictionary<string, string> pyTooltips)
        {
            var pname = GetStringProp(p, "Name");
            if (string.IsNullOrWhiteSpace(pname)) return null;

            var disp = GetStringProp(p, "DisplayName");
            var tip = GetStringProp(p, "Tooltip");
            if (string.IsNullOrWhiteSpace(tip) && pyTooltips.TryGetValue(pname, out var pyTip))
            {
                tip = pyTip;
            }

            var ptype = GetStringProp(p, "Type");
            var defVal = GetStringProp(p, "DefaultValue");
            var val = GetStringProp(p, "Value");
            if (string.IsNullOrEmpty(val)) val = defVal;

            var unit = string.Empty;
            if (string.Equals(ptype, "d", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(ptype, "d0", StringComparison.OrdinalIgnoreCase))
            {
                unit = lengthUnit;
            }
            else if (string.Equals(ptype, "a", StringComparison.OrdinalIgnoreCase))
            {
                unit = "°";
            }

            return new EquipmentParamItem
            {
                GroupName = groupName,
                CategoryIndex = categoryIndex,
                Name = pname,
                DisplayName = string.IsNullOrWhiteSpace(disp) ? pname : disp,
                Tooltip = tip,
                DefaultValue = defVal,
                Value = val,
                ParamType = ptype,
                Unit = unit
            };
        }

        private static List<EquipmentPropertyItem> BuildFallbackProperties(EquipmentTemplateItem template)
        {
            return new List<EquipmentPropertyItem>
            {
                new EquipmentPropertyItem { Name = "LongDescriptionSize", DisplayName = LocalizationManager.T("EqPropDesc", "详细描述(尺寸)", "Long Description (Size)"), Value = template.DisplayName, IsCommon = true },
                new EquipmentPropertyItem { Name = "ShortDescription", DisplayName = LocalizationManager.T("EqPropShortDesc", "简短描述", "Short Description"), Value = template.CategoryDisplayName, IsCommon = true },
                new EquipmentPropertyItem { Name = "Material", DisplayName = LocalizationManager.T("EqPropMaterial", "材质", "Material"), Value = string.Empty, IsCommon = true },
                new EquipmentPropertyItem { Name = "Manufacturer", DisplayName = LocalizationManager.T("EqPropManufacturer", "制造商", "Manufacturer"), Value = string.Empty, IsCommon = true },
                new EquipmentPropertyItem { Name = "DesignStandard", DisplayName = LocalizationManager.T("EqPropStd", "设计标准", "Design Standard"), Value = string.Empty, IsCommon = true },
                new EquipmentPropertyItem { Name = "Weight", DisplayName = LocalizationManager.T("EqPropWeight", "重量", "Weight"), Value = string.Empty, IsCommon = true },
            };
        }

        private static object GetProp(object obj, string propName)
        {
            if (obj == null) return null;
            return obj.GetType().GetProperty(propName, BindingFlags.Public | BindingFlags.Instance)?.GetValue(obj, null);
        }

        private static string GetStringProp(object obj, string propName)
        {
            var val = GetProp(obj, propName);
            return val != null ? Convert.ToString(val, CultureInfo.InvariantCulture) : string.Empty;
        }

        private static double GetDoubleProp(object obj, string propName)
        {
            var val = GetProp(obj, propName);
            if (val is double d) return d;
            if (val != null && double.TryParse(val.ToString(), NumberStyles.Float, CultureInfo.InvariantCulture, out var parsed))
            {
                return parsed;
            }
            return 0.0;
        }

        private static int GetIntProp(object obj, string propName)
        {
            var val = GetProp(obj, propName);
            if (val is int i) return i;
            if (val != null && int.TryParse(val.ToString(), NumberStyles.Integer, CultureInfo.InvariantCulture, out var parsed))
            {
                return parsed;
            }
            return 0;
        }

        private static void SetProp(object obj, string propName, object value)
        {
            if (obj == null) return;
            var prop = obj.GetType().GetProperty(propName, BindingFlags.Public | BindingFlags.Instance);
            if (prop != null && prop.CanWrite)
            {
                prop.SetValue(obj, value, null);
            }
        }
    }
}
