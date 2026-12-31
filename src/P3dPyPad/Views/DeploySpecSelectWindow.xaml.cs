using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Linq;
using System.Windows;
using System.Windows.Controls;

namespace P3dPyPad
{
    /// <summary>
    /// 一键部署 (PYDEPLOY) 前置等级库选择窗口：
    /// 展示全部内置等级库的介绍、族数/规格数、端口端型、关联元件库与当前项目部署状态，
    /// 允许工程师按需勾选本次要部署与挂载的等级库。
    /// </summary>
    public partial class DeploySpecSelectWindow : Window
    {
        private readonly List<OneClickDeployService.DeploySpecOption> _allOptions;
        private readonly ObservableCollection<OneClickDeployService.DeploySpecOption> _visibleOptions;
        private readonly bool _zh;
        private bool _isLoading;
        private bool _prevSyncScripts = true;
        private bool _prevAppendNative = true;
        private bool _prevArchiveObsolete = false;

        public HashSet<string> SelectedSpecStems { get; private set; }
        public bool ScriptsAndPreviewsOnly { get { return ChkScriptsOnly.IsChecked == true; } }
        public bool SyncScriptsAndEquipment { get { return ChkSyncScripts.IsChecked == true; } }
        public bool AppendToNativeLibraries { get { return !ScriptsAndPreviewsOnly && ChkAppendNative.IsChecked == true; } }
        public bool ArchiveObsoleteLibraries { get { return !ScriptsAndPreviewsOnly && ChkArchiveObsolete.IsChecked == true; } }

        internal DeploySpecSelectWindow(OneClickDeployService.DeployScanContext scanCtx)
        {
            InitializeComponent();
#if APPSTORE_BUILD
            // 商店版默认不勾选追加至原厂库，避免误改 Autodesk 内置库；用户仍可主动勾选。
            ChkAppendNative.IsChecked = false;
            _prevAppendNative = false;
#endif
            _zh = LocalizationManager.IsChinese;
            _allOptions = new List<OneClickDeployService.DeploySpecOption>();
            _visibleOptions = new ObservableCollection<OneClickDeployService.DeploySpecOption>();
            SelectedSpecStems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            ApplyLocalization(scanCtx?.SpecSourceDir, scanCtx?.TargetCpakDir, scanCtx?.ProjectSpecDir);
            SpecGrid.ItemsSource = _visibleOptions;
            SetLoadingState(true);
            try { UserSettings.AlignWindowToAutoCadScreen(this); } catch { }

            // 窗口先即时显示 Loading，SQLite 扫描放到后台线程执行，消除打开瞬间卡顿
            Loaded += delegate { StartAsyncScan(scanCtx); };
        }

        internal DeploySpecSelectWindow(
            List<OneClickDeployService.DeploySpecOption> options,
            string specSourceDir,
            string targetCpakDir,
            string projectSpecDir)
        {
            InitializeComponent();
#if APPSTORE_BUILD
            // 商店版默认不勾选追加至原厂库，避免误改 Autodesk 内置库；用户仍可主动勾选。
            ChkAppendNative.IsChecked = false;
            _prevAppendNative = false;
#endif
            _zh = LocalizationManager.IsChinese;
            _allOptions = options ?? new List<OneClickDeployService.DeploySpecOption>();
            _visibleOptions = new ObservableCollection<OneClickDeployService.DeploySpecOption>();
            SelectedSpecStems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            ApplyLocalization(specSourceDir, targetCpakDir, projectSpecDir);
            InitCategoryFilter();
            SpecGrid.ItemsSource = _visibleOptions;
            ApplyFilter();

            if (_visibleOptions.Count > 0)
            {
                SpecGrid.SelectedIndex = 0;
            }
            UpdateSummary();
            try { UserSettings.AlignWindowToAutoCadScreen(this); } catch { }
        }

