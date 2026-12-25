using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using Autodesk.AutoCAD.ApplicationServices;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace P3dPyPad
{
    /// <summary>
    /// 一键打包诊断日志服务 (PYPACKLOG)：
    /// - 仅采集日志、注册表配置文件、部署快照清单、Spec Editor 列配置及库文件元数据（路径/大小/时间/SHA256 前缀）；
    /// - 绝不采集用户 .dwg 图纸、.py 脚本、.pcat/.pspc/.pspx 库本体或任何凭据；
    /// - 写入单个 P3dPyPad-Logs-&lt;时间戳&gt;.zip，便于用户回传排查部署/桥架/注册/显示问题。
    /// </summary>
    internal static class DiagnosticBundleService
    {
        private const long MaxSingleLogBytes = 20L * 1024L * 1024L;
        private const long MaxConfigBytes = 5L * 1024L * 1024L;
        private const int MaxDeployLogs = 20;
        private static readonly UTF8Encoding Utf8NoBom = new UTF8Encoding(false);

        internal sealed class BundleResult
        {
            public bool Success { get; set; }
            public string ZipPath { get; set; }
            public long ZipSizeBytes { get; set; }
            public int FileCount { get; set; }
            public string SummaryPreview { get; set; }
            public string ErrorMessage { get; set; }
        }

        public static BundleResult CreateBundle(Document doc, string outputDir)
        {
            var res = new BundleResult();
            if (string.IsNullOrWhiteSpace(outputDir))
            {
                res.ErrorMessage = LocalizationManager.IsChinese ? "未选择输出目录。" : "No output folder selected.";
                return res;
            }

            try
            {
                Directory.CreateDirectory(outputDir);
            }
            catch (Exception ex)
            {
                res.ErrorMessage = (LocalizationManager.IsChinese ? "无法创建输出目录：" : "Cannot create output folder: ") + ex.Message;
                return res;
            }

            var zipName = "P3dPyPad-Logs-" + DateTime.Now.ToString("yyyyMMdd-HHmmss", CultureInfo.InvariantCulture) + ".zip";
            var zipPath = Path.Combine(outputDir, zipName);
            var included = new List<string>();
            var notes = new List<string>();
            var summary = new StringBuilder();

            try
            {
                var asm = typeof(DiagnosticBundleService).Assembly;
                var asmPath = asm.Location ?? string.Empty;
                var asmDir = string.IsNullOrEmpty(asmPath) ? string.Empty : (Path.GetDirectoryName(asmPath) ?? string.Empty);
                var bundleParent = string.IsNullOrEmpty(asmDir) ? string.Empty : (Directory.GetParent(asmDir)?.FullName ?? string.Empty);
                var localRoot = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "P3dPyPad");

                // 静默探测全部关键目录（不弹额外选择框）
                var srcScripts = OneClickDeployService.ResolveSourceScriptsDirSilent();
                var catalogSrc = OneClickDeployService.ResolveCatalogSourceDir(srcScripts);
                var specSrc = OneClickDeployService.ResolveSpecSourceDir(srcScripts, catalogSrc);
                var targetCpak = OneClickDeployService.ResolveTargetCpakDir();
                var customScriptsDir = string.IsNullOrEmpty(targetCpak) ? string.Empty : Path.Combine(targetCpak, "CustomScripts");
                object pipingPart;
                var projectSpecDir = OneClickDeployService.ResolveCurrentProjectSpecDir(doc, out pipingPart);

                // 1. 环境与插件信息
                summary.AppendLine("================================================================");
                summary.AppendLine("P3dPyPad 诊断日志汇总 (summary.txt)");
                summary.AppendLine("注：本压缩包仅含日志、注册表、界面配置及库文件元数据，不包含 .dwg 图纸、脚本源码、库文件本体或密码。");
                summary.AppendLine("================================================================");
                summary.AppendLine("打包时间: " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss zzz", CultureInfo.InvariantCulture));
                summary.AppendLine("操作系统: " + Environment.OSVersion + " | 64位=" + Environment.Is64BitOperatingSystem);
                summary.AppendLine("CLR 版本: " + Environment.Version);
                summary.AppendLine("插件版本: " + asm.GetName().Version);
                summary.AppendLine("插件 DLL: " + DescribeFile(asmPath));
                try
                {
                    var acadVer = AcadApp.GetSystemVariable("ACADVER");
                    summary.AppendLine("AutoCAD ACADVER: " + Convert.ToString(acadVer, CultureInfo.InvariantCulture));
                }
                catch { }
                try
                {
                    summary.AppendLine("宿主基目录: " + AppDomain.CurrentDomain.BaseDirectory);
                }
                catch { }
                if (doc != null)
                {
                    try
                    {
                        var docName = doc.Name ?? string.Empty;
                        summary.AppendLine("当前活动图纸名: " + (string.IsNullOrEmpty(docName) ? "(空)" : Path.GetFileName(docName))
                            + " | 已落盘=" + (!string.IsNullOrEmpty(docName) && File.Exists(docName)));
                    }
                    catch { }
                }

                // 2. 路径解析结果
                summary.AppendLine();
                summary.AppendLine("[目录解析结果]");
                summary.AppendLine("  srcScripts     : " + ShowPath(srcScripts));
                summary.AppendLine("  catalogSrc     : " + ShowPath(catalogSrc));
                summary.AppendLine("  specSrc        : " + ShowPath(specSrc));
                summary.AppendLine("  targetCpak     : " + ShowPath(targetCpak));
                summary.AppendLine("  customScripts  : " + ShowPath(customScriptsDir));
                summary.AppendLine("  projectSpecDir : " + ShowPath(projectSpecDir));

                // 3. 候选库目录文件清单（对比旧 _libs / 安装包自带 catalog|specs / LocalAppData / CPak / 项目目录）
                summary.AppendLine();
                summary.AppendLine("[各目录库文件元数据（大小 / 修改时间 / SHA256前16位）]");
                var libDirs = new[]
                {
                    Tuple.Create("Bundle Contents\\catalog", string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "catalog")),
                    Tuple.Create("Bundle Contents\\specs", string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "specs")),
                    Tuple.Create("LocalAppData\\catalog", Path.Combine(localRoot, "catalog")),
                    Tuple.Create("LocalAppData\\specs", Path.Combine(localRoot, "specs")),
                    Tuple.Create("LocalAppData\\pyscripts\\_libs", Path.Combine(localRoot, "pyscripts", "_libs")),
                    Tuple.Create("CPak Common", targetCpak),
                    Tuple.Create("Project Spec Sheets", projectSpecDir),
                };
                foreach (var item in libDirs)
                {
                    AppendLibDirInventory(summary, item.Item1, item.Item2);
                }

                // 4. Plant 3D 原生 API 实测当前可见的 P3dPyPadCableTray.pspx/.pspc
                summary.AppendLine();
                summary.AppendLine("[Plant 3D 桥架等级库读取探测]");
                AppendCableTraySpecProbe(summary, projectSpecDir, targetCpak, bundleParent);

                // 5. CustomScripts 注册表体检
                summary.AppendLine();
                summary.AppendLine("[CustomScripts 注册表体检]");
                AppendRegistryReport(summary, customScriptsDir);

                // 6. 部署快照与覆盖备份
                summary.AppendLine();
                summary.AppendLine("[部署快照与覆盖备份]");
                var backupRoot = Path.Combine(localRoot, "deploy_backup");
                var manifestPath = Path.Combine(backupRoot, "manifest.tsv");
                summary.AppendLine("  manifest.tsv : " + DescribeFile(manifestPath));
                var overridesDir = Path.Combine(backupRoot, "lib_overrides");
                if (Directory.Exists(overridesDir))
                {
                    var dirs = Directory.GetDirectories(overridesDir).OrderByDescending(d => d).Take(10).ToArray();
                    summary.AppendLine("  lib_overrides 目录数: " + dirs.Length);
                    foreach (var d in dirs) summary.AppendLine("    - " + Path.GetFileName(d));
                }
                else
                {
                    summary.AppendLine("  lib_overrides: (无)");
                }

                // 7. Spec Editor 列宽配置诊断
                summary.AppendLine();
                summary.AppendLine("[Spec Editor user.config]");
                var specConfigs = FindSpecEditorConfigs();
                if (specConfigs.Count == 0)
                {
                    summary.AppendLine("  (未检测到 SpecsAndCatalogsEditor user.config)");
                }
                else
                {
                    foreach (var cfg in specConfigs)
                    {
                        summary.AppendLine("  " + DescribeFile(cfg));
                    }
                }

                // 8. 打包 ZIP
                using (var fs = new FileStream(zipPath, FileMode.Create, FileAccess.Write, FileShare.None))
                using (var zip = new ZipArchive(fs, ZipArchiveMode.Create, false, Encoding.UTF8))
                {
                    // 8a. TEMP 日志
                    var tempDir = Path.GetTempPath();
                    var deployLogs = SafeGetFiles(tempDir, "P3dPyPad-deploy-*.log")
                        .OrderByDescending(f => SafeLastWriteUtc(f))
                        .Take(MaxDeployLogs)
                        .ToArray();
                    foreach (var f in deployLogs)
                    {
                        AddFileToZip(zip, f, "logs/" + Path.GetFileName(f), MaxSingleLogBytes, included, notes);
                    }

                    foreach (var name in new[]
                    {
                        "p3dpypad_pytrayconv.log",
                        "p3dpypad_convert_api.log",
                        "p3dpypad_capture.log",
                        "p3dpypad_crash.log",
                        "p3dpypad_subst.log"
                    })
                    {
                        var p = Path.Combine(tempDir, name);
                        if (File.Exists(p))
                        {
                            AddFileToZip(zip, p, "logs/" + name, MaxSingleLogBytes, included, notes);
                        }
                    }

                    // 8b. CustomScripts 日志与注册表
                    if (!string.IsNullOrEmpty(customScriptsDir) && Directory.Exists(customScriptsDir))
                    {
                        var devLog = Path.Combine(customScriptsDir, "dev_reload.log");
                        if (File.Exists(devLog))
                        {
                            AddFileToZip(zip, devLog, "logs/dev_reload.log", MaxSingleLogBytes, included, notes);
                        }
                        foreach (var name in new[] { "ScriptGroup.xml", "variants.map", "variants.xml" })
                        {
                            var p = Path.Combine(customScriptsDir, name);
                            if (File.Exists(p))
                            {
                                AddFileToZip(zip, p, "registry/" + name, MaxConfigBytes, included, notes);
                            }
                        }
                    }

                    // 8c. 部署快照清单
                    if (File.Exists(manifestPath))
                    {
                        AddFileToZip(zip, manifestPath, "deploy_backup/manifest.tsv", MaxConfigBytes, included, notes);
                    }

                    // 8d. Spec Editor user.config（仅 UI 列宽/路径配置）
                    for (int i = 0; i < specConfigs.Count; i++)
                    {
                        var cfg = specConfigs[i];
                        var verFolder = Path.GetFileName(Path.GetDirectoryName(cfg) ?? string.Empty);
                        var tag = string.IsNullOrEmpty(verFolder) ? ("cfg" + i) : verFolder;
                        AddFileToZip(zip, cfg, "spec_editor/" + tag + "_" + i + "_user.config", 1024L * 1024L, included, notes);
                    }

                    // 8e. 写入收集文件清单与 summary.txt
                    summary.AppendLine();
                    summary.AppendLine("[已打包文件 (" + included.Count + ")]");
                    foreach (var entry in included)
                    {
                        summary.AppendLine("  + " + entry);
                    }
                    if (notes.Count > 0)
                    {
                        summary.AppendLine();
                        summary.AppendLine("[采集说明/异常]");
                        foreach (var n in notes)
                        {
                            summary.AppendLine("  ! " + n);
                        }
                    }

                    var sumEntry = zip.CreateEntry("summary.txt", CompressionLevel.Optimal);
                    using (var es = sumEntry.Open())
                    using (var sw = new StreamWriter(es, Utf8NoBom))
                    {
                        sw.Write(summary.ToString());
                    }
                }

                var zipInfo = new FileInfo(zipPath);
                res.Success = true;
                res.ZipPath = zipPath;
                res.ZipSizeBytes = zipInfo.Exists ? zipInfo.Length : 0;
                res.FileCount = included.Count + 1; // + summary.txt
                res.SummaryPreview =
                    "catalogSrc=" + ShowPath(catalogSrc) + "\n" +
                    "specSrc=" + ShowPath(specSrc) + "\n" +
                    "projectSpecDir=" + ShowPath(projectSpecDir);
                return res;
            }
            catch (Exception ex)
            {
                res.ErrorMessage = ex.Message;
                return res;
            }
        }

        private static void AppendLibDirInventory(StringBuilder sb, string label, string dir)
        {
            sb.AppendLine("  --- " + label + " : " + ShowPath(dir));
            if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return;
            try
            {
                var files = Directory.EnumerateFiles(dir, "*", SearchOption.TopDirectoryOnly)
                    .Where(f =>
                    {
                        var ext = Path.GetExtension(f).ToLowerInvariant();
                        return ext == ".pcat" || ext == ".acat" || ext == ".pspc" || ext == ".pspx";
                    })
                    .OrderBy(f => Path.GetFileName(f), StringComparer.OrdinalIgnoreCase)
                    .ToArray();
                if (files.Length == 0)
                {
                    sb.AppendLine("      (无 .pcat/.acat/.pspc/.pspx)");
                    return;
                }
                foreach (var f in files)
                {
                    var name = Path.GetFileName(f);
                    // 优先详列 P3dPyPad/YOULI/GF/HERSHEY 等相关库，避免列出大量原厂库淹没关键信息
                    if (label == "CPak Common" &&
                        name.IndexOf("P3dPyPad", StringComparison.OrdinalIgnoreCase) < 0 &&
                        name.IndexOf("YOULI", StringComparison.OrdinalIgnoreCase) < 0 &&
                        name.IndexOf("GF_", StringComparison.OrdinalIgnoreCase) < 0 &&
                        name.IndexOf("HERSHEY", StringComparison.OrdinalIgnoreCase) < 0)
                    {
                        continue;
                    }
                    sb.AppendLine("      " + DescribeFile(f));
                }
            }
            catch (Exception ex)
            {
                sb.AppendLine("      (枚举失败: " + ex.Message + ")");
            }
        }

        private static void AppendCableTraySpecProbe(StringBuilder sb, string projectSpecDir, string targetCpak, string bundleParent)
        {
            if (!PlantSpecTest.EnsureLoaded())
            {
                sb.AppendLine("  (未能加载 Plant 3D 程序集，跳过等级库 API 探测)");
                return;
            }
            var dirs = new[]
            {
                projectSpecDir,
                targetCpak,
                string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "specs")
            };
            var probed = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var dir in dirs)
            {
                if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) continue;
                foreach (var fn in new[] { "P3dPyPadCableTray.pspx", "P3dPyPadCableTray.pspc" })
                {
                    var p = Path.Combine(dir, fn);
                    if (!File.Exists(p) || !probed.Add(Path.GetFullPath(p))) continue;
                    object repo = null;
                    try
                    {
                        repo = PlantSpecTest.OpenSpecification(p);
                        var types = PlantSpecTest.GetAvailablePartTypes(repo);
                        var sleeve = PlantSpecTest.SelectParts(repo, "Sleeve", 100).Count;
                        var coupling = PlantSpecTest.SelectParts(repo, "Coupling", 100).Count;
                        var pipe = PlantSpecTest.SelectParts(repo, "Pipe", 100).Count;
                        var elbow = PlantSpecTest.SelectParts(repo, "Elbow", 200).Count;
                        sb.AppendLine("  " + DescribeFile(p));
                        sb.AppendLine("    PartTypes=[" + string.Join(", ", types) + "] Sleeve=" + sleeve + " Coupling=" + coupling + " Pipe=" + pipe + " Elbow=" + elbow);
                    }
                    catch (Exception ex)
                    {
                        sb.AppendLine("  " + DescribeFile(p) + " -> 打开失败: " + ex.Message);
                    }
                    finally
                    {
                        var disp = repo as IDisposable;
                        if (disp != null) { try { disp.Dispose(); } catch { } }
                    }
                }
            }
            if (probed.Count == 0)
            {
                sb.AppendLine("  (上述目录均未发现 P3dPyPadCableTray.pspx/.pspc)");
            }
        }

        private static void AppendRegistryReport(StringBuilder sb, string customScriptsDir)
        {
            if (string.IsNullOrEmpty(customScriptsDir) || !Directory.Exists(customScriptsDir))
            {
                sb.AppendLine("  CustomScripts 目录不存在: " + ShowPath(customScriptsDir));
                return;
            }
            try
            {
                var rep = CustomScriptRegistry.Analyze(customScriptsDir);
                sb.AppendLine("  目录: " + customScriptsDir);
                sb.AppendLine(string.Format(
                    CultureInfo.InvariantCulture,
                    "  Scripts={0} (Catalog={1}) | ScriptGroup={2} (dup={3}, dangling={4}, missing={5}) | Map={6} (dup={7}, nonUtf8={8}) | variants.xml={9} (invalid={10}, missingIds={11}) | devProxyMissing={12} | issues={13} (errors={14})",
                    rep.ScriptCount, rep.CatalogCount,
                    rep.ScriptGroupEntries, rep.ScriptGroupDuplicates, rep.ScriptGroupDangling, rep.ScriptGroupMissing,
                    rep.MapEntries, rep.MapDuplicates, rep.MapNotUtf8,
                    rep.VariantsXmlExists, rep.VariantsXmlInvalid, rep.VariantsMissingIds,
                    rep.DevProxyMissing, rep.Issues.Count, rep.ErrorCount));
                foreach (var it in rep.Issues.Take(30))
                {
                    sb.AppendLine("    [" + it.Severity + "] " + it.Message);
                }
            }
            catch (Exception ex)
            {
                sb.AppendLine("  体检失败: " + ex.Message);
            }
        }

        private static List<string> FindSpecEditorConfigs()
        {
            var result = new List<string>();
            try
            {
                var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                var autodeskInc = Path.Combine(local, "Autodesk,_Inc");
                if (!Directory.Exists(autodeskInc)) return result;
                foreach (var dir in Directory.GetDirectories(autodeskInc, "SpecsAndCatalogsEditor*"))
                {
                    foreach (var cfg in SafeGetFilesRecursive(dir, "user.config"))
                    {
                        result.Add(cfg);
                    }
                }
            }
            catch { }
            return result;
        }

        private static void AddFileToZip(
            ZipArchive zip,
            string srcPath,
            string entryPath,
            long maxBytes,
            List<string> included,
            List<string> notes)
        {
            try
            {
                using (var fs = new FileStream(srcPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                {
                    var entry = zip.CreateEntry(entryPath, CompressionLevel.Optimal);
                    using (var es = entry.Open())
                    {
                        if (fs.Length > maxBytes)
                        {
                            var head = Utf8NoBom.GetBytes(
                                "[TRUNCATED: original size=" + fs.Length + " B, keeping last " + maxBytes + " B]\r\n");
                            es.Write(head, 0, head.Length);
                            fs.Seek(-maxBytes, SeekOrigin.End);
                            notes.Add(entryPath + " 超出单文件上限，已截断保留末尾 " + maxBytes + " B");
                        }
                        fs.CopyTo(es);
                    }
                }
                included.Add(entryPath + " <- " + srcPath);
            }
            catch (Exception ex)
            {
                notes.Add("读取失败 " + srcPath + " : " + ex.Message);
            }
        }

        private static string DescribeFile(string path)
        {
            if (string.IsNullOrEmpty(path)) return "(空)";
            try
            {
                var fi = new FileInfo(path);
                if (!fi.Exists) return path + " [不存在]";
                string sha16 = "?";
                if (fi.Length <= 100L * 1024L * 1024L)
                {
                    using (var sha = SHA256.Create())
                    using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                    {
                        var bytes = sha.ComputeHash(fs);
                        var sb = new StringBuilder(16);
                        for (int i = 0; i < 8 && i < bytes.Length; i++) sb.Append(bytes[i].ToString("x2"));
                        sha16 = sb.ToString();
                    }
                }
                return string.Format(
                    CultureInfo.InvariantCulture,
                    "{0} | {1} B | {2:yyyy-MM-dd HH:mm:ss} | sha256={3}",
                    fi.Name, fi.Length, fi.LastWriteTime, sha16);
            }
            catch (Exception ex)
            {
                return path + " [stat 失败: " + ex.Message + "]";
            }
        }

        private static string ShowPath(string path)
        {
            if (string.IsNullOrEmpty(path)) return "(未定位)";
            return path + (Directory.Exists(path) ? " [存在]" : " [不存在]");
        }

        private static string[] SafeGetFiles(string dir, string pattern)
        {
            try
            {
                if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return new string[0];
                return Directory.GetFiles(dir, pattern, SearchOption.TopDirectoryOnly);
            }
            catch
            {
                return new string[0];
            }
        }

        private static List<string> SafeGetFilesRecursive(string dir, string pattern)
        {
            var list = new List<string>();
            try
            {
                if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return list;
                list.AddRange(Directory.GetFiles(dir, pattern, SearchOption.AllDirectories));
            }
            catch { }
            return list;
        }

        private static DateTime SafeLastWriteUtc(string path)
        {
            try { return File.GetLastWriteTimeUtc(path); }
            catch { return DateTime.MinValue; }
        }
    }
}
