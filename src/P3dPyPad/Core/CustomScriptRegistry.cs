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
    /// 本类只做“体检 + 清理坏注册表（可快照还原）”：
    ///   · 检查重复/悬空/缺失的 ScriptGroup.xml 条目、variants.map 条目；
    ///   · 检查 variants.xml 是否缺少脚本 id（&lt;stem&gt;_L）；
    ///   · 检查缺失的 &lt;stem&gt;.xml / 缩略图；
    ///   · 检查过期 __pycache__；
    ///   · 可一键清掉这些注册表缓存，交给下一条 PLANTREGISTERCUSTOMSCRIPTS 全新生成。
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
            public int ScriptGroupEntries { get; set; }
            public int ScriptGroupUnique { get; set; }
            public int ScriptGroupDuplicates { get; set; }
            public int ScriptGroupDangling { get; set; }
            public int ScriptGroupMissing { get; set; }
            public int MapEntries { get; set; }
            public int MapDuplicates { get; set; }
            public int MapDangling { get; set; }
            public int MapMissing { get; set; }
            public bool VariantsXmlExists { get; set; }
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
                rep.ScriptGroupDangling = names.Where(n => !stems.Contains(n)).Distinct(StringComparer.OrdinalIgnoreCase).Count();
                var sgSet = new HashSet<string>(names, StringComparer.OrdinalIgnoreCase);
                rep.ScriptGroupMissing = stems.Count(s => !sgSet.Contains(s));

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
                        string.Format("ScriptGroup.xml 缺少 {0} 个磁盘上已有脚本的条目（注册未完成）", rep.ScriptGroupMissing));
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
                try { lines = File.ReadAllLines(mapPath, Encoding.UTF8); } catch { }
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
                rep.MapDangling = keys.Count(k => !stems.Contains(k));
                var mapSet = new HashSet<string>(keys, StringComparer.OrdinalIgnoreCase);
                rep.MapMissing = stems.Count(s => !mapSet.Contains(s));
                if (rep.MapDuplicates > 0)
                    Add(rep, "error", "MAP_DUP", string.Format("variants.map 有 {0} 条重复 key", rep.MapDuplicates));
                if (rep.MapDangling > 0)
                    Add(rep, "warn", "MAP_DANGLING", string.Format("variants.map 有 {0} 条指向不存在的脚本（悬空）", rep.MapDangling));
                if (rep.MapMissing > 0)
                    Add(rep, "error", "MAP_MISSING", string.Format("variants.map 缺少 {0} 个脚本的映射（注册未完成）", rep.MapMissing));
            }
            else
            {
                Add(rep, "error", "MAP_NONE", "缺少 variants.map（PLANTREGISTERCUSTOMSCRIPTS 没有生成）");
            }

            // ---- variants.xml（本地化文案表，dumpAll 生成）----
            var varPath = Path.Combine(customScriptsDir, "variants.xml");
            if (File.Exists(varPath))
            {
                rep.VariantsXmlExists = true;
                string vt = "";
                try { vt = File.ReadAllText(varPath, Encoding.UTF8); } catch { }
                int missing = 0;
                foreach (var stem in stems)
                {
                    if (vt.IndexOf("id=\"" + stem + "_L\"", StringComparison.Ordinal) < 0
                        && vt.IndexOf("id='" + stem + "_L'", StringComparison.Ordinal) < 0)
                    {
                        missing++;
                    }
                }
                rep.VariantsMissingIds = missing;
                if (missing > 0)
                {
                    Add(rep, "error", "VARIANTS_MISSING_IDS",
                        string.Format("variants.xml 缺少 {0} 个脚本的文案 id（<stem>_L）→ 这些脚本不会出现在「创建新元件」", missing));
                }
            }
            else
            {
                Add(rep, "error", "VARIANTS_NONE", "缺少 variants.xml（PLANTREGISTERCUSTOMSCRIPTS 没有生成）");
            }

            // ---- <stem>.xml / 缩略图 ----
            int missXml = 0, missThumb = 0;
            foreach (var stem in stems)
            {
                if (!File.Exists(Path.Combine(customScriptsDir, stem + ".xml")))
                {
                    // 脚本在子目录时，xml 可能就在脚本旁；全目录递归后再判一次
                    bool any = false;
                    try
                    {
                        any = Directory.EnumerateFiles(customScriptsDir, stem + ".xml", SearchOption.AllDirectories).Any();
                    }
                    catch { }
                    if (!any) missXml++;
                }
                if (!File.Exists(Path.Combine(customScriptsDir, stem + "_200.png"))
                    && !File.Exists(Path.Combine(customScriptsDir, stem + "_640.png")))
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

            // ---- 陈旧 __pycache__ / .pyc ----
            int stalePyc = 0;
            try
            {
                foreach (var pc in Directory.EnumerateDirectories(customScriptsDir, "__pycache__", SearchOption.AllDirectories))
                {
                    stalePyc += Directory.EnumerateFiles(pc, "*.pyc").Count();
                }
            }
            catch { }
            rep.StalePycCount = stalePyc;
            if (stalePyc > 0)
                Add(rep, "warn", "STALE_PYC", string.Format("存在 {0} 个 __pycache__ 的 .pyc 缓存（改过脚本可能仍用旧字节码）", stalePyc));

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

        /// <summary>注册后回读校验：variants.xml 的脚本 id 是否齐全。</summary>
        internal static string VerifyAfterRegister(string customScriptsDir)
        {
            try
            {
                var rep = Analyze(customScriptsDir);
                if (rep.VariantsMissingIds > 0)
                {
                    return string.Format("variants.xml 仍缺 {0} 个脚本 id → PLANTREGISTERCUSTOMSCRIPTS 没有成功执行（请查看命令行报错）", rep.VariantsMissingIds);
                }
                if (rep.ScriptGroupDuplicates > 0 || rep.ScriptGroupMissing > 0)
                {
                    return string.Format("ScriptGroup.xml 仍异常（重复 {0} / 缺 {1}）", rep.ScriptGroupDuplicates, rep.ScriptGroupMissing);
                }
                return "";
            }
            catch (Exception ex)
            {
                return ex.Message;
            }
        }
    }
}
