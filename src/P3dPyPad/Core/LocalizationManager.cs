using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows;

namespace P3dPyPad
{
    public enum LanguageOption
    {
        Auto = 0,
        Chinese = 1,
        English = 2
    }

    /// <summary>
    /// AutoCAD Plant 3D C# 插件中/英文双语国际化 (i18n) 管理器。
    /// 支持：
    /// 1. 默认自动匹配操作系统语言；
    /// 2. 用户在任意窗口手动切换并持久化保存至 %APPDATA%\P3dPyPad\settings.json；
    /// 3. 通过 WPF Application.Current.Resources 资源字典与事件驱动全局窗口与 Ribbon 实时热切换。
    /// </summary>
    public static class LocalizationManager
    {
        private static readonly string SettingsFile = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            "P3dPyPad",
            "settings.json");

        private static LanguageOption _currentOption = LanguageOption.Auto;
        private static bool _effectiveIsChinese = true;

        public static event Action LanguageChanged;

        static LocalizationManager()
        {
            _currentOption = LoadConfiguredOption();
            _effectiveIsChinese = ResolveIsChinese(_currentOption);
            UpdateResourceDictionary();
        }

        public static LanguageOption CurrentOption => _currentOption;
        public static bool IsChinese => _effectiveIsChinese;
        public static string CurrentCultureCode => _effectiveIsChinese ? "zh-CN" : "en-US";

        public static LanguageOption DetectSystemOption()
        {
            try
            {
                var culture = CultureInfo.CurrentUICulture;
                if (culture.Name.StartsWith("zh", StringComparison.OrdinalIgnoreCase))
                {
                    return LanguageOption.Chinese;
                }
            }
            catch
            {
            }
            return LanguageOption.English;
        }

        private static bool ResolveIsChinese(LanguageOption option)
        {
            if (option == LanguageOption.Auto)
            {
                return DetectSystemOption() == LanguageOption.Chinese;
            }
            return option == LanguageOption.Chinese;
        }

        private static LanguageOption LoadConfiguredOption()
        {
            try
            {
                if (File.Exists(SettingsFile))
                {
                    var text = File.ReadAllText(SettingsFile, Encoding.UTF8);
                    if (text.Contains("\"language\":\"zh\"")) return LanguageOption.Chinese;
                    if (text.Contains("\"language\":\"en\"")) return LanguageOption.English;
                    if (text.Contains("\"language\":\"auto\"")) return LanguageOption.Auto;
                }
            }
            catch
            {
            }
            return LanguageOption.Auto;
        }

