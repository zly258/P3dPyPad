using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace P3dPyPad
{
    /// <summary>
    /// Plant 3D 自定义脚本注册表 体检 / 修复（PYCHECK）。
    ///
    /// Plant 3D 的「创建新元件 → Plant 3D 参数化图形」列表读的是
    /// PLANTREGISTERCUSTOMSCRIPTS 生成的注册表（variants.xml / &lt;stem&gt;.xml /
    /// ScriptGroup.xml / variants.map）。历史版本的手写合并会把 ScriptGroup.xml
    /// 写成同名的重复条目（784 条只对 534 个脚本 → 250 条重复），并留下过期
    /// variants.xml / __pycache__，导致整个自定义脚本树加载失败（连用户自己写的
    /// 脚本也一起消失）。
    ///
    /// 本类做“体检 + 按磁盘脚本修复注册表（可快照还原）”：
    ///   · 检查重复/悬空/缺失的 ScriptGroup.xml 条目、variants.map 条目；
    ///   · 检查 variants.xml 是否缺少可注册脚本的文案 id（&lt;名称&gt;_L）；
    ///   · 检查缺失的 &lt;stem&gt;.xml / 缩略图；
    ///   · 检查过期 __pycache__；
    ///   · Repair() 直接去重、去掉没有对应 .py 的悬空条目、补上 @activate 脚本，
    ///     并写入 variants.xml 的 &lt;名称&gt;_L。不再依赖 PLANTREGISTERCUSTOMSCRIPTS
    ///     （该命令导入失败或文件被占用时不会重写 variants.xml）。
    /// </summary>
    internal static class CustomScriptRegistry
    {
        internal sealed class Issue
        {
            public string Code { get; set; }
            public string Severity { get; set; }   // "error" | "warn"
            public string Message { get; set; }
        }

        internal sealed class Report
        {
            public string Dir { get; set; }
            public bool DirExists { get; set; }
            public int ScriptCount { get; set; }
            /// <summary>带 @activate、应出现在「创建新元件」里的脚本数（不含 DEV_PROXY 等辅助文件）。</summary>
            public int CatalogCount { get; set; }
            public int ScriptGroupEntries { get; set; }
            public int ScriptGroupUnique { get; set; }
            public int ScriptGroupDuplicates { get; set; }
            public int ScriptGroupDangling { get; set; }
            public int ScriptGroupMissing { get; set; }
            public int MapEntries { get; set; }
            public int MapDuplicates { get; set; }
            public int MapDangling { get; set; }
            public int MapMissing { get; set; }
            public bool MapNotUtf8 { get; set; }
            public bool DevProxyMissing { get; set; }
            public bool DevProxyUnregistered { get; set; }
            public bool VariantsXmlExists { get; set; }
            public bool VariantsXmlInvalid { get; set; }
            public string VariantsXmlError { get; set; }
            public int VariantsMissingIds { get; set; }
            public int MissingScriptXml { get; set; }
            public int MissingThumbnail { get; set; }
            public int StalePycCount { get; set; }
            public List<Issue> Issues { get; set; }

            public Report()
            {
                Issues = new List<Issue>();
            }

            public bool Ok { get { return Issues.Count == 0; } }

            public int ErrorCount
            {
                get { return Issues.Count(i => i.Severity == "error"); }
            }
        }

        private static readonly Regex ScriptGroupBlock = new Regex(
            @"<ScriptGroup>\s*<ScriptName>([^<]+)</ScriptName>\s*<Group>([^<]*)</Group>\s*<FirstPortEndtypes>([^<]*)</FirstPortEndtypes>\s*</ScriptGroup>",
            RegexOptions.Singleline | RegexOptions.IgnoreCase | RegexOptions.Compiled);

        /// <summary>收集 CustomScripts 下所有可注册的脚本名（stem，不含下划线开头的辅助文件）。</summary>
        internal static HashSet<string> CollectScriptStems(string customScriptsDir)
        {
            var stems = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (string.IsNullOrEmpty(customScriptsDir) || !Directory.Exists(customScriptsDir))
            {
                return stems;
            }
            try
            {
                foreach (var py in Directory.EnumerateFiles(customScriptsDir, "*.py", SearchOption.AllDirectories))
                {
                    var name = Path.GetFileNameWithoutExtension(py);
                    if (string.IsNullOrEmpty(name) || name.StartsWith("_", StringComparison.Ordinal)
                        || string.Equals(name, "sitecustomize", StringComparison.OrdinalIgnoreCase))
                    {
                        continue;
                    }
                    var rel = py.Substring(customScriptsDir.Length).TrimStart('\\', '/');
                    if (rel.IndexOf("__pycache__", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        continue;
                    }
                    stems.Add(name);
                }
            }
            catch
            {
            }
            return stems;
        }

        /// <summary>扫描 CustomScripts 目录，返回“遗留问题”报告（不修改任何文件）。</summary>
        internal static Report Analyze(string customScriptsDir)
        {
            var rep = new Report { Dir = customScriptsDir };
            rep.DirExists = !string.IsNullOrEmpty(customScriptsDir) && Directory.Exists(customScriptsDir);
            if (!rep.DirExists)
            {
                Add(rep, "error", "NO_DIR", "找不到 CustomScripts 目录：" + (customScriptsDir ?? "(null)"));
                return rep;
            }

            var stems = CollectScriptStems(customScriptsDir);
            rep.ScriptCount = stems.Count;
            if (!stems.Contains("DEV_PROXY"))
            {
                rep.DevProxyMissing = true;
                Add(rep, "error", "DEV_PROXY_MISSING", "缺少热更新外壳 DEV_PROXY.py（PYPAD 脚本测试无法热更新）→ 运行 PYCHECK 修复或重新一键部署");
            }
            var catalog = CollectCatalog(customScriptsDir);
            rep.CatalogCount = catalog.Count;
            var catalogNames = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var c in catalog)
            {
                catalogNames.Add(c.Name);
            }

            // ---- ScriptGroup.xml ----
            var sgPath = Path.Combine(customScriptsDir, "ScriptGroup.xml");
            if (File.Exists(sgPath))
            {
                string sgText = "";
                try { sgText = File.ReadAllText(sgPath, Encoding.UTF8); } catch { }
                var blocks = ScriptGroupBlock.Matches(sgText);
                rep.ScriptGroupEntries = blocks.Count;
                var names = new List<string>();
                foreach (Match m in blocks)
                {
                    names.Add(m.Groups[1].Value.Trim());
                }
                rep.ScriptGroupUnique = new HashSet<string>(names, StringComparer.OrdinalIgnoreCase).Count;
                rep.ScriptGroupDuplicates = names.Count - rep.ScriptGroupUnique;
                rep.ScriptGroupDangling = names.Where(n => !stems.Contains(n) && !catalogNames.Contains(n)).Distinct(StringComparer.OrdinalIgnoreCase).Count();
                var sgSet = new HashSet<string>(names, StringComparer.OrdinalIgnoreCase);
                rep.ScriptGroupMissing = catalogNames.Count(s => !sgSet.Contains(s));

                if (rep.ScriptGroupDuplicates > 0)
                {
                    Add(rep, "error", "SCRIPTGROUP_DUP",
                        string.Format("ScriptGroup.xml 存在重复条目：共 {0} 条 / 去重 {1} 个脚本 → 重复 {2} 条（会拖垮「创建新元件」整棵脚本树）",
                            rep.ScriptGroupEntries, rep.ScriptGroupUnique, rep.ScriptGroupDuplicates));
                }
                if (rep.ScriptGroupDangling > 0)
                {
                    Add(rep, "warn", "SCRIPTGROUP_DANGLING",
                        string.Format("ScriptGroup.xml 有 {0} 个已不存在的脚本条目（悬空）", rep.ScriptGroupDangling));
                }
                if (rep.ScriptGroupMissing > 0)
                {
                    Add(rep, "error", "SCRIPTGROUP_MISSING",
                        string.Format("ScriptGroup.xml 缺少 {0} 个可注册脚本的条目（注册未完成）", rep.ScriptGroupMissing));
                }
            }
            else
            {
                Add(rep, "error", "SCRIPTGROUP_NONE", "缺少 ScriptGroup.xml（PLANTREGISTERCUSTOMSCRIPTS 没有生成）");
            }

            // ---- variants.map ----
            var mapPath = Path.Combine(customScriptsDir, "variants.map");
            if (File.Exists(mapPath))
            {
                string[] lines = new string[0];
                try
                {
                    bool mapIsUtf8;
                    var mapText = ReadTextUtf8OrDefault(mapPath, out mapIsUtf8);
                    if (!mapIsUtf8)
                    {
                        rep.MapNotUtf8 = true;
                        Add(rep, "error", "MAP_ENCODING", "variants.map 不是 UTF-8 编码（PLANTREGISTERCUSTOMSCRIPTS 在中文 Windows 下默认写 GBK，含中文路径会乱码）");
                    }
                    lines = mapText.Split(new[] { "\r\n", "\n" }, StringSplitOptions.None);
                }
                catch { }
                var keys = new List<string>();
                foreach (var raw in lines)
                {
                    var line = raw.Trim();
                    if (line.Length == 0) continue;
                    var eq = line.IndexOf('=');
                    if (eq <= 0) continue;
                    keys.Add(line.Substring(0, eq).Trim());
                }
                rep.MapEntries = keys.Count;
                rep.MapDuplicates = keys.Count - new HashSet<string>(keys, StringComparer.OrdinalIgnoreCase).Count;
                rep.MapDangling = keys.Where(k => !stems.Contains(k) && !catalogNames.Contains(k)).Distinct(StringComparer.OrdinalIgnoreCase).Count();
                var mapSet = new HashSet<string>(keys, StringComparer.OrdinalIgnoreCase);
                rep.MapMissing = catalogNames.Count(s => !mapSet.Contains(s));
                if (rep.MapDuplicates > 0)
                    Add(rep, "error", "MAP_DUP", string.Format("variants.map 有 {0} 条重复 key", rep.MapDuplicates));
                if (rep.MapDangling > 0)
                    Add(rep, "warn", "MAP_DANGLING", string.Format("variants.map 有 {0} 条指向不存在的脚本（悬空）", rep.MapDangling));
                if (rep.MapMissing > 0)
                    Add(rep, "error", "MAP_MISSING", string.Format("variants.map 缺少 {0} 个可注册脚本的映射（注册未完成）", rep.MapMissing));
                if (!mapSet.Contains("DEV_PROXY"))
                {
                    rep.DevProxyUnregistered = true;
                    Add(rep, "error", "DEV_PROXY_UNREGISTERED", "variants.map 缺少热更新外壳 DEV_PROXY=DEV_PROXY（PYPAD 单件测试外壳未能执行）→ 运行 PYCHECK 修复或重新一键部署");
                }
            }
            else
            {
                rep.DevProxyUnregistered = true;
                Add(rep, "error", "MAP_NONE", "缺少 variants.map（PLANTREGISTERCUSTOMSCRIPTS 没有生成）");
            }

            // ---- variants.xml（本地化文案表，dumpAll 生成）----
            var varPath = Path.Combine(customScriptsDir, "variants.xml");
            if (File.Exists(varPath))
            {
                rep.VariantsXmlExists = true;
                string vt = "";
                try { vt = File.ReadAllText(varPath, Encoding.UTF8); } catch { }
                try
                {
                    var xdoc = new System.Xml.XmlDocument();
                    xdoc.LoadXml(vt);
                }
                catch (Exception ex)
                {
                    rep.VariantsXmlInvalid = true;
                    rep.VariantsXmlError = ex.Message;
                    Add(rep, "error", "VARIANTS_XML_INVALID",
                        "variants.xml XML 语法非法（常见原因：脚本 Tooltip 含未转义的 <、>、&）→ 整个自定义脚本列表会加载失败：" + ex.Message);
                }
                int missing = 0;
                foreach (var name in catalogNames)
                {
                    if (!HasXmlId(vt, name + "_L"))
                    {
                        missing++;
                    }
                }
                rep.VariantsMissingIds = missing;
                if (missing > 0)
                {
                    Add(rep, "error", "VARIANTS_MISSING_IDS",
                        string.Format("variants.xml 缺少 {0} 个脚本的文案 id（<名称>_L）→ 这些脚本不会出现在「创建新元件」", missing));
                }
            }
            else
            {
                Add(rep, "error", "VARIANTS_NONE", "缺少 variants.xml（PLANTREGISTERCUSTOMSCRIPTS 没有生成）");
            }

            // ---- <stem>.xml / 缩略图 ----
            int missXml = 0, missThumb = 0;
            foreach (var c in catalog)
            {
                var stem = c.Name;
                var scriptDir = Path.GetDirectoryName(Path.Combine(customScriptsDir, c.RelNoExt + ".py"));
                var hasXml = (!string.IsNullOrEmpty(scriptDir) && File.Exists(Path.Combine(scriptDir, stem + ".xml")))
                    || File.Exists(Path.Combine(customScriptsDir, stem + ".xml"));
                if (!hasXml)
                {
                    // 全目录递归兜底
                    try
                    {
                        hasXml = Directory.EnumerateFiles(customScriptsDir, stem + ".xml", SearchOption.AllDirectories).Any();
                    }
                    catch { }
                    if (!hasXml) missXml++;
                }

                // 先看脚本所在分类子目录，再看 CustomScripts 根目录
                var hasThumb = (!string.IsNullOrEmpty(scriptDir)
                        && (File.Exists(Path.Combine(scriptDir, stem + "_200.png"))
                            || File.Exists(Path.Combine(scriptDir, stem + "_640.png"))))
                    || File.Exists(Path.Combine(customScriptsDir, stem + "_200.png"))
                    || File.Exists(Path.Combine(customScriptsDir, stem + "_640.png"));
                if (!hasThumb)
                {
                    missThumb++;
                }
            }
            rep.MissingScriptXml = missXml;
            rep.MissingThumbnail = missThumb;
            if (missXml > 0)
                Add(rep, "warn", "MISSING_SCRIPT_XML", string.Format("有 {0} 个脚本缺少 <stem>.xml（参数声明）", missXml));
            if (missThumb > 0)
                Add(rep, "warn", "MISSING_THUMB", string.Format("有 {0} 个脚本缺少 _200/_640 缩略图", missThumb));

            // ---- 陈旧 __pycache__ / .pyc（仅当对应 .py 存在且 .pyc 早于 .py 时才算过期）----
            int stalePyc = 0;
            try
            {
                foreach (var pc in Directory.EnumerateDirectories(customScriptsDir, "__pycache__", SearchOption.AllDirectories))
                {
                    var parentDir = Path.GetDirectoryName(pc);
                    if (string.IsNullOrEmpty(parentDir)) continue;
                    foreach (var pyc in Directory.EnumerateFiles(pc, "*.pyc"))
                    {
                        var pycName = Path.GetFileName(pyc);
                        if (string.IsNullOrEmpty(pycName)) continue;
                        var dot = pycName.IndexOf('.');
                        if (dot <= 0) continue;
                        var pyStem = pycName.Substring(0, dot);
                        var pyFile = Path.Combine(parentDir, pyStem + ".py");
                        if (!File.Exists(pyFile)) continue;
                        try
                        {
                            if (File.GetLastWriteTimeUtc(pyc) < File.GetLastWriteTimeUtc(pyFile))
                            {
                                stalePyc++;
                            }
                        }
                        catch { }
                    }
                }
            }
            catch { }
            rep.StalePycCount = stalePyc;
            if (stalePyc > 0)
                Add(rep, "warn", "STALE_PYC", string.Format("存在 {0} 个早于 .py 的陈旧 __pycache__ .pyc 缓存（改过脚本可能仍用旧字节码）", stalePyc));

            return rep;
        }

        private static void Add(Report rep, string severity, string code, string message)
        {
            rep.Issues.Add(new Issue { Severity = severity, Code = code, Message = message });
        }

        /// <summary>
        /// 清掉“坏注册表”（ScriptGroup.xml / variants.map / variants.xml / __pycache__），
        /// 交给下一次 PLANTREGISTERCUSTOMSCRIPTS 全新生成。有快照则先备份，可 PYROLLBACK 还原。
        /// 返回被删除的文件数。
        /// </summary>
        internal static int ResetGeneratedRegistries(string customScriptsDir, DeploySnapshotStore snapshot)
        {
            int removed = 0;
            if (string.IsNullOrEmpty(customScriptsDir) || !Directory.Exists(customScriptsDir))
            {
                return 0;
            }

            foreach (var name in new[] { "ScriptGroup.xml", "variants.map", "variants.xml" })
            {
                var p = Path.Combine(customScriptsDir, name);
                if (!File.Exists(p)) continue;
                try
                {
                    if (snapshot != null) snapshot.PrepareFileWrite(p);
                    File.Delete(p);
                    removed++;
                }
                catch { }
            }

            // __pycache__：旧 .pyc 会让 Plant 3D 用旧代码（dumpAll 只补缺失的 .pyc，不会覆盖时新的）
            try
            {
                foreach (var pc in Directory.EnumerateDirectories(customScriptsDir, "__pycache__", SearchOption.AllDirectories).ToList())
                {
                    try
                    {
                        foreach (var f in Directory.EnumerateFiles(pc))
                        {
                            if (snapshot != null) snapshot.PrepareFileWrite(f);
                        }
                        Directory.Delete(pc, true);
                        removed++;
                    }
                    catch { }
                }
            }
            catch { }

            return removed;
        }

        /// <summary>ScriptGroup.xml 去重（保留首次出现；同时剔除悬空条目）。返回清理后的条目数。</summary>
        internal static int DedupeScriptGroup(string customScriptsDir)
        {
            var sgPath = Path.Combine(customScriptsDir, "ScriptGroup.xml");
            if (!File.Exists(sgPath)) return 0;

            string text = File.ReadAllText(sgPath, Encoding.UTF8);
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var kept = new List<string>();
            var blocks = new List<Match>();
            foreach (Match m in ScriptGroupBlock.Matches(text)) blocks.Add(m);

            var sb = new StringBuilder();
            sb.AppendLine("<?xml version=\"1.0\" encoding=\"utf-8\"?>");
            sb.AppendLine("<ScriptInfo>");
            foreach (var m in blocks)
            {
                var name = m.Groups[1].Value.Trim();
                if (!seen.Add(name)) continue;
                sb.AppendLine("\t<ScriptGroup>");
                sb.AppendLine("\t\t<ScriptName>" + SecurityEscape(name) + "</ScriptName>");
                sb.AppendLine("\t\t<Group>" + SecurityEscape(m.Groups[2].Value.Trim()) + "</Group>");
                sb.AppendLine("\t\t<FirstPortEndtypes>" + SecurityEscape(m.Groups[3].Value.Trim()) + "</FirstPortEndtypes>");
                sb.AppendLine("\t</ScriptGroup>");
                kept.Add(name);
            }
            sb.AppendLine("</ScriptInfo>");
            File.WriteAllText(sgPath, sb.ToString(), new UTF8Encoding(true));
            return kept.Count;
        }

        private static string SecurityEscape(string s)
        {
            return (s ?? string.Empty).Replace("&", "&amp;").Replace("<", "&lt;").Replace(">", "&gt;");
        }

        /// <summary>注册后回读校验。只看会挡住「创建新元件」的错误，缩略图和 .pyc 不算失败。</summary>
        internal static string VerifyAfterRegister(string customScriptsDir)
        {
            try
            {
                var rep = Analyze(customScriptsDir);
                if (!string.IsNullOrEmpty(rep.Dir) && !rep.DirExists)
                {
                    return "找不到 CustomScripts 目录";
                }
                if (rep.VariantsXmlInvalid)
                {
                    return "variants.xml XML 语法非法（脚本 Tooltip 含未转义的 <、>、&）：" + rep.VariantsXmlError;
                }
                if (rep.VariantsMissingIds > 0)
                {
                    return string.Format("variants.xml 仍缺 {0} 个脚本 id（<名称>_L）→ 这些脚本不会出现在「创建新元件」", rep.VariantsMissingIds);
                }
                if (!rep.VariantsXmlExists && rep.CatalogCount > 0)
                {
                    return "缺少 variants.xml";
                }
                if (rep.ScriptGroupDuplicates > 0 || rep.ScriptGroupMissing > 0)
                {
                    return string.Format("ScriptGroup.xml 仍异常（重复 {0} / 缺 {1}）", rep.ScriptGroupDuplicates, rep.ScriptGroupMissing);
                }
                if (rep.MapNotUtf8)
                {
                    return "variants.map 不是 UTF-8 编码（含中文路径可能导致加载失败）";
                }
                if (rep.MapMissing > 0 || rep.MapDuplicates > 0)
                {
                    return string.Format("variants.map 仍异常（重复 {0} / 缺 {1}）", rep.MapDuplicates, rep.MapMissing);
                }
                if (rep.DevProxyMissing)
                {
                    return "缺少热更新外壳 DEV_PROXY.py（PYPAD 单件测试无法热更新）";
                }
                if (rep.DevProxyUnregistered)
                {
                    return "variants.map 缺少 DEV_PROXY=DEV_PROXY（PYPAD 单件测试外壳未能执行）";
                }
                return "";
            }
            catch (Exception ex)
            {
                return ex.Message;
            }
        }

        internal sealed class CatalogScript
        {
            public string Name;
            public string RelNoExt;
            public string Group;
            public string FirstEnd;
            public string TooltipShort;
            public string TooltipLong;
            public int Ports;
            public string LengthUnit;
            public List<ScriptParameter> Parameters;
        }

        internal sealed class RepairResult
        {
            public string Error { get; set; }
            public int CatalogCount { get; set; }
            public int DuplicatesRemoved { get; set; }
            public int DanglingRemoved { get; set; }
            public int GroupAdded { get; set; }
            public int MapFixed { get; set; }
            public int TooltipIdsAdded { get; set; }
            public int ScriptXmlPatched { get; set; }
            public int ScriptXmlCreated { get; set; }
            public int NestedDirsRemoved { get; set; }
            public int ScriptsHoisted { get; set; }
        }

        internal struct NestedCleanup
        {
            public int DirsRemoved;
        }

        /// <summary>
        /// 删掉旧版部署留下的 custom_scripts / supports 整树。
        /// 新部署已把 .py 和 _200.png 放进「阀门 / 仪表 / 设备」等分类目录，这两棵旧目录再留着会重复注册。
        /// 不把文件抬回根目录。
        /// </summary>
        /// <summary>旧版中文分类目录 → 纯 ASCII p3d_* 目录映射（避免 dumpAll 写 GBK 导致 variants.map 乱码）。</summary>
        private static readonly KeyValuePair<string, string>[] LegacyChineseCategoryMap = new[]
        {
            new KeyValuePair<string, string>("法兰", "p3d_flanges"),
            new KeyValuePair<string, string>("管件", "p3d_fittings"),
            new KeyValuePair<string, string>("阀门", "p3d_valves"),
            new KeyValuePair<string, string>("仪表", "p3d_instruments"),
            new KeyValuePair<string, string>("支吊架", "p3d_supports"),
            new KeyValuePair<string, string>("设备", "p3d_equipment"),
            new KeyValuePair<string, string>("特殊件", "p3d_specials"),
            new KeyValuePair<string, string>("卡套", "p3d_shxi_lok"),
            new KeyValuePair<string, string>("其他", "p3d_others"),
        };

        /// <summary>
        /// 无损迁移旧版中文分类目录到纯英文 p3d_* 目录：
        /// 目标目录中尚不存在的文件自动保留迁入，绝不删丢任何用户文件；旧目录清空后移除，避免重复注册。
        /// 不会触碰任何非这 9 个名称的用户自定义目录（如 UPVC-FV 等）。
        /// </summary>
        internal static int MigrateLegacyChineseCategoryDirs(string customScriptsDir, DeploySnapshotStore snapshot)
        {
            if (string.IsNullOrEmpty(customScriptsDir) || !Directory.Exists(customScriptsDir))
            {
                return 0;
            }
            int migratedDirs = 0;
            foreach (var kv in LegacyChineseCategoryMap)
            {
                var oldDir = Path.Combine(customScriptsDir, kv.Key);
                if (!Directory.Exists(oldDir)) continue;
                var newDir = Path.Combine(customScriptsDir, kv.Value);
                try
                {
                    if (!Directory.Exists(newDir))
                    {
                        Directory.CreateDirectory(newDir);
                    }
                    foreach (var file in Directory.EnumerateFiles(oldDir, "*", SearchOption.AllDirectories).ToList())
                    {
                        var rel = file.Substring(oldDir.Length).TrimStart('\\', '/');
                        if (rel.IndexOf("__pycache__", StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            continue;
                        }
                        var dst = Path.Combine(newDir, rel);
                        var dstParent = Path.GetDirectoryName(dst);
                        if (!string.IsNullOrEmpty(dstParent) && !Directory.Exists(dstParent))
                        {
                            Directory.CreateDirectory(dstParent);
                        }
                        if (!File.Exists(dst))
                        {
                            if (snapshot != null) snapshot.PrepareFileWrite(dst);
                            File.Copy(file, dst, false);
                        }
                        if (snapshot != null) snapshot.PrepareLegacyOwnedDelete(file);
                    }
                    Directory.Delete(oldDir, true);
                    migratedDirs++;
                }
                catch { }
            }
            return migratedDirs;
        }

        internal static NestedCleanup RemoveLegacyScriptTrees(string customScriptsDir, DeploySnapshotStore snapshot)
        {
            var cleanup = RemoveNestedScriptTrees(customScriptsDir, snapshot);
            cleanup.DirsRemoved += MigrateLegacyChineseCategoryDirs(customScriptsDir, snapshot);
            return cleanup;
        }

        internal static NestedCleanup RemoveNestedScriptTrees(string customScriptsDir, DeploySnapshotStore snapshot)
        {
            var cleanup = new NestedCleanup();
            if (string.IsNullOrEmpty(customScriptsDir) || !Directory.Exists(customScriptsDir))
            {
                return cleanup;
            }

            foreach (var name in new[] { "custom_scripts", "supports" })
            {
                var dir = Path.Combine(customScriptsDir, name);
                if (!Directory.Exists(dir)) continue;

                try
                {
                    // 旧版 custom_scripts / supports 是 P3dPyPad 历史部署残留，不是用户原始文件：
                    // 不再备份进 originals，避免 PYROLLBACK 时把旧垃圾目录错误还原出来。
                    foreach (var file in Directory.EnumerateFiles(dir, "*", SearchOption.AllDirectories).ToList())
                    {
                        try { if (snapshot != null) snapshot.PrepareLegacyOwnedDelete(file); }
                        catch { }
                    }
                    Directory.Delete(dir, true);
                    cleanup.DirsRemoved++;
                }
                catch { }
            }

            try
            {
                foreach (var pc in Directory.EnumerateDirectories(customScriptsDir, "__pycache__", SearchOption.AllDirectories).ToList())
                {
                    try { Directory.Delete(pc, true); }
                    catch { }
                }
            }
            catch { }

            return cleanup;
        }

        /// <summary>
        /// 按磁盘上的 @activate 脚本修复注册表，不依赖 PLANTREGISTERCUSTOMSCRIPTS。
        /// 保留已有分组/端型；只删除没有对应 .py 的悬空条目；补缺失条目和 &lt;名称&gt;_L 文案 id。
        /// 不删除用户的 .py。
        /// </summary>
        internal static RepairResult Repair(string customScriptsDir, DeploySnapshotStore snapshot)
        {
            var result = new RepairResult();
            if (string.IsNullOrEmpty(customScriptsDir) || !Directory.Exists(customScriptsDir))
            {
                result.Error = "找不到 CustomScripts 目录";
                return result;
            }

            try
            {
                MigrateLegacyChineseCategoryDirs(customScriptsDir, snapshot);
                // 修复注册表时顺带补回热更新外壳，保证 DEV_PROXY 也在 ScriptGroup/variants.map 里
                ScriptRunner.DeployProxyScript(customScriptsDir, snapshot);
                var stems = CollectScriptStems(customScriptsDir);
                var catalog = CollectCatalog(customScriptsDir);
                result.CatalogCount = catalog.Count;
                var byName = new Dictionary<string, CatalogScript>(StringComparer.OrdinalIgnoreCase);
                foreach (var c in catalog)
                {
                    byName[c.Name] = c;
                }

                RepairScriptGroup(customScriptsDir, stems, byName, snapshot, result);
                RepairVariantsMap(customScriptsDir, stems, byName, snapshot, result);
                RepairVariantsXml(customScriptsDir, catalog, snapshot, result);
                RepairScriptXmlFiles(customScriptsDir, catalog, snapshot, result);
            }
            catch (Exception ex)
            {
                result.Error = ex.Message;
            }
            return result;
        }

        /// <summary>带 @activate 的脚本。同名时保留离 CustomScripts 根更近的那一份，避免 ScriptGroup 写出重复条目。</summary>
        internal static List<CatalogScript> CollectCatalog(string customScriptsDir)
        {
            var found = new List<CatalogScript>();
            if (string.IsNullOrEmpty(customScriptsDir) || !Directory.Exists(customScriptsDir))
            {
                return found;
            }

            var files = new List<string>();
            try
            {
                files.AddRange(Directory.EnumerateFiles(customScriptsDir, "*.py", SearchOption.AllDirectories));
            }
            catch
            {
                return found;
            }

            files.Sort(delegate(string a, string b)
            {
                var ra = RelativeNoExt(customScriptsDir, a);
                var rb = RelativeNoExt(customScriptsDir, b);
                var ca = ra.Split('\\').Length;
                var cb = rb.Split('\\').Length;
                var cmp = ca.CompareTo(cb);
                if (cmp != 0) return cmp;
                return string.Compare(ra, rb, StringComparison.OrdinalIgnoreCase);
            });

            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var py in files)
            {
                var stem = Path.GetFileNameWithoutExtension(py);
                if (string.IsNullOrEmpty(stem) || stem.StartsWith("_", StringComparison.Ordinal)
                    || string.Equals(stem, "sitecustomize", StringComparison.OrdinalIgnoreCase)
                    || string.Equals(stem, "DEV_PROXY", StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }
                var rel = py.Substring(customScriptsDir.Length).TrimStart('\\', '/');
                if (rel.IndexOf("__pycache__", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    continue;
                }

                string text;
                try { text = File.ReadAllText(py, Encoding.UTF8); }
                catch { continue; }
                if (text.IndexOf("@activate", StringComparison.OrdinalIgnoreCase) < 0)
                {
                    continue;
                }

                ParsedScript meta;
                try { meta = ScriptParser.Parse(text, py); }
                catch { continue; }

                var name = meta != null && !string.IsNullOrEmpty(meta.EntryName) ? meta.EntryName.Trim() : stem;
                if (!seen.Add(name))
                {
                    continue;
                }

                var group = meta != null && !string.IsNullOrWhiteSpace(meta.Group) ? meta.Group.Trim() : "Support";
                var end = meta != null && meta.FirstPortEndtypes != null ? meta.FirstPortEndtypes.Trim() : "";
                found.Add(new CatalogScript
                {
                    Name = name,
                    RelNoExt = RelativeNoExt(customScriptsDir, py),
                    Group = group,
                    FirstEnd = end,
                    TooltipShort = meta != null ? meta.TooltipShort : null,
                    TooltipLong = meta != null ? meta.TooltipLong : null,
                    Ports = meta != null ? meta.Ports : 1,
                    LengthUnit = meta != null && !string.IsNullOrWhiteSpace(meta.LengthUnit) ? meta.LengthUnit.Trim() : "mm",
                    Parameters = meta != null ? meta.Parameters : null
                });
            }
            return found;
        }

        private static string RelativeNoExt(string root, string pyPath)
        {
            var rel = pyPath.Substring(root.Length).TrimStart('\\', '/');
            if (rel.EndsWith(".py", StringComparison.OrdinalIgnoreCase))
            {
                rel = rel.Substring(0, rel.Length - 3);
            }
            return rel.Replace('/', '\\');
        }

        private static void RepairScriptGroup(
            string dir,
            HashSet<string> stems,
            Dictionary<string, CatalogScript> catalog,
            DeploySnapshotStore snapshot,
            RepairResult result)
        {
            var kept = new List<KeyValuePair<string, string[]>>();
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var path = Path.Combine(dir, "ScriptGroup.xml");
            if (File.Exists(path))
            {
                string text = "";
                try { text = File.ReadAllText(path, Encoding.UTF8); } catch { }
                foreach (Match m in ScriptGroupBlock.Matches(text))
                {
                    var name = m.Groups[1].Value.Trim();
                    if (string.IsNullOrEmpty(name)) continue;
                    if (!seen.Add(name))
                    {
                        result.DuplicatesRemoved++;
                        continue;
                    }
                    if (!stems.Contains(name) && !catalog.ContainsKey(name))
                    {
                        result.DanglingRemoved++;
                        continue;
                    }
                    kept.Add(new KeyValuePair<string, string[]>(name, new[]
                    {
                        m.Groups[2].Value.Trim(),
                        m.Groups[3].Value.Trim()
                    }));
                }
            }

            var have = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var kv in kept) have.Add(kv.Key);
            foreach (var c in catalog.Values)
            {
                if (have.Add(c.Name))
                {
                    kept.Add(new KeyValuePair<string, string[]>(c.Name, new[] { c.Group ?? "Support", c.FirstEnd ?? "" }));
                    result.GroupAdded++;
                }
            }

            kept.Sort(delegate(KeyValuePair<string, string[]> a, KeyValuePair<string, string[]> b)
            {
                return string.Compare(a.Key, b.Key, StringComparison.OrdinalIgnoreCase);
            });

            var sb = new StringBuilder();
            sb.AppendLine("<?xml version=\"1.0\" encoding=\"utf-8\"?>");
            sb.AppendLine("<ScriptInfo>");
            foreach (var kv in kept)
            {
                sb.AppendLine("\t<ScriptGroup>");
                sb.AppendLine("\t\t<ScriptName>" + SecurityEscape(kv.Key) + "</ScriptName>");
                sb.AppendLine("\t\t<Group>" + SecurityEscape(kv.Value[0]) + "</Group>");
                sb.AppendLine("\t\t<FirstPortEndtypes>" + SecurityEscape(kv.Value[1]) + "</FirstPortEndtypes>");
                sb.AppendLine("\t</ScriptGroup>");
            }
            sb.AppendLine("</ScriptInfo>");
            WriteText(path, sb.ToString(), true, snapshot);
        }

        private static void RepairVariantsMap(
            string dir,
            HashSet<string> stems,
            Dictionary<string, CatalogScript> catalog,
            DeploySnapshotStore snapshot,
            RepairResult result)
        {
            var path = Path.Combine(dir, "variants.map");
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            var mapWasNonUtf8 = false;
            if (File.Exists(path))
            {
                string[] lines = new string[0];
                try
                {
                    bool isUtf8;
                    var mapText = ReadTextUtf8OrDefault(path, out isUtf8);
                    mapWasNonUtf8 = !isUtf8;
                    if (mapWasNonUtf8)
                    {
                        result.MapFixed++;
                    }
                    lines = mapText.Split(new[] { "\r\n", "\n" }, StringSplitOptions.None);
                }
                catch { }
                foreach (var raw in lines)
                {
                    var line = raw.Trim();
                    if (line.Length == 0) continue;
                    var eq = line.IndexOf('=');
                    if (eq <= 0) continue;
                    var key = line.Substring(0, eq).Trim();
                    var val = line.Substring(eq + 1).Trim();
                    if (string.IsNullOrEmpty(key)) continue;
                    if (!stems.Contains(key) && !catalog.ContainsKey(key))
                    {
                        result.MapFixed++;
                        continue;
                    }
                    if (!map.ContainsKey(key))
                    {
                        map[key] = val;
                    }
                    else
                    {
                        result.DuplicatesRemoved++;
                    }
                }
            }

            foreach (var c in catalog.Values)
            {
                string existing;
                var ok = map.TryGetValue(c.Name, out existing) && MapTargetExists(dir, existing);
                // PLANTREGISTERCUSTOMSCRIPTS（varmain.custom.dumpAll）对子目录脚本写的是相对路径
                // 「分类\\脚本名」，根目录脚本写「脚本名」。Repair 必须写成同一格式，
                // 否则 PYCHECK/部署回退修复后与官方注册结果不一致。
                var want = string.IsNullOrEmpty(c.RelNoExt) ? c.Name : c.RelNoExt;
                var same = ok && string.Equals(existing.Replace('/', '\\'), want, StringComparison.OrdinalIgnoreCase);
                if (!same)
                {
                    map[c.Name] = want;
                    result.MapFixed++;
                }
            }

            // DEV_PROXY 不属于 @activate 元件目录，但 PYPAD 单件测试依赖它在 variants.map 中注册
            if (stems.Contains("DEV_PROXY") || File.Exists(Path.Combine(dir, "DEV_PROXY.py")))
            {
                string existingProxy;
                if (!map.TryGetValue("DEV_PROXY", out existingProxy) ||
                    !string.Equals(existingProxy.Replace('/', '\\'), "DEV_PROXY", StringComparison.OrdinalIgnoreCase))
                {
                    map["DEV_PROXY"] = "DEV_PROXY";
                    result.MapFixed++;
                }
            }

            var keys = new List<string>(map.Keys);
            keys.Sort(StringComparer.OrdinalIgnoreCase);
            var sb = new StringBuilder();
            foreach (var key in keys)
            {
                sb.Append(key);
                sb.Append('=');
                sb.Append(map[key]);
                sb.Append('\n');
            }
            WriteText(path, sb.ToString(), false, snapshot);
        }

        private static bool MapTargetExists(string dir, string value)
        {
            if (string.IsNullOrEmpty(value)) return false;
            var rel = value.Replace('/', '\\').TrimStart('\\');
            return File.Exists(Path.Combine(dir, rel + ".py"));
        }

        private static void RepairVariantsXml(string dir, List<CatalogScript> catalog, DeploySnapshotStore snapshot, RepairResult result)
        {
            var path = Path.Combine(dir, "variants.xml");
            string xml;
            if (File.Exists(path))
            {
                xml = File.ReadAllText(path, Encoding.UTF8);
            }
            else
            {
                xml = "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n"
                    + "<MsgList xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\" xmlns:xsd=\"http://www.w3.org/2001/XMLSchema\">\n"
                    + "\t<ToolTipLongColl>\n\t</ToolTipLongColl>\n"
                    + "\t<ToolTipShortColl>\n\t</ToolTipShortColl>\n"
                    + "\t<ParamGroups>\n\t</ParamGroups>\n"
                    + "\t<EnumColl>\n\t</EnumColl>\n"
                    + "</MsgList>\n";
            }

            var nl = xml.IndexOf("\r\n", StringComparison.Ordinal) >= 0 ? "\r\n" : "\n";
            var escapedCount = 0;
            xml = SanitizeVariantsXmlData(xml, out escapedCount);
            xml = EnsureCollection(xml, "ToolTipLongColl", nl);
            xml = EnsureCollection(xml, "ToolTipShortColl", nl);
            var added = 0;
            foreach (var c in catalog)
            {
                var longText = FirstNonEmpty(c.TooltipLong, c.TooltipShort, c.Name);
                var shortText = FirstNonEmpty(c.TooltipShort, c.TooltipLong, c.Name);
                EnsureData(ref xml, "ToolTipLongColl", c.Name + "_L", longText, nl, ref added);
                EnsureData(ref xml, "ToolTipShortColl", c.Name, shortText, nl, ref added);
                if (c.Parameters == null) continue;
                foreach (var p in c.Parameters)
                {
                    if (p == null || string.IsNullOrWhiteSpace(p.Name)) continue;
                    var id = c.Name + "." + p.Name.Trim();
                    var pLong = FirstNonEmpty(p.TooltipLong, p.Tooltip, null);
                    var pShort = FirstNonEmpty(p.Tooltip, p.TooltipLong, null);
                    if (!string.IsNullOrEmpty(pLong))
                    {
                        EnsureData(ref xml, "ToolTipLongColl", id, pLong, nl, ref added);
                    }
                    if (!string.IsNullOrEmpty(pShort))
                    {
                        EnsureData(ref xml, "ToolTipShortColl", id, pShort, nl, ref added);
                    }
                }
            }
            result.TooltipIdsAdded = added;
            if (added > 0 || escapedCount > 0 || !File.Exists(path))
            {
                WriteText(path, xml, true, snapshot);
            }
        }

        private static readonly Regex DataElementRegex = new Regex(
            @"(<Data\s+id=""[^""]*"">)(.*?)(</Data>)",
            RegexOptions.Singleline | RegexOptions.IgnoreCase | RegexOptions.Compiled);

        private static readonly Regex BareAmpRegex = new Regex(
            @"&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)",
            RegexOptions.Compiled);

        /// <summary>转义 variants.xml 中 &lt;Data&gt; 文本内未转义的 &lt;、&gt;、&amp;（避免官方 dumpAll 写坏 XML）。</summary>
        private static string SanitizeVariantsXmlData(string xml, out int fixedCount)
        {
            int count = 0;
            var res = DataElementRegex.Replace(xml, m =>
            {
                var inner = m.Groups[2].Value;
                var fixedInner = BareAmpRegex.Replace(inner, "&amp;")
                    .Replace("<", "&lt;")
                    .Replace(">", "&gt;");
                if (fixedInner != inner)
                {
                    count++;
                }
                return m.Groups[1].Value + fixedInner + m.Groups[3].Value;
            });
            fixedCount = count;
            return res;
        }

        /// <summary>按严格 UTF-8 读取文本；若解码失败则回退到系统默认编码（中文 Windows 为 GBK/CP936）。</summary>
        private static string ReadTextUtf8OrDefault(string path, out bool isUtf8)
        {
            var bytes = File.ReadAllBytes(path);
            try
            {
                var strictUtf8 = new UTF8Encoding(false, true);
                var text = strictUtf8.GetString(bytes);
                if (text.Length > 0 && text[0] == '\uFEFF')
                {
                    text = text.Substring(1);
                }
                isUtf8 = true;
                return text;
            }
            catch (DecoderFallbackException)
            {
                isUtf8 = false;
                return Encoding.Default.GetString(bytes);
            }
        }

        private static string EnsureCollection(string xml, string coll, string nl)
        {
            if (xml.IndexOf("</" + coll + ">", StringComparison.Ordinal) >= 0)
            {
                return xml;
            }
            var block = "\t<" + coll + ">" + nl + "\t</" + coll + ">" + nl;
            var end = xml.IndexOf("</MsgList>", StringComparison.Ordinal);
            if (end < 0) return xml + block;
            return xml.Insert(end, block);
        }

        private static void EnsureData(ref string xml, string coll, string id, string text, string nl, ref int added)
        {
            if (CollectionHasId(xml, coll, id)) return;
            var close = "</" + coll + ">";
            var at = xml.IndexOf(close, StringComparison.Ordinal);
            if (at < 0) return;
            var node = "\t\t<Data id=\"" + SecurityEscape(id) + "\">" + SecurityEscape(text ?? id) + "</Data>" + nl + "\t";
            xml = xml.Insert(at, node);
            added++;
        }

        private static bool CollectionHasId(string xml, string coll, string id)
        {
            var open = "<" + coll + ">";
            var close = "</" + coll + ">";
            var a = xml.IndexOf(open, StringComparison.Ordinal);
            var b = xml.IndexOf(close, StringComparison.Ordinal);
            if (a < 0 || b <= a)
            {
                return HasXmlId(xml, id);
            }
            var slice = xml.Substring(a, b - a);
            return slice.IndexOf("id=\"" + id + "\"", StringComparison.Ordinal) >= 0
                || slice.IndexOf("id='" + id + "'", StringComparison.Ordinal) >= 0;
        }

        private static bool HasXmlId(string xml, string id)
        {
            if (string.IsNullOrEmpty(xml) || string.IsNullOrEmpty(id)) return false;
            return xml.IndexOf("id=\"" + id + "\"", StringComparison.Ordinal) >= 0
                || xml.IndexOf("id='" + id + "'", StringComparison.Ordinal) >= 0;
        }

        private static string FirstNonEmpty(params string[] values)
        {
            if (values == null) return "";
            foreach (var v in values)
            {
                if (!string.IsNullOrWhiteSpace(v)) return v.Trim();
            }
            return "";
        }

        private static void RepairScriptXmlFiles(string dir, List<CatalogScript> catalog, DeploySnapshotStore snapshot, RepairResult result)
        {
            foreach (var c in catalog)
            {
                var scriptDir = Path.GetDirectoryName(Path.Combine(dir, c.RelNoExt + ".py"));
                if (string.IsNullOrEmpty(scriptDir)) scriptDir = dir;
                var xmlPath = Path.Combine(scriptDir, c.Name + ".xml");
                if (!File.Exists(xmlPath))
                {
                    var rootXml = Path.Combine(dir, c.Name + ".xml");
                    if (File.Exists(rootXml))
                    {
                        xmlPath = rootXml;
                    }
                    else
                    {
                        try
                        {
                            var any = Directory.EnumerateFiles(dir, c.Name + ".xml", SearchOption.AllDirectories).FirstOrDefault();
                            if (!string.IsNullOrEmpty(any)) xmlPath = any;
                        }
                        catch { }
                    }
                }

                if (!File.Exists(xmlPath))
                {
                    // 写到脚本所在目录，不再把 <stem>.xml 写回 CustomScripts 根目录
                    WriteScriptXml(Path.Combine(scriptDir, c.Name + ".xml"), c, snapshot);
                    result.ScriptXmlCreated++;
                    continue;
                }

                string text;
                try { text = File.ReadAllText(xmlPath, Encoding.UTF8); }
                catch { continue; }
                var rx = new Regex("LDesId=\"" + Regex.Escape(c.Name) + "\"(?![A-Za-z0-9_])");
                if (!rx.IsMatch(text)) continue;
                var next = rx.Replace(text, "LDesId=\"" + c.Name + "_L\"");
                if (next == text) continue;
                WriteText(xmlPath, next, true, snapshot);
                result.ScriptXmlPatched++;
            }
        }

        private static void WriteScriptXml(string path, CatalogScript c, DeploySnapshotStore snapshot)
        {
            var name = SecurityEscape(c.Name);
            var unit = SecurityEscape(string.IsNullOrEmpty(c.LengthUnit) ? "mm" : c.LengthUnit);
            var sb = new StringBuilder();
            sb.AppendLine("<?xml version=\"1.0\" encoding=\"utf-8\"?>");
            sb.AppendLine("<ArrayOfScript xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\" xmlns:xsd=\"http://www.w3.org/2001/XMLSchema\">");
            sb.AppendFormat(
                "\t<Script Name=\"{0}\" LDesId=\"{0}_L\" SDesId=\"{0}\" ConnPortNum=\"{1}\" LengthUnit=\"{2}\">\n",
                name, Math.Max(1, c.Ports), unit);
            sb.AppendLine("\t\t<Params>");
            if (c.Parameters != null)
            {
                foreach (var p in c.Parameters)
                {
                    if (p == null || string.IsNullOrWhiteSpace(p.Name)) continue;
                    var pn = SecurityEscape(p.Name.Trim());
                    var pt = SecurityEscape(string.IsNullOrWhiteSpace(p.TypeName) ? "LENGTH" : p.TypeName.Trim());
                    var pv = SecurityEscape(string.IsNullOrWhiteSpace(p.DefaultText) ? "0" : p.DefaultText.Trim());
                    var pg = SecurityEscape(string.IsNullOrWhiteSpace(p.ParamGroup) ? "MainDimensions" : p.ParamGroup.Trim());
                    sb.AppendFormat(
                        "\t\t\t<Param Name=\"{0}\" LDesId=\"{1}.{0}\" SDesId=\"{1}.{0}\" Type=\"{2}\" Ask4Dist=\"{3}\" Value=\"{4}\" pg=\"{5}\" />\n",
                        pn, name, pt, p.Ask4Dist ? "true" : "false", pv, pg);
                }
            }
            sb.AppendLine("\t\t</Params>");
            sb.AppendLine("\t</Script>");
            sb.AppendLine("</ArrayOfScript>");
            WriteText(path, sb.ToString(), true, snapshot);
        }

        private static void WriteText(string path, string text, bool bom, DeploySnapshotStore snapshot)
        {
            if (snapshot != null) snapshot.PrepareFileWrite(path);
            var enc = bom ? new UTF8Encoding(true) : new UTF8Encoding(false);
            File.WriteAllText(path, text, enc);
        }
    }
}
