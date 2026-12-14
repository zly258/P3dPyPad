using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security;
using System.Text;
using System.Text.RegularExpressions;
using Autodesk.AutoCAD.ApplicationServices;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace P3dPyPad
{
    /// <summary>
    /// 工程师一键部署服务 (PYDEPLOY)：
    /// 1. 拷贝 pyscripts 到当前 Plant 3D 的 Content\CustomScripts 目录；
    /// 2. 自动为 06_equipment\*.py 生成标准 .peqx 设备模板并注册到 CPak Common\equipment；
    /// 3. 自动拷贝扩展元件库 (.pcat/.acat) 到 CPak Common；
    /// 4. 自动拷贝扩展等级库 (.pspc/.pspx) 到当前 Plant 3D 项目的 Spec Sheets 目录；
    /// 5. 自动向命令行发送 PLANTREGISTERCUSTOMSCRIPTS 完成脚本注册。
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
            public string ProjectSpecDir { get; set; }
            public int ScriptsCopied { get; set; }
            public int EquipmentRegistered { get; set; }
            public int CatalogsCopied { get; set; }
            public int SpecsCopied { get; set; }
            public bool RegisterCommandSent { get; set; }
        }

        public static DeployResult Execute(Document doc)
        {
            var result = new DeployResult();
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

            // 1. 拷贝 scripts -> <CPak Common>\CustomScripts
            var targetCustomScripts = Path.Combine(targetCpak, "CustomScripts");
            Directory.CreateDirectory(targetCustomScripts);
            result.ScriptsCopied = CopyScriptsFolder(srcScripts, targetCustomScripts);

            // 2. 自动注册设备 -> <CPak Common>\equipment\*.peqx
            var targetEquipmentDir = Path.Combine(targetCpak, "equipment");
            Directory.CreateDirectory(targetEquipmentDir);
            result.EquipmentRegistered = RegisterEquipmentPeqx(srcScripts, targetEquipmentDir);

            // 3. 拷贝元件库 (.pcat/.acat) 及等级库备份 (.pspc/.pspx) -> <CPak Common>\
            var catalogSrc = ResolveCatalogSourceDir(srcScripts);
            if (!string.IsNullOrEmpty(catalogSrc) && Directory.Exists(catalogSrc))
            {
                result.CatalogsCopied = CopyFilesByExtension(
                    catalogSrc,
                    targetCpak,
                    new[] { ".pcat", ".acat" });
            }

            // 4. 拷贝等级库 (.pspc/.pspx) -> <CPak Common>\（与元件库同目录）及当前项目 Spec Sheets
            var specSrc = ResolveSpecSourceDir(srcScripts, catalogSrc);
            if (!string.IsNullOrEmpty(specSrc) && Directory.Exists(specSrc))
            {
                CopyFilesByExtension(specSrc, targetCpak, new[] { ".pspc", ".pspx" });
            }

            object pipingPart;
            var projectSpecDir = ResolveCurrentProjectSpecDir(doc, out pipingPart);
            result.ProjectSpecDir = projectSpecDir;
            if (!string.IsNullOrEmpty(projectSpecDir) && Directory.Exists(projectSpecDir) &&
                !string.IsNullOrEmpty(specSrc) && Directory.Exists(specSrc))
            {
                result.SpecsCopied = CopyFilesByExtension(
                    specSrc,
                    projectSpecDir,
                    new[] { ".pspc", ".pspx" });
                TryAttachSpecsToPipingProject(pipingPart, projectSpecDir);
            }

            // 5. 自动触发 PLANTREGISTERCUSTOMSCRIPTS
            if (doc != null)
            {
                try
                {
                    doc.SendStringToExecute("PLANTREGISTERCUSTOMSCRIPTS\n", true, false, false);
                    result.RegisterCommandSent = true;
                }
                catch
                {
                    result.RegisterCommandSent = false;
                }
            }

            result.Success = true;
            return result;
        }

        private static string ResolveSourceScriptsDir()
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
                localApp,
                bundleScripts1,
                bundleScripts2,
                UserSettings.Get("ScriptsDir")
            };

            foreach (var cand in candidates)
            {
                if (IsValidPyScriptsRoot(cand))
                {
                    return cand;
                }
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

        private static bool IsValidPyScriptsRoot(string dir)
        {
            if (string.IsNullOrWhiteSpace(dir) || !Directory.Exists(dir))
            {
                return false;
            }
            return Directory.Exists(Path.Combine(dir, "custom_scripts")) ||
                   Directory.Exists(Path.Combine(dir, "supports"));
        }

        private static string ResolveTargetCpakDir()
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
            foreach (var year in new[] { "2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019" })
            {
                var cand = Path.Combine(sysDrive, $"AutoCAD Plant 3D {year} Content", "CPak Common");
                if (Directory.Exists(cand))
                {
                    return cand;
                }
            }

            return string.Empty;
        }

        private static string ResolveCatalogSourceDir(string srcScripts)
        {
            var localCat = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "P3dPyPad",
                "catalog");
            var asmDir = Path.GetDirectoryName(typeof(OneClickDeployService).Assembly.Location) ?? string.Empty;
            var bundleParent = Directory.GetParent(asmDir)?.FullName ?? string.Empty;
            var bundleCat1 = Path.Combine(asmDir, "catalog");
            var bundleCat2 = string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "catalog");
            var parentDir = Directory.GetParent(srcScripts.TrimEnd('\\', '/'))?.FullName ?? string.Empty;
            var siblingCpak = string.IsNullOrEmpty(parentDir) ? string.Empty : Path.Combine(parentDir, "CPak Common");

            foreach (var cand in new[] { localCat, bundleCat2, bundleCat1, siblingCpak })
            {
                if (!string.IsNullOrEmpty(cand) && Directory.Exists(cand))
                {
                    return cand;
                }
            }
            return string.Empty;
        }

        private static string ResolveSpecSourceDir(string srcScripts, string catalogSrc)
        {
            var localSpec = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "P3dPyPad",
                "specs");
            var asmDir = Path.GetDirectoryName(typeof(OneClickDeployService).Assembly.Location) ?? string.Empty;
            var bundleParent = Directory.GetParent(asmDir)?.FullName ?? string.Empty;
            var bundleSpec = string.IsNullOrEmpty(bundleParent) ? string.Empty : Path.Combine(bundleParent, "specs");
            var parentDir = Directory.GetParent(srcScripts.TrimEnd('\\', '/'))?.FullName ?? string.Empty;
            var siblingSpec = string.IsNullOrEmpty(parentDir)
                ? string.Empty
                : Path.Combine(parentDir, "Spec Sheets (等级库工作表)");

            foreach (var cand in new[] { localSpec, bundleSpec, siblingSpec, catalogSrc })
            {
                if (!string.IsNullOrEmpty(cand) && Directory.Exists(cand) &&
                    Directory.GetFiles(cand, "*.psp*").Length > 0)
                {
                    return cand;
                }
            }
            return string.Empty;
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

        private static string ResolveCurrentProjectSpecDir(Document doc, out object pipingPart)
        {
            pipingPart = null;

            // 方式 1：反射查询 PlantApplication.CurrentProject（兼容 Plant 3D 2019-2026）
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

            // 方式 2：从当前活动图纸路径向上探测 Project.xml + Spec Sheets
            if (doc != null && !string.IsNullOrEmpty(doc.Name) && File.Exists(doc.Name))
            {
                var dir = Path.GetDirectoryName(doc.Name);
                for (var depth = 0; depth < 6 && !string.IsNullOrEmpty(dir); depth++)
                {
                    if (File.Exists(Path.Combine(dir, "Project.xml")))
                    {
                        var specDir = Path.Combine(dir, "Spec Sheets");
                        if (Directory.Exists(specDir))
                        {
                            return specDir;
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

        private static void TryAttachSpecsToPipingProject(object pipingPart, string projectSpecDir)
        {
            if (pipingPart == null || string.IsNullOrEmpty(projectSpecDir)) return;
            try
            {
                var t = pipingPart.GetType();
                var addMethod = t.GetMethod("AddPnPSpecFile", new[] { typeof(string) });
                if (addMethod != null)
                {
                    foreach (var pspc in Directory.GetFiles(projectSpecDir, "P3dPyPadCustom*.pspc"))
                    {
                        try { addMethod.Invoke(pipingPart, new object[] { pspc }); } catch { }
                    }
                }
                var refreshMethod = t.GetMethod("CreateSpecItemsFromSpecFolder", Type.EmptyTypes);
                if (refreshMethod != null)
                {
                    try { refreshMethod.Invoke(pipingPart, null); } catch { }
                }
            }
            catch { }
        }

        private static int CopyScriptsFolder(string srcRoot, string dstRoot)
        {
            // 清理可能残留的原厂缓存目录，避免 PLANTREGISTERCUSTOMSCRIPTS 扫描失败
            foreach (var stale in new[] { "system_defaults", "_benchmarks", "cad_renders" })
            {
                var staleDir = Path.Combine(dstRoot, stale);
                if (Directory.Exists(staleDir))
                {
                    try { Directory.Delete(staleDir, true); } catch { }
                }
            }

            var copied = 0;
            foreach (var file in Directory.EnumerateFiles(srcRoot, "*", SearchOption.AllDirectories))
            {
                var rel = file.Substring(srcRoot.Length).TrimStart('\\', '/');
                if (rel.StartsWith("system_defaults", StringComparison.OrdinalIgnoreCase) ||
                    rel.StartsWith("_benchmarks", StringComparison.OrdinalIgnoreCase) ||
                    rel.StartsWith("cad_renders", StringComparison.OrdinalIgnoreCase) ||
                    rel.IndexOf("__pycache__", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    continue;
                }
                var ext = Path.GetExtension(file).ToLowerInvariant();
                if (ext == ".pyc" || ext == ".pyo" || ext == ".log" || ext == ".bak")
                {
                    continue;
                }

                var dstFile = Path.Combine(dstRoot, rel);
                var dstDir = Path.GetDirectoryName(dstFile);
                if (!string.IsNullOrEmpty(dstDir))
                {
                    Directory.CreateDirectory(dstDir);
                }
                File.Copy(file, dstFile, true);
                copied++;
            }
            return copied;
        }

        private static int CopyFilesByExtension(string srcDir, string dstDir, string[] extensions)
        {
            var copied = 0;
            foreach (var file in Directory.EnumerateFiles(srcDir, "*", SearchOption.TopDirectoryOnly))
            {
                var ext = Path.GetExtension(file).ToLowerInvariant();
                if (!extensions.Contains(ext))
                {
                    continue;
                }
                var dst = Path.Combine(dstDir, Path.GetFileName(file));
                File.Copy(file, dst, true);
                copied++;
            }
            return copied;
        }

        private static int RegisterEquipmentPeqx(string srcScripts, string targetEquipmentDir)
        {
            var eqSrcDir = Path.Combine(srcScripts, "custom_scripts", "06_equipment");
            if (!Directory.Exists(eqSrcDir))
            {
                return 0;
            }

            var registered = 0;
            foreach (var pyPath in Directory.EnumerateFiles(eqSrcDir, "*.py", SearchOption.TopDirectoryOnly))
            {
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

                var meta = ScriptParser.Parse(text);
                var shortDesc = !string.IsNullOrWhiteSpace(meta.TooltipShort)
                    ? meta.TooltipShort
                    : (ExtractRegexGroup(TooltipShortRegex, text) ?? stem);
                var longDesc = !string.IsNullOrWhiteSpace(meta.TooltipLong)
                    ? meta.TooltipLong
                    : (ExtractRegexGroup(TooltipLongRegex, text) ?? shortDesc);
                var subType = (stem.IndexOf("HORIZONTAL", StringComparison.OrdinalIgnoreCase) >= 0 ||
                               stem.IndexOf("SEPARATOR", StringComparison.OrdinalIgnoreCase) >= 0 ||
                               stem.IndexOf("KETTLE", StringComparison.OrdinalIgnoreCase) >= 0 ||
                               stem.IndexOf("AIR_COOLER", StringComparison.OrdinalIgnoreCase) >= 0 ||
                               stem.IndexOf("DRYER_ROTARY", StringComparison.OrdinalIgnoreCase) >= 0 ||
                               stem.IndexOf("DRYER_FLUID", StringComparison.OrdinalIgnoreCase) >= 0)
                    ? "H"
                    : "V";

                var peqxPath = Path.Combine(targetEquipmentDir, stem + ".peqx");
                var pngPath = Path.Combine(eqSrcDir, stem + "_iso.png");
                WriteEquipmentPeqx(peqxPath, stem, shortDesc, longDesc, subType, meta.Parameters, pngPath);
                registered++;
            }

            return registered;
        }

        private static string ExtractRegexGroup(Regex regex, string text)
        {
            var m = regex.Match(text);
            if (!m.Success) return null;
            return !string.IsNullOrEmpty(m.Groups[1].Value) ? m.Groups[1].Value : m.Groups[2].Value;
        }

        private static void WriteEquipmentPeqx(
            string peqxPath,
            string stem,
            string displayName,
            string tooltip,
            string subType,
            IReadOnlyList<ScriptParameter> parameters,
            string previewPngPath)
        {
            var paramNodes = new StringBuilder();
            foreach (var p in parameters)
            {
                if (string.Equals(p.TypeName, "STRING", StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }
                var val = string.IsNullOrWhiteSpace(p.DefaultText) ? "0" : p.DefaultText.Trim();
                var pDesc = SecurityElement.Escape(string.IsNullOrWhiteSpace(p.Tooltip) ? p.Name : p.Tooltip);
                paramNodes.AppendLine(
                    $"      <Parameter Name=\"{SecurityElement.Escape(p.Name)}\" Value=\"{SecurityElement.Escape(val)}\" Unit=\"mm\" Description=\"{pDesc}\" />");
            }

            var eqXml =
                "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n" +
                $"<EquipmentType Name=\"{SecurityElement.Escape(stem)}\" PartType=\"GeneralEquipment\" PartSubType=\"{subType}\" SubType=\"{subType}\">\n" +
                $"  <DisplayName>{SecurityElement.Escape(displayName)}</DisplayName>\n" +
                $"  <Tooltip>{SecurityElement.Escape(tooltip)}</Tooltip>\n" +
                $"  <Script>{SecurityElement.Escape(stem)}</Script>\n" +
                "  <Parameters>\n" +
                paramNodes.ToString() +
                "  </Parameters>\n" +
                "  <Nozzles>\n" +
                "    <NozzleInfo Name=\"N1\" Size=\"100\" PressureClass=\"150\" Facing=\"RF\" EndType=\"FL\" />\n" +
                "  </Nozzles>\n" +
                "</EquipmentType>\n";

            var variantsMap = $"{stem} = {stem}\n";

            if (File.Exists(peqxPath))
            {
                File.Delete(peqxPath);
            }

            using (var fs = new FileStream(peqxPath, FileMode.Create, FileAccess.Write))
            using (var za = new ZipArchive(fs, ZipArchiveMode.Create))
            {
                WriteZipEntry(za, "EquipmentType.xml", Encoding.UTF8.GetBytes(eqXml));
                WriteZipEntry(za, "variants.map", Encoding.UTF8.GetBytes(variantsMap));
                if (!string.IsNullOrEmpty(previewPngPath) && File.Exists(previewPngPath))
                {
                    WriteZipEntry(za, stem + "_640.png", File.ReadAllBytes(previewPngPath));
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