        private void SetLoadingState(bool loading)
        {
            _isLoading = loading;
            LoadingOverlay.Visibility = loading && !ScriptsAndPreviewsOnly ? Visibility.Visible : Visibility.Collapsed;
            var specInteractive = !loading && !ScriptsAndPreviewsOnly;
            BtnDeploy.IsEnabled = ScriptsAndPreviewsOnly || (!loading && (_allOptions.Any(o => o.IsSelected) || SyncScriptsAndEquipment));
            BtnSelectAll.IsEnabled = specInteractive;
            BtnSelectNone.IsEnabled = specInteractive;
            BtnSelectMissing.IsEnabled = specInteractive;
            BtnInvert.IsEnabled = specInteractive;
            CategoryCombo.IsEnabled = specInteractive;
            SearchBox.IsEnabled = specInteractive;
            SpecGrid.IsEnabled = specInteractive;
            if (loading)
            {
                TxtBadgeTotal.Text = _zh ? "扫描中…" : "Scanning…";
                if (!ScriptsAndPreviewsOnly)
                {
                    TxtSummary.Text = _zh ? "正在读取内置等级库信息…" : "Loading built-in specs…";
                }
                TxtLoading.Text = _zh ? "正在扫描内置等级库与项目状态…" : "Scanning built-in specs & project…";
            }
        }

        private void StartAsyncScan(OneClickDeployService.DeployScanContext scanCtx)
        {
            System.Threading.Tasks.Task.Run(() =>
            {
                try
                {
                    return OneClickDeployService.ScanDeploySpecs(scanCtx);
                }
                catch
                {
                    return new List<OneClickDeployService.DeploySpecOption>();
                }
            }).ContinueWith(t =>
            {
                Dispatcher.BeginInvoke(new Action(() =>
                {
                    if (!IsLoaded) return;
                    _allOptions.Clear();
                    if (t.Result != null) _allOptions.AddRange(t.Result);
                    TxtBadgeTotal.Text = _zh
                        ? string.Format("共 {0} 套", _allOptions.Count)
                        : string.Format("{0} specs", _allOptions.Count);
                    InitCategoryFilter();
                    ApplyFilter();
                    if (_visibleOptions.Count > 0)
                    {
                        SpecGrid.SelectedIndex = 0;
                    }
                    SetLoadingState(false);
                    UpdateSummary();
                }));
            });
        }

