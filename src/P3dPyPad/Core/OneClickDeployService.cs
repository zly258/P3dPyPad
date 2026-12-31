using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Autodesk.AutoCAD.ApplicationServices;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace P3dPyPad
{
    /// <summary>
    /// 工程师一键部署服务 (PYDEPLOY)：
    /// 1. 拷贝 .py 与 _32/_64/_200/_640.png 到当前 Plant 3D 的 Content\CustomScripts 中文分类子目录，并清理旧版残留；
    /// 2. 自动为 06_equipment\*.py 生成标准 .peqx 设备模板并注册到 CPak Common\equipment；
    /// 3. 自动拷贝扩展元件库 (.pcat/.acat) 及同名缩略图目录到 CPak Common；
    /// 4. 自动拷贝扩展等级库 (.pspc/.pspx) 到 CPak Common 及当前 Plant 3D 项目的 Spec Sheets 目录；
    /// 5. 清空旧注册表后由 PLANTREGISTERCUSTOMSCRIPTS 独占重新生成并回读校验。
    /// </summary>
    internal static class OneClickDeployService
    {
        private static readonly Regex GroupEquipmentRegex = new Regex(
            @"@activate\s*\([^)]*?Group\s*=\s*[""']Equipment[""']",
            RegexOptions.IgnoreCase | RegexOptions.Singleline | RegexOptions.Compiled);

        private static readonly Regex TooltipShortRegex = new Regex(
            @"TooltipShort\s*=\s*(?:u|U)?(?:""([^""]*)""|'([^']*)')",
            RegexOptions.Compiled);

        private static readonly Regex TooltipLongRegex = new Regex(
            @"TooltipLong\s*=\s*(?:u|U)?(?:""([^""]*)""|'([^']*)')",
            RegexOptions.Compiled);

        internal sealed class DeployResult
        {
            public bool Success { get; set; }
            public string ErrorMessage { get; set; }
            public string SourceScriptsDir { get; set; }
            public string TargetCpakDir { get; set; }
            public string CatalogSourceDir { get; set; }
            public string SpecSourceDir { get; set; }
            public string ProjectSpecDir { get; set; }
            public int ScriptsCopied { get; set; }
            public int EquipmentRegistered { get; set; }
            public int CatalogsCopied { get; set; }
            public int CatalogThumbDirsCopied { get; set; }
            public int CatalogThumbFilesCopied { get; set; }
            public int CpakSpecsCopied { get; set; }
            public int SpecsCopied { get; set; }
            public int SpecsAttached { get; set; }
            public bool RegisterCommandSent { get; set; }
            public bool RegisterVerified { get; set; }
            public bool ScriptsAndPreviewsOnly { get; set; }
            public string RegistryMessage { get; set; }
            public int RegistryIssueCount { get; set; }
            public int ObsoleteArchivedCount { get; set; }
            public string ObsoleteBackupDir { get; set; }
            public List<string> NativeAppendLogs { get; } = new List<string>();
            public List<string> Warnings { get; } = new List<string>();
        }

        internal sealed class DeploySpecOption : INotifyPropertyChanged
        {
            private bool _isSelected = true;

            public event PropertyChangedEventHandler PropertyChanged;

            public bool IsSelected
            {
                get { return _isSelected; }
                set
                {
                    if (_isSelected == value) return;
                    _isSelected = value;
                    PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(IsSelected)));
                }
            }

            public string Stem { get; set; }
            public string DisplayName { get; set; }
            public string Category { get; set; }
            public string Description { get; set; }
            public int FamilyCount { get; set; }
            public int RowCount { get; set; }
            public string StatsText { get { return FamilyCount > 0 || RowCount > 0 ? string.Format("{0} 族 / {1} 行", FamilyCount, RowCount) : "-"; } }
            public string EndTypesText { get; set; }
            public List<string> ReferencedCatalogStems { get; set; } = new List<string>();
            public string CatalogsText { get; set; }
            public bool HasPspx { get; set; }
            public bool InCpak { get; set; }
            public bool InProject { get; set; }
            public bool MountedInProject { get; set; }
            public bool IsFullyDeployed { get; set; }
            public int StatusOrder { get; set; }
            public string StatusText { get; set; }
            public string StatusBgHex { get; set; }
            public string StatusFgHex { get; set; }
            public long FileSizeBytes { get; set; }
            public string SizeText
            {
                get
                {
                    if (FileSizeBytes >= 1024L * 1024L)
                        return string.Format(CultureInfo.InvariantCulture, "{0:0.0} MB", FileSizeBytes / (1024.0 * 1024.0));
                    return string.Format(CultureInfo.InvariantCulture, "{0:0} KB", Math.Max(1, Math.Round(FileSizeBytes / 1024.0)));
                }
            }
        }

        private sealed class SpecMetaInfo
        {
            public string DisplayName;
            public string Category;
            public string Description;
            public string[] FallbackCatalogs;

            public SpecMetaInfo(string displayName, string category, string description, params string[] fallbackCatalogs)
            {
                DisplayName = displayName;
                Category = category;
                Description = description;
                FallbackCatalogs = fallbackCatalogs ?? new string[0];
            }
        }

        private static readonly Dictionary<string, SpecMetaInfo> BuiltInSpecMeta =
            new Dictionary<string, SpecMetaInfo>(StringComparer.OrdinalIgnoreCase)
            {
                { "P3dPyPadGB_PN16", new SpecMetaInfo("国标工业管道等级库 PN16", "国标 GB/HG", "覆盖 GB/T 12459 对焊管件、HG/T 20592 PN16 法兰/盲板、国标阀门、垫片与支管台，内置 BV 无缝钢管直管 (SCH40)。", "P3dPyPadGB") },
                { "P3dPyPadGB_PN40", new SpecMetaInfo("国标中高压管道等级库 PN40+", "国标 GB/HG", "覆盖国标/化工标 PN25~PN420 高压法兰、盲板、透镜垫与高压阀门，配对焊管件及 BV 无缝钢管直管。", "P3dPyPadGB") },
                { "P3dPyPadASME_CL150", new SpecMetaInfo("美标工业管道等级库 CL150", "美标 ASME/API", "覆盖 ASME B16.5/B16.47 CL150 法兰、API 阀门及对焊管件，内置 BV 无缝钢管直管。", "P3dPyPadASME") },
                { "P3dPyPadASME_CL300", new SpecMetaInfo("美标中高压管道等级库 CL300+", "美标 ASME/API", "覆盖 ASME B16.5 CL300~CL2500 法兰、RTJ 环垫、API 阀门及对焊管件，内置 BV 无缝钢管直管。", "P3dPyPadASME") },
                { "P3dPyPadForged_CL3000", new SpecMetaInfo("锻钢承插/螺纹高压小管件等级库", "美标 ASME/API", "覆盖 GB/T 14383 / ASME B16.11 锻钢 SW/THDF/THDM 小管件与 CL800/CL3000 阀门，内置 PL 平端直管。", "P3dPyPadASME") },
                { "P3dPyPadInstrument", new SpecMetaInfo("在线工业仪表等级库", "仪表与特种", "集中收录 04_instruments 全部在线仪表，配齐 BV/PL 直管以便独立选型与布置。", "P3dPyPadSpecialty") },
                { "P3dPyPadSpecial", new SpecMetaInfo("特种工艺与卫生/沟槽等级库", "仪表与特种", "覆盖衬氟、夹套、卫生级 TC、沟槽 GRV 及罐顶附件（已剔除多口分配器），配齐对应 BV/PL/GRV/TC 直管。", "P3dPyPadSpecialty") },
                { "P3dPyPadCableTray", new SpecMetaInfo("槽式电缆桥架等级库", "电缆桥架", "依据 T/CECS 31-2017 / JB/T 10216 槽式电缆桥架体系，内置 BV 端型直管（供 PLANTPIPEADD 绘制）及水平/垂直弯通、三通、四通与变径，不匹配法兰。", "P3dPyPadCableTray") },
                { "P3dPyPadSHXI_Metric", new SpecMetaInfo("SHXI-LOK 卡套仪表等级库 (公制)", "卡套仪表", "双卡套仪表管件与仪表阀门（公制 mm，Ø3~25），端型 SW + PL 直管，统一 PN40。", "P3dPyPadSHXI") },
                { "P3dPyPadSHXI_Inch", new SpecMetaInfo("SHXI-LOK 卡套仪表等级库 (英制)", "卡套仪表", "双卡套仪表管件与仪表阀门（英制 in，1/8\"~1\"），端型 SW + PL 直管，统一 PN40。", "P3dPyPadSHXI") },
                { "P3dPyPadPE_SW", new SpecMetaInfo("PE 承插热熔等级库 (PN16)", "PE 管道", "合并重构后的 PE 承插热熔管道等级库（GB/T 13663，PL 直管 + SW 管件 + PN16 FF 法兰）。", "P3dPyPadPE") },
                { "P3dPyPadPE_EF", new SpecMetaInfo("PE 钢骨架/电熔等级库 (PN16)", "PE 管道", "合并重构后的钢丝网骨架/PE 电熔复合管道等级库（CJ/T 189，标准公制 DN，PN16 FF 法兰）。", "P3dPyPadPE") },
                { "P3dPyPadFRP", new SpecMetaInfo("FRP 玻璃钢等级库 (HG/T 21633)", "玻璃钢", "玻璃纤维增强塑料 (GRE/GRUP) 耐腐蚀管道配件，统一 PN10 + 法兰 FF + 完整 S2 端口。", "P3dPyPadFRP") },
                { "P3dPyPadSupports", new SpecMetaInfo("通用与化工支吊架等级库", "支吊架", "合并 05_supports 通用支吊架与 HG/T 21629 管架图集（共 178 类），全部使用标准公制 DN。", "P3dPyPadSupports") },
                { "P3dPyPadZD2010", new SpecMetaInfo("CD-ZD2010 电力支吊架等级库", "支吊架", "依据 CD-ZD2010 支吊架图集（共 83 类），全量消除零 DN 并映射标准公制 DN。", "P3dPyPadZD2010") },
                { "P3dPyPadYLCPVC", new SpecMetaInfo("上海佑利 CPVC 管道等级库", "佑利 PVC", "上海佑利工业用氯化聚氯乙烯 CPVC 管道体系（GB/T 18998，PN16/PN10），含直管、管件、阀门及法兰垫片。", "P3dPyPadYLPVC") },
                { "P3dPyPadYLUPVC", new SpecMetaInfo("上海佑利 UPVC 管道等级库", "佑利 PVC", "上海佑利工业用硬聚氯乙烯 UPVC 管道体系（GB/T 4219，PN16/PN10），与 CPVC 共享 P3dPyPadYLPVC 元件库。", "P3dPyPadYLPVC") },
                { "P3dPyPadGFPE100P10BW", new SpecMetaInfo("GF ecoFIT PE100 PN10 对焊", "GF +GF+", "瑞士乔治费歇尔 (+GF+) ecoFIT 系列 PE100 PN10 对焊 (BW) 公制塑料管道等级库，含管材、管件、阀门、法兰及仪表。", "P3dPyPadGF") },
                { "P3dPyPadGFPE100P10EF", new SpecMetaInfo("GF ELGEF PE100 PN10 电熔", "GF +GF+", "瑞士乔治费歇尔 (+GF+) ELGEF 系列 PE100 PN10 电熔 (EF/BW) 管道等级库，适合埋地及工业给水电熔连接。", "P3dPyPadGF") },
                { "P3dPyPadGFPE100P16BW", new SpecMetaInfo("GF ecoFIT PE100 PN16 对焊", "GF +GF+", "瑞士乔治费歇尔 (+GF+) ecoFIT 系列 PE100 PN16 对焊 (BW) 高压塑料管道等级库。", "P3dPyPadGF") },
                { "P3dPyPadGFPE100P16EF", new SpecMetaInfo("GF ELGEF PE100 PN16 电熔", "GF +GF+", "瑞士乔治费歇尔 (+GF+) ELGEF 系列 PE100 PN16 电熔 (EF/BW) 高压管道等级库。", "P3dPyPadGF") },
                { "P3dPyPadGFPE80P10SW", new SpecMetaInfo("GF ecoFIT PE80 PN10 承插焊", "GF +GF+", "瑞士乔治费歇尔 (+GF+) ecoFIT 系列 PE80 PN10 承插热熔 (SW) 管道等级库。", "P3dPyPadGF") },
                { "P3dPyPadGFPPHP10BW", new SpecMetaInfo("GF PROGEF PP-H PN10 对焊", "GF +GF+", "瑞士乔治费歇尔 (+GF+) PROGEF Standard PP-H 均聚聚丙烯 PN10 对焊 (BW) 管道等级库。", "P3dPyPadGF") },
                { "P3dPyPadGFPPHP10SW", new SpecMetaInfo("GF PROGEF PP-H PN10 承插焊", "GF +GF+", "瑞士乔治费歇尔 (+GF+) PROGEF Standard PP-H 均聚聚丙烯 PN10 承插焊 (SW) 管道等级库。", "P3dPyPadGF") },
                { "P3dPyPadGFPPHP6BW", new SpecMetaInfo("GF PROGEF PP-H PN6 对焊", "GF +GF+", "瑞士乔治费歇尔 (+GF+) PROGEF Standard PP-H 均聚聚丙烯 PN6 对焊 (BW) 管道等级库。", "P3dPyPadGF") },
                { "P3dPyPadGFPPNP10WNF", new SpecMetaInfo("GF PROGEF Natural PP PN10", "GF +GF+", "瑞士乔治费歇尔 (+GF+) PROGEF Natural 本色高纯 PP PN10 无颜料管道等级库，适用于超纯水/半导体/制药。", "P3dPyPadGF") },
                { "P3dPyPadGFPPPP10IR", new SpecMetaInfo("GF PROGEF Plus PP PN10 IR 熔接", "GF +GF+", "瑞士乔治费歇尔 (+GF+) PROGEF Plus PP PN10 红外热熔 (IR/BW) 洁净管道等级库。", "P3dPyPadGF") },
                { "P3dPyPadHSCPVCCTS", new SpecMetaInfo("赫希 CPVC CTS 铜管尺寸等级库", "赫希 CPVC", "美国赫希 (Hershey) CPVC CTS 铜管尺寸体系承插粘接管道等级库，含管材、管件及球阀。", "P3dPyPadHSCPVC") },
                { "P3dPyPadHSCPVCS40", new SpecMetaInfo("赫希 CPVC SCH40 等级库", "赫希 CPVC", "美国赫希 (Hershey) CPVC SCH40 美标管道等级库，含管材、承插管件、法兰及阀门。", "P3dPyPadHSCPVC") },
                { "P3dPyPadHSCPVCS80", new SpecMetaInfo("赫希 CPVC SCH80 等级库", "赫希 CPVC", "美国赫希 (Hershey) CPVC SCH80 加厚高压美标管道等级库，含管材、承插管件、法兰及阀门。", "P3dPyPadHSCPVC") }
            };

        /// <summary>
        /// 枚举待部署的内置等级库及其元数据（描述、族数/行数、端型、关联元件库与当前部署状态）。
        /// </summary>
        internal sealed class DeployScanContext
        {
            public string SourceScriptsDir { get; set; }
            public string CatalogSourceDir { get; set; }
            public string SpecSourceDir { get; set; }
            public string TargetCpakDir { get; set; }
            public string ProjectSpecDir { get; set; }
            public HashSet<string> ApiMountedNames { get; } = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        }

        /// <summary>
        /// 在 AutoCAD 主线程快速收集目录与当前项目挂载清单（毫秒级，避免先阻塞界面打开）。
        /// </summary>
        public static DeployScanContext PrepareDeployScanContext(Document doc, out string errorMessage)
        {
            errorMessage = string.Empty;
            var ctx = new DeployScanContext();
            ctx.SourceScriptsDir = ResolveSourceScriptsDir();
            ctx.TargetCpakDir = ResolveTargetCpakDir();
            ctx.CatalogSourceDir = string.IsNullOrEmpty(ctx.SourceScriptsDir) ? string.Empty : ResolveCatalogSourceDir(ctx.SourceScriptsDir);
            ctx.SpecSourceDir = string.IsNullOrEmpty(ctx.SourceScriptsDir) ? string.Empty : ResolveSpecSourceDir(ctx.SourceScriptsDir, ctx.CatalogSourceDir);
            object pipingPart;
            ctx.ProjectSpecDir = ResolveCurrentProjectSpecDir(doc, out pipingPart);

            if (string.IsNullOrEmpty(ctx.SourceScriptsDir) || !Directory.Exists(ctx.SourceScriptsDir))
            {
                errorMessage = LocalizationManager.IsChinese
                    ? "未找到内置或本地 pyscripts 脚本库目录，请先运行 P3dPyPad 安装包或手动选择 pyscripts 目录。"
                    : "Could not locate pyscripts source folder. Please run the P3dPyPad installer first.";
                return ctx;
            }
            if (string.IsNullOrEmpty(ctx.TargetCpakDir) || !Directory.Exists(ctx.TargetCpakDir))
            {
                errorMessage = LocalizationManager.IsChinese
                    ? "未能定位当前 AutoCAD Plant 3D 的 CPak Common 内容目录。"
                    : "Could not locate AutoCAD Plant 3D CPak Common content folder.";
                return ctx;
            }
            if (!string.IsNullOrEmpty(ctx.ProjectSpecDir) && Directory.Exists(ctx.ProjectSpecDir))
            {
                foreach (var n in CollectExistingSpecFileNames(pipingPart))
                {
                    ctx.ApiMountedNames.Add(n);
                }
            }
            return ctx;
        }

        /// <summary>
        /// 纯文件/SQLite 扫描逻辑，可安全放在后台线程执行以避免阻塞弹窗显示。
        /// </summary>
        public static List<DeploySpecOption> ScanDeploySpecs(DeployScanContext ctx)
        {
            var list = new List<DeploySpecOption>();
            if (ctx == null || string.IsNullOrEmpty(ctx.SpecSourceDir) || !Directory.Exists(ctx.SpecSourceDir))
            {
                return list;
            }
            var specSrc = ctx.SpecSourceDir;
            var targetCpak = ctx.TargetCpakDir;
            var projectSpecDir = ctx.ProjectSpecDir;

            // 采集当前项目已挂载的等级库文件名（API + XML + Piping.dcf 三重读取）
            var mountedNames = new HashSet<string>(ctx.ApiMountedNames, StringComparer.OrdinalIgnoreCase);
            if (!string.IsNullOrEmpty(projectSpecDir) && Directory.Exists(projectSpecDir))
            {
                var projRoot = Directory.GetParent(projectSpecDir.TrimEnd('\\', '/'))?.FullName;
                if (!string.IsNullOrEmpty(projRoot) && Directory.Exists(projRoot))
                {
                    foreach (var xmlName in new[] { "PipingPart.xml", "Project.xml" })
                    {
                        var xmlPath = Path.Combine(projRoot, xmlName);
                        if (!File.Exists(xmlPath)) continue;
                        try
                        {
                            var xmlText = File.ReadAllText(xmlPath, Encoding.UTF8);
                            foreach (Match m in Regex.Matches(xmlText, @"[^\\/:*?""<>|\r\n]+\.psp[cx]", RegexOptions.IgnoreCase))
                            {
                                var fn = Path.GetFileName(m.Value);
                                if (!string.IsNullOrEmpty(fn)) mountedNames.Add(fn);
                            }
                        }
                        catch { }
                    }
                    var dcfPath = Path.Combine(projRoot, "Piping.dcf");
                    if (File.Exists(dcfPath))
                    {
                        CollectSpecFileNamesFromDcf(dcfPath, mountedNames);
                    }
                }
            }

            var connType = ResolveSqliteConnectionType();
            var pspcFiles = Directory.EnumerateFiles(specSrc, "*.pspc", SearchOption.TopDirectoryOnly)
                .OrderBy(f => Path.GetFileNameWithoutExtension(f), StringComparer.OrdinalIgnoreCase)
                .ToArray();

            foreach (var pspc in pspcFiles)
            {
                var stem = Path.GetFileNameWithoutExtension(pspc);
                if (string.IsNullOrEmpty(stem)) continue;

                var pspx = Path.ChangeExtension(pspc, ".pspx");
                var hasPspx = File.Exists(pspx);
                long totalBytes = 0;
                try
                {
                    totalBytes += new FileInfo(pspc).Length;
                    if (hasPspx) totalBytes += new FileInfo(pspx).Length;
                }
                catch { }

                SpecMetaInfo meta;
                BuiltInSpecMeta.TryGetValue(stem, out meta);

                int famCount = 0;
                int rowCount = 0;
                string dbDesc = string.Empty;
                var endTypes = new List<string>();
                var catalogStems = new List<string>();
                ReadSpecPreviewMetadata(connType, pspc, out dbDesc, out famCount, out rowCount, endTypes, catalogStems);

                if (catalogStems.Count == 0 && meta != null && meta.FallbackCatalogs.Length > 0)
                {
                    catalogStems.AddRange(meta.FallbackCatalogs);
                }

                var cpakPspc = Path.Combine(targetCpak, stem + ".pspc");
                var cpakPspx = Path.Combine(targetCpak, stem + ".pspx");
                var inCpak = File.Exists(cpakPspc);
                var hasProj = !string.IsNullOrEmpty(projectSpecDir) && Directory.Exists(projectSpecDir);
                var projPspc = hasProj ? Path.Combine(projectSpecDir, stem + ".pspc") : string.Empty;
                var projPspx = hasProj ? Path.Combine(projectSpecDir, stem + ".pspx") : string.Empty;
                var inProj = hasProj && File.Exists(projPspc);
                var mounted = hasProj && (mountedNames.Contains(stem + ".pspx") || mountedNames.Contains(stem + ".pspc"));
                var hasUpdate = (inCpak && (!Unchanged(pspc, cpakPspc) || (hasPspx && (!File.Exists(cpakPspx) || !Unchanged(pspx, cpakPspx)))))
                    || (inProj && (!Unchanged(pspc, projPspc) || (hasPspx && (!File.Exists(projPspx) || !Unchanged(pspx, projPspx)))));
                var fullyDeployed = (hasProj ? (inCpak && inProj && mounted) : inCpak) && !hasUpdate;

                string statusText;
                string statusBg;
                string statusFg;
                int statusOrder;
                if (fullyDeployed)
                {
                    statusText = hasProj ? "已挂载项目" : "已部署 CPak";
                    statusBg = "#DCFCE7";
                    statusFg = "#166534";
                    statusOrder = 3;
                }
                else if (hasUpdate && (inCpak || inProj))
                {
                    statusText = "有更新";
                    statusBg = "#FFEDD5";
                    statusFg = "#9A3412";
                    statusOrder = 0;
                }
                else if (inProj)
                {
                    statusText = "项目已有(未挂载)";
                    statusBg = "#FEF3C7";
                    statusFg = "#92400E";
                    statusOrder = 2;
                }
                else if (inCpak)
                {
                    statusText = hasProj ? "仅在 CPak" : "已部署 CPak";
                    statusBg = "#DBEAFE";
                    statusFg = "#1E40AF";
                    statusOrder = 1;
                }
                else
                {
                    statusText = "未部署";
                    statusBg = "#F1F5F9";
                    statusFg = "#475569";
                    statusOrder = 0;
                }

                var opt = new DeploySpecOption
                {
                    IsSelected = true,
                    Stem = stem,
                    DisplayName = meta != null ? meta.DisplayName : stem,
                    Category = meta != null ? meta.Category : "自定义库",
                    Description = meta != null
                        ? meta.Description
                        : (!string.IsNullOrWhiteSpace(dbDesc) ? dbDesc : "内置参数化等级库。"),
                    FamilyCount = famCount,
                    RowCount = rowCount,
                    EndTypesText = string.Join(", ", endTypes),
                    ReferencedCatalogStems = catalogStems,
                    CatalogsText = catalogStems.Count > 0 ? string.Join(", ", catalogStems) : "-",
                    HasPspx = hasPspx,
                    InCpak = inCpak,
                    InProject = inProj,
                    MountedInProject = mounted,
                    IsFullyDeployed = fullyDeployed,
                    StatusOrder = statusOrder,
                    StatusText = statusText,
                    StatusBgHex = statusBg,
                    StatusFgHex = statusFg,
                    FileSizeBytes = totalBytes
                };
                list.Add(opt);
            }

            return list;
        }

        private static void ReadSpecPreviewMetadata(
            Type connType,
            string pspcPath,
            out string dbDesc,
            out int famCount,
            out int rowCount,
            List<string> endTypes,
            List<string> catalogStems)
        {
            dbDesc = string.Empty;
            famCount = 0;
            rowCount = 0;
            if (connType == null || !File.Exists(pspcPath)) return;

            try
            {
                var cs = "Data Source=" + pspcPath + ";Read Only=True;Version=3;";
                using (var conn = (IDisposable)Activator.CreateInstance(connType, new object[] { cs }))
                {
                    connType.GetMethod("Open").Invoke(conn, null);
                    var createCmd = connType.GetMethod("CreateCommand");

                    using (var cmd = (IDisposable)createCmd.Invoke(conn, null))
                    {
                        var ct = cmd.GetType();
                        ct.GetProperty("CommandText").SetValue(cmd, "SELECT Description FROM RepositoryDescriptor LIMIT 1");
                        using (var rdr = (IDisposable)ct.GetMethod("ExecuteReader", Type.EmptyTypes).Invoke(cmd, null))
                        {
                            var rt = rdr.GetType();
                            if ((bool)rt.GetMethod("Read").Invoke(rdr, null) &&
                                !(bool)rt.GetMethod("IsDBNull", new[] { typeof(int) }).Invoke(rdr, new object[] { 0 }))
                            {
                                dbDesc = (string)rt.GetMethod("GetString", new[] { typeof(int) }).Invoke(rdr, new object[] { 0 });
                            }
                        }
                    }

                    using (var cmd = (IDisposable)createCmd.Invoke(conn, null))
                    {
                        var ct = cmd.GetType();
                        ct.GetProperty("CommandText").SetValue(cmd, "SELECT COUNT(*), COUNT(DISTINCT ContentGeometryTemplate) FROM EngineeringItems");
                        using (var rdr = (IDisposable)ct.GetMethod("ExecuteReader", Type.EmptyTypes).Invoke(cmd, null))
                        {
                            var rt = rdr.GetType();
                            if ((bool)rt.GetMethod("Read").Invoke(rdr, null))
                            {
                                var getValM = rt.GetMethod("GetValue", new[] { typeof(int) });
                                rowCount = Convert.ToInt32(getValM.Invoke(rdr, new object[] { 0 }), CultureInfo.InvariantCulture);
                                famCount = Convert.ToInt32(getValM.Invoke(rdr, new object[] { 1 }), CultureInfo.InvariantCulture);
                            }
                        }
                    }

                    using (var cmd = (IDisposable)createCmd.Invoke(conn, null))
                    {
                        var ct = cmd.GetType();
                        ct.GetProperty("CommandText").SetValue(cmd,
                            "SELECT DISTINCT EndType FROM EngineeringItems WHERE EndType IS NOT NULL AND TRIM(EndType) != '' ORDER BY EndType");
                        using (var rdr = (IDisposable)ct.GetMethod("ExecuteReader", Type.EmptyTypes).Invoke(cmd, null))
                        {
                            var rt = rdr.GetType();
                            var readM = rt.GetMethod("Read");
                            var isNullM = rt.GetMethod("IsDBNull", new[] { typeof(int) });
                            var getStrM = rt.GetMethod("GetString", new[] { typeof(int) });
                            while ((bool)readM.Invoke(rdr, null))
                            {
                                if (!(bool)isNullM.Invoke(rdr, new object[] { 0 }))
                                {
                                    var et = (string)getStrM.Invoke(rdr, new object[] { 0 });
                                    if (!string.IsNullOrWhiteSpace(et)) endTypes.Add(et.Trim());
                                }
                            }
                        }
                    }

                    using (var cmd = (IDisposable)createCmd.Invoke(conn, null))
                    {
                        var ct = cmd.GetType();
                        ct.GetProperty("CommandText").SetValue(cmd,
                            "SELECT DISTINCT CatalogId FROM EngineeringItems WHERE CatalogId IS NOT NULL AND TRIM(CatalogId) != '' ORDER BY CatalogId");
                        using (var rdr = (IDisposable)ct.GetMethod("ExecuteReader", Type.EmptyTypes).Invoke(cmd, null))
                        {
                            var rt = rdr.GetType();
                            var readM = rt.GetMethod("Read");
                            var isNullM = rt.GetMethod("IsDBNull", new[] { typeof(int) });
                            var getStrM = rt.GetMethod("GetString", new[] { typeof(int) });
                            while ((bool)readM.Invoke(rdr, null))
                            {
                                if (!(bool)isNullM.Invoke(rdr, new object[] { 0 }))
                                {
                                    var cid = (string)getStrM.Invoke(rdr, new object[] { 0 });
                                    if (!string.IsNullOrWhiteSpace(cid)) catalogStems.Add(cid.Trim());
                                }
                            }
                        }
                    }
                }
            }
            catch { }
        }

        private static HashSet<string> ResolveSelectedCatalogStems(string specSrc, ICollection<string> selectedSpecStems)
        {
            if (selectedSpecStems == null) return null; // null 表示全量部署
            var catStems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (selectedSpecStems.Count == 0 || string.IsNullOrEmpty(specSrc) || !Directory.Exists(specSrc))
            {
                return catStems;
            }

            var connType = ResolveSqliteConnectionType();
            foreach (var rawStem in selectedSpecStems)
            {
                if (string.IsNullOrWhiteSpace(rawStem)) continue;
                var stem = rawStem.Trim();
                var pspc = Path.Combine(specSrc, stem + ".pspc");
                var found = new List<string>();
                if (File.Exists(pspc))
                {
                    string unusedDesc;
                    int unusedFam, unusedRows;
                    ReadSpecPreviewMetadata(connType, pspc, out unusedDesc, out unusedFam, out unusedRows, new List<string>(), found);
                }
                if (found.Count == 0)
                {
                    SpecMetaInfo meta;
                    if (BuiltInSpecMeta.TryGetValue(stem, out meta) && meta.FallbackCatalogs.Length > 0)
                    {
                        found.AddRange(meta.FallbackCatalogs);
                    }
                    else
                    {
                        found.Add(stem);
                    }
                }
                foreach (var c in found)
                {
                    catStems.Add(c);
                }
            }
            return catStems;
        }

        public static DeployResult Execute(
            Document doc,
            Action<int, string> progress = null,
            ICollection<string> selectedSpecStems = null,
            bool syncScriptsAndEquipment = true,
            bool appendToNativeLibraries = false,
            bool scriptsAndPreviewsOnly = false,
            bool archiveObsoleteLibraries = false)
        {
            progress?.Invoke(1, "检查脚本目录与 Plant 3D 内容目录");
            var result = new DeployResult();
            if (scriptsAndPreviewsOnly)
            {
                result.ScriptsAndPreviewsOnly = true;
                syncScriptsAndEquipment = true;
                appendToNativeLibraries = false;
            }
            var srcScripts = ResolveSourceScriptsDir();
            if (string.IsNullOrEmpty(srcScripts) || !Directory.Exists(srcScripts))
            {
                result.ErrorMessage = LocalizationManager.IsChinese
                    ? "未找到内置或本地 pyscripts 脚本库目录，请先运行 P3dPyPad 安装包或手动选择 pyscripts 目录。"
                    : "Could not locate pyscripts source folder. Please run the P3dPyPad installer first.";
                return result;
            }
            result.SourceScriptsDir = srcScripts;

            var targetCpak = ResolveTargetCpakDir();
            if (string.IsNullOrEmpty(targetCpak) || !Directory.Exists(targetCpak))
            {
                result.ErrorMessage = LocalizationManager.IsChinese
                    ? "未能定位当前 AutoCAD Plant 3D 的 CPak Common 内容目录。"
                    : "Could not locate AutoCAD Plant 3D CPak Common content folder.";
                return result;
            }
            result.TargetCpakDir = targetCpak;

            // 加载或新建部署快照：所有写入/覆盖操作均先登记，确保 PYROLLBACK 与卸载向导可无损还原至安装前状态
            var snapshot = DeploySnapshotStore.LoadOrCreate();
            var specFilter = selectedSpecStems == null
                ? null
                : new HashSet<string>(selectedSpecStems, StringComparer.OrdinalIgnoreCase);
            var targetCustomScripts = Path.Combine(targetCpak, "CustomScripts");

            try
            {
                if (syncScriptsAndEquipment)
                {
                    // 1. 把 .py 和 _32/_64/_200/_640.png 按分类放进 CustomScripts 子目录。
                    //    xml / ScriptGroup.xml / variants.map / variants.xml 由 PLANTREGISTERCUSTOMSCRIPTS 生成
                    //    （现场验证：只拷 py+缩略图再编译，新建零件里就能看到）。
                    //    不再把整库摊平到根目录，也不再预写脚本 xml。
                    snapshot.EnsureDirectory(targetCustomScripts);
                    progress?.Invoke(6, "复制脚本与四档预览图 " + srcScripts);
                    result.ScriptsCopied = CopyScriptsFolder(srcScripts, targetCustomScripts, snapshot, progress);
                    // 热更新外壳必须和其它脚本一起登记进注册表；否则全新部署后首次 PYPAD
                    // 点击才会复制 DEV_PROXY.py，当前 CAD 进程未索引它，TESTACPSCRIPT 静默跳过。
                    ScriptRunner.DeployProxyScript(targetCustomScripts, snapshot);
                    progress?.Invoke(33, "检查脚本重名和注册缓存");
                    CustomScriptRegistry.RemoveLegacyScriptTrees(targetCustomScripts, snapshot);
                    // 清掉旧版残留的坏注册表与过期缓存（已入快照，可 PYROLLBACK 还原），
                    // 交由下方 PLANTREGISTERCUSTOMSCRIPTS 独占全新生成。
                    // dumpAll stops at the first broken decorator, including third-party scripts.
                    foreach (var script in Directory.EnumerateFiles(targetCustomScripts, "*.py", SearchOption.AllDirectories))
                    {
                        var text = File.ReadAllText(script, Encoding.UTF8);
                        if (!Regex.IsMatch(text, @"\bTooltip\s*=")) continue;
                        var error = ScriptParser.Parse(text, script).RegistrationError;
                        if (!string.IsNullOrEmpty(error))
                        {
                            result.ErrorMessage = script + Environment.NewLine + error;
                            return result;
                        }
                    }
                    progress?.Invoke(35, "重置旧脚本注册表缓存");
                    CustomScriptRegistry.ResetGeneratedRegistries(targetCustomScripts, snapshot);

                    // 2. 自动注册设备 -> <CPak Common>\equipment\*.peqx（仅更新脚本与预览图模式跳过）
                    if (!scriptsAndPreviewsOnly)
                    {
                        var targetEquipmentDir = Path.Combine(targetCpak, "equipment");
                        snapshot.EnsureDirectory(targetEquipmentDir);
                        progress?.Invoke(37, "处理设备模板 (.peqx)");
                        result.EquipmentRegistered = RegisterEquipmentPeqx(srcScripts, targetEquipmentDir, targetCustomScripts, snapshot, progress);
                    }
                    else
                    {
                        progress?.Invoke(37, "已跳过设备模板 (.peqx)，仅更新脚本与四档预览图");
                    }
                }
                else
                {
                    progress?.Invoke(37, "已跳过脚本与设备同步，仅部署所选等级库");
                }

                if (scriptsAndPreviewsOnly)
                {
                    // 仅更新脚本与四档预览图模式：跳过全部元件库/等级库/项目挂载/原厂库操作
                    progress?.Invoke(76, "仅更新脚本与预览图模式：已跳过元件库、等级库、项目挂载与原厂库");
                }
                else
                {
                // 3. 拷贝元件库 (.pcat/.acat) 及同名缩略图目录（含空格目录名） -> <CPak Common>\
                var overrideBackupRoot = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "P3dPyPad",
                    "deploy_backup",
                    "lib_overrides",
                    DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture));
                var catalogSrc = ResolveCatalogSourceDir(srcScripts);
                result.CatalogSourceDir = catalogSrc;
                var specSrc = ResolveSpecSourceDir(srcScripts, catalogSrc);
                result.SpecSourceDir = specSrc;
                var catalogFilter = ResolveSelectedCatalogStems(specSrc, specFilter);
                progress?.Invoke(42, "库源目录: catalog=" + (string.IsNullOrEmpty(catalogSrc) ? "<none>" : catalogSrc)
                    + " | spec=" + (string.IsNullOrEmpty(specSrc) ? "<none>" : specSrc));

                if (!string.IsNullOrEmpty(catalogSrc) && Directory.Exists(catalogSrc) &&
                    (catalogFilter == null || catalogFilter.Count > 0))
                {
                    progress?.Invoke(43, "清理旧版元件库残留");
                    CleanupLegacyLibraryFiles(targetCpak, new[] { ".pcat", ".acat" }, removeThumbDirs: true, snapshot);
                    progress?.Invoke(44, "复制元件库 " + catalogSrc);
                    result.CatalogsCopied = CopyFilesByExtension(
                        catalogSrc,
                        targetCpak,
                        new[] { ".pcat", ".acat" },
                        snapshot,
                        owned: true,
                        progress: progress,
                        progressStart: 44,
                        progressEnd: 50,
                        stageLabel: "元件库",
                        allowedStems: catalogFilter,
                        overrideBackupDir: Path.Combine(overrideBackupRoot, "cpak_catalog"));

                    progress?.Invoke(51, "同步元件库缩略图目录");
                    int thumbDirs, thumbFiles;
                    CopyCatalogThumbnailDirs(
                        catalogSrc,
                        targetCpak,
                        snapshot,
                        out thumbDirs,
                        out thumbFiles,
                        result.Warnings,
                        progress,
                        allowedStems: catalogFilter);
                    result.CatalogThumbDirsCopied = thumbDirs;
                    result.CatalogThumbFilesCopied = thumbFiles;
                }
                else if (catalogFilter != null && catalogFilter.Count == 0)
                {
                    progress?.Invoke(58, "未勾选任何等级库，跳过元件库拷贝");
                }
                else
                {
                    result.Warnings.Add("未找到包含 .pcat/.acat 的元件库源目录（已优先检查安装包自带 catalog 与 <pyscripts>/_libs）。");
                }

                // 4. 拷贝等级库 (.pspc/.pspx) -> <CPak Common>\（与元件库同目录）及当前项目 Spec Sheets
                if (!string.IsNullOrEmpty(specSrc) && Directory.Exists(specSrc) &&
                    (specFilter == null || specFilter.Count > 0))
                {
                    var ctSpecCheck = Path.Combine(specSrc, "P3dPyPadCableTray.pspc");
                    if (File.Exists(ctSpecCheck))
                    {
                        progress?.Invoke(59, "桥架库校验: " + DescribeFileDigest(ctSpecCheck));
                    }
                    CheckSpecPairs(specSrc, result.Warnings, specFilter);
                    progress?.Invoke(59, "清理旧版等级库残留");
                    CleanupLegacyLibraryFiles(targetCpak, new[] { ".pspc", ".pspx" }, removeThumbDirs: false, snapshot);
                    progress?.Invoke(60, "复制等级库至 CPak Common");
                    result.CpakSpecsCopied = CopyFilesByExtension(
                        specSrc,
                        targetCpak,
                        new[] { ".pspc", ".pspx" },
                        snapshot,
                        owned: true,
                        progress: progress,
                        progressStart: 60,
                        progressEnd: 67,
                        stageLabel: "CPak 等级库",
                        allowedStems: specFilter,
                        overrideBackupDir: Path.Combine(overrideBackupRoot, "cpak_specs"));
                }
                else if (specFilter != null && specFilter.Count == 0)
                {
                    progress?.Invoke(67, "未勾选任何等级库，跳过等级库拷贝");
                }
                else
                {
                    result.Warnings.Add("未找到包含 .pspc/.pspx 的等级库源目录（已优先检查安装包自带 specs 与 <pyscripts>/_libs）。");
                }

                object pipingPart;
                var projectSpecDir = ResolveCurrentProjectSpecDir(doc, out pipingPart);
                result.ProjectSpecDir = projectSpecDir;
                if (!string.IsNullOrEmpty(projectSpecDir) && Directory.Exists(projectSpecDir) &&
                    !string.IsNullOrEmpty(specSrc) && Directory.Exists(specSrc) &&
                    (specFilter == null || specFilter.Count > 0))
                {
                    progress?.Invoke(67, "清理项目目录旧版等级库残留");
                    CleanupLegacyLibraryFiles(projectSpecDir, new[] { ".pspc", ".pspx" }, removeThumbDirs: false, snapshot);
                    progress?.Invoke(68, "复制等级库至当前项目 Spec Sheets");
                    result.SpecsCopied = CopyFilesByExtension(
                        specSrc,
                        projectSpecDir,
                        new[] { ".pspc", ".pspx" },
                        snapshot,
                        owned: true,
                        progress: progress,
                        progressStart: 68,
                        progressEnd: 72,
                        stageLabel: "项目等级库",
                        allowedStems: specFilter,
                        overrideBackupDir: Path.Combine(overrideBackupRoot, "project_specs"));
                    progress?.Invoke(73, "挂载项目等级库并检查重复项");
                    result.SpecsAttached = TryAttachSpecsToPipingProject(
                        pipingPart,
                        projectSpecDir,
                        snapshot,
                        specSrc,
                        result.Warnings,
                        progress,
                        allowedStems: specFilter,
                        dcfBackupDir: Path.Combine(overrideBackupRoot, "project_dcf"));
                }

                // 4.5 按模板幂等追加支吊架/管嘴至原厂库（SUPPORTS Catalog metric / PipeSupportsSpec / NOZZLE Catalog）
                if (appendToNativeLibraries)
                {
                    progress?.Invoke(76, "按模板幂等追加支吊架/管嘴至原厂库");
                    var nativeBackupDir = Path.Combine(
                        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                        "P3dPyPad",
                        "deploy_backup",
                        "native_append",
                        DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture));
                    try
                    {
                        AppendSelectedDomainLibrariesToNative(
                            catalogSrc,
                            specSrc,
                            targetCpak,
                            projectSpecDir,
                            catalogFilter,
                            specFilter,
                            nativeBackupDir,
                            result);
                    }
                    catch (Exception ex)
                    {
                        // 兜底保护：原厂库被占用或版本差异异常时绝不中断整体部署流程
                        result.Warnings.Add("追加至原厂库时出现异常（已跳过，不影响独立库部署）：" + ex.GetBaseException().Message);
                    }
                }

                // 4b. 可选：将已知废弃旧库安全移至备份目录（仅在用户主动勾选时执行，绝不永久删除）
                if (archiveObsoleteLibraries)
                {
                    progress?.Invoke(78, "归档废弃旧库到备份目录");
                    try
                    {
                        ArchiveObsoleteLibrariesToBackup(targetCpak, projectSpecDir, result);
                    }
                    catch (Exception ex)
                    {
                        result.Warnings.Add("归档废弃旧库时出现异常（已跳过）：" + ex.GetBaseException().Message);
                    }
                }
                }
            }
            finally
            {
                progress?.Invoke(79, "保存回滚快照");
                snapshot.Save();
            }

            // 5. 由官方命令 PLANTREGISTERCUSTOMSCRIPTS 独占重建注册表并回读校验（仅同步脚本时触发）；
            //    不再静默调用 Repair() 手写注册表或向根目录写 <stem>.xml，失败则如实汇报原因。
            var customScriptsDir = string.IsNullOrEmpty(result.TargetCpakDir) ? string.Empty : Path.Combine(result.TargetCpakDir, "CustomScripts");
            if (syncScriptsAndEquipment && doc != null)
            {
                result.RegisterCommandSent = true;
                string cmdError = null;
                try
                {
                    progress?.Invoke(82, "正在执行 Plant 3D 注册，请留意 CAD 提示");
                    doc.Editor.Command("PLANTREGISTERCUSTOMSCRIPTS");
                }
                catch (Exception ex)
                {
                    // 不退回异步 SendStringToExecute：异步执行无法同步回读验证结果。
                    cmdError = ex.Message;
                }

                try
                {
                    progress?.Invoke(94, "回读并检查注册结果");
                    var verify = CustomScriptRegistry.VerifyAfterRegister(customScriptsDir);
                    if (!string.IsNullOrEmpty(verify))
                    {
                        result.RegistryMessage = string.IsNullOrEmpty(cmdError)
                            ? verify
                            : "PLANTREGISTERCUSTOMSCRIPTS 调用异常（" + cmdError + "）；" + verify;
                        result.RegisterVerified = false;
                    }
                    else if (!string.IsNullOrEmpty(cmdError))
                    {
                        result.RegistryMessage = "PLANTREGISTERCUSTOMSCRIPTS 调用异常：" + cmdError;
                        result.RegisterVerified = false;
                    }
                    else
                    {
                        result.RegistryMessage = string.Empty;
                        result.RegisterVerified = true;
                    }
                    result.RegistryIssueCount = CustomScriptRegistry.Analyze(customScriptsDir).ErrorCount;
                }
                catch (Exception ex)
                {
                    result.RegistryMessage = ex.Message;
                    result.RegisterVerified = false;
                }
            }

            // 官方命令未能生成完整注册表（2019 出现过命令后 ScriptGroup.xml、variants.map、variants.xml 全缺）时，
            // 按磁盘脚本补齐注册表与分类目录下的 <stem>.xml，保证 Spec Editor 与「创建新元件」能识别全部脚本。
            if (syncScriptsAndEquipment && !string.IsNullOrEmpty(customScriptsDir) && Directory.Exists(customScriptsDir))
            {
                try
                {
                    var remaining = CustomScriptRegistry.VerifyAfterRegister(customScriptsDir);
                    if (!string.IsNullOrEmpty(remaining))
                    {
                        progress?.Invoke(97, "按磁盘脚本补齐注册表");
                        CustomScriptRegistry.Repair(customScriptsDir, snapshot);
                        var afterRepair = CustomScriptRegistry.VerifyAfterRegister(customScriptsDir);
                        if (string.IsNullOrEmpty(afterRepair))
                        {
                            result.RegistryMessage = (string.IsNullOrEmpty(result.RegistryMessage) ? remaining : result.RegistryMessage)
                                + "；已按磁盘脚本补齐注册表";
                            result.RegisterVerified = true;
                        }
                        else
                        {
                            result.RegistryMessage = afterRepair;
                            result.RegisterVerified = false;
                        }
                        result.RegistryIssueCount = CustomScriptRegistry.Analyze(customScriptsDir).ErrorCount;
                    }
                    else if (doc == null)
                    {
                        result.RegisterVerified = true;
                    }
                }
                catch (Exception ex)
                {
                    result.RegistryMessage = ex.Message;
                }
            }

            result.Success = true;
            return result;
        }

        /// <summary>
        /// 一键还原部署 (PYROLLBACK)：按部署快照还原被覆盖的原文件、删除新增脚本/设备/元件库/等级库。
        /// </summary>
        public static DeploySnapshotStore.RollbackResult Rollback(Document doc)
        {
            var res = DeploySnapshotStore.Rollback();
            if (res.HasSnapshot && doc != null)
            {
                try
                {
                    doc.SendStringToExecute("PLANTREGISTERCUSTOMSCRIPTS\n", true, false, false);
                }
                catch
                {
                }
            }
            return res;
        }

        /// <summary>
        /// 当前 Plant 3D 的 CPak Common\CustomScripts 目录（PYCHECK / 部署结果展示用）。
        /// 定位不到返回空串。
        /// </summary>
        internal static string GetTargetCustomScriptsDir()
        {
            try
            {
                var cpak = ResolveTargetCpakDir();
                if (string.IsNullOrEmpty(cpak))
                {
                    return string.Empty;
                }
                return Path.Combine(cpak, "CustomScripts");
            }
            catch
            {
                return string.Empty;
            }
        }

        private static string ResolveSourceScriptsDir()
        {
            var silent = ResolveSourceScriptsDirSilent();
            if (!string.IsNullOrEmpty(silent))
            {
                return silent;
            }

            // 交互式回退：请工程师选择 pyscripts 目录
            using (var dlg = new System.Windows.Forms.FolderBrowserDialog())
            {
                dlg.Description = LocalizationManager.IsChinese
                    ? "请选择 P3dPyPad 的 pyscripts 脚本库文件夹"
                    : "Select the P3dPyPad pyscripts folder";
                dlg.ShowNewFolderButton = false;
                if (dlg.ShowDialog() == System.Windows.Forms.DialogResult.OK &&
                    IsValidPyScriptsRoot(dlg.SelectedPath))
                {
                    UserSettings.Set("ScriptsDir", dlg.SelectedPath);
                    return dlg.SelectedPath;
                }
            }

            return string.Empty;
        }

        internal static string ResolveSourceScriptsDirSilent()
        {
            var localApp = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "P3dPyPad",
                "pyscripts");
            var asmDir = Path.GetDirectoryName(typeof(OneClickDeployService).Assembly.Location) ?? string.Empty;
            var bundleScripts1 = Path.Combine(asmDir, "pyscripts");
            var bundleParent = Directory.GetParent(asmDir)?.FullName ?? string.Empty;
            var bundleScripts2 = string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "pyscripts");

            var candidates = new[]
            {
                // 统一优先使用同包自带脚本（与 ResolveCatalogSourceDir / ResolveSpecSourceDir 一致），
                // 避免升级后被旧版 %LOCALAPPDATA%\P3dPyPad\pyscripts 遮蔽导致脚本与库/等级库错配。
                bundleScripts2,
                bundleScripts1,
                localApp,
                UserSettings.Get("ScriptsDir")
            };

            foreach (var cand in candidates)
            {
                if (IsValidPyScriptsRoot(cand))
                {
                    return cand;
                }
            }
            return string.Empty;
        }

        private static bool IsValidPyScriptsRoot(string dir)
        {
            if (string.IsNullOrWhiteSpace(dir) || !Directory.Exists(dir))
            {
                return false;
            }
            return Directory.Exists(Path.Combine(dir, "custom_scripts")) ||
                   Directory.Exists(Path.Combine(dir, "supports"));
        }

        internal static string ResolveTargetCpakDir()
        {
            var eqDir = EquipmentCatalogService.ResolveEquipmentFolder();
            if (!string.IsNullOrEmpty(eqDir))
            {
                var parent = Directory.GetParent(eqDir.TrimEnd('\\', '/'))?.FullName;
                if (!string.IsNullOrEmpty(parent) && Directory.Exists(parent))
                {
                    return parent;
                }
            }

            var csDir = ScriptRunner.ScriptsDir;
            if (!string.IsNullOrEmpty(csDir))
            {
                var parent = Directory.GetParent(csDir.TrimEnd('\\', '/'))?.FullName;
                if (!string.IsNullOrEmpty(parent) && Directory.Exists(parent))
                {
                    return parent;
                }
            }

            var sysDrive = Path.GetPathRoot(Environment.SystemDirectory) ?? @"C:\";
            var fallbackYears = new List<string> { "2027", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019" };
            // 多版本共存时优先匹配当前宿主 AutoCAD/Plant 3D 进程所在年份，避免误投放到高版本目录
            var baseDir = AppDomain.CurrentDomain.BaseDirectory ?? string.Empty;
            for (var i = 0; i < fallbackYears.Count; i++)
            {
                if (baseDir.IndexOf(fallbackYears[i], StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    var activeYear = fallbackYears[i];
                    fallbackYears.RemoveAt(i);
                    fallbackYears.Insert(0, activeYear);
                    break;
                }
            }
            foreach (var year in fallbackYears)
            {
                var cand = Path.Combine(sysDrive, $"AutoCAD Plant 3D {year} Content", "CPak Common");
                if (Directory.Exists(cand))
                {
                    return cand;
                }
            }

            return string.Empty;
        }

        // 仅归档已彻底废弃的旧库；注意 P3dPyPadSHXI.pcat 与缩略图目录仍被 SHXI_Metric/Inch 共用，故按目录区分扩展名
        private static readonly string[] ObsoleteSpecOnlyStems = new[]
        {
            "P3dPyPadSHXI"
        };

        private static readonly string[] ObsoleteLibraryStems = new[]
        {
            "P3dPyPadCustom",
            "P3dPyPadHGT21629",
            "P3dPyPadPESF",
            "P3dPyPadPERK",
            "P3dPyPad Pipes and Fittings Catalog",
            "P3dPyPad Valves Catalog"
        };

        private static string PendingObsoleteListPath
        {
            get
            {
                return Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "P3dPyPad",
                    "pending_obsolete_archive.tsv");
            }
        }

        private static string MakeUniqueArchivePath(string dstDir, string name, bool isDir)
        {
            var cand = Path.Combine(dstDir, name);
            if (!File.Exists(cand) && !Directory.Exists(cand)) return cand;
            var stem = isDir ? name : Path.GetFileNameWithoutExtension(name);
            var ext = isDir ? string.Empty : Path.GetExtension(name);
            for (var i = 1; i < 1000; i++)
            {
                cand = Path.Combine(dstDir, $"{stem}_{i}{ext}");
                if (!File.Exists(cand) && !Directory.Exists(cand)) return cand;
            }
            return Path.Combine(dstDir, $"{stem}_{Guid.NewGuid():N}{ext}");
        }

        private static void SavePendingObsoleteEntries(Dictionary<string, string> pending)
        {
            try
            {
                var listPath = PendingObsoleteListPath;
                if (pending == null || pending.Count == 0)
                {
                    if (File.Exists(listPath)) File.Delete(listPath);
                    return;
                }
                Directory.CreateDirectory(Path.GetDirectoryName(listPath));
                var lines = pending.Select(kv => kv.Key + "\t" + kv.Value).ToArray();
                File.WriteAllLines(listPath, lines, Encoding.UTF8);
            }
            catch { }
        }

        private static Dictionary<string, string> LoadPendingObsoleteEntries()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            try
            {
                var listPath = PendingObsoleteListPath;
                if (!File.Exists(listPath)) return map;
                foreach (var line in File.ReadAllLines(listPath, Encoding.UTF8))
                {
                    if (string.IsNullOrWhiteSpace(line)) continue;
                    var idx = line.IndexOf('\t');
                    if (idx <= 0 || idx >= line.Length - 1) continue;
                    var src = line.Substring(0, idx).Trim();
                    var sub = line.Substring(idx + 1).Trim();
                    if (!string.IsNullOrEmpty(src) && !string.IsNullOrEmpty(sub))
                    {
                        map[src] = sub;
                    }
                }
            }
            catch { }
            return map;
        }

        /// <summary>
        /// 在 Plant 3D 刚启动（尚未打开项目锁定 .pspc）时静默归档之前因占用而延后的废弃旧库。
        /// 严格只做 File.Move / Directory.Move 至 backup 目录，绝不删除文件、绝不修改 Piping.dcf 或任何项目数据。
        /// </summary>
        internal static int TryFlushPendingObsoleteArchives()
        {
            try
            {
                var pending = LoadPendingObsoleteEntries();
                if (pending.Count == 0) return 0;

                var stamp = DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture);
                var backupRoot = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "P3dPyPad",
                    "deploy_backup",
                    "obsolete_libs",
                    stamp);

                var moved = 0;
                var stillPending = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
                foreach (var kv in pending)
                {
                    var src = kv.Key;
                    var sub = kv.Value;
                    try
                    {
                        if (File.Exists(src))
                        {
                            var dstDir = Path.Combine(backupRoot, sub);
                            Directory.CreateDirectory(dstDir);
                            File.Move(src, MakeUniqueArchivePath(dstDir, Path.GetFileName(src), false));
                            moved++;
                        }
                        else if (Directory.Exists(src))
                        {
                            var dstDir = Path.Combine(backupRoot, sub);
                            Directory.CreateDirectory(dstDir);
                            Directory.Move(src, MakeUniqueArchivePath(dstDir, new DirectoryInfo(src).Name, true));
                            moved++;
                        }
                        // 若源已不存在则视为已清理，不再保留
                    }
                    catch
                    {
                        // 仍被占用则继续保留到下次启动
                        stillPending[src] = sub;
                    }
                }

                SavePendingObsoleteEntries(stillPending);
                return moved;
            }
            catch
            {
                return 0;
            }
        }

        private static void ArchiveObsoleteLibrariesToBackup(string targetCpak, string projectSpecDir, DeployResult result)
        {
            var stamp = DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture);
            var backupRoot = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "P3dPyPad",
                "deploy_backup",
                "obsolete_libs",
                stamp);
            var moved = 0;
            var pending = LoadPendingObsoleteEntries();
            var deferred = 0;

            void MoveOne(string srcPath, string subName, bool isDir)
            {
                try
                {
                    if (isDir)
                    {
                        if (!Directory.Exists(srcPath)) return;
                        var dstDir = Path.Combine(backupRoot, subName);
                        Directory.CreateDirectory(dstDir);
                        Directory.Move(srcPath, MakeUniqueArchivePath(dstDir, new DirectoryInfo(srcPath).Name, true));
                        moved++;
                    }
                    else
                    {
                        if (!File.Exists(srcPath)) return;
                        var dstDir = Path.Combine(backupRoot, subName);
                        Directory.CreateDirectory(dstDir);
                        File.Move(srcPath, MakeUniqueArchivePath(dstDir, Path.GetFileName(srcPath), false));
                        moved++;
                    }
                    pending.Remove(srcPath);
                }
                catch
                {
                    // 仅记录仍被占用的白名单旧库，留待下次重启 Plant 3D（尚未锁文件时）自动安全归档
                    pending[srcPath] = subName;
                    deferred++;
                }
            }

            void MoveFilesByExt(string dir, string subName, string[] stems, string[] exts, bool includeThumbDir)
            {
                if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return;
                foreach (var stem in stems)
                {
                    foreach (var ext in exts)
                    {
                        MoveOne(Path.Combine(dir, stem + ext), subName, false);
                    }
                    if (includeThumbDir)
                    {
                        MoveOne(Path.Combine(dir, stem), subName, true);
                    }
                }
            }

            MoveFilesByExt(projectSpecDir, "project_specs", ObsoleteLibraryStems, new[] { ".pspc", ".pspx", ".pcat", ".acat" }, true);
            MoveFilesByExt(projectSpecDir, "project_specs", ObsoleteSpecOnlyStems, new[] { ".pspc", ".pspx" }, false);
            MoveFilesByExt(targetCpak, "cpak_common", ObsoleteLibraryStems, new[] { ".pspc", ".pspx", ".pcat", ".acat" }, true);
            MoveFilesByExt(targetCpak, "cpak_common", ObsoleteSpecOnlyStems, new[] { ".pspc", ".pspx" }, false);

            SavePendingObsoleteEntries(pending);
            result.ObsoleteArchivedCount = moved;
            if (moved > 0)
            {
                result.ObsoleteBackupDir = backupRoot;
            }
            if (deferred > 0)
            {
                result.Warnings.Add($"有 {deferred} 个废弃旧库文件正被 Plant 3D 占用，已登记为待归档；完全重启 Plant 3D 后将自动安全移入 deploy_backup\\obsolete_libs\\（不删除文件、不修改项目数据）。");
            }
        }

        private static bool ContainsAnyExtension(string dir, params string[] extensions)
        {
            if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return false;
            try
            {
                foreach (var file in Directory.EnumerateFiles(dir, "*", SearchOption.TopDirectoryOnly))
                {
                    var ext = Path.GetExtension(file).ToLowerInvariant();
                    if (extensions.Contains(ext)) return true;
                }
            }
            catch
            {
            }
            return false;
        }

        internal static string ResolveCatalogSourceDir(string srcScripts)
        {
            // 优先使用当前插件 DLL 同包自带的 Contents\catalog，防止升级后被旧版 %LOCALAPPDATA%\P3dPyPad\pyscripts\_libs 遮蔽；
            // 开发态无同包 catalog 时再依次回退本地 catalog 与 <srcScripts>\_libs。
            var libsDir = string.IsNullOrEmpty(srcScripts) ? string.Empty : Path.Combine(srcScripts, "_libs");
            var localCat = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "P3dPyPad",
                "catalog");
            var asmDir = Path.GetDirectoryName(typeof(OneClickDeployService).Assembly.Location) ?? string.Empty;
            var bundleParent = Directory.GetParent(asmDir)?.FullName ?? string.Empty;
            var bundleCat1 = Path.Combine(asmDir, "catalog");
            var bundleCat2 = string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "catalog");
            var parentDir = string.IsNullOrEmpty(srcScripts)
                ? string.Empty
                : (Directory.GetParent(srcScripts.TrimEnd('\\', '/'))?.FullName ?? string.Empty);
            var siblingCpak = string.IsNullOrEmpty(parentDir) ? string.Empty : Path.Combine(parentDir, "CPak Common");

            foreach (var cand in new[] { bundleCat2, bundleCat1, localCat, libsDir, siblingCpak })
            {
                if (ContainsAnyExtension(cand, ".pcat", ".acat"))
                {
                    return cand;
                }
            }
            return string.Empty;
        }

        internal static string ResolveSpecSourceDir(string srcScripts, string catalogSrc)
        {
            // 优先使用当前插件 DLL 同包自带的 Contents\specs，避免升级后被旧版 _libs 遮蔽。
            var libsDir = string.IsNullOrEmpty(srcScripts) ? string.Empty : Path.Combine(srcScripts, "_libs");
            var localSpec = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "P3dPyPad",
                "specs");
            var asmDir = Path.GetDirectoryName(typeof(OneClickDeployService).Assembly.Location) ?? string.Empty;
            var bundleParent = Directory.GetParent(asmDir)?.FullName ?? string.Empty;
            var bundleSpec1 = Path.Combine(asmDir, "specs");
            var bundleSpec2 = string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "specs");
            var parentDir = string.IsNullOrEmpty(srcScripts)
                ? string.Empty
                : (Directory.GetParent(srcScripts.TrimEnd('\\', '/'))?.FullName ?? string.Empty);
            var siblingSpec = string.IsNullOrEmpty(parentDir)
                ? string.Empty
                : Path.Combine(parentDir, "Spec Sheets (等级库工作表)");

            foreach (var cand in new[] { bundleSpec2, bundleSpec1, localSpec, libsDir, siblingSpec, catalogSrc })
            {
                if (ContainsAnyExtension(cand, ".pspc", ".pspx"))
                {
                    return cand;
                }
            }
            return string.Empty;
        }

        private static void CheckSpecPairs(string specSrc, List<string> warnings, HashSet<string> allowedStems = null)
        {
            if (warnings == null || string.IsNullOrEmpty(specSrc) || !Directory.Exists(specSrc)) return;
            try
            {
                var pspcStems = new HashSet<string>(
                    Directory.EnumerateFiles(specSrc, "*.pspc", SearchOption.TopDirectoryOnly)
                        .Select(f => Path.GetFileNameWithoutExtension(f))
                        .Where(s => allowedStems == null || allowedStems.Contains(s)),
                    StringComparer.OrdinalIgnoreCase);
                var pspxStems = new HashSet<string>(
                    Directory.EnumerateFiles(specSrc, "*.pspx", SearchOption.TopDirectoryOnly)
                        .Select(f => Path.GetFileNameWithoutExtension(f))
                        .Where(s => allowedStems == null || allowedStems.Contains(s)),
                    StringComparer.OrdinalIgnoreCase);

                foreach (var s in pspcStems)
                {
                    if (!pspxStems.Contains(s))
                    {
                        warnings.Add("等级库缺少配对 .pspx：" + s + ".pspc（将跳过项目自动挂载）");
                    }
                }
                foreach (var s in pspxStems)
                {
                    if (!pspcStems.Contains(s))
                    {
                        warnings.Add("存在孤立 .pspx 缺少同名 .pspc：" + s + ".pspx");
                    }
                }
            }
            catch
            {
            }
        }

        private static Type FindPlantApplicationType()
        {
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                try
                {
                    var t = asm.GetType("Autodesk.ProcessPower.PlantInstance.PlantApplication", false);
                    if (t != null) return t;
                }
                catch { }
            }

            var baseDir = AppDomain.CurrentDomain.BaseDirectory ?? string.Empty;
            foreach (var cand in new[]
            {
                Path.Combine(baseDir, "PnPProjectManagerMgd.DLL"),
                Path.Combine(baseDir, "PLNT3D", "PnPProjectManagerMgd.DLL"),
            })
            {
                if (!File.Exists(cand)) continue;
                try
                {
                    var asm = Assembly.LoadFrom(cand);
                    var t = asm.GetType("Autodesk.ProcessPower.PlantInstance.PlantApplication", false);
                    if (t != null) return t;
                }
                catch { }
            }
            return null;
        }

        internal static string ResolveCurrentProjectSpecDir(Document doc, out object pipingPart)
        {
            pipingPart = null;

            // 方式 1：反射查询 PlantApplication.CurrentProject（兼容 Plant 3D 2019-2027）
            try
            {
                var plantAppType = FindPlantApplicationType();
                if (plantAppType != null)
                {
                    var curProjProp = plantAppType.GetProperty("CurrentProject", BindingFlags.Public | BindingFlags.Static);
                    var curProj = curProjProp?.GetValue(null, null);
                    if (curProj != null)
                    {
                        var candidateTargets = new List<object>();

                        // 1a) 从 ProjectParts 获取 PipingProject（ProjectParts 是自定义集合，非 IDictionary）
                        try
                        {
                            var partsProp = curProj.GetType().GetProperty("ProjectParts", BindingFlags.Public | BindingFlags.Instance);
                            var partsObj = partsProp?.GetValue(curProj, null);
                            if (partsObj != null)
                            {
                                var itemMethod = partsObj.GetType().GetMethod("get_Item", new[] { typeof(string) });
                                if (itemMethod != null)
                                {
                                    try { pipingPart = itemMethod.Invoke(partsObj, new object[] { "Piping" }); } catch { }
                                }
                                if (pipingPart != null)
                                {
                                    candidateTargets.Add(pipingPart);
                                }
                                if (partsObj is System.Collections.IEnumerable enumerable)
                                {
                                    foreach (var part in enumerable)
                                    {
                                        if (part == null) continue;
                                        if (pipingPart == null)
                                        {
                                            var pn = TryReadPathProperty(part, "PartName");
                                            if (string.Equals(pn, "Piping", StringComparison.OrdinalIgnoreCase))
                                            {
                                                pipingPart = part;
                                            }
                                        }
                                        if (!candidateTargets.Contains(part))
                                        {
                                            candidateTargets.Add(part);
                                        }
                                    }
                                }
                            }
                        }
                        catch { }

                        candidateTargets.Add(curProj);

                        // 1b) 优先读取 SpecSheetsDirectory，其次读取项目根目录拼 Spec Sheets
                        foreach (var target in candidateTargets)
                        {
                            var specDir = TryReadPathProperty(target, "SpecSheetsDirectory");
                            if (!string.IsNullOrEmpty(specDir) && Directory.Exists(specDir))
                            {
                                return specDir;
                            }
                        }

                        foreach (var target in candidateTargets)
                        {
                            foreach (var propName in new[]
                            {
                                "ProjectFolderPath", "ProjectDirectory", "ProjectFolder",
                                "AbsoluteFolderPath", "AbsolutePath", "FolderPath", "RootPath"
                            })
                            {
                                var val = TryReadPathProperty(target, propName);
                                if (string.IsNullOrEmpty(val)) continue;
                                var specSub = Path.Combine(val, "Spec Sheets");
                                if (Directory.Exists(specSub))
                                {
                                    return specSub;
                                }
                            }

                            var xmlFile = TryReadPathProperty(target, "ProjectXmlFile");
                            if (!string.IsNullOrEmpty(xmlFile) && File.Exists(xmlFile))
                            {
                                var projRoot = Path.GetDirectoryName(xmlFile);
                                var specSub = string.IsNullOrEmpty(projRoot) ? string.Empty : Path.Combine(projRoot, "Spec Sheets");
                                if (!string.IsNullOrEmpty(specSub) && Directory.Exists(specSub))
                                {
                                    return specSub;
                                }
                            }
                        }
                    }
                }
            }
            catch
            {
            }

            // 方式 2：从当前活动图纸路径向上探测 Project.xml + Spec Sheets（兼容中文“等级库工作表”）
            if (doc != null && !string.IsNullOrEmpty(doc.Name) && File.Exists(doc.Name))
            {
                var dir = Path.GetDirectoryName(doc.Name);
                for (var depth = 0; depth < 6 && !string.IsNullOrEmpty(dir); depth++)
                {
                    if (File.Exists(Path.Combine(dir, "Project.xml")))
                    {
                        foreach (var sub in new[] { "Spec Sheets", "等级库工作表" })
                        {
                            var specDir = Path.Combine(dir, sub);
                            if (Directory.Exists(specDir))
                            {
                                return specDir;
                            }
                        }
                    }
                    dir = Directory.GetParent(dir)?.FullName;
                }
            }

            return string.Empty;
        }

        private static string TryReadPathProperty(object obj, string propName)
        {
            try
            {
                var prop = obj.GetType().GetProperty(propName, BindingFlags.Public | BindingFlags.Instance);
                var val = prop?.GetValue(obj, null);
                if (val == null) return null;
                if (val is string s) return s;

                // 若返回 PnPProjectFolder 对象，继续读取其 AbsoluteFolderPath / AbsolutePath
                foreach (var subName in new[] { "AbsoluteFolderPath", "AbsolutePath", "FullPath", "Path" })
                {
                    var subProp = val.GetType().GetProperty(subName, BindingFlags.Public | BindingFlags.Instance);
                    if (subProp?.GetValue(val, null) is string subStr && !string.IsNullOrEmpty(subStr))
                    {
                        return subStr;
                    }
                }
            }
            catch { }
            return null;
        }

        private static int TryAttachSpecsToPipingProject(
            object pipingPart,
            string projectSpecDir,
            DeploySnapshotStore snapshot,
            string source,
            List<string> warnings,
            Action<int, string> progress,
            HashSet<string> allowedStems = null,
            string dcfBackupDir = null)
        {
            var attached = 0;
            if (pipingPart == null || string.IsNullOrEmpty(projectSpecDir)) return 0;
            try
            {
                var t = pipingPart.GetType();
                var existingSpecs = CollectExistingSpecFileNames(pipingPart);

                // 同时检查项目目录下的 Project.xml / PipingPart.xml 与 Piping.dcf (PnPDrawings)，防止漏判重复挂载
                var projRoot = Directory.GetParent(projectSpecDir.TrimEnd('\\', '/'))?.FullName;
                if (!string.IsNullOrEmpty(projRoot) && Directory.Exists(projRoot))
                {
                    foreach (var xmlName in new[] { "PipingPart.xml", "Project.xml" })
                    {
                        var xmlPath = Path.Combine(projRoot, xmlName);
                        if (!File.Exists(xmlPath)) continue;
                        try
                        {
                            var xmlText = File.ReadAllText(xmlPath, Encoding.UTF8);
                            foreach (Match m in Regex.Matches(xmlText, @"[^\\/:*?""<>|\r\n]+\.psp[cx]", RegexOptions.IgnoreCase))
                            {
                                var fn = Path.GetFileName(m.Value);
                                if (!string.IsNullOrEmpty(fn))
                                {
                                    existingSpecs.Add(fn);
                                }
                            }
                        }
                        catch { }
                    }

                    // 直读 Piping.dcf 的 PnPDrawings 表做二次精准去重校验
                    var dcfPath = Path.Combine(projRoot, "Piping.dcf");
                    if (File.Exists(dcfPath))
                    {
                        CollectSpecFileNamesFromDcf(dcfPath, existingSpecs);
                    }
                }

                // Discover only pairs shipped with this release. Never attach unrelated user specs.
                var specFiles = Directory.GetFiles(source, "*.pspc")
                    .Where(f => allowedStems == null || allowedStems.Contains(Path.GetFileNameWithoutExtension(f)))
                    .Where(f => File.Exists(Path.ChangeExtension(f, ".pspx")))
                    .Select(f => Path.Combine(projectSpecDir, Path.GetFileName(f)))
                    .Where(File.Exists).ToArray();
                progress?.Invoke(74, $"发现 {specFiles.Length} 对等级库 " + string.Join(", ", specFiles.Select(f => Path.GetFileNameWithoutExtension(f))));
                var missingSpecs = new List<string>();
                foreach (var pspc in specFiles)
                {
                    var fileName = Path.GetFileName(pspc);
                    var pspxName = Path.ChangeExtension(fileName, ".pspx");
                    if (!string.IsNullOrEmpty(fileName) &&
                        !existingSpecs.Contains(fileName) &&
                        !existingSpecs.Contains(pspxName))
                    {
                        missingSpecs.Add(pspc);
                    }
                }

                // 绝不调用 CreateSpecItemsFromSpecFolder()：该原厂 API 不会去重，
                // 每次调用都会把项目 Spec Sheets 中全部等级库（含用户自有等级库）重复追加一遍。
                if (missingSpecs.Count == 0)
                {
                    progress?.Invoke(78, $"项目等级库均已挂载（共 {specFiles.Length} 对）");
                    return 0;
                }

                // 挂载前备份项目配置文件，以便 PYROLLBACK / 卸载可还原项目管理器等级库列表
                if (!string.IsNullOrEmpty(projRoot) && Directory.Exists(projRoot))
                {
                    foreach (var xmlName in new[] { "PipingPart.xml", "Project.xml" })
                    {
                        var xmlPath = Path.Combine(projRoot, xmlName);
                        if (File.Exists(xmlPath))
                        {
                            snapshot?.PrepareFileWrite(xmlPath);
                        }
                    }
                    // Piping.dcf 还会记录后续绘制的管道数据，绝不放入 PYROLLBACK 覆盖清单，
                    // 仅按时间戳单独留一份全量备份供人工核对或恢复。
                    var dcfToBackup = Path.Combine(projRoot, "Piping.dcf");
                    if (!string.IsNullOrEmpty(dcfBackupDir) && File.Exists(dcfToBackup))
                    {
                        try
                        {
                            Directory.CreateDirectory(dcfBackupDir);
                            File.Copy(dcfToBackup, Path.Combine(dcfBackupDir, "Piping.dcf"), true);
                        }
                        catch (Exception bkEx)
                        {
                            warnings?.Add("备份项目 Piping.dcf 失败（已继续挂载）：" + bkEx.Message);
                        }
                    }
                }

                // PipingProject.AddPnPSpecFile 的真实签名（Plant 3D 2019-2027）：
                //   string AddPnPSpecFile(string sFile, string parentGuid, string sTitle, ref bool FileAlreadyExists)
                // 原实现只按 (string) 查找，永远找不到方法，导致新等级库只拷文件、不挂载到项目
                // Piping.dcf -> PnPDrawings，项目管理器 / Spec Editor 里看不到。
                var addMethod = t.GetMethod(
                    "AddPnPSpecFile",
                    BindingFlags.Public | BindingFlags.Instance,
                    null,
                    new[] { typeof(string), typeof(string), typeof(string), typeof(bool).MakeByRefType() },
                    null);
                if (addMethod != null)
                {
                    for (var i = 0; i < missingSpecs.Count; i++)
                    {
                        var pspc = missingSpecs[i];
                        var pspx = Path.ChangeExtension(pspc, ".pspx");
                        var specFile = File.Exists(pspx) ? pspx : pspc;
                        var pct = 75 + (int)Math.Round(3.0 * (i + 1) / Math.Max(1, missingSpecs.Count));
                        progress?.Invoke(pct, $"挂载项目等级库 {i + 1}/{missingSpecs.Count}：{Path.GetFileName(specFile)}");
                        try
                        {
                            var invokeArgs = new object[]
                            {
                                specFile,
                                string.Empty,
                                Path.GetFileNameWithoutExtension(specFile),
                                false
                            };
                            var result = addMethod.Invoke(pipingPart, invokeArgs);
                            var alreadyExists = invokeArgs[3] is bool b && b;
                            var guid = result as string;
                            if (!alreadyExists && string.IsNullOrEmpty(guid))
                            {
                                var msg = "挂载失败 " + Path.GetFileName(specFile) + "：AddPnPSpecFile 返回空 GUID";
                                warnings?.Add(msg);
                                progress?.Invoke(pct, msg);
                            }
                            else
                            {
                                attached++;
                            }
                        }
                        catch (Exception ex)
                        {
                            var msg = "挂载失败 " + Path.GetFileName(specFile) + "：" + ex.GetBaseException().Message;
                            warnings?.Add(msg);
                            progress?.Invoke(pct, msg);
                        }
                    }
                }
                else
                {
                    warnings?.Add("当前项目 PipingPart 未暴露 AddPnPSpecFile(string,string,string,ref bool) 接口，跳过自动挂载。");
                    progress?.Invoke(78, "当前项目没有 AddPnPSpecFile 接口");
                }
            }
            catch (Exception ex)
            {
                var msg = "项目挂载异常：" + ex.GetBaseException().Message;
                warnings?.Add(msg);
                progress?.Invoke(78, msg);
            }
            return attached;
        }

        /// <summary>
        /// 解析当前打开项目对应的 Piping.dcf 路径（不存在则返回空字符串）
        /// </summary>
        public static string ResolveCurrentProjectDcfPath(Document doc)
        {
            try
            {
                object pipingPart;
                var specDir = ResolveCurrentProjectSpecDir(doc, out pipingPart);
                if (string.IsNullOrEmpty(specDir)) return string.Empty;
                var projRoot = Directory.GetParent(specDir.TrimEnd('\\', '/'))?.FullName;
                if (string.IsNullOrEmpty(projRoot)) return string.Empty;
                var dcf = Path.Combine(projRoot, "Piping.dcf");
                return File.Exists(dcf) ? dcf : string.Empty;
            }
            catch
            {
                return string.Empty;
            }
        }

        private static void AppendSelectedDomainLibrariesToNative(
            string catalogSrc,
            string specSrc,
            string targetCpak,
            string projectSpecDir,
            HashSet<string> catalogFilter,
            HashSet<string> specFilter,
            string backupDir,
            DeployResult result)
        {
            // A. 元件库追加：Pipe Supports -> SUPPORTS Catalog metric.acat；Equipment(管嘴) -> NOZZLE Catalog.acat
            if (!string.IsNullOrEmpty(catalogSrc) && Directory.Exists(catalogSrc))
            {
                foreach (var pcat in Directory.EnumerateFiles(catalogSrc, "*.pcat", SearchOption.TopDirectoryOnly).OrderBy(f => f))
                {
                    var stem = Path.GetFileNameWithoutExtension(pcat);
                    if (catalogFilter != null && !catalogFilter.Contains(stem)) continue;

                    var ct = NativeCatalogAppender.ReadContentType(pcat);
                    string nativeName = null;
                    if (string.Equals(ct, "Pipe Supports", StringComparison.OrdinalIgnoreCase))
                        nativeName = "SUPPORTS Catalog metric.acat";
                    else if (string.Equals(ct, "Equipment", StringComparison.OrdinalIgnoreCase))
                        nativeName = "NOZZLE Catalog.acat";
                    else
                        continue;

                    var nativePath = Path.Combine(targetCpak, nativeName);
                    if (!File.Exists(nativePath))
                    {
                        result.Warnings.Add($"未找到原厂库 {nativeName}，已跳过追加 {stem}");
                        continue;
                    }
                    var nativeThumb = Path.Combine(targetCpak, Path.GetFileNameWithoutExtension(nativeName));
                    var srcThumb = Path.Combine(catalogSrc, stem);
                    var ar = NativeCatalogAppender.AppendByTemplate(pcat, nativePath, backupDir, null, srcThumb, nativeThumb);
                    if (ar.Success)
                        result.NativeAppendLogs.Add($"{stem}.pcat → {nativeName}（{ar.TemplateCount} 模板，清理旧行 {ar.RemovedRows}，写入 {ar.InsertedRows}，缩略图 {ar.ThumbFilesCopied}）");
                    else
                        result.Warnings.Add($"追加 {stem}.pcat 到 {nativeName} 失败：{ar.ErrorMessage}");
                }
            }

            // B. 支吊架等级库追加：Supports -> 当前项目 PipeSupportsSpec.pspc（存在时）或 CPak Common\PipeSupportsSpec.pspc
            if (!string.IsNullOrEmpty(specSrc) && Directory.Exists(specSrc))
            {
                string targetSupportSpec = null;
                if (!string.IsNullOrEmpty(projectSpecDir))
                {
                    var projCand = Path.Combine(projectSpecDir, "PipeSupportsSpec.pspc");
                    if (File.Exists(projCand)) targetSupportSpec = projCand;
                }
                if (targetSupportSpec == null)
                {
                    var cpakCand = Path.Combine(targetCpak, "PipeSupportsSpec.pspc");
                    if (File.Exists(cpakCand)) targetSupportSpec = cpakCand;
                }

                if (!string.IsNullOrEmpty(targetSupportSpec))
                {
                    foreach (var pspc in Directory.EnumerateFiles(specSrc, "*.pspc", SearchOption.TopDirectoryOnly).OrderBy(f => f))
                    {
                        var stem = Path.GetFileNameWithoutExtension(pspc);
                        if (specFilter != null && !specFilter.Contains(stem)) continue;

                        var ct = NativeCatalogAppender.ReadContentType(pspc);
                        if (!string.Equals(ct, "Supports", StringComparison.OrdinalIgnoreCase)) continue;

                        var ar = NativeCatalogAppender.AppendByTemplate(
                            pspc, targetSupportSpec, backupDir, "SUPPORTS Catalog metric", null, null);
                        if (ar.Success)
                            result.NativeAppendLogs.Add($"{stem}.pspc → {Path.GetFileName(targetSupportSpec)}（{ar.TemplateCount} 模板，清理旧行 {ar.RemovedRows}，写入 {ar.InsertedRows}）");
                        else
                            result.Warnings.Add($"追加 {stem}.pspc 到 {Path.GetFileName(targetSupportSpec)} 失败：{ar.ErrorMessage}");
                    }
                }
            }
        }

        private static Type ResolveSqliteConnectionType()
        {
            try
            {
                foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
                {
                    if (asm.GetName().Name.IndexOf("System.Data.SQLite", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        var t = asm.GetType("System.Data.SQLite.SQLiteConnection", false);
                        if (t != null) return t;
                    }
                }
                var baseDir = AppDomain.CurrentDomain.BaseDirectory ?? string.Empty;
                var dll = Path.Combine(baseDir, "System.Data.SQLite.dll");
                if (File.Exists(dll))
                {
                    var asm = Assembly.LoadFrom(dll);
                    return asm.GetType("System.Data.SQLite.SQLiteConnection", false);
                }
            }
            catch { }
            return null;
        }

        private static void CollectSpecFileNamesFromDcf(string dcfPath, HashSet<string> target)
        {
            var connType = ResolveSqliteConnectionType();
            if (connType == null || target == null || !File.Exists(dcfPath)) return;
            try
            {
                var cs = "Data Source=" + dcfPath + ";Read Only=True;Version=3;";
                using (var conn = (IDisposable)Activator.CreateInstance(connType, new object[] { cs }))
                {
                    connType.GetMethod("Open").Invoke(conn, null);
                    using (var cmd = (IDisposable)connType.GetMethod("CreateCommand").Invoke(conn, null))
                    {
                        var cmdType = cmd.GetType();
                        cmdType.GetProperty("CommandText").SetValue(cmd,
                            "SELECT \"Dwg Name\" FROM PnPDrawings WHERE lower(\"Dwg Name\") LIKE '%.pspx' OR lower(\"Dwg Name\") LIKE '%.pspc'");
                        using (var rdr = (IDisposable)cmdType.GetMethod("ExecuteReader", Type.EmptyTypes).Invoke(cmd, null))
                        {
                            var rdrType = rdr.GetType();
                            var readM = rdrType.GetMethod("Read");
                            var isDbNullM = rdrType.GetMethod("IsDBNull", new[] { typeof(int) });
                            var getStrM = rdrType.GetMethod("GetString", new[] { typeof(int) });
                            while ((bool)readM.Invoke(rdr, null))
                            {
                                if (!(bool)isDbNullM.Invoke(rdr, new object[] { 0 }))
                                {
                                    var name = (string)getStrM.Invoke(rdr, new object[] { 0 });
                                    if (!string.IsNullOrEmpty(name))
                                    {
                                        target.Add(Path.GetFileName(name));
                                    }
                                }
                            }
                        }
                    }
                }
            }
            catch { }
        }

        /// <summary>
        /// 保守去重 Piping.dcf -> PnPDrawings 中由旧版 CreateSpecItemsFromSpecFolder() 导致的重复等级库记录：
        /// - 仅匹配 .pspx / .pspc，绝不触碰任何 .dwg 图纸；
        /// - 按归一化 (文件名, 相对路径/绝对路径) 双重键分组，避免误删不同目录的同名文件；
        /// - 跳过任何被 PnPDataLinks / P3dDrawingLineGroupRelationship 引用的 PnPID；
        /// - 实际删除前必须先备份 Piping.dcf 到 backupRoot。
        /// </summary>
        public static int DeduplicateProjectSpecRowsInDcf(string dcfPath, string backupRoot, bool dryRun, out string backupPath, out string error)
        {
            backupPath = string.Empty;
            error = string.Empty;
            if (string.IsNullOrEmpty(dcfPath) || !File.Exists(dcfPath)) return 0;

            var connType = ResolveSqliteConnectionType();
            if (connType == null)
            {
                error = "未找到 System.Data.SQLite.dll";
                return 0;
            }

            try
            {
                var rows = new List<Tuple<long, string, string, string>>();
                var protectedIds = new HashSet<long>();
                var readCs = "Data Source=" + dcfPath + ";Read Only=True;Version=3;";
                using (var conn = (IDisposable)Activator.CreateInstance(connType, new object[] { readCs }))
                {
                    connType.GetMethod("Open").Invoke(conn, null);
                    var createCmd = connType.GetMethod("CreateCommand");
                    using (var cmd = (IDisposable)createCmd.Invoke(conn, null))
                    {
                        var cmdType = cmd.GetType();
                        cmdType.GetProperty("CommandText").SetValue(cmd,
                            "SELECT PnPID, \"Dwg Name\", Path, PnPRelativePath FROM PnPDrawings " +
                            "WHERE lower(\"Dwg Name\") LIKE '%.pspx' OR lower(\"Dwg Name\") LIKE '%.pspc' " +
                            "ORDER BY \"Dwg Name\", PnPID");
                        using (var rdr = (IDisposable)cmdType.GetMethod("ExecuteReader", Type.EmptyTypes).Invoke(cmd, null))
                        {
                            var rt = rdr.GetType();
                            var readM = rt.GetMethod("Read");
                            var isNullM = rt.GetMethod("IsDBNull", new[] { typeof(int) });
                            var getInt64M = rt.GetMethod("GetInt64", new[] { typeof(int) });
                            var getStrM = rt.GetMethod("GetString", new[] { typeof(int) });
                            while ((bool)readM.Invoke(rdr, null))
                            {
                                var id = (long)getInt64M.Invoke(rdr, new object[] { 0 });
                                var name = (bool)isNullM.Invoke(rdr, new object[] { 1 }) ? "" : (string)getStrM.Invoke(rdr, new object[] { 1 });
                                var path = (bool)isNullM.Invoke(rdr, new object[] { 2 }) ? "" : (string)getStrM.Invoke(rdr, new object[] { 2 });
                                var rel = (bool)isNullM.Invoke(rdr, new object[] { 3 }) ? "" : (string)getStrM.Invoke(rdr, new object[] { 3 });
                                rows.Add(Tuple.Create(id, name, path, rel));
                            }
                        }
                    }

                    foreach (var sql in new[]
                    {
                        "SELECT DISTINCT DwgId FROM PnPDataLinks WHERE DwgId IS NOT NULL",
                        "SELECT DISTINCT Drawing FROM P3dDrawingLineGroupRelationship WHERE Drawing IS NOT NULL"
                    })
                    {
                        try
                        {
                            using (var cmd = (IDisposable)createCmd.Invoke(conn, null))
                            {
                                var ct = cmd.GetType();
                                ct.GetProperty("CommandText").SetValue(cmd, sql);
                                using (var rdr = (IDisposable)ct.GetMethod("ExecuteReader", Type.EmptyTypes).Invoke(cmd, null))
                                {
                                    var rt = rdr.GetType();
                                    var readM = rt.GetMethod("Read");
                                    var getInt64M = rt.GetMethod("GetInt64", new[] { typeof(int) });
                                    while ((bool)readM.Invoke(rdr, null))
                                    {
                                        try { protectedIds.Add((long)getInt64M.Invoke(rdr, new object[] { 0 })); } catch { }
                                    }
                                }
                            }
                        }
                        catch { }
                    }
                }

                var toDelete = new List<long>();
                foreach (var grp in rows.GroupBy(r => Tuple.Create(
                    (r.Item2 ?? "").Trim().ToLowerInvariant(),
                    (!string.IsNullOrWhiteSpace(r.Item4) ? r.Item4 : (r.Item3 ?? "")).Trim().ToLowerInvariant())))
                {
                    if (grp.Count() <= 1) continue;
                    var keep = grp.FirstOrDefault(r => protectedIds.Contains(r.Item1)) ?? grp.First();
                    foreach (var item in grp)
                    {
                        if (item.Item1 == keep.Item1) continue;
                        if (!protectedIds.Contains(item.Item1))
                        {
                            toDelete.Add(item.Item1);
                        }
                    }
                }

                if (dryRun || toDelete.Count == 0) return toDelete.Count;

                if (!string.IsNullOrEmpty(backupRoot))
                {
                    Directory.CreateDirectory(backupRoot);
                    backupPath = Path.Combine(backupRoot, "Piping.dcf");
                    File.Copy(dcfPath, backupPath, true);
                }

                var writeCs = "Data Source=" + dcfPath + ";Version=3;";
                using (var conn = (IDisposable)Activator.CreateInstance(connType, new object[] { writeCs }))
                {
                    connType.GetMethod("Open").Invoke(conn, null);
                    using (var cmd = (IDisposable)connType.GetMethod("CreateCommand").Invoke(conn, null))
                    {
                        var ct = cmd.GetType();
                        var idList = string.Join(",", toDelete);
                        ct.GetProperty("CommandText").SetValue(cmd,
                            "DELETE FROM PnPDrawings WHERE PnPID IN (" + idList + ") " +
                            "AND (lower(\"Dwg Name\") LIKE '%.pspx' OR lower(\"Dwg Name\") LIKE '%.pspc')");
                        ct.GetMethod("ExecuteNonQuery").Invoke(cmd, null);

                        ct.GetProperty("CommandText").SetValue(cmd,
                            "DELETE FROM PnPBase WHERE PnPID IN (" + idList + ") " +
                            "AND PnPClassName IN ('PnPDrawings','PnPFile') " +
                            "AND PnPID NOT IN (SELECT ROWID FROM PnPRowRelations)");
                        ct.GetMethod("ExecuteNonQuery").Invoke(cmd, null);
                    }
                }
                return toDelete.Count;
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return 0;
            }
        }

        private static HashSet<string> CollectExistingSpecFileNames(object pipingPart)
        {
            var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (pipingPart == null) return names;
            var t = pipingPart.GetType();

            // 方式 A：读取 PipingProject 上的 Spec 集合属性或无参方法（含真实 API：SpecFileNames / GetSpecs）
            foreach (var propName in new[] { "SpecFileNames", "SpecFiles", "Specs", "ProjectSpecs", "PnPSpecFiles" })
            {
                try
                {
                    var prop = t.GetProperty(propName, BindingFlags.Public | BindingFlags.Instance);
                    ExtractSpecNamesFromEnumerable(prop?.GetValue(pipingPart, null), names);
                }
                catch { }
            }

            foreach (var methodName in new[] { "GetSpecs", "GetAllSpecFiles", "GetSpecFiles", "GetProjectFiles" })
            {
                try
                {
                    var m = t.GetMethod(methodName, BindingFlags.Public | BindingFlags.Instance, null, Type.EmptyTypes, null);
                    ExtractSpecNamesFromEnumerable(m?.Invoke(pipingPart, null), names);
                }
                catch { }
            }

            // 方式 B：兜底读取 Project.xml（若能定位）中的 .pspc 引用，防止重复注册
            try
            {
                var xmlPath = TryReadPathProperty(pipingPart, "ProjectXmlFile");
                if (!string.IsNullOrEmpty(xmlPath) && File.Exists(xmlPath))
                {
                    var content = File.ReadAllText(xmlPath, Encoding.UTF8);
                    foreach (Match m in Regex.Matches(content, @"([A-Za-z0-9_\-\.]+\.pspc)", RegexOptions.IgnoreCase))
                    {
                        names.Add(m.Groups[1].Value);
                    }
                }
            }
            catch { }

            return names;
        }

        private static void ExtractSpecNamesFromEnumerable(object obj, HashSet<string> names)
        {
            if (obj == null || obj is string) return;
            var enumerable = obj as System.Collections.IEnumerable;
            if (enumerable == null) return;
            foreach (var item in enumerable)
            {
                if (item == null) continue;
                string path = item as string;
                if (string.IsNullOrEmpty(path))
                {
                    path = TryReadPathProperty(item, "ResolvedFilePath")
                        ?? TryReadPathProperty(item, "AbsoluteFileName")
                        ?? TryReadPathProperty(item, "FullPath")
                        ?? TryReadPathProperty(item, "FilePath")
                        ?? TryReadPathProperty(item, "FileName")
                        ?? TryReadPathProperty(item, "Name");
                }
                if (!string.IsNullOrEmpty(path) &&
                    (path.EndsWith(".pspc", StringComparison.OrdinalIgnoreCase) ||
                     path.EndsWith(".pspx", StringComparison.OrdinalIgnoreCase)))
                {
                    names.Add(Path.GetFileName(path));
                }
            }
        }

        private static int CopyScriptsFolder(string srcRoot, string dstRoot, DeploySnapshotStore snapshot, Action<int, string> progress)
        {
            // 清理可能残留的缓存目录，避免 PLANTREGISTERCUSTOMSCRIPTS 扫描失败
            foreach (var stale in new[] { "system_defaults", "_benchmarks", "cad_renders" })
            {
                var staleDir = Path.Combine(dstRoot, stale);
                if (Directory.Exists(staleDir))
                {
                    try { Directory.Delete(staleDir, true); } catch { }
                }
            }

            var copied = 0;
            var seenStems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var activeFiles = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var activeByStem = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            var files = Directory.GetFiles(srcRoot, "*", SearchOption.AllDirectories);
            int visited = 0;
            foreach (var file in files)
            {
                if (++visited % 100 == 0) progress?.Invoke(6 + 26 * visited / files.Length, $"扫描脚本与图片 {visited}/{files.Length} · {Path.GetFileName(file)}");
                var rel = file.Substring(srcRoot.Length).TrimStart('\\', '/');
                if (rel.StartsWith("system_defaults", StringComparison.OrdinalIgnoreCase) ||
                    rel.StartsWith("_benchmarks", StringComparison.OrdinalIgnoreCase) ||
                    rel.StartsWith("cad_renders", StringComparison.OrdinalIgnoreCase) ||
                    rel.StartsWith("test_scripts", StringComparison.OrdinalIgnoreCase) ||
                    rel.IndexOf("__pycache__", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    continue;
                }

                var name = Path.GetFileName(file);
                var isPy = name.EndsWith(".py", StringComparison.OrdinalIgnoreCase);
                var isThumb = name.EndsWith("_32.png", StringComparison.OrdinalIgnoreCase)
                    || name.EndsWith("_64.png", StringComparison.OrdinalIgnoreCase)
                    || name.EndsWith("_200.png", StringComparison.OrdinalIgnoreCase)
                    || name.EndsWith("_640.png", StringComparison.OrdinalIgnoreCase);
                if (!isPy && !isThumb)
                {
                    continue;
                }

                var category = CategoryFolderFor(rel);
                if (string.IsNullOrEmpty(category))
                {
                    continue;
                }
                var categoryDir = Path.Combine(dstRoot, category);
                var dstFile = Path.Combine(categoryDir, name);
                if (isPy)
                {
                    var stem = Path.GetFileNameWithoutExtension(name);
                    if (!seenStems.Add(stem))
                    {
                        continue;
                    }
                    activeByStem[stem] = Path.GetFullPath(dstFile);
                }

                Directory.CreateDirectory(categoryDir);
                snapshot?.EnsureOwnedDirectory(categoryDir);
                activeFiles.Add(Path.GetFullPath(dstFile));
                if (!Unchanged(file, dstFile))
                {
                    snapshot?.PrepareOwnedFileWrite(dstFile);
                    File.Copy(file, dstFile, true);
                }
                copied++;

                // 根目录上一次部署摊平的同名文件会和分类目录里的脚本重复注册，整棵树又会加载失败。
                RemoveRootDuplicate(dstRoot, name, snapshot);
            }
            // 安全清理 1：清单差集（仅删除先前由 PYDEPLOY 写入 FILE_CREATED、但当前版本已移除/迁走的脚本与缩略图）
            CleanupRemovedOwnedScripts(dstRoot, activeFiles, snapshot);
            // 安全清理 2：已知 P3dPyPad 分类目录内的同名错位副本去重（删除前仍备份进快照，支持 PYROLLBACK）
            CleanupMisplacedOwnedDuplicates(dstRoot, activeByStem, snapshot);
            // 保守清理历史上已改名/下线的旧版 P3dPyPad 根目录平铺脚本（绝不触碰用户自建脚本）
            CleanupLegacyRootP3dPyPadScripts(dstRoot, seenStems, snapshot);
            return copied;
        }

        private static readonly string[] ManagedCategoryFolders = new[]
        {
            "p3d_flanges", "p3d_fittings", "p3d_valves", "p3d_instruments", "p3d_supports",
            "p3d_equipment", "p3d_specials", "p3d_shxi_lok", "p3d_cable_tray", "p3d_pe_sf",
            "p3d_pe_rk", "p3d_frp", "p3d_gf_hershey", "p3d_youli", "p3d_cad_ext", "p3d_others"
        };

        /// <summary>
        /// 按 manifest.tsv 的 FILE_CREATED 清单差集清理旧版已删除/迁走的脚本与配套缩略图：
        /// 绝不触碰用户自建或第三方插件文件；清理后仅删除空目录（non-recursive）。
        /// </summary>
        private static void CleanupRemovedOwnedScripts(string customScriptsRoot, HashSet<string> activeFiles, DeploySnapshotStore snapshot)
        {
            if (snapshot == null || string.IsNullOrEmpty(customScriptsRoot) || !Directory.Exists(customScriptsRoot)) return;
            var rootFull = Path.GetFullPath(customScriptsRoot).TrimEnd('\\', '/');
            var touchedDirs = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            foreach (var oldPath in snapshot.GetCreatedFilesUnder(rootFull))
            {
                if (activeFiles.Contains(oldPath)) continue;

                var fileName = Path.GetFileName(oldPath);
                if (string.IsNullOrEmpty(fileName) ||
                    fileName.StartsWith("_", StringComparison.Ordinal) ||
                    string.Equals(fileName, "DEV_PROXY.py", StringComparison.OrdinalIgnoreCase) ||
                    string.Equals(fileName, "DEV_PROXY.pyc", StringComparison.OrdinalIgnoreCase) ||
                    string.Equals(fileName, "sitecustomize.py", StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }

                var isPy = fileName.EndsWith(".py", StringComparison.OrdinalIgnoreCase);
                var isThumb = fileName.EndsWith("_32.png", StringComparison.OrdinalIgnoreCase)
                    || fileName.EndsWith("_64.png", StringComparison.OrdinalIgnoreCase)
                    || fileName.EndsWith("_200.png", StringComparison.OrdinalIgnoreCase)
                    || fileName.EndsWith("_640.png", StringComparison.OrdinalIgnoreCase);
                if (!isPy && !isThumb) continue;

                if (File.Exists(oldPath))
                {
                    try
                    {
                        File.Delete(oldPath);
                        var parent = Path.GetDirectoryName(oldPath);
                        if (!string.IsNullOrEmpty(parent) && !string.Equals(parent.TrimEnd('\\', '/'), rootFull, StringComparison.OrdinalIgnoreCase))
                        {
                            touchedDirs.Add(parent);
                        }
                        if (isPy)
                        {
                            var stem = Path.GetFileNameWithoutExtension(fileName);
                            foreach (var ext in new[] { ".xml", ".pyc" })
                            {
                                var sidecar = Path.Combine(parent ?? rootFull, stem + ext);
                                if (File.Exists(sidecar))
                                {
                                    try { File.Delete(sidecar); } catch { }
                                }
                            }
                        }
                    }
                    catch { continue; }
                }
                snapshot.ForgetCreatedFile(oldPath);
            }

            // 仅尝试非递归删除空目录，绝不影响包含用户文件的目录
            foreach (var dir in touchedDirs.OrderByDescending(d => d.Length))
            {
                try
                {
                    if (Directory.Exists(dir) && Directory.GetFileSystemEntries(dir).Length == 0)
                    {
                        Directory.Delete(dir, false);
                    }
                }
                catch { }
            }
        }

        /// <summary>
        /// 仅在 P3dPyPad 已知 p3d_* 分类目录内做同名错位副本去重：
        /// 若某脚本在新版中已归入目标分类，但其他 p3d_* 目录仍留有历史错位副本，
        /// 则先备份进快照（可 PYROLLBACK 还原）再删除重复副本。绝不扫描用户自定义目录。
        /// </summary>
        private static void CleanupMisplacedOwnedDuplicates(string customScriptsRoot, Dictionary<string, string> activeByStem, DeploySnapshotStore snapshot)
        {
            if (activeByStem == null || activeByStem.Count == 0 || string.IsNullOrEmpty(customScriptsRoot) || !Directory.Exists(customScriptsRoot)) return;
            foreach (var cat in ManagedCategoryFolders)
            {
                var catDir = Path.Combine(customScriptsRoot, cat);
                if (!Directory.Exists(catDir)) continue;
                try
                {
                    foreach (var py in Directory.EnumerateFiles(catDir, "*.py", SearchOption.TopDirectoryOnly).ToList())
                    {
                        var full = Path.GetFullPath(py);
                        var stem = Path.GetFileNameWithoutExtension(py);
                        string canonical;
                        if (!activeByStem.TryGetValue(stem, out canonical)) continue;
                        if (string.Equals(full, canonical, StringComparison.OrdinalIgnoreCase)) continue;

                        TryDeleteDeployed(full, snapshot);
                        foreach (var extra in new[] { stem + ".xml", stem + "_32.png", stem + "_64.png", stem + "_200.png", stem + "_640.png", stem + ".pyc" })
                        {
                            TryDeleteDeployed(Path.Combine(catDir, extra), snapshot);
                        }
                    }
                    if (Directory.GetFileSystemEntries(catDir).Length == 0)
                    {
                        Directory.Delete(catDir, false);
                    }
                }
                catch { }
            }
        }

        /// <summary>
        /// 源码相对路径 → CustomScripts 下的纯 ASCII 分类目录名（源文件仍留在安装目录）。
        /// 采用 p3d_* 纯英文前缀：避免 Plant 3D 2026 Python 3 在中文 Windows 下以 GBK 写 variants.map
        /// 导致中文路径乱码，同时绝不与旧版 supports 残留目录或用户自建目录冲突。
        /// </summary>
        private static string CategoryFolderFor(string relativePath)
        {
            var norm = (relativePath ?? string.Empty).Replace('/', '\\');
            if (norm.StartsWith(@"custom_scripts\01_flanges\", StringComparison.OrdinalIgnoreCase)) return "p3d_flanges";
            if (norm.StartsWith(@"custom_scripts\02_pipe_fittings\", StringComparison.OrdinalIgnoreCase)) return "p3d_fittings";
            if (norm.StartsWith(@"custom_scripts\03_valves\", StringComparison.OrdinalIgnoreCase)) return "p3d_valves";
            if (norm.StartsWith(@"custom_scripts\04_instruments\", StringComparison.OrdinalIgnoreCase)) return "p3d_instruments";
            if (norm.StartsWith(@"custom_scripts\05_supports\", StringComparison.OrdinalIgnoreCase)) return "p3d_supports";
            if (norm.StartsWith(@"custom_scripts\06_equipment\", StringComparison.OrdinalIgnoreCase)) return "p3d_equipment";
            if (norm.StartsWith(@"custom_scripts\07_specialty\", StringComparison.OrdinalIgnoreCase)) return "p3d_specials";
            if (norm.StartsWith(@"custom_scripts\08_shxi_lok\", StringComparison.OrdinalIgnoreCase)) return "p3d_shxi_lok";
            if (norm.StartsWith(@"custom_scripts\09_cable_tray\", StringComparison.OrdinalIgnoreCase)) return "p3d_cable_tray";
            if (norm.StartsWith(@"custom_scripts\10_PE_socket_fusion\", StringComparison.OrdinalIgnoreCase)) return "p3d_pe_sf";
            if (norm.StartsWith(@"custom_scripts\11_PE_pipe_rack\", StringComparison.OrdinalIgnoreCase)) return "p3d_pe_rk";
            if (norm.StartsWith(@"custom_scripts\13_GF_Hershey\", StringComparison.OrdinalIgnoreCase)) return "p3d_gf_hershey";
            if (norm.StartsWith(@"custom_scripts\12_FRP_HGT21633\", StringComparison.OrdinalIgnoreCase)) return "p3d_frp";
            if (norm.StartsWith(@"custom_scripts\13_YOULI_UPVC_CPVC\", StringComparison.OrdinalIgnoreCase)) return "p3d_youli";
            if (norm.StartsWith(@"custom_scripts\p3d_cad_ext\", StringComparison.OrdinalIgnoreCase)) return "p3d_cad_ext";
            if (norm.StartsWith(@"supports\", StringComparison.OrdinalIgnoreCase)) return "p3d_supports";
            if (norm.StartsWith(@"custom_scripts\", StringComparison.OrdinalIgnoreCase)) return "p3d_others";
            return null;
        }

        private static void RemoveRootDuplicate(string customScriptsRoot, string fileName, DeploySnapshotStore snapshot)
        {
            var rootCopy = Path.Combine(customScriptsRoot, fileName);
            TryDeleteDeployed(rootCopy, snapshot);
            if (!fileName.EndsWith(".py", StringComparison.OrdinalIgnoreCase))
            {
                return;
            }
            var stem = Path.GetFileNameWithoutExtension(fileName);
            foreach (var extra in new[]
            {
                stem + ".xml",
                stem + "_32.png",
                stem + "_64.png",
                stem + "_200.png",
                stem + "_640.png",
                stem + ".pyc"
            })
            {
                TryDeleteDeployed(Path.Combine(customScriptsRoot, extra), snapshot);
            }
        }

        private static void TryDeleteDeployed(string path, DeploySnapshotStore snapshot)
        {
            if (!File.Exists(path)) return;
            try
            {
                if (snapshot != null) snapshot.PrepareFileWrite(path);
                File.Delete(path);
            }
            catch
            {
            }
        }

        // 历史上 P3dPyPad 旧版曾部署到 CustomScripts 根目录、但后续版本已改名或下线的脚本名清单。
        // 清理时仍走快照备份（可 PYROLLBACK 还原），绝不触碰任何不确定的用户自建脚本。
        private static readonly HashSet<string> LegacyRemovedP3dPyPadStems = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "BUTTERFLY_VALVE_HANDLE",
            "CHECK_VALVE_144F"
        };

        /// <summary>
        /// 保守清理历史遗留的旧版根目录平铺 P3dPyPad 脚本：
        /// 1. 先前 P3dPyPad 部署快照中记录为 FILE_CREATED、但当前脚本库已不再包含的根目录 .py；
        /// 2. 命中 LegacyRemovedP3dPyPadStems 已知改名/下线清单的根目录 .py（删除前仍备份进快照，可回滚）。
        /// 其他任何用户自建脚本一律不碰。
        /// </summary>
        private static void CleanupLegacyRootP3dPyPadScripts(string customScriptsRoot, HashSet<string> activeStems, DeploySnapshotStore snapshot)
        {
            if (string.IsNullOrEmpty(customScriptsRoot) || !Directory.Exists(customScriptsRoot)) return;
            try
            {
                foreach (var rootPy in Directory.EnumerateFiles(customScriptsRoot, "*.py", SearchOption.TopDirectoryOnly).ToList())
                {
                    var name = Path.GetFileName(rootPy);
                    var stem = Path.GetFileNameWithoutExtension(rootPy);
                    if (string.IsNullOrEmpty(stem) || stem.StartsWith("_", StringComparison.Ordinal) ||
                        string.Equals(stem, "sitecustomize", StringComparison.OrdinalIgnoreCase) ||
                        string.Equals(stem, "DEV_PROXY", StringComparison.OrdinalIgnoreCase))
                    {
                        continue;
                    }
                    if (activeStems != null && activeStems.Contains(stem))
                    {
                        continue;
                    }
                    var wasOwned = snapshot != null && snapshot.WasCreatedByP3dPyPad(rootPy);
                    var isKnownLegacy = LegacyRemovedP3dPyPadStems.Contains(stem);
                    if (!wasOwned && !isKnownLegacy)
                    {
                        continue;
                    }
                    if (wasOwned)
                    {
                        RemoveLegacyOwnedRootFile(customScriptsRoot, name, snapshot);
                    }
                    else
                    {
                        RemoveRootDuplicate(customScriptsRoot, name, snapshot);
                    }
                }
            }
            catch { }
        }

        private static void RemoveLegacyOwnedRootFile(string customScriptsRoot, string fileName, DeploySnapshotStore snapshot)
        {
            var stem = Path.GetFileNameWithoutExtension(fileName);
            foreach (var candidate in new[]{ fileName, stem + ".xml", stem + "_32.png", stem + "_64.png", stem + "_200.png", stem + "_640.png", stem + ".pyc" })
            {
                var full = Path.Combine(customScriptsRoot, candidate);
                if (!File.Exists(full)) continue;
                try
                {
                    snapshot?.PrepareLegacyOwnedDelete(full);
                    File.Delete(full);
                }
                catch { }
            }
        }

        private static bool Unchanged(string source, string target)
        {
            var src = new FileInfo(source);
            var dst = new FileInfo(target);
            if (!dst.Exists || src.Length != dst.Length || src.LastWriteTimeUtc != dst.LastWriteTimeUtc) return false;
            using (var hash = SHA256.Create())
            using (var a = new FileStream(source, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
            using (var b = new FileStream(target, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                return hash.ComputeHash(a).SequenceEqual(hash.ComputeHash(b));
        }

        // 仅清理原先不带 P3dPyPad 前缀的旧名库（YOULI_/GF_/HERSHEY_/Hershey_），
        // 绝不删除原有 P3dPyPadCustom/CableTray/FRP/PERK/PESF/SHXI 及双拆库，保障旧项目兼容。
        private static readonly string[] LegacyLibraryStems =
        {
            "YOULI_GB_PVC",
            "YOULI_CPVC_PN16",
            "YOULI_UPVC_PN16",
            "GF_PipingSystems_PROGEF_ecoFIT_Metric",
            "GF_ECOFIT_PE100_PN10_BW",
            "GF_ECOFIT_PE100_PN16_BW",
            "GF_ECOFIT_PE80_PN10_SW",
            "GF_ELGEF_PE100_PN10_EF",
            "GF_ELGEF_PE100_PN16_EF",
            "GF_PROGEF_NATURAL_PN10_WNF",
            "GF_PROGEF_PLUS_PN10_IR",
            "GF_PROGEF_PPH_PN10_BW",
            "GF_PROGEF_PPH_PN10_SW",
            "GF_PROGEF_PPH_PN6_BW",
            "Hershey_CPVC_SCH40_SCH80_CTS_Metric",
            "HERSHEY_CPVC_CTS",
            "HERSHEY_CPVC_SCH40",
            "HERSHEY_CPVC_SCH80"
        };

        private static void CleanupLegacyLibraryFiles(
            string targetDir,
            string[] extensions,
            bool removeThumbDirs,
            DeploySnapshotStore snapshot)
        {
            if (string.IsNullOrEmpty(targetDir) || !Directory.Exists(targetDir)) return;
            foreach (var stem in LegacyLibraryStems)
            {
                foreach (var ext in extensions)
                {
                    var fp = Path.Combine(targetDir, stem + ext);
                    if (File.Exists(fp))
                    {
                        try
                        {
                            snapshot?.PrepareLegacyOwnedDelete(fp);
                            File.Delete(fp);
                        }
                        catch { }
                    }
                }
                if (removeThumbDirs)
                {
                    var dir = Path.Combine(targetDir, stem);
                    if (Directory.Exists(dir))
                    {
                        try { Directory.Delete(dir, true); } catch { }
                    }
                }
            }
        }

        private static string DescribeFileDigest(string path)
        {
            try
            {
                var fi = new FileInfo(path);
                if (!fi.Exists) return path + " (missing)";
                string sha8 = "?";
                using (var hash = SHA256.Create())
                using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                {
                    var bytes = hash.ComputeHash(fs);
                    var sb = new StringBuilder(8);
                    for (int i = 0; i < 4 && i < bytes.Length; i++) sb.Append(bytes[i].ToString("x2"));
                    sha8 = sb.ToString();
                }
                return string.Format(
                    CultureInfo.InvariantCulture,
                    "{0} ({1} B, {2:yyyy-MM-dd HH:mm:ss}, sha256={3})",
                    fi.Name, fi.Length, fi.LastWriteTime, sha8);
            }
            catch
            {
                return Path.GetFileName(path);
            }
        }

        private static int CopyFilesByExtension(
            string srcDir,
            string dstDir,
            string[] extensions,
            DeploySnapshotStore snapshot,
            bool owned = false,
            Action<int, string> progress = null,
            int progressStart = 0,
            int progressEnd = 0,
            string stageLabel = null,
            HashSet<string> allowedStems = null,
            string overrideBackupDir = null)
        {
            var matched = Directory.EnumerateFiles(srcDir, "*", SearchOption.TopDirectoryOnly)
                .Where(f => extensions.Contains(Path.GetExtension(f).ToLowerInvariant()))
                .Where(f => allowedStems == null || allowedStems.Contains(Path.GetFileNameWithoutExtension(f)))
                .OrderBy(f => f, StringComparer.OrdinalIgnoreCase)
                .ToArray();

            var copied = 0;
            for (var i = 0; i < matched.Length; i++)
            {
                var file = matched[i];
                var fileName = Path.GetFileName(file);
                if (progress != null && progressEnd >= progressStart && !string.IsNullOrEmpty(stageLabel))
                {
                    var pct = progressStart + (int)Math.Round((double)(progressEnd - progressStart) * (i + 1) / Math.Max(1, matched.Length));
                    progress(pct, $"{stageLabel} {i + 1}/{matched.Length}：{fileName}");
                }

                var dst = Path.Combine(dstDir, fileName);
                if (Unchanged(file, dst))
                {
                    if (owned) snapshot?.PrepareOwnedFileWrite(dst);
                    copied++;
                    continue;
                }
                // 覆盖已存在且内容不同的库文件前单独留一份时间戳备份，避免误伤用户手工编辑且不影响 PYROLLBACK
                if (owned && !string.IsNullOrEmpty(overrideBackupDir) && File.Exists(dst))
                {
                    try
                    {
                        Directory.CreateDirectory(overrideBackupDir);
                        File.Copy(dst, Path.Combine(overrideBackupDir, fileName), true);
                    }
                    catch { }
                }
                if (owned) snapshot?.PrepareOwnedFileWrite(dst);
                else snapshot?.PrepareFileWrite(dst);
                try
                {
                    File.Copy(file, dst, true);
                }
                catch (IOException ioEx)
                {
                    // 目标文件被 Plant 3D / Spec Editor 占用：给出明确处理指引（部署会整体回滚，不会产生半应用状态）
                    throw new IOException("文件被占用，无法覆盖：" + dst + "\n请关闭 Spec Editor 并完全退出 AutoCAD Plant 3D 后，在不打开项目的状态重新启动并再次部署；部署完成后必须重启 Plant 3D。(" + ioEx.Message + ")", ioEx);
                }
                copied++;
            }
            return copied;
        }

        /// <summary>
        /// 递归拷贝元件库对应的全部同名缩略图目录（含空格名称，如 P3dPyPad Pipes and Fittings Catalog\32|64|200|640\*.png），
        /// 否则 AutoCAD Plant 3D 工具选项板（Tool Palette）与 Spec Editor 中零件缩略图会显示为空白。
        /// </summary>
        private static void CopyCatalogThumbnailDirs(
            string catalogSrcDir,
            string targetCpakDir,
            DeploySnapshotStore snapshot,
            out int dirsCopied,
            out int filesCopied,
            List<string> warnings,
            Action<int, string> progress = null,
            HashSet<string> allowedStems = null)
        {
            dirsCopied = 0;
            filesCopied = 0;

            var catFiles = Directory.EnumerateFiles(catalogSrcDir, "*", SearchOption.TopDirectoryOnly)
                .Where(f =>
                {
                    var ext = Path.GetExtension(f).ToLowerInvariant();
                    return ext == ".pcat" || ext == ".acat";
                })
                .Where(f => allowedStems == null || allowedStems.Contains(Path.GetFileNameWithoutExtension(f)))
                .OrderBy(f => f, StringComparer.OrdinalIgnoreCase)
                .ToArray();

            var dirPlans = new List<Tuple<string, string, string[]>>();
            var totalImages = 0;
            foreach (var catFile in catFiles)
            {
                var stem = Path.GetFileNameWithoutExtension(catFile);
                if (string.IsNullOrEmpty(stem)) continue;
                var srcThumbDir = Path.Combine(catalogSrcDir, stem);
                if (!Directory.Exists(srcThumbDir))
                {
                    warnings?.Add("元件库缺少同名缩略图目录：" + stem + "/");
                    continue;
                }
                var imgs = Directory.EnumerateFiles(srcThumbDir, "*", SearchOption.AllDirectories).ToArray();
                dirPlans.Add(Tuple.Create(stem, srcThumbDir, imgs));
                totalImages += imgs.Length;
            }

            var processedImages = 0;
            foreach (var plan in dirPlans)
            {
                var stem = plan.Item1;
                var srcThumbDir = plan.Item2;
                var imgs = plan.Item3;
                var dstThumbDir = Path.Combine(targetCpakDir, stem);
                snapshot?.EnsureOwnedDirectory(dstThumbDir);
                dirsCopied++;

                foreach (var img in imgs)
                {
                    processedImages++;
                    var rel = img.Substring(srcThumbDir.Length).TrimStart('\\', '/');
                    var dst = Path.Combine(dstThumbDir, rel);
                    try
                    {
                        var dstParent = Path.GetDirectoryName(dst);
                        if (!string.IsNullOrEmpty(dstParent))
                        {
                            snapshot?.EnsureOwnedDirectory(dstParent);
                        }
                        if (!Unchanged(img, dst))
                        {
                            snapshot?.PrepareOwnedFileWrite(dst);
                            File.Copy(img, dst, true);
                        }
                        else
                        {
                            snapshot?.PrepareOwnedFileWrite(dst);
                        }
                        filesCopied++;
                    }
                    catch (Exception ex)
                    {
                        warnings?.Add($"缩略图复制失败 {stem}/{rel}：{ex.Message}");
                    }

                    if (progress != null && (processedImages == 1 || processedImages == totalImages || processedImages % 25 == 0))
                    {
                        var pct = 51 + (int)Math.Round(8.0 * processedImages / Math.Max(1, totalImages));
                        progress(pct, $"缩略图 {processedImages}/{totalImages}（{stem}）");
                    }
                }
            }
        }

        private static readonly UTF8Encoding Utf8NoBom = new UTF8Encoding(false);

        private const string ContentTypesXml =
            "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n" +
            "<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\">\n" +
            "<Default Extension=\"xml\" ContentType=\"text/xml\" />\n" +
            "<Default Extension=\"png\" ContentType=\"image/png\" />\n" +
            "<Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\" />\n" +
            "</Types>\n";

        private const string RelNamespace = "http://schemas.openxmlformats.org/package/2006/relationships";
        private const string DefaultNozzleSizeId = "4b77a031-115e-53ce-affc-6aa39b8177f1";
        private const string DefaultNozzleSizeMm = "100";

        // @param 类型 → peqx ParameterInfo/@Type 映射（STRING/ENUM 无对应类型，跳过）
        private static readonly Dictionary<string, string> PeqxParamTypes =
            new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                { "LENGTH", "d" },
                { "LENGTH0", "d0" },
                { "ANGLE", "a" },
                { "INT", "r" },
                { "BOOL", "b" }
            };

        // 管嘴口径参数禁止包含的非口径语义（数量、长度、间距等），避免写回脚本导致设备变形
        private static readonly string[] NozzleNonBoreTokens =
        {
            "PLATE", "STAGE", "BLADE", "TRAY", "TUBE", "LEG", "PASS", "BOLT",
            "FIN", "RING", "COIL", "COUNT", "QTY", "NUMBER",
            "EXT", "LEN", "LENGTH", "GAP", "SPACING", "PITCH", "OFFSET", "DIST"
        };

        // N_ 前缀参数中仅允许带端口语义的口径参数
        private static readonly string[] NozzleBorePortTokens =
        {
            "TOP", "REF", "FEED", "REB", "BOT", "SIDE", "IN", "OUT", "VENT",
            "GAS", "LIQ", "DRAIN", "DRN", "SUC", "SUCT", "DIS", "DISCH",
            "MH", "MANHOLE", "SPARE", "CIRC", "RET", "SUP", "ST", "AIR",
            "STEAM", "CW", "CHW", "HOT", "N2"
        };

        private static int RegisterEquipmentPeqx(
            string srcScripts,
            string targetEquipmentDir,
            string targetCustomScripts = null,
            DeploySnapshotStore snapshot = null,
            Action<int, string> progress = null)
        {
            var eqSrcDir = Path.Combine(srcScripts, "custom_scripts", "06_equipment");
            if (!Directory.Exists(eqSrcDir))
            {
                return 0;
            }

            var eqFiles = Directory.EnumerateFiles(eqSrcDir, "*.py", SearchOption.TopDirectoryOnly).ToArray();
            var registered = 0;
            for (var eqIdx = 0; eqIdx < eqFiles.Length; eqIdx++)
            {
                var pyPath = eqFiles[eqIdx];
                if (progress != null && (eqIdx == 0 || eqIdx == eqFiles.Length - 1 || eqIdx % 10 == 0))
                {
                    var pct = 37 + (int)Math.Round(6.0 * (eqIdx + 1) / Math.Max(1, eqFiles.Length));
                    progress(pct, $"设备模板 {eqIdx + 1}/{eqFiles.Length}：{Path.GetFileNameWithoutExtension(pyPath)}");
                }
                var stem = Path.GetFileNameWithoutExtension(pyPath);
                if (string.IsNullOrEmpty(stem) || stem.StartsWith("_", StringComparison.Ordinal))
                {
                    continue;
                }

                var text = File.ReadAllText(pyPath, Encoding.UTF8);
                if (!GroupEquipmentRegex.IsMatch(text))
                {
                    continue;
                }

                var meta = ScriptParser.Parse(text, pyPath);
                var rawShort = !string.IsNullOrWhiteSpace(meta.TooltipShort)
                    ? meta.TooltipShort
                    : ExtractRegexGroup(TooltipShortRegex, text);
                var displayName = ResolveDisplayName(stem, rawShort);
                var lengthUnit = string.IsNullOrWhiteSpace(meta.LengthUnit) ? "mm" : meta.LengthUnit.Trim();
                var ports = Math.Max(1, meta.Ports);

                string partType;
                string partSubType;
                ResolveEquipmentType(stem, meta.Group, out partType, out partSubType);
                var subType = ResolveEquipmentSubType(partType, partSubType, stem);

                // .peqx 已内嵌高清预览图（由 ResolvePreviewPngPath 直接从 eqSrcDir 读取 _640.png），
                // 不再向 CustomScripts 根目录拷贝设备 _640.png，保持 CustomScripts 根目录整洁。
                var peqxPath = Path.Combine(targetEquipmentDir, stem + ".peqx");
                var pngPath = ResolvePreviewPngPath(eqSrcDir, targetCustomScripts, stem);
                snapshot?.PrepareOwnedFileWrite(peqxPath);
                WriteEquipmentPeqx(
                    peqxPath,
                    stem,
                    displayName,
                    lengthUnit,
                    partType,
                    partSubType,
                    subType,
                    ports,
                    meta.Parameters,
                    pngPath);
                registered++;
            }

            return registered;
        }

        private static string ResolvePreviewPngPath(string eqSrcDir, string targetCustomScripts, string stem)
        {
            // 优先使用 640×640 白底 HLR 消隐线 + 参数名标注图，其次 200 缩略图，最后兜底着色等轴测图
            var candidates = new List<string>
            {
                Path.Combine(eqSrcDir, stem + "_640.png")
            };
            if (!string.IsNullOrEmpty(targetCustomScripts))
            {
                candidates.Add(Path.Combine(targetCustomScripts, stem + "_640.png"));
            }
            candidates.Add(Path.Combine(eqSrcDir, stem + "_200.png"));
            if (!string.IsNullOrEmpty(targetCustomScripts))
            {
                candidates.Add(Path.Combine(targetCustomScripts, stem + "_200.png"));
            }
            candidates.Add(Path.Combine(eqSrcDir, stem + "_iso.png"));
            candidates.Add(Path.Combine(eqSrcDir, stem + ".png"));

            foreach (var p in candidates)
            {
                if (File.Exists(p))
                {
                    return p;
                }
            }
            return null;
        }

        private static string ExtractRegexGroup(Regex regex, string text)
        {
            var m = regex.Match(text);
            if (!m.Success) return null;
            return !string.IsNullOrEmpty(m.Groups[1].Value) ? m.Groups[1].Value : m.Groups[2].Value;
        }

        /// <summary>
        /// 按脚本名与 Group 推断合法的 Plant 3D (PartType, PartSubType) 枚举，与 plant3d_manifold/catalog/equipment.py 保持一致。
        /// </summary>
        private static void ResolveEquipmentType(string stem, string group, out string partType, out string partSubType)
        {
            var grpStr = string.IsNullOrWhiteSpace(group)
                ? string.Empty
                : group.Split(',')[0].Trim();
            var nmUp = (stem ?? string.Empty).ToUpperInvariant();
            var allStr = (nmUp + " " + grpStr).ToLowerInvariant();

            if (allStr.Contains("pump") || nmUp.StartsWith("CAP", StringComparison.Ordinal))
            {
                partType = "Pump";
                if (allStr.Contains("sump"))
                    partSubType = "CentrifugalSumpPump";
                else if (allStr.Contains("inline") || allStr.Contains("vertical"))
                    partSubType = "VerticalInlinePump";
                else
                    partSubType = "HorizontalCentrifugalPump";
                return;
            }
            if (allStr.Contains("drum") || allStr.Contains("tank"))
            {
                partType = "Tank";
                partSubType = "GeneralVessel";
                return;
            }
            if (allStr.Contains("reboiler"))
            {
                partType = "HeatExchanger";
                partSubType = "General1HeatExchanger";
                return;
            }
            if (allStr.Contains("plate") && (allStr.Contains("heat") || allStr.Contains("exch")))
            {
                partType = "HeatExchanger";
                partSubType = "PlateAndFrameExchanger";
                return;
            }
            if (allStr.Contains("heat") || allStr.Contains("exch") || allStr.Contains("evaporator"))
            {
                partType = "HeatExchanger";
                partSubType = "ShellTubeHeatExchanger";
                return;
            }
            if (allStr.Contains("scrubber"))
            {
                partType = "Scrubber";
                partSubType = "General";
                return;
            }
            if (allStr.Contains("column") || allStr.Contains("tower"))
            {
                // Plant 3D 原生设备分类无 Column/General，塔器需归入 Vessel/GeneralVessel
                partType = "Vessel";
                partSubType = "GeneralVessel";
                return;
            }
            if (allStr.Contains("cyclone"))
            {
                partType = "Cyclone";
                partSubType = "General";
                return;
            }
            if (allStr.Contains("centrifuge"))
            {
                partType = "Centrifuge";
                partSubType = "General";
                return;
            }
            if (allStr.Contains("compressor"))
            {
                partType = "Compressor";
                partSubType = "General";
                return;
            }
            if (allStr.Contains("mixer"))
            {
                partType = "Mixer";
                partSubType = "General";
                return;
            }
            if (allStr.Contains("filter"))
            {
                partType = "Filter";
                partSubType = "General";
                return;
            }
            if (allStr.Contains("strainer"))
            {
                partType = "StrainerEquipment";
                partSubType = "General";
                return;
            }
            if (allStr.Contains("heater"))
            {
                partType = "Heater";
                partSubType = "FiredHeater";
                return;
            }
            partType = "Vessel";
            partSubType = "GeneralVessel";
        }

        /// <summary>
        /// 推导设备 SubType: "H" (卧式) 或 "V" (立式)，与 plant3d_manifold/catalog/equipment.py 保持一致。
        /// </summary>
        private static string ResolveEquipmentSubType(string partType, string partSubType, string stem)
        {
            var text = ((stem ?? string.Empty) + " " + (partType ?? string.Empty) + " " + (partSubType ?? string.Empty))
                .ToUpperInvariant();
            if (ContainsAny(text, "VERTICAL", "STAND", "TOWER", "REACTOR", "COLUMN"))
                return "V";
            if (ContainsAny(text, "HORIZONTAL", "DRUM", "HEATEX", "EXCHANGER", "REBOILER"))
                return "H";
            if (string.Equals(partType, "HeatExchanger", StringComparison.Ordinal))
            {
                return ContainsAny(text, "PLATE", "VDN", "VUP") ? "V" : "H";
            }
            if (string.Equals(partType, "Vessel", StringComparison.Ordinal) ||
                string.Equals(partType, "Tank", StringComparison.Ordinal))
            {
                return ContainsAny(text, "VERTICAL", "REACTOR") ? "V" : "H";
            }
            if (string.Equals(partType, "Heater", StringComparison.Ordinal))
                return "V";
            if (string.Equals(partType, "Pump", StringComparison.Ordinal))
                return ContainsAny(text, "VERTICAL", "INLINE") ? "V" : "H";
            return "H";
        }

        private static string ResolveDisplayName(string stem, string tooltipShort)
        {
            var raw = (tooltipShort ?? string.Empty).Trim();
            if (!string.IsNullOrEmpty(raw))
                return raw;

            var up = (stem ?? string.Empty).ToUpperInvariant();
            if (up.Contains("CENTRIFUGAL_PUMP")) return "化工标准离心泵 (ISO 2858)";
            if (up.Contains("HORIZONTAL_DRUM")) return "卧式储罐/容器 (NB/T 47042)";
            if (up.Contains("JACKETED_REACTOR")) return "标准夹套反应釜 (HG/T 20569)";
            if (up.Contains("SHELL_TUBE_EXCHANGER")) return "化工固定管板列管换热器 (GB/T 151 BEM)";
            if (up.Contains("VERTICAL_VESSEL")) return "立式工艺容器 (GB 150)";
            if (up.Contains("PUMP")) return "自定义工艺泵";
            if (up.Contains("TANK") || up.Contains("DRUM")) return "自定义储罐";
            if (up.Contains("HEAT") || up.Contains("EXCH")) return "自定义换热器";
            if (up.Contains("VESSEL") || up.Contains("REACTOR")) return "自定义工艺容器";
            return stem;
        }

        private static bool ContainsAny(string text, params string[] tokens)
        {
            foreach (var tok in tokens)
            {
                if (text.IndexOf(tok, StringComparison.Ordinal) >= 0)
                    return true;
            }
            return false;
        }

        /// <summary>
        /// 按 RFC 4122 生成确定性 UUIDv5（等价于 Python uuid.uuid5(uuid.NAMESPACE_URL, "plant3d-occ:equipment:" + stem)）。
        /// </summary>
        private static string ComputeDeterministicEquipmentGuid(string stem)
        {
            // uuid.NAMESPACE_URL = 6ba7b811-9dad-11d1-80b4-00c04fd430c8（网络字节序）
            var namespaceBytes = new byte[]
            {
                0x6b, 0xa7, 0xb8, 0x11,
                0x9d, 0xad,
                0x11, 0xd1,
                0x80, 0xb4,
                0x00, 0xc0, 0x4f, 0xd4, 0x30, 0xc8
            };
            var nameBytes = Utf8NoBom.GetBytes("plant3d-occ:equipment:" + (stem ?? string.Empty));
            var data = new byte[namespaceBytes.Length + nameBytes.Length];
            Buffer.BlockCopy(namespaceBytes, 0, data, 0, namespaceBytes.Length);
            Buffer.BlockCopy(nameBytes, 0, data, namespaceBytes.Length, nameBytes.Length);

            byte[] hash;
            using (var sha1 = SHA1.Create())
            {
                hash = sha1.ComputeHash(data);
            }

            var uuidBytes = new byte[16];
            Buffer.BlockCopy(hash, 0, uuidBytes, 0, 16);
            // 版本 5 (SHA-1) 与 RFC 4122 变体位
            uuidBytes[6] = (byte)((uuidBytes[6] & 0x0F) | 0x50);
            uuidBytes[8] = (byte)((uuidBytes[8] & 0x3F) | 0x80);

            // 转换为 .NET Guid（小端前 3 段）
            SwapBytes(uuidBytes, 0, 3);
            SwapBytes(uuidBytes, 1, 2);
            SwapBytes(uuidBytes, 4, 5);
            SwapBytes(uuidBytes, 6, 7);

            return new Guid(uuidBytes).ToString("D").ToUpperInvariant();
        }

        private static void SwapBytes(byte[] bytes, int a, int b)
        {
            var tmp = bytes[a];
            bytes[a] = bytes[b];
            bytes[b] = tmp;
        }

        private static string NormalizeDefaultValue(string raw)
        {
            var text = (raw ?? string.Empty).Trim();
            if (text.Length >= 2 && (text[0] == 'u' || text[0] == 'U') && (text[1] == '"' || text[1] == '\''))
            {
                text = text.Substring(1).Trim();
            }
            if (text.Length >= 2 && ((text[0] == '"' && text[text.Length - 1] == '"') ||
                                     (text[0] == '\'' && text[text.Length - 1] == '\'')))
            {
                text = text.Substring(1, text.Length - 2).Trim();
            }
            if (string.IsNullOrEmpty(text))
            {
                return "0";
            }
            double num;
            if (double.TryParse(text, NumberStyles.Float, CultureInfo.InvariantCulture, out num))
            {
                return num.ToString("G", CultureInfo.InvariantCulture);
            }
            return text;
        }

        private static bool IsPositiveNumberText(string text)
        {
            double num;
            return double.TryParse(text, NumberStyles.Float, CultureInfo.InvariantCulture, out num) && num > 0.0;
        }

        private static bool IsBoreParamName(string name, params string[] prefixes)
        {
            var up = (name ?? string.Empty).ToUpperInvariant();
            var matchedPrefix = false;
            foreach (var prefix in prefixes)
            {
                if (up.StartsWith(prefix, StringComparison.Ordinal))
                {
                    matchedPrefix = true;
                    break;
                }
            }
            if (!matchedPrefix)
                return false;

            foreach (var tok in NozzleNonBoreTokens)
            {
                if (up.Contains(tok))
                    return false;
            }
            return true;
        }

        /// <summary>
        /// 安全选择管嘴口径参数，绝不引用主筒体直径或数量/长度参数，避免创建设备时主尺寸被覆盖变形。
        /// </summary>
        private static Tuple<string, string> PickNozzleSizeParam(IReadOnlyList<ScriptParameter> parameters)
        {
            if (parameters == null) return null;

            foreach (var p in parameters)
            {
                var def = NormalizeDefaultValue(p.DefaultText);
                if (IsPositiveNumberText(def) && IsBoreParamName(p.Name, "NOZ_", "NOZZLE"))
                    return Tuple.Create(p.Name, def);
            }
            foreach (var p in parameters)
            {
                var def = NormalizeDefaultValue(p.DefaultText);
                if (IsPositiveNumberText(def) && IsBoreParamName(p.Name, "DN"))
                    return Tuple.Create(p.Name, def);
            }
            foreach (var p in parameters)
            {
                var up = (p.Name ?? string.Empty).ToUpperInvariant();
                var def = NormalizeDefaultValue(p.DefaultText);
                if (!IsPositiveNumberText(def))
                    continue;
                if (up.StartsWith("N_", StringComparison.Ordinal) && IsBoreParamName(p.Name, "N_"))
                {
                    var tail = up.Substring(2);
                    foreach (var tok in NozzleBorePortTokens)
                    {
                        if (tail.Contains(tok))
                            return Tuple.Create(p.Name, def);
                    }
                }
            }
            return null;
        }

        private static string FormatParameterInfoXml(ScriptParameter p, string indent)
        {
            string peqxType;
            if (p == null || string.IsNullOrWhiteSpace(p.TypeName) || !PeqxParamTypes.TryGetValue(p.TypeName.Trim(), out peqxType))
            {
                return null;
            }
            var defaultVal = NormalizeDefaultValue(p.DefaultText);
            var attrs = $"Name=\"{SecurityElement.Escape(p.Name)}\" DefaultValue=\"{SecurityElement.Escape(defaultVal)}\" Type=\"{peqxType}\"";
            var tip = (p.Tooltip ?? string.Empty).Trim();
            if (!string.IsNullOrEmpty(tip))
            {
                return $"{indent}<ParameterInfo {attrs}>\n{indent}  <Tooltip>{SecurityElement.Escape(tip)}</Tooltip>\n{indent}</ParameterInfo>";
            }
            return $"{indent}<ParameterInfo {attrs} />";
        }

        private static string BuildNozzlesXml(int ports, IReadOnlyList<ScriptParameter> mainParams, string indent)
        {
            var count = Math.Max(1, ports);
            var nozzleParam = PickNozzleSizeParam(mainParams);
            var sb = new StringBuilder();
            var sub = indent + "  ";
            sb.Append(indent).Append("<Nozzles>\n");
            for (var idx = 1; idx <= count; idx++)
            {
                sb.Append(sub).AppendFormat(CultureInfo.InvariantCulture, "<NozzleInfo Name=\"Nozzle {0}\" PortName=\"S{0}\" PortIndex=\"{0}\">\n", idx);
                sb.Append(sub).AppendFormat(CultureInfo.InvariantCulture, "  <DisplayName>Nozzle {0}</DisplayName>\n", idx);
                sb.Append(sub).Append("  <Tooltip />\n");
                sb.Append(sub).Append("  <NozzleTypes>\n");
                sb.Append(sub).Append("    <NozzleType PartType=\"Nozzle\" PartSubType=\"StraightNozzle\" EndType=\"FL\" />\n");
                sb.Append(sub).Append("  </NozzleTypes>\n");
                sb.Append(sub).Append("  <Parameters>\n");
                if (nozzleParam != null)
                {
                    sb.Append(sub).AppendFormat(
                        CultureInfo.InvariantCulture,
                        "    <ParameterInfo Name=\".{0}\" DefaultValue=\"{1}\" Type=\"d\" Source=\"\" />\n",
                        SecurityElement.Escape(nozzleParam.Item1),
                        SecurityElement.Escape(nozzleParam.Item2));
                }
                else
                {
                    sb.Append(sub).AppendFormat(
                        CultureInfo.InvariantCulture,
                        "    <ParameterInfo Name=\".NOZ_D\" DefaultValue=\"{0}\" Type=\"d\" Source=\"\" />\n",
                        DefaultNozzleSizeMm);
                }
                sb.Append(sub).Append("  </Parameters>\n");
                sb.Append(sub).Append("  <PortProperties>\n");
                sb.Append(sub).AppendFormat(
                    CultureInfo.InvariantCulture,
                    "    <PropertyInfo Name=\".SizeRecordId\" DefaultValue=\"{0}\" />\n",
                    DefaultNozzleSizeId);
                sb.Append(sub).Append("  </PortProperties>\n");
                sb.Append(sub).Append("</NozzleInfo>\n");
            }
            sb.Append(indent).Append("</Nozzles>");
            return sb.ToString();
        }

        private static string BuildEquipmentXml(
            string stem,
            string displayName,
            string lengthUnit,
            string partType,
            string partSubType,
            string subType,
            int ports,
            IReadOnlyList<ScriptParameter> parameters)
        {
            var guid = ComputeDeterministicEquipmentGuid(stem);
            var mainParams = new List<ScriptParameter>();
            var extraGroups = new Dictionary<string, List<ScriptParameter>>(StringComparer.Ordinal);
            var extraGroupOrder = new List<string>();

            if (parameters != null)
            {
                foreach (var p in parameters)
                {
                    var grp = string.IsNullOrWhiteSpace(p.ParamGroup) ? "MainDimensions" : p.ParamGroup.Trim();
                    if (string.Equals(grp, "MainDimensions", StringComparison.Ordinal))
                    {
                        mainParams.Add(p);
                    }
                    else
                    {
                        List<ScriptParameter> list;
                        if (!extraGroups.TryGetValue(grp, out list))
                        {
                            list = new List<ScriptParameter>();
                            extraGroups[grp] = list;
                            extraGroupOrder.Add(grp);
                        }
                        list.Add(p);
                    }
                }
            }

            var sb = new StringBuilder();
            sb.Append("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n");
            sb.Append("<EquipmentType\n");
            sb.Append("\txmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\"\n");
            sb.Append("\txmlns:xsd=\"http://www.w3.org/2001/XMLSchema\"\n");
            sb.AppendFormat(CultureInfo.InvariantCulture, "\tLengthUnit=\"{0}\"\n", SecurityElement.Escape(lengthUnit));
            sb.AppendFormat(CultureInfo.InvariantCulture, "\tName=\"{0}\"\n", SecurityElement.Escape(stem));
            sb.Append("\tType=\"C\"\n");
            sb.AppendFormat(CultureInfo.InvariantCulture, "\tSubType=\"{0}\"\n", SecurityElement.Escape(subType));
            sb.AppendFormat(CultureInfo.InvariantCulture, "\tPartType=\"{0}\"\n", SecurityElement.Escape(partType));
            sb.AppendFormat(CultureInfo.InvariantCulture, "\tPartSubType=\"{0}\"\n", SecurityElement.Escape(partSubType));
            sb.AppendFormat(CultureInfo.InvariantCulture, "\tGUID=\"{{{0}}}\">\n", guid);
            sb.AppendFormat(CultureInfo.InvariantCulture, "  <DisplayName>{0}</DisplayName>\n", SecurityElement.Escape(displayName));

            sb.Append("  <Parameters>\n");
            foreach (var p in mainParams)
            {
                var node = FormatParameterInfoXml(p, "    ");
                if (!string.IsNullOrEmpty(node))
                {
                    sb.Append(node).Append('\n');
                }
            }
            sb.Append("  </Parameters>\n");

            if (extraGroupOrder.Count > 0)
            {
                sb.Append("  <Categories>\n");
                foreach (var gname in extraGroupOrder)
                {
                    var gParams = extraGroups[gname];
                    var rendered = new List<string>();
                    foreach (var p in gParams)
                    {
                        var node = FormatParameterInfoXml(p, "        ");
                        if (!string.IsNullOrEmpty(node))
                            rendered.Add(node);
                    }
                    if (rendered.Count == 0) continue;

                    sb.AppendFormat(CultureInfo.InvariantCulture, "    <CategoryInfo Name=\"{0}\">\n", SecurityElement.Escape(gname));
                    sb.AppendFormat(CultureInfo.InvariantCulture, "      <DisplayName>{0}</DisplayName>\n", SecurityElement.Escape(gname));
                    sb.Append("      <Tooltip />\n");
                    sb.Append("      <Parameters>\n");
                    foreach (var node in rendered)
                    {
                        sb.Append(node).Append('\n');
                    }
                    sb.Append("      </Parameters>\n");
                    sb.Append("    </CategoryInfo>\n");
                }
                sb.Append("  </Categories>\n");
            }

            sb.Append(BuildNozzlesXml(ports, mainParams, "  ")).Append('\n');
            sb.Append("</EquipmentType>\n");
            return sb.ToString();
        }

        private static string BuildRelsXml(string stem, string previewRelative)
        {
            var sb = new StringBuilder();
            sb.Append("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n");
            sb.AppendFormat(CultureInfo.InvariantCulture, "<Relationships xmlns=\"{0}\">\n", RelNamespace);
            sb.Append("\t<Relationship Type=\"Plant/Equipment/EquipmentType\" Target=\"/content/EquipmentType.xml\" Id=\"PlantEquipmentType\" />\n");
            if (!string.IsNullOrEmpty(previewRelative))
            {
                sb.AppendFormat(
                    CultureInfo.InvariantCulture,
                    "\t<Relationship Type=\"Plant/Equipment/Preview\" Target=\"/{0}\" Id=\"{1}\" />\n",
                    previewRelative,
                    SecurityElement.Escape(stem));
            }
            sb.Append("</Relationships>\n");
            return sb.ToString();
        }

        private static void WriteEquipmentPeqx(
            string peqxPath,
            string stem,
            string displayName,
            string lengthUnit,
            string partType,
            string partSubType,
            string subType,
            int ports,
            IReadOnlyList<ScriptParameter> parameters,
            string previewPngPath)
        {
            var eqXml = BuildEquipmentXml(stem, displayName, lengthUnit, partType, partSubType, subType, ports, parameters);
            var previewRelative = (!string.IsNullOrEmpty(previewPngPath) && File.Exists(previewPngPath))
                ? "preview/" + stem.ToLowerInvariant() + ".png"
                : string.Empty;
            var relsXml = BuildRelsXml(stem, previewRelative);

            if (File.Exists(peqxPath))
            {
                File.Delete(peqxPath);
            }

            using (var fs = new FileStream(peqxPath, FileMode.Create, FileAccess.Write))
            using (var za = new ZipArchive(fs, ZipArchiveMode.Create))
            {
                WriteZipEntry(za, "[Content_Types].xml", Utf8NoBom.GetBytes(ContentTypesXml));
                WriteZipEntry(za, "content/EquipmentType.xml", Utf8NoBom.GetBytes(eqXml));
                WriteZipEntry(za, "_rels/.rels", Utf8NoBom.GetBytes(relsXml));
                if (!string.IsNullOrEmpty(previewRelative))
                {
                    WriteZipEntry(za, previewRelative, File.ReadAllBytes(previewPngPath));
                }
            }
        }

        private static void WriteZipEntry(ZipArchive za, string entryName, byte[] data)
        {
            var entry = za.CreateEntry(entryName, CompressionLevel.Optimal);
            using (var s = entry.Open())
            {
                s.Write(data, 0, data.Length);
            }
        }
    }
}
