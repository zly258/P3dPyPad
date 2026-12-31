using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace P3dPyPad
{
    /// <summary>
    /// 部署快照与无损回滚管理器：
    /// 每次执行 PYDEPLOY 写入 CPak Common 或项目 Spec Sheets 前，记录新增文件/目录，
    /// 并在首次覆盖既有文件前将其原始副本备份到 %LOCALAPPDATA%\P3dPyPad\deploy_backup\originals。
    /// 清单采用纯文本 TSV 格式（manifest.tsv），供插件内 PYROLLBACK 与 Inno Setup 卸载向导共同解析还原。
    /// </summary>
    internal sealed class DeploySnapshotStore
    {
        private static readonly UTF8Encoding Utf8NoBom = new UTF8Encoding(false);

        private readonly string _backupRoot;
        private readonly string _originalsDir;
        private readonly string _manifestPath;

        private readonly HashSet<string> _createdFiles = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private readonly List<string> _createdFileOrder = new List<string>();

        private readonly Dictionary<string, string> _backedUpFiles = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        private readonly List<string> _backedUpOrder = new List<string>();

        private readonly HashSet<string> _createdDirs = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private readonly List<string> _createdDirOrder = new List<string>();

        internal sealed class RollbackResult
        {
            public bool HasSnapshot { get; set; }
            public int RestoredFiles { get; set; }
            public int DeletedFiles { get; set; }
            public int RemovedDirs { get; set; }
            public int FailedCount { get; set; }
            public string ErrorMessage { get; set; }
        }

        private DeploySnapshotStore(string backupRoot)
        {
            _backupRoot = backupRoot;
            _originalsDir = Path.Combine(backupRoot, "originals");
            _manifestPath = Path.Combine(backupRoot, "manifest.tsv");
        }

        public static string DefaultBackupRoot => Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "P3dPyPad",
            "deploy_backup");

        public static string DefaultManifestPath => Path.Combine(DefaultBackupRoot, "manifest.tsv");

        public static bool HasActiveSnapshot()
        {
            return File.Exists(DefaultManifestPath) && new FileInfo(DefaultManifestPath).Length > 0;
        }

        public static DeploySnapshotStore LoadOrCreate()
        {
            var store = new DeploySnapshotStore(DefaultBackupRoot);
            store.LoadExisting();
            return store;
        }

        private void LoadExisting()
        {
            if (!File.Exists(_manifestPath))
            {
                return;
            }

            try
            {
                foreach (var rawLine in File.ReadAllLines(_manifestPath, Encoding.UTF8))
                {
                    if (string.IsNullOrWhiteSpace(rawLine)) continue;
                    var parts = rawLine.Split('\t');
                    if (parts.Length < 2) continue;

                    var kind = parts[0].Trim();
                    var target = parts[1].Trim();
                    if (string.IsNullOrEmpty(target)) continue;

                    if (string.Equals(kind, "FILE_CREATED", StringComparison.Ordinal))
                    {
                        if (_createdFiles.Add(target))
                        {
                            _createdFileOrder.Add(target);
                        }
                    }
                    else if (string.Equals(kind, "FILE_BACKUP", StringComparison.Ordinal) && parts.Length >= 3)
                    {
                        var backup = parts[2].Trim();
                        if (!string.IsNullOrEmpty(backup) && !_backedUpFiles.ContainsKey(target))
                        {
                            _backedUpFiles[target] = backup;
                            _backedUpOrder.Add(target);
                        }
                    }
                    else if (string.Equals(kind, "DIR_CREATED", StringComparison.Ordinal))
                    {
                        if (_createdDirs.Add(target))
                        {
                            _createdDirOrder.Add(target);
                        }
                    }
                }
            }
            catch
            {
            }
        }

        /// <summary>
        /// 确保目录存在；若目录（含逐级父目录）原先不存在，则按从父到子顺序记录以便回滚时逆序清理空目录。
        /// </summary>
        public void EnsureDirectory(string dirPath)
        {
            if (string.IsNullOrWhiteSpace(dirPath)) return;
            var full = Path.GetFullPath(dirPath).TrimEnd('\\', '/');
            if (Directory.Exists(full)) return;

            var missing = new Stack<string>();
            var cur = full;
            while (!string.IsNullOrEmpty(cur) && !Directory.Exists(cur))
            {
                missing.Push(cur);
                var parent = Directory.GetParent(cur)?.FullName;
                if (string.Equals(parent, cur, StringComparison.OrdinalIgnoreCase))
                {
                    break;
                }
                cur = parent;
            }

            Directory.CreateDirectory(full);

            while (missing.Count > 0)
            {
                var created = missing.Pop();
                if (_createdDirs.Add(created))
                {
                    _createdDirOrder.Add(created);
                }
            }
        }

        /// <summary>
        /// 登记明确属于 P3dPyPad 自有资产的目录（如 P3dPyPadCustom、CustomScripts\custom_scripts、CustomScripts\supports）。
        /// 即使是从旧版覆盖安装而来导致目录已存在，也记为 DIR_CREATED，以便还原/卸载时清理空目录。
        /// </summary>
        public void EnsureOwnedDirectory(string dirPath)
        {
            if (string.IsNullOrWhiteSpace(dirPath)) return;
            var full = Path.GetFullPath(dirPath).TrimEnd('\\', '/');
            if (!Directory.Exists(full))
            {
                EnsureDirectory(full);
                return;
            }
            if (_createdDirs.Add(full))
            {
                _createdDirOrder.Add(full);
            }
        }

        /// <summary>
        /// 写入明确属于 P3dPyPad 自有资产的文件（如 P3dPyPadCustom.*、custom_scripts/**、supports/**、EQ_*.peqx 等）。
        /// 即使覆盖安装时旧版 P3dPyPad 文件已存在，也直接登记为 FILE_CREATED，避免还原时倒退回旧版而非清理干净。
        /// </summary>
        public void PrepareOwnedFileWrite(string targetFilePath)
        {
            if (string.IsNullOrWhiteSpace(targetFilePath)) return;
            var full = Path.GetFullPath(targetFilePath);
            var parent = Path.GetDirectoryName(full);
            if (!string.IsNullOrEmpty(parent))
            {
                EnsureDirectory(parent);
                // 若父目录位于 P3dPyPad 自有子树（custom_scripts / supports / P3dPyPadCustom）内，
                // 即使是从旧版覆盖安装而来导致子目录已存在，也登记为 DIR_CREATED 以便回滚时彻底清理空目录。
                if (IsInsideOwnedSubtree(parent))
                {
                    EnsureOwnedDirectory(parent);
                }
            }
            if (_backedUpFiles.ContainsKey(full))
            {
                _backedUpFiles.Remove(full);
                _backedUpOrder.RemoveAll(x => string.Equals(x, full, StringComparison.OrdinalIgnoreCase));
            }
            if (_createdFiles.Add(full))
            {
                _createdFileOrder.Add(full);
            }
        }

        private static readonly string[] OwnedCategoryFolders = new[]{
            "p3d_flanges", "p3d_fittings", "p3d_valves", "p3d_instruments", "p3d_supports",
            "p3d_equipment", "p3d_specials", "p3d_shxi_lok", "p3d_cable_tray", "p3d_pe_sf", "p3d_pe_rk", "p3d_frp", "p3d_gf_hershey", "p3d_others",
            "法兰", "管件", "阀门", "仪表", "支吊架", "设备", "特殊件", "卡套", "其他"
        };

        /// <summary>判断文件是否由先前的 P3dPyPad 部署写入（记录在 FILE_CREATED 中）。</summary>
        public bool WasCreatedByP3dPyPad(string targetFilePath)
        {
            if (string.IsNullOrWhiteSpace(targetFilePath)) return false;
            var full = Path.GetFullPath(targetFilePath);
            return _createdFiles.Contains(full);
        }

        /// <summary>返回指定根目录下由先前 P3dPyPad 部署创建（记录在 FILE_CREATED 中）的文件快照列表。</summary>
        public List<string> GetCreatedFilesUnder(string rootDir)
        {
            var result = new List<string>();
            if (string.IsNullOrWhiteSpace(rootDir)) return result;
            var prefix = Path.GetFullPath(rootDir).TrimEnd('\\', '/') + Path.DirectorySeparatorChar;
            foreach (var f in _createdFileOrder)
            {
                if (f.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                {
                    result.Add(f);
                }
            }
            return result;
        }

        /// <summary>从 FILE_CREATED 清单移除已清理掉的旧部署文件记录。</summary>
        public void ForgetCreatedFile(string targetFilePath)
        {
            if (string.IsNullOrWhiteSpace(targetFilePath)) return;
            var full = Path.GetFullPath(targetFilePath);
            if (_createdFiles.Remove(full))
            {
                _createdFileOrder.RemoveAll(x => string.Equals(x, full, StringComparison.OrdinalIgnoreCase));
            }
        }

        /// <summary>
        /// 删除明确属于旧版 P3dPyPad 部署残留的自有文件（如旧版 custom_scripts/supports 子树或旧快照已登记文件）前调用：
        /// 不再把旧部署垃圾备份进 originals，避免 PYROLLBACK 时把旧残留错误还原出来。
        /// </summary>
        public void PrepareLegacyOwnedDelete(string targetFilePath)
        {
            if (string.IsNullOrWhiteSpace(targetFilePath)) return;
            var full = Path.GetFullPath(targetFilePath);
            if (_backedUpFiles.ContainsKey(full))
            {
                _backedUpFiles.Remove(full);
                _backedUpOrder.RemoveAll(x => string.Equals(x, full, StringComparison.OrdinalIgnoreCase));
            }
        }

        private static readonly string[] OwnedLibraryFolders = new[]
        {
            "P3dPyPadGB",
            "P3dPyPadASME",
            "P3dPyPadSpecialty",
            "P3dPyPadActuators",
            "P3dPyPadPE",
            "P3dPyPadSupports",
            "P3dPyPadZD2010",
            "P3dPyPadCustom",
            "P3dPyPad Pipes and Fittings Catalog",
            "P3dPyPad Valves Catalog",
            "P3dPyPadSHXI",
            "P3dPyPadCableTray",
            "P3dPyPadPESF",
            "P3dPyPadPERK",
            "P3dPyPadHGT21629",
            "P3dPyPadFRP",
            "P3dPyPadYLPVC",
            "P3dPyPadGF",
            "P3dPyPadHSCPVC"
        };

        private static bool IsInsideOwnedSubtree(string dirPath)
        {
            var norm = dirPath.Replace('/', '\\');
            if (norm.IndexOf(@"\custom_scripts\", StringComparison.OrdinalIgnoreCase) >= 0 ||
                norm.EndsWith(@"\custom_scripts", StringComparison.OrdinalIgnoreCase) ||
                norm.IndexOf(@"\supports\", StringComparison.OrdinalIgnoreCase) >= 0 ||
                norm.EndsWith(@"\supports", StringComparison.OrdinalIgnoreCase))
            {
                return true;
            }
            foreach (var libFolder in OwnedLibraryFolders)
            {
                var seg = @"\" + libFolder;
                if (norm.IndexOf(seg + @"\", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    norm.EndsWith(seg, StringComparison.OrdinalIgnoreCase))
                {
                    return true;
                }
            }
            foreach (var cat in OwnedCategoryFolders)
            {
                var seg = @"\CustomScripts\" + cat;
                if (norm.IndexOf(seg + "\\", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    norm.EndsWith(seg, StringComparison.OrdinalIgnoreCase))
                {
                    return true;
                }
            }
            return false;
        }

        /// <summary>
        /// 在写入或覆盖共享目标文件（如 variants.map、ScriptGroup.xml、PipingPart.xml）前调用：
        /// 若目标此前已在本快照中登记，保持原始登记不变（保证多次部署仍保留安装前初始状态）；
        /// 若目标已存在，先备份原文件；若目标不存在，登记为新增文件。
        /// </summary>
        public void PrepareFileWrite(string targetFilePath)
        {
            if (string.IsNullOrWhiteSpace(targetFilePath)) return;
            var full = Path.GetFullPath(targetFilePath);
            var parent = Path.GetDirectoryName(full);
            if (!string.IsNullOrEmpty(parent))
            {
                EnsureDirectory(parent);
            }

            if (_createdFiles.Contains(full) || _backedUpFiles.ContainsKey(full))
            {
                return;
            }

            if (File.Exists(full))
            {
                try
                {
                    Directory.CreateDirectory(_originalsDir);
                    var hash = ComputeShortHash(full.ToLowerInvariant());
                    var safeName = Path.GetFileName(full);
                    var backupPath = Path.Combine(_originalsDir, hash + "_" + safeName);
                    if (!File.Exists(backupPath))
                    {
                        File.Copy(full, backupPath, false);
                    }
                    _backedUpFiles[full] = backupPath;
                    _backedUpOrder.Add(full);
                }
                catch
                {
                }
            }
            else
            {
                if (_createdFiles.Add(full))
                {
                    _createdFileOrder.Add(full);
                }
            }
        }

        public void Save()
        {
            try
            {
                Directory.CreateDirectory(_backupRoot);
                var sb = new StringBuilder();
                foreach (var target in _backedUpOrder)
                {
                    if (_backedUpFiles.TryGetValue(target, out var backup))
                    {
                        sb.Append("FILE_BACKUP\t").Append(target).Append('\t').Append(backup).Append('\n');
                    }
                }
                foreach (var target in _createdFileOrder)
                {
                    sb.Append("FILE_CREATED\t").Append(target).Append('\n');
                }
                foreach (var dir in _createdDirOrder)
                {
                    sb.Append("DIR_CREATED\t").Append(dir).Append('\n');
                }
                File.WriteAllText(_manifestPath, sb.ToString(), Utf8NoBom);
            }
            catch
            {
            }
        }

        /// <summary>
        /// 按快照清单执行无损回滚：先还原被覆盖的原始文件，再删除新增文件，最后逆序清理新增空目录。
        /// </summary>
        public static RollbackResult Rollback()
        {
            var result = new RollbackResult();
            if (!HasActiveSnapshot())
            {
                result.HasSnapshot = false;
                return result;
            }

            result.HasSnapshot = true;
            var store = LoadOrCreate();

            // 1. 还原被覆盖的原厂/用户既有文件
            foreach (var target in store._backedUpOrder)
            {
                if (!store._backedUpFiles.TryGetValue(target, out var backup) || !File.Exists(backup))
                {
                    continue;
                }
                try
                {
                    var parent = Path.GetDirectoryName(target);
                    if (!string.IsNullOrEmpty(parent))
                    {
                        Directory.CreateDirectory(parent);
                    }
                    File.Copy(backup, target, true);
                    result.RestoredFiles++;
                }
                catch
                {
                    result.FailedCount++;
                }
            }

            // 2. 删除一键部署新增的文件
            foreach (var target in store._createdFileOrder)
            {
                if (!File.Exists(target)) continue;
                try
                {
                    File.Delete(target);
                    result.DeletedFiles++;
                }
                catch
                {
                    result.FailedCount++;
                }
            }

            // 3. 逆序清理一键部署新建的空目录（先清 __pycache__，不删除含用户自建文件的目录）
            for (var i = store._createdDirOrder.Count - 1; i >= 0; i--)
            {
                var dir = store._createdDirOrder[i];
                if (!Directory.Exists(dir)) continue;
                try
                {
                    var pycache = Path.Combine(dir, "__pycache__");
                    if (Directory.Exists(pycache))
                    {
                        try { Directory.Delete(pycache, true); } catch { }
                    }
                    if (Directory.GetFiles(dir).Length == 0 && Directory.GetDirectories(dir).Length == 0)
                    {
                        Directory.Delete(dir, false);
                        result.RemovedDirs++;
                    }
                }
                catch
                {
                }
            }

            // 全部成功时清理快照目录，避免重复回滚
            if (result.FailedCount == 0)
            {
                try
                {
                    if (File.Exists(store._manifestPath)) File.Delete(store._manifestPath);
                    if (Directory.Exists(store._originalsDir)) Directory.Delete(store._originalsDir, true);
                }
                catch
                {
                }
            }

            return result;
        }

        private static string ComputeShortHash(string text)
        {
            using (var sha = SHA256.Create())
            {
                var bytes = sha.ComputeHash(Utf8NoBom.GetBytes(text ?? string.Empty));
                var sb = new StringBuilder(12);
                for (var i = 0; i < 6; i++)
                {
                    sb.Append(bytes[i].ToString("x2"));
                }
                return sb.ToString();
            }
        }
    }
}