        private static void SaveConfiguredOption(LanguageOption option)
        {
            try
            {
                var dir = Path.GetDirectoryName(SettingsFile);
                if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);

                string langKey = option == LanguageOption.Chinese ? "zh" : (option == LanguageOption.English ? "en" : "auto");
                var json = "{\n  \"language\": \"" + langKey + "\"\n}";
                File.WriteAllText(SettingsFile, json, new UTF8Encoding(false));
            }
            catch
            {
            }
        }

        public static void SetLanguage(LanguageOption option)
        {
            _currentOption = option;
            _effectiveIsChinese = ResolveIsChinese(option);
            SaveConfiguredOption(option);
            UpdateResourceDictionary();

            try
            {
                LanguageChanged?.Invoke();
            }
            catch
            {
            }
        }

        public static string T(string key, string fallbackZh = null, string fallbackEn = null)
        {
            string val;
            var dict = _effectiveIsChinese ? StringsZh : StringsEn;
            if (dict.TryGetValue(key, out val))
            {
                return val;
            }
            return _effectiveIsChinese ? (fallbackZh ?? key) : (fallbackEn ?? fallbackZh ?? key);
        }

        private static readonly ResourceDictionary _stringResourceDict = new ResourceDictionary();

        public static ResourceDictionary ResourceDictionary => _stringResourceDict;

        public static void EnsureInitialized(FrameworkElement element = null)
        {
            try
            {
                if (Application.Current == null)
                {
                    try
                    {
                        var app = new Application
                        {
                            ShutdownMode = ShutdownMode.OnExplicitShutdown
                        };
                    }
                    catch { }
                }

                // 在非 WPF 原生宿主 (AutoCAD) 中，防止由于关闭窗口触发 WPF 默认的 OnLastWindowClose 导致 Application 进入关闭状态
                var currentApp = Application.Current;
                if (currentApp != null)
                {
                    try
                    {
                        if (currentApp.ShutdownMode != ShutdownMode.OnExplicitShutdown)
                        {
                            currentApp.ShutdownMode = ShutdownMode.OnExplicitShutdown;
                        }

                        // 若已误触发 IsShuttingDown，反射复位标志位，彻底杜绝 LoadComponent 抛出“应用程序对象正在关闭”
                        var fieldShuttingDown = typeof(Application).GetField("_isShuttingDown", BindingFlags.Instance | BindingFlags.NonPublic);
                        if (fieldShuttingDown != null && (bool)fieldShuttingDown.GetValue(currentApp))
                        {
                            fieldShuttingDown.SetValue(currentApp, false);
                        }

                        var fieldAppIsClosing = typeof(Application).GetField("_appIsClosing", BindingFlags.Instance | BindingFlags.NonPublic);
                        if (fieldAppIsClosing != null && (bool)fieldAppIsClosing.GetValue(currentApp))
                        {
                            fieldAppIsClosing.SetValue(currentApp, false);
                        }
                    }
                    catch { }
                }

                UpdateResourceDictionary();

                if (Application.Current != null && !Application.Current.Resources.MergedDictionaries.Contains(_stringResourceDict))
                {
                    Application.Current.Resources.MergedDictionaries.Add(_stringResourceDict);
                }

                if (element != null)
                {
                    if (!element.Resources.MergedDictionaries.Contains(_stringResourceDict))
                    {
                        element.Resources.MergedDictionaries.Add(_stringResourceDict);
                    }
                }
            }
            catch
            {
            }
        }

        private static void UpdateResourceDictionary()
        {
            try
            {
                var dict = _effectiveIsChinese ? StringsZh : StringsEn;
                foreach (var kv in dict)
                {
                    _stringResourceDict["Loc." + kv.Key] = kv.Value;
                }
            }
            catch
            {
            }
        }

        #region 双语字典清单

        private static readonly Dictionary<string, string> StringsZh = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            // 通用
            { "Ready", "就绪" },
            { "Browse", "浏览" },
            { "Close", "关闭" },

            // ScriptPadWindow
            { "PadWindowTitle", "Plant 3D 参数化构件单件测试器 (PYPAD)" },
            { "NewScript", "新建" },
            { "NewScriptTip", "新建空白脚本，可直接粘贴代码测试 (Ctrl+N)" },
            { "ConfirmClearDraft", "当前编辑器有未保存内容，确定要新建空白脚本吗？" },
            { "BlankScriptReady", "已新建空白脚本" },
            { "SelectScript", "选择脚本..." },
            { "NoScriptSelected", "未选择脚本" },
            { "PresetTable", "规格表..." },
            { "NoPresetTable", "无预设表" },
            { "SaveScript", "保存 (Ctrl+S)" },
            { "RunModelF5", "生成 3D 模型 (F5)" },
            { "PresetLabel", "规格" },
            { "ResetDefaults", "还原默认" },
            { "ParamNameColumn", "参数名" },
            { "ValueColumn", "取值" },
            { "ExecutionLogTitle", "执行与调试日志" },

            // BatchTestWindow
            { "BatchWindowTitle", "Plant 3D 构件批量测试器 (PYBATCH)" },
            { "ScriptDirLabel", "脚本目录:" },
            { "OutputDirLabel", "出图目录:" },
            { "StartBatchBtn", "开始批量测试" },
            { "StopBatchBtn", "停止" },
            { "FilterLabel", "结果筛选:" },
            { "FilterAll", "全部结果" },
            { "FilterSuccess", "仅看成功" },
            { "FilterFailed", "仅看失败" },
            { "OpenOutputDirBtn", "打开出图目录" },

            // Ribbon (脚本测试 / 批量测试 / 语言切换 / 关于)
            { "RibbonTabTitle", "参数化构件" },
            { "RibbonPanelTest", "构件测试" },
            { "RibbonBtnPad", "单件测试" },
            { "RibbonBtnPadTip", "打开参数化构件单件测试器，实时热更新生成 3D 模型 (命令: PYPAD)" },
            { "RibbonBtnBatch", "批量测试" },
            { "RibbonBtnBatchTip", "批量运行目录下所有构件脚本，生成测试截图与测试报告 (命令: PYBATCH)" },
            { "RibbonPanelEquipment", "设备" },
            { "RibbonBtnEqCreate", "创建设备" },
            { "RibbonBtnEqCreateTip", "打开优化版 Plant 3D 设备浏览器，支持搜索、高清缩放预览与参数配置创建原生设备 (命令: PYEQCREATE)" },
            { "RibbonBtnEqEdit", "编辑设备" },
            { "RibbonBtnEqEditTip", "拾取图面上的 Plant 3D 设备，直观修改尺寸参数、位号与工程特性并实时更新 (命令: PYEQEDIT)" },
            { "RibbonPanelDeploy", "部署维护" },
            { "RibbonBtnDeploy", "一键部署" },
            { "RibbonBtnDeployTip", "自动拷贝 scripts 至当前 Plant 3D CustomScripts、执行 PLANTREGISTERCUSTOMSCRIPTS、注册设备 .peqx 并拷贝等级库至当前项目 (命令: PYDEPLOY)" },
            { "RibbonBtnRollback", "还原部署" },
            { "RibbonBtnRollbackTip", "按部署快照无损撤回一键部署，恢复原文件并清理本插件释放的脚本/设备/元件库 (命令: PYROLLBACK)" },
            { "RibbonBtnCheck", "体检修复" },
            { "RibbonBtnCheckTip", "检查自定义脚本注册表遗留问题（ScriptGroup 重复/悬空、variants.xml 缺 id、缺 xml/缩略图、陈旧 .pyc）并可一键清理重建 (命令: PYCHECK)" },
            { "RibbonBtnCleanCache", "清理缓存" },
            { "RibbonBtnCleanCacheTip", "保守清理 Plant 3D 可再生外部数据缓存 (ExternalDataCache) 与过期 .pyc，绝不触碰等级库、元件库、图纸与自定义脚本 (命令: PYCLEANCACHE)" },
            { "RibbonBtnPackLog", "打包日志" },
            { "RibbonBtnPackLogTip", "选择保存目录，一键打包部署/桥架/注册表/Spec Editor 诊断日志与库文件元数据为 ZIP（不含图纸与密码），便于回传排查问题 (命令: PYPACKLOG)" },
            { "RibbonPanelTrayConv", "桥架" },
            { "RibbonBtnTrayConv", "管转桥架" },
            { "RibbonBtnTrayConvTip", "把选中圆管转换为 Sleeve(Custom) 桥架直段并重连两端端口 (PYTRAYCONV)；弯通翻转用 PYTRAYFLIP" },
            { "RibbonBtnTrayFlip", "翻转桥架" },
            { "RibbonBtnTrayFlipTip", "将选中的对称桥架弯通绕两端口角平分轴原地翻转 180° 并重连两端端口 (命令: PYTRAYFLIP)" },
            { "RibbonPanelSettings", "帮助" },
            { "RibbonBtnLangTip", "中英文双语界面即时切换 (中 / EN)" },
            { "RibbonBtnManual", "用户手册" },
            { "RibbonBtnManualTip", "在默认浏览器中打开离线用户手册，查看使用步骤、命令速查与常见问题解决 (命令: PYMANUAL)" },
            { "RibbonBtnAbout", "关于" },
            { "RibbonBtnAboutTip", "查看 P3dPyPad 插件版本与功能说明 (命令: PYABOUT)" },
            { "AboutTitle", "关于 P3dPyPad" },
            { "AboutDesc", "AutoCAD Plant 3D 参数化构件开发与批量测试工具箱" },
            { "AboutVersion", "版本: v1.8.0 (2026.12)" },
            { "AboutLinksHeader", "项目与支持" },
            { "AboutDevLabel", "开发者：" },
            { "AboutRepoLabel", "仓库地址：" },
            { "AboutEmailLabel", "联系邮箱：" },
            { "AboutSponsorLabel", "赞助地址：" },
            { "AboutSponsorText", "爱发电 (Afdian)" },
            { "AboutLicenseLabel", "开源协议：" },
        };

        private static readonly Dictionary<string, string> StringsEn = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            // General
            { "Ready", "Ready" },
            { "Browse", "Browse" },
            { "Close", "Close" },

            // ScriptPadWindow
            { "PadWindowTitle", "Plant 3D Parametric Script Single Test Bench (PYPAD)" },
            { "NewScript", "New" },
            { "NewScriptTip", "Start a blank script and paste code to test (Ctrl+N)" },
            { "ConfirmClearDraft", "The editor has unsaved content. Start a blank script anyway?" },
            { "BlankScriptReady", "Blank script ready" },
            { "SelectScript", "Select Script..." },
            { "NoScriptSelected", "No Script Selected" },
            { "PresetTable", "Presets..." },
            { "NoPresetTable", "No Preset Table" },
            { "SaveScript", "Save (Ctrl+S)" },
            { "RunModelF5", "Run & Build 3D (F5)" },
            { "PresetLabel", "Preset" },
            { "ResetDefaults", "Reset Defaults" },
            { "ParamNameColumn", "Parameter" },
            { "ValueColumn", "Value" },
            { "ExecutionLogTitle", "Execution & Debug Logs" },

            // BatchTestWindow
            { "BatchWindowTitle", "Plant 3D Batch Test Bench (PYBATCH)" },
            { "ScriptDirLabel", "Script Dir:" },
            { "OutputDirLabel", "Output Dir:" },
            { "StartBatchBtn", "Start Batch Test" },
            { "StopBatchBtn", "Stop" },
            { "FilterLabel", "Filter:" },
            { "FilterAll", "All Results" },
            { "FilterSuccess", "Success Only" },
            { "FilterFailed", "Failed Only" },
            { "OpenOutputDirBtn", "Open Output Folder" },

            // Ribbon (Script Test / Batch Test / Language / About)
            { "RibbonTabTitle", "Parametric Components" },
            { "RibbonPanelTest", "Testing" },
            { "RibbonBtnPad", "Single Test" },
            { "RibbonBtnPadTip", "Open parametric single component test bench to generate 3D models (Command: PYPAD)" },
            { "RibbonBtnBatch", "Batch Test" },
            { "RibbonBtnBatchTip", "Batch run scripts in folder, auto-generate screenshots and test report (Command: PYBATCH)" },
            { "RibbonPanelEquipment", "Equipment" },
            { "RibbonBtnEqCreate", "Create Equipment" },
            { "RibbonBtnEqCreateTip", "Open modern Plant 3D equipment browser with search, zoomable preview and parameter editor (Command: PYEQCREATE)" },
            { "RibbonBtnEqEdit", "Edit Equipment" },
            { "RibbonBtnEqEditTip", "Pick a Plant 3D equipment in drawing to edit dimensions, tag and properties with live update (Command: PYEQEDIT)" },
            { "RibbonPanelDeploy", "Deploy & Maintain" },
            { "RibbonBtnDeploy", "One-Click Deploy" },
            { "RibbonBtnDeployTip", "Copy scripts to CustomScripts, run PLANTREGISTERCUSTOMSCRIPTS, register equipment .peqx and copy specs into current project (Command: PYDEPLOY)" },
            { "RibbonBtnRollback", "Rollback" },
            { "RibbonBtnRollbackTip", "Restore pre-deploy state from snapshot by recovering backed-up originals and removing files deployed by P3dPyPad (Command: PYROLLBACK)" },
            { "RibbonBtnCheck", "Check" },
            { "RibbonBtnCheckTip", "Diagnose legacy custom-script registry problems (duplicate/dangling ScriptGroup entries, variants.xml missing ids, missing xml/thumbnails, stale .pyc) and rebuild them (Command: PYCHECK)" },
            { "RibbonBtnCleanCache", "Clean Cache" },
            { "RibbonBtnCleanCacheTip", "Conservatively clear regenerable Plant 3D ExternalDataCache files and stale .pyc only; never touches specs, catalogs, drawings, or user scripts (Command: PYCLEANCACHE)" },
            { "RibbonBtnPackLog", "Pack Logs" },
            { "RibbonBtnPackLogTip", "Pick a folder to export a diagnostic ZIP of deploy/cable-tray/registry/Spec Editor logs and library metadata (no drawings or credentials) for troubleshooting (Command: PYPACKLOG)" },
            { "RibbonPanelTrayConv", "Cable Tray" },
            { "RibbonBtnTrayConv", "Pipe to Tray" },
            { "RibbonBtnTrayConvTip", "Convert selected pipes into Sleeve(Custom) cable tray straights and reconnect both ports (PYTRAYCONV); use PYTRAYFLIP to flip elbows." },
            { "RibbonBtnTrayFlip", "Flip Tray" },
            { "RibbonBtnTrayFlipTip", "Flip selected symmetric cable tray elbows 180° in place around the port bisector axis and reconnect both ports (Command: PYTRAYFLIP)" },
            { "RibbonPanelSettings", "Help" },
            { "RibbonBtnLangTip", "Switch UI language between Chinese and English (中 / EN)" },
            { "RibbonBtnManual", "Manual" },
            { "RibbonBtnManualTip", "Open the offline user manual in your default browser for usage guides and FAQ (Command: PYMANUAL)" },
            { "RibbonBtnAbout", "About" },
            { "RibbonBtnAboutTip", "View P3dPyPad plugin version and features (Command: PYABOUT)" },
            { "AboutTitle", "About P3dPyPad" },
            { "AboutDesc", "AutoCAD Plant 3D Parametric Component Dev & Batch Test Suite" },
            { "AboutVersion", "Version: v1.8.0 (2026.12)" },
            { "AboutLinksHeader", "Links & Support" },
            { "AboutDevLabel", "Developer: " },
            { "AboutRepoLabel", "Repository: " },
            { "AboutEmailLabel", "Email: " },
            { "AboutSponsorLabel", "Sponsor: " },
            { "AboutSponsorText", "Afdian (爱发电)" },
            { "AboutLicenseLabel", "License: " },
        };

        #endregion
    }
}