        private void ApplyLocalization(string specSourceDir, string targetCpakDir, string projectSpecDir)
        {
            Title = _zh
                ? "选择要部署的等级库 - P3dPyPad (PYDEPLOY)"
                : "Select Specs to Deploy - P3dPyPad (PYDEPLOY)";
            TxtTitle.Text = _zh
                ? "一键部署 · 选择等级库与关联元件库"
                : "One-Click Deploy · Select Specs & Catalogs";
            TxtBadgeTotal.Text = _zh
                ? string.Format("共 {0} 套", _allOptions.Count)
                : string.Format("{0} specs", _allOptions.Count);

            var projName = string.IsNullOrEmpty(projectSpecDir)
                ? (_zh ? "未打开项目（仅部署至 CPak Common）" : "No open project (CPak Common only)")
                : System.IO.Path.GetFileName(System.IO.Path.GetDirectoryName(projectSpecDir.TrimEnd('\\', '/')) ?? projectSpecDir);
            TxtPaths.Text = _zh
                ? string.Format("目标项目：{0}（悬停查看完整路径）", projName)
                : string.Format("Project: {0} (hover for paths)", projName);
            TxtPaths.ToolTip = _zh
                ? string.Format("源目录：{0}\nCPak：{1}\n项目等级库：{2}",
                    specSourceDir ?? "-", targetCpakDir ?? "-", string.IsNullOrEmpty(projectSpecDir) ? "-" : projectSpecDir)
                : string.Format("Source: {0}\nCPak: {1}\nProject specs: {2}",
                    specSourceDir ?? "-", targetCpakDir ?? "-", string.IsNullOrEmpty(projectSpecDir) ? "-" : projectSpecDir);

            LblCategory.Text = _zh ? "分类：" : "Category:";
            LblSearch.Text = _zh ? "搜索：" : "Search:";
            BtnSelectAll.Content = _zh ? "全选" : "All";
            BtnSelectNone.Content = _zh ? "全不选" : "None";
            BtnSelectMissing.Content = _zh ? "仅未部署" : "Not deployed";
            BtnInvert.Content = _zh ? "反选" : "Invert";
            ChkScriptsOnly.Content = _zh
                ? "仅更新脚本和预览图（修复错位 · 不改库数据）"
                : "Update scripts & previews only (no catalog/spec changes)";
            ChkScriptsOnly.ToolTip = _zh
                ? "只同步 .py 脚本与四档预览图 (_32/_64/_200/_640.png) 并重新执行 PLANTREGISTERCUSTOMSCRIPTS，不改动任何 .pcat/.acat/.pspc/.pspx、Piping.dcf、.peqx 或原厂库数据。"
                : "Only sync .py scripts and 4-size thumbnails and re-run PLANTREGISTERCUSTOMSCRIPTS; leaves all .pcat/.acat/.pspc/.pspx, Piping.dcf, .peqx, and native catalogs untouched.";
            ChkSyncScripts.Content = _zh
                ? "同步脚本与设备模板 (.py / 缩略图 / .peqx)"
                : "Sync scripts & equipment (.py / thumbnails / .peqx)";
            ChkAppendNative.Content = _zh
                ? "追加支吊架/管嘴至原厂库（自动备份 · 零重复）"
                : "Append supports/nozzles to native catalogs (auto-backup, zero duplicates)";
            ChkAppendNative.ToolTip = _zh
                ? "按模板幂等追加至 SUPPORTS Catalog metric / PipeSupportsSpec / NOZZLE Catalog，自动备份，绝不覆盖原厂其他零件。"
                : "Idempotently append by template to SUPPORTS Catalog metric / PipeSupportsSpec / NOZZLE Catalog with backup.";
            ChkArchiveObsolete.Content = _zh
                ? "归档废弃旧库到备份目录（默认不删）"
                : "Archive obsolete legacy libs to backup folder";
            ChkArchiveObsolete.ToolTip = _zh
                ? "将当前项目 Spec Sheets 与 CPak Common 中已废弃的旧库（P3dPyPadCustom / HGT21629 / PESF / PERK / SHXI 及旧合集元件库）安全移至 %LOCALAPPDATA%\\P3dPyPad\\deploy_backup\\obsolete_libs\\，不永久删除。"
                : "Moves obsolete legacy libs (P3dPyPadCustom / HGT21629 / PESF / PERK / SHXI and legacy combined catalogs) into %LOCALAPPDATA%\\P3dPyPad\\deploy_backup\\obsolete_libs\\ without deleting them.";
            DetailGroupBox.Header = _zh ? "等级库详情" : "Spec Details";
            BtnCancel.Content = _zh ? "取消" : "Cancel";
            BtnDeploy.Content = _zh ? "开始部署" : "Deploy";

            if (!_zh && SpecGrid.Columns.Count >= 9)
            {
                SpecGrid.Columns[0].Header = "Use";
                SpecGrid.Columns[1].Header = "Spec File";
                SpecGrid.Columns[2].Header = "Name";
                SpecGrid.Columns[3].Header = "Category";
                SpecGrid.Columns[4].Header = "Status";
                SpecGrid.Columns[5].Header = "Families/Rows";
                SpecGrid.Columns[6].Header = "EndTypes";
                SpecGrid.Columns[7].Header = "Size";
                SpecGrid.Columns[8].Header = "Catalogs";
            }
        }

        private void InitCategoryFilter()
        {
            CategoryCombo.Items.Clear();
            CategoryCombo.Items.Add(_zh ? "全部分类" : "All categories");
            foreach (var cat in _allOptions
                .Select(o => o.Category)
                .Where(c => !string.IsNullOrEmpty(c))
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .OrderBy(c => c, StringComparer.OrdinalIgnoreCase))
            {
                CategoryCombo.Items.Add(cat);
            }
            CategoryCombo.SelectedIndex = 0;
        }

