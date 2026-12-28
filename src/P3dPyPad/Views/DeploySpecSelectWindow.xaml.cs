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

        public HashSet<string> SelectedSpecStems { get; private set; }
        public bool SyncScriptsAndEquipment { get { return ChkSyncScripts.IsChecked == true; } }
        public bool AppendToNativeLibraries { get { return ChkAppendNative.IsChecked == true; } }

        internal DeploySpecSelectWindow(
            List<OneClickDeployService.DeploySpecOption> options,
            string specSourceDir,
            string targetCpakDir,
            string projectSpecDir)
        {
            InitializeComponent();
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

        private void ApplyLocalization(string specSourceDir, string targetCpakDir, string projectSpecDir)
        {
            Title = _zh
                ? "选择要部署的等级库 - P3dPyPad (PYDEPLOY)"
                : "Select Specs to Deploy - P3dPyPad (PYDEPLOY)";
            TxtTitle.Text = _zh
                ? "一键部署 · 选择等级库与关联元件库"
                : "One-Click Deploy · Select Specs & Catalogs";
            TxtBadgeTotal.Text = _zh
                ? string.Format("共 {0} 套内置等级库", _allOptions.Count)
                : string.Format("{0} built-in specs", _allOptions.Count);

            var projText = string.IsNullOrEmpty(projectSpecDir)
                ? (_zh ? "未检测到打开的项目（仅部署至 CPak Common）" : "No open project (CPak Common only)")
                : projectSpecDir;
            TxtPaths.Text = _zh
                ? string.Format("源目录：{0}    |    CPak：{1}\n当前项目等级库：{2}",
                    specSourceDir ?? "-", targetCpakDir ?? "-", projText)
                : string.Format("Source: {0}    |    CPak: {1}\nActive project specs: {2}",
                    specSourceDir ?? "-", targetCpakDir ?? "-", projText);

            LblCategory.Text = _zh ? "分类：" : "Category:";
            LblSearch.Text = _zh ? "搜索：" : "Search:";
            BtnSelectAll.Content = _zh ? "全选" : "All";
            BtnSelectNone.Content = _zh ? "全不选" : "None";
            BtnSelectMissing.Content = _zh ? "仅未部署" : "Not deployed";
            BtnInvert.Content = _zh ? "反选" : "Invert";
            ChkSyncScripts.Content = _zh
                ? "同时同步全部参数化脚本 (.py)、四档缩略图与设备模板 (.peqx)"
                : "Also sync all parametric scripts (.py), thumbnails & equipment (.peqx)";
            ChkAppendNative.Content = _zh
                ? "同时按模板幂等追加支吊架/管嘴至原厂库（自动备份、零重复、不覆盖原厂零件）"
                : "Also idempotently append supports/nozzles to native catalogs (auto-backup, zero duplicates)";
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
            var selected = _allOptions.Where(o => o.IsSelected).ToList();
            var catalogCount = selected
                .SelectMany(o => o.ReferencedCatalogStems ?? new List<string>())
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .Count();

            var canDeploy = selected.Count > 0 || SyncScriptsAndEquipment;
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
                ? string.Format("已勾选 {0} / {1} 套等级库（共 {2} 条规格，关联 {3} 个元件库） · 未勾选的已部署库不会被删除",
                    selected.Count, _allOptions.Count, totalRows, catalogCount)
                : string.Format("Selected {0} / {1} specs ({2} rows, {3} catalogs) · Unchecked deployed specs are kept untouched",
                    selected.Count, _allOptions.Count, totalRows, catalogCount);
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