        private void ApplyFilter()
        {
            var cat = CategoryCombo.SelectedIndex > 0 ? (CategoryCombo.SelectedItem as string) : null;
            var q = (SearchBox.Text ?? string.Empty).Trim();

            _visibleOptions.Clear();
            foreach (var opt in _allOptions)
            {
                if (!string.IsNullOrEmpty(cat) &&
                    !string.Equals(opt.Category, cat, StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }
                if (!string.IsNullOrEmpty(q))
                {
                    var match = ContainsIgnoreCase(opt.Stem, q)
                        || ContainsIgnoreCase(opt.DisplayName, q)
                        || ContainsIgnoreCase(opt.Category, q)
                        || ContainsIgnoreCase(opt.Description, q)
                        || ContainsIgnoreCase(opt.EndTypesText, q)
                        || ContainsIgnoreCase(opt.CatalogsText, q);
                    if (!match) continue;
                }
                _visibleOptions.Add(opt);
            }

            if (SpecGrid.SelectedItem == null && _visibleOptions.Count > 0)
            {
                SpecGrid.SelectedIndex = 0;
            }
        }

        private static bool ContainsIgnoreCase(string source, string query)
        {
            return !string.IsNullOrEmpty(source) &&
                   source.IndexOf(query, StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private void UpdateSummary()
        {
            if (ScriptsAndPreviewsOnly)
            {
                BtnDeploy.IsEnabled = true;
                BtnDeploy.Content = _zh ? "仅更新脚本" : "Update Scripts";
                TxtSummary.Text = _zh
                    ? "仅同步 .py 脚本与四档预览图并重新注册，不改动任何元件库 / 等级库 / 原厂库 / 项目挂载数据。"
                    : "Syncs .py scripts and thumbnails and re-registers only; no catalog/spec/native DB changes.";
                TxtSummary.ToolTip = _zh
                    ? "适合修复脚本错位、更新模型几何与预览图。"
                    : "Ideal for fixing script misalignment and refreshing previews.";
                return;
            }

            BtnDeploy.Content = _zh ? "开始部署" : "Deploy";
            var selected = _allOptions.Where(o => o.IsSelected).ToList();
            var catalogCount = selected
                .SelectMany(o => o.ReferencedCatalogStems ?? new List<string>())
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .Count();

            var canDeploy = !_isLoading && (selected.Count > 0 || SyncScriptsAndEquipment);
            BtnDeploy.IsEnabled = canDeploy;

            if (!canDeploy)
            {
                TxtSummary.Text = _zh
                    ? "请至少勾选 1 套等级库，或勾选同步脚本与设备模板。"
                    : "Select at least 1 spec or keep script/equipment sync enabled.";
                return;
            }

            var totalRows = selected.Sum(o => o.RowCount);
            TxtSummary.Text = _zh
                ? string.Format("已选 {0} / {1} 套 · {2:N0} 行 · {3} 个元件库",
                    selected.Count, _allOptions.Count, totalRows, catalogCount)
                : string.Format("{0} / {1} specs · {2:N0} rows · {3} catalogs",
                    selected.Count, _allOptions.Count, totalRows, catalogCount);
            TxtSummary.ToolTip = _zh
                ? "未勾选的已部署库不会被删除。"
                : "Unchecked deployed specs are kept untouched.";
        }

        private void ShowDetail(OneClickDeployService.DeploySpecOption opt)
        {
            if (opt == null)
            {
                TxtDetailTitle.Text = _zh ? "点击上方任意等级库查看详细介绍" : "Select a spec above to view details";
                TxtDetailMeta.Text = string.Empty;
                TxtDetailDesc.Text = string.Empty;
                TxtDetailCatalogs.Text = string.Empty;
                return;
            }
            TxtDetailTitle.Text = string.IsNullOrEmpty(opt.DisplayName)
                ? opt.Stem
                : opt.Stem + "  —  " + opt.DisplayName;
            TxtDetailMeta.Text = string.Format("{0}  |  {1}  |  {2}  |  {3}",
                opt.Category, opt.StatusText, opt.StatsText, opt.SizeText);
            TxtDetailDesc.Text = opt.Description ?? string.Empty;
            TxtDetailCatalogs.Text = _zh
                ? string.Format("关联元件库：{0}    |    端口端型：{1}    |    配对 .pspx：{2}",
                    opt.CatalogsText,
                    string.IsNullOrEmpty(opt.EndTypesText) ? "-" : opt.EndTypesText,
                    opt.HasPspx ? "完整" : "缺失")
                : string.Format("Catalogs: {0}    |    EndTypes: {1}    |    Paired .pspx: {2}",
                    opt.CatalogsText,
                    string.IsNullOrEmpty(opt.EndTypesText) ? "-" : opt.EndTypesText,
                    opt.HasPspx ? "Yes" : "Missing");
        }

        private void Filter_Changed(object sender, EventArgs e)
        {
            if (!IsLoaded) return;
            ApplyFilter();
        }

        private void SpecGrid_SelectionChanged(object sender, SelectionChangedEventArgs e)
        {
            ShowDetail(SpecGrid.SelectedItem as OneClickDeployService.DeploySpecOption);
        }

        private void RowCheck_Click(object sender, RoutedEventArgs e)
        {
            UpdateSummary();
        }

        private void ScriptsOnly_Changed(object sender, RoutedEventArgs e)
        {
            if (!IsLoaded) return;
            if (ScriptsAndPreviewsOnly)
            {
                // 记住用户先前勾选状态，取消“仅更新脚本”时自动恢复
                _prevSyncScripts = ChkSyncScripts.IsChecked == true;
                _prevAppendNative = ChkAppendNative.IsChecked == true;
                _prevArchiveObsolete = ChkArchiveObsolete.IsChecked == true;
                ChkSyncScripts.IsChecked = true;
                ChkSyncScripts.IsEnabled = false;
                ChkAppendNative.IsChecked = false;
                ChkAppendNative.IsEnabled = false;
                ChkArchiveObsolete.IsChecked = false;
                ChkArchiveObsolete.IsEnabled = false;
            }
            else
            {
                ChkSyncScripts.IsEnabled = true;
                ChkSyncScripts.IsChecked = _prevSyncScripts;
                ChkAppendNative.IsEnabled = true;
                ChkAppendNative.IsChecked = _prevAppendNative;
                ChkArchiveObsolete.IsEnabled = true;
                ChkArchiveObsolete.IsChecked = _prevArchiveObsolete;
            }
            SetLoadingState(_isLoading);
            UpdateSummary();
        }

        private void Option_Changed(object sender, RoutedEventArgs e)
        {
            if (!IsLoaded) return;
            UpdateSummary();
        }

        private void SelectAll_Click(object sender, RoutedEventArgs e)
        {
            foreach (var opt in _visibleOptions) opt.IsSelected = true;
            UpdateSummary();
        }

        private void SelectNone_Click(object sender, RoutedEventArgs e)
        {
            foreach (var opt in _visibleOptions) opt.IsSelected = false;
            UpdateSummary();
        }

        private void SelectMissing_Click(object sender, RoutedEventArgs e)
        {
            foreach (var opt in _visibleOptions) opt.IsSelected = !opt.IsFullyDeployed;
            UpdateSummary();
        }

        private void Invert_Click(object sender, RoutedEventArgs e)
        {
            foreach (var opt in _visibleOptions) opt.IsSelected = !opt.IsSelected;
            UpdateSummary();
        }

        private void Deploy_Click(object sender, RoutedEventArgs e)
        {
            if (ScriptsAndPreviewsOnly)
            {
                var scriptsMsg = _zh
                    ? "本次将仅更新 CustomScripts 目录下的 .py 脚本与四档预览图（_32/_64/_200/_640.png），清理错位副本并重新执行 PLANTREGISTERCUSTOMSCRIPTS。\n\n"
                      + "• 不会修改任何元件库 (.pcat/.acat)、等级库 (.pspc/.pspx)、项目 Piping.dcf、设备模板 (.peqx) 或原厂库数据。\n"
                      + "• 完成后完全重启 AutoCAD Plant 3D 即可生效。\n\n确认继续更新吗？"
                    : "This will only update .py scripts and 4-size thumbnails in CustomScripts, clean up misplaced duplicates, and re-run PLANTREGISTERCUSTOMSCRIPTS.\n\n"
                      + "• No .pcat/.acat, .pspc/.pspx, Piping.dcf, .peqx, or native catalog data will be modified.\n"
                      + "• Restart AutoCAD Plant 3D afterward to refresh.\n\nContinue?";
                var scriptsTitle = _zh ? "仅更新脚本和预览图 - P3dPyPad" : "Update Scripts & Previews Only - P3dPyPad";
                if (MessageBox.Show(this, scriptsMsg, scriptsTitle, MessageBoxButton.OKCancel, MessageBoxImage.Information, MessageBoxResult.OK) != MessageBoxResult.OK)
                {
                    return;
                }
                SelectedSpecStems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                DialogResult = true;
                Close();
                return;
            }

            // 部署前明确提示用户手动备份关键数据，并说明程序自动备份的范围与位置（不堆积到主界面小字中）
            var appendNoteZh = AppendToNativeLibraries
                ? "本次将追加支吊架/管嘴至原厂库（按模板幂等替换，写入前自动全量备份目标 .acat / .pspc）。"
                : "本次不会修改原厂 .acat / .pspc 库。";
            var appendNoteEn = AppendToNativeLibraries
                ? "Supports/nozzles will be appended to native catalogs (idempotent by template; full pre-write backup of target .acat/.pspc)."
                : "Native .acat/.pspc catalogs will not be modified.";
            var archiveNoteZh = ArchiveObsoleteLibraries
                ? "\n• 已勾选【归档废弃旧库】：将已知废弃旧库（P3dPyPadCustom / HGT21629 / PESF / PERK / SHXI 及旧合集元件库）安全移至 deploy_backup\\obsolete_libs\\<时间>\\（不永久删除）。"
                : string.Empty;
            var archiveNoteEn = ArchiveObsoleteLibraries
                ? "\n• [Archive Obsolete Libs] enabled: known legacy libs will be moved to deploy_backup\\obsolete_libs\\<timestamp>\\ (not permanently deleted)."
                : string.Empty;
            var promptMsg = _zh
                ? "⚠ 重要提示（v1.9.4 库全面梳理重构）：\n"
                  + "本版本已对元件库与等级库进行了全面梳理与重构（拆分/合并并调整了部分库名与结构，如 GB/ASME 分压库、SHXI 公英制、PE 承插/电熔、Supports 合并等）。\n"
                  + "虽然程序会自动备份被覆盖的文件，但仍可能影响旧项目引用或自定义修改，请务必提前自行备份关键数据（当前项目的 Piping.dcf、Spec Sheets 以及自定义过的 CPak Common 原厂库）并留意风险。\n\n"
                  + "程序自动保护备份范围（按文件/按库备份，非整目录全量）：\n"
                  + "• 首次修改的共享配置/注册表 → deploy_backup\\originals\\\n"
                  + "• 被覆盖的 P3dPyPad 库文件及挂载前的 Piping.dcf → deploy_backup\\lib_overrides\\<时间>\\\n"
                  + "• 追加写入前的原厂库 → deploy_backup\\native_append\\<时间>\\\n"
                  + "备份目录：%LOCALAPPDATA%\\P3dPyPad\\deploy_backup\\\n\n"
                  + appendNoteZh + archiveNoteZh + "\n\n确认已了解风险并继续部署吗？"
                : "⚠ Important Notice (v1.9.4 Catalog & Spec Restructuring):\n"
                  + "This release thoroughly reorganized and restructured the catalogs and specs (split/merged and renamed several libraries such as GB/ASME, SHXI Metric/Inch, PE SW/EF, and Supports).\n"
                  + "Although automatic backups are created before overwriting files, legacy project references or custom edits may still be affected. Please manually back up critical data (project Piping.dcf, Spec Sheets, and customized CPak Common native catalogs) and proceed with caution.\n\n"
                  + "Automatic protection backups (per-file/per-DB, not full folder clone):\n"
                  + "• First-time modified configs/registries -> deploy_backup\\originals\\\n"
                  + "• Overwritten P3dPyPad DBs & pre-mount Piping.dcf -> deploy_backup\\lib_overrides\\<timestamp>\\\n"
                  + "• Native catalogs before append -> deploy_backup\\native_append\\<timestamp>\\\n"
                  + "Backup root: %LOCALAPPDATA%\\P3dPyPad\\deploy_backup\\\n\n"
                  + appendNoteEn + archiveNoteEn + "\n\nI understand the risks. Continue with deployment?";
            var promptTitle = _zh ? "部署前风险与备份提醒 - P3dPyPad" : "Pre-Deploy Risk & Backup Notice - P3dPyPad";
            if (MessageBox.Show(this, promptMsg, promptTitle, MessageBoxButton.OKCancel, MessageBoxImage.Warning, MessageBoxResult.Cancel) != MessageBoxResult.OK)
            {
                return;
            }

            SelectedSpecStems = new HashSet<string>(
                _allOptions.Where(o => o.IsSelected).Select(o => o.Stem),
                StringComparer.OrdinalIgnoreCase);
            DialogResult = true;
            Close();
        }

        private void Cancel_Click(object sender, RoutedEventArgs e)
        {
            DialogResult = false;
            Close();
        }
    }
}
