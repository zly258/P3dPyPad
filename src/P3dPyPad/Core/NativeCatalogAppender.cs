using System;
using System.Collections.Generic;
using System.Data;
using System.Data.Common;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;

namespace P3dPyPad
{
    /// <summary>
    /// 原厂元件库 / 等级库幂等追加器（基于标准 ADO.NET <see cref="DbConnection"/>）。
    ///
    /// 为什么不直接静态引用 System.Data.SQLite.dll：
    ///   Plant 3D 2019 自带 System.Data.SQLite 1.0.65.0，2026 自带 1.0.119.0 + SQLite.Interop.dll，
    ///   强命名版本号不一致；直接 Private=false 引用在 .NET Framework 下会触发 FileLoadException，
    ///   Private=true 打包又会与宿主原生 Interop 冲突。
    ///   这里仅在创建连接实例时定位宿主已加载的 SQLiteConnection（1 行），后续全部使用
    ///   System.Data.Common 标准强类型接口（DbConnection / DbCommand / DbDataReader / DbTransaction），
    ///   做到零方法反射且全版本（2019–2027）兼容。
    ///
    /// 零重复幂等保证：
    ///   每次写入前自动备份目标库，在单个事务内按 ContentGeometryTemplate 与 SizeRecordId
    ///   仅清理本插件同名模板的旧行（绝不触碰原厂其他零件），再按目标库 MAX(PnPID)+1 分配新 ID 写入，
    ///   并同步更新 PnPSys_PnPBase_PnPID / sqlite_sequence，重复执行 N 次行数保持不变。
    /// </summary>
    internal static class NativeCatalogAppender
    {
        private static Type _cachedSqliteConnType;

        internal sealed class AppendResult
        {
            public bool Success { get; set; }
            public int TemplateCount { get; set; }
            public int RemovedRows { get; set; }
            public int InsertedRows { get; set; }
            public int ThumbFilesCopied { get; set; }
            public string BackupPath { get; set; } = string.Empty;
            public string ErrorMessage { get; set; } = string.Empty;
        }

        private static Type ResolveSqliteConnectionType()
        {
            if (_cachedSqliteConnType != null) return _cachedSqliteConnType;

            try
            {
                foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
                {
                    var name = asm.GetName().Name ?? string.Empty;
                    if (name.IndexOf("System.Data.SQLite", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        var t = asm.GetType("System.Data.SQLite.SQLiteConnection", false);
                        if (t != null && typeof(DbConnection).IsAssignableFrom(t))
                        {
                            _cachedSqliteConnType = t;
                            return t;
                        }
                    }
                }

                var baseDir = AppDomain.CurrentDomain.BaseDirectory ?? string.Empty;
                var dll = Path.Combine(baseDir, "System.Data.SQLite.dll");
                if (File.Exists(dll))
                {
                    var asm = Assembly.LoadFrom(dll);
                    var t = asm.GetType("System.Data.SQLite.SQLiteConnection", false);
                    if (t != null && typeof(DbConnection).IsAssignableFrom(t))
                    {
                        _cachedSqliteConnType = t;
                        return t;
                    }
                }
            }
            catch
            {
            }
            return null;
        }

        private static DbConnection OpenConnection(string dbPath, bool readOnly)
        {
            var connType = ResolveSqliteConnectionType();
            if (connType == null)
            {
                throw new InvalidOperationException("未找到宿主进程的 System.Data.SQLite.dll，无法读写 SQLite 库。");
            }

            DbConnection conn;
            if (readOnly)
            {
                var cs = "Data Source=" + dbPath + ";Read Only=True;Version=3;";
                try
                {
                    conn = (DbConnection)Activator.CreateInstance(connType, new object[] { cs });
                    conn.Open();
                }
                catch
                {
                    // 部分旧版 SQLite (如 1.0.65) 在特殊路径下对 Read Only 关键字敏感，回退标准只读打开
                    var fallbackCs = "Data Source=" + dbPath + ";Version=3;";
                    conn = (DbConnection)Activator.CreateInstance(connType, new object[] { fallbackCs });
                    conn.Open();
                }
            }
            else
            {
                var cs = "Data Source=" + dbPath + ";Version=3;";
                conn = (DbConnection)Activator.CreateInstance(connType, new object[] { cs });
                conn.Open();
                // 尽力设置锁等待超时，降低与 Spec Editor/Plant 3D 短暂并发锁冲突概率
                try
                {
                    using (var cmd = conn.CreateCommand())
                    {
                        cmd.CommandText = "PRAGMA busy_timeout=5000";
                        cmd.ExecuteNonQuery();
                    }
                }
                catch { }
            }
            return conn;
        }

        /// <summary>只读获取库的 RepositoryDescriptor.ContentType（如 Standard / Pipe Supports / Supports / Equipment）。</summary>
        public static string ReadContentType(string dbPath)
        {
            if (string.IsNullOrEmpty(dbPath) || !File.Exists(dbPath)) return string.Empty;
            try
            {
                using (var conn = OpenConnection(dbPath, readOnly: true))
                using (var cmd = conn.CreateCommand())
                {
                    cmd.CommandText = "SELECT ContentType FROM RepositoryDescriptor LIMIT 1";
                    var val = cmd.ExecuteScalar();
                    return val == null || val == DBNull.Value ? string.Empty : Convert.ToString(val, CultureInfo.InvariantCulture)?.Trim() ?? string.Empty;
                }
            }
            catch
            {
                return string.Empty;
            }
        }

        /// <summary>
        /// 按 ContentGeometryTemplate 将 sourceDbPath 的全部零件幂等追加到 targetDbPath。
        /// 支持可选 catalogIdOverride（如追加至 PipeSupportsSpec.pspc 时统一指向 SUPPORTS Catalog metric）。
        /// </summary>
        public static AppendResult AppendByTemplate(
            string sourceDbPath,
            string targetDbPath,
            string backupDir,
            string catalogIdOverride = null,
            string sourceThumbDir = null,
            string targetThumbDir = null)
        {
            var res = new AppendResult();
            if (string.IsNullOrEmpty(sourceDbPath) || !File.Exists(sourceDbPath))
            {
                res.ErrorMessage = "源库不存在：" + sourceDbPath;
                return res;
            }
            if (string.IsNullOrEmpty(targetDbPath) || !File.Exists(targetDbPath))
            {
                res.ErrorMessage = "目标原厂库不存在：" + targetDbPath;
                return res;
            }
            try
            {
                if ((File.GetAttributes(targetDbPath) & FileAttributes.ReadOnly) != 0)
                {
                    res.ErrorMessage = "目标原厂库为只读文件，请先取消只读属性或关闭占用程序：" + targetDbPath;
                    return res;
                }
            }
            catch { }

            try
            {
                // 1. 只读加载源库零件数据与模板清单
                List<string> srcTemplates;
                HashSet<string> srcSizeRecordIds;
                List<long> srcPartIds;
                Dictionary<string, List<string>> srcColsByTable;
                Dictionary<string, List<object[]>> srcRowsByTable;
                List<long> srcPortIds;
                List<Tuple<long, long>> srcPartPorts; // (Part, Port)

                using (var src = OpenConnection(sourceDbPath, readOnly: true))
                {
                    var srcTables = GetTableNames(src);
                    if (!srcTables.Contains("PnPBase") || !srcTables.Contains("EngineeringItems"))
                    {
                        res.ErrorMessage = "源库缺少 PnPBase 或 EngineeringItems 表：" + Path.GetFileName(sourceDbPath);
                        return res;
                    }

                    srcTemplates = ReadDistinctTemplates(src);
                    if (srcTemplates.Count == 0)
                    {
                        res.Success = true;
                        return res;
                    }
                    res.TemplateCount = srcTemplates.Count;

                    srcColsByTable = new Dictionary<string, List<string>>(StringComparer.OrdinalIgnoreCase);
                    srcRowsByTable = new Dictionary<string, List<object[]>>(StringComparer.OrdinalIgnoreCase);

                    // 读取全部工程零件 PnPID 与 SizeRecordId
                    srcPartIds = new List<long>();
                    srcSizeRecordIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    var eiCols = GetColumns(src, "EngineeringItems");
                    int srIdx = eiCols.FindIndex(c => string.Equals(c, "SizeRecordId", StringComparison.OrdinalIgnoreCase));
                    int pnpIdx = eiCols.FindIndex(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase));
                    int tplIdx = eiCols.FindIndex(c => string.Equals(c, "ContentGeometryTemplate", StringComparison.OrdinalIgnoreCase));
                    if (pnpIdx < 0 || tplIdx < 0)
                    {
                        res.ErrorMessage = "源库 EngineeringItems 缺少 PnPID 或 ContentGeometryTemplate 列。";
                        return res;
                    }

                    var eiRows = ReadTableRows(src, "EngineeringItems", eiCols, "WHERE ContentGeometryTemplate IS NOT NULL AND TRIM(ContentGeometryTemplate) != ''");
                    var partIdSet = new HashSet<long>();
                    foreach (var row in eiRows)
                    {
                        var pid = Convert.ToInt64(row[pnpIdx], CultureInfo.InvariantCulture);
                        srcPartIds.Add(pid);
                        partIdSet.Add(pid);
                        if (srIdx >= 0 && row[srIdx] != null && row[srIdx] != DBNull.Value)
                        {
                            var sr = Convert.ToString(row[srIdx], CultureInfo.InvariantCulture);
                            if (!string.IsNullOrEmpty(sr)) srcSizeRecordIds.Add(sr);
                        }
                    }
                    srcColsByTable["EngineeringItems"] = eiCols;
                    srcRowsByTable["EngineeringItems"] = eiRows;

                    // 读取 Port 与 PartPort（支吊架单端口库无此表，自动跳过）
                    srcPortIds = new List<long>();
                    srcPartPorts = new List<Tuple<long, long>>();
                    var portIdSet = new HashSet<long>();
                    if (srcTables.Contains("PartPort") && srcTables.Contains("Port"))
                    {
                        var ppCols = GetColumns(src, "PartPort");
                        var ppRows = ReadTableRows(src, "PartPort", ppCols, null);
                        int ppPartIdx = ppCols.FindIndex(c => string.Equals(c, "Part", StringComparison.OrdinalIgnoreCase));
                        int ppPortIdx = ppCols.FindIndex(c => string.Equals(c, "Port", StringComparison.OrdinalIgnoreCase));
                        var keptPp = new List<object[]>();
                        foreach (var r in ppRows)
                        {
                            var partId = Convert.ToInt64(r[ppPartIdx], CultureInfo.InvariantCulture);
                            var portId = Convert.ToInt64(r[ppPortIdx], CultureInfo.InvariantCulture);
                            if (partIdSet.Contains(partId))
                            {
                                keptPp.Add(r);
                                srcPartPorts.Add(Tuple.Create(partId, portId));
                                if (portIdSet.Add(portId)) srcPortIds.Add(portId);
                            }
                        }
                        srcColsByTable["PartPort"] = ppCols;
                        srcRowsByTable["PartPort"] = keptPp;

                        var portCols = GetColumns(src, "Port");
                        var portRows = ReadTableRows(src, "Port", portCols, null)
                            .Where(r => portIdSet.Contains(Convert.ToInt64(r[0], CultureInfo.InvariantCulture)))
                            .ToList();
                        srcColsByTable["Port"] = portCols;
                        srcRowsByTable["Port"] = portRows;
                    }

                    // 读取 PnPBase（仅保留本次需要追加的零件及端口）
                    var baseCols = GetColumns(src, "PnPBase");
                    int baseIdIdx = baseCols.FindIndex(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase));
                    var baseRows = ReadTableRows(src, "PnPBase", baseCols, null)
                        .Where(r =>
                        {
                            var id = Convert.ToInt64(r[baseIdIdx], CultureInfo.InvariantCulture);
                            return partIdSet.Contains(id) || portIdSet.Contains(id);
                        })
                        .ToList();
                    srcColsByTable["PnPBase"] = baseCols;
                    srcRowsByTable["PnPBase"] = baseRows;

                    // 读取类别子类表（PipeRunComponent / Support / Nozzle / Flange / Valve / ...）
                    var skipTables = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
                    {
                        "PnPBase", "EngineeringItems", "Port", "PartPort",
                        "RepositoryDescriptor", "PnPDatabase", "PnPTables", "PnPTombstone",
                        "PnPProperties", "PnPRelationshipTypes", "PnPRoleTypes",
                        "PnPRelationshipProperties", "PnPTableAttributes", "PnPColumnAttributes",
                        "PnPRowRelations", "PnPIndexes", "PnPIndexColumns",
                        "PnPSys_PnPBase_PnPID", "PnPSys_RelationshipSystem_PnPID",
                        "sqlite_sequence", "MigratePartSizeRecordIds"
                    };
                    foreach (var tbl in srcTables)
                    {
                        if (skipTables.Contains(tbl)) continue;
                        var cols = GetColumns(src, tbl);
                        int idIdx = cols.FindIndex(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase));
                        if (idIdx < 0) continue;
                        var rows = ReadTableRows(src, tbl, cols, null)
                            .Where(r => partIdSet.Contains(Convert.ToInt64(r[idIdx], CultureInfo.InvariantCulture)))
                            .ToList();
                        if (rows.Count > 0)
                        {
                            srcColsByTable[tbl] = cols;
                            srcRowsByTable[tbl] = rows;
                        }
                    }
                }

                // 2. 写入前自动备份目标原厂库（同一次运行只备份一份，不覆盖已有备份）
                if (!string.IsNullOrEmpty(backupDir))
                {
                    Directory.CreateDirectory(backupDir);
                    var bkPath = Path.Combine(backupDir, Path.GetFileName(targetDbPath));
                    if (!File.Exists(bkPath))
                    {
                        File.Copy(targetDbPath, bkPath, false);
                    }
                    res.BackupPath = bkPath;
                }

                // 3. 在单个事务内按模板幂等删除旧行 + 重新分配 PnPID 插入新行
                using (var dst = OpenConnection(targetDbPath, readOnly: false))
                {
                    var dstTables = GetTableNames(dst);
                    using (var tx = dst.BeginTransaction())
                    {
                        try
                        {
                            // 3a. 找出目标库中与本次模板重名（或 SizeRecordId 冲突）的旧零件行
                            var oldPartIds = FindExistingPartIds(dst, tx, srcTemplates, srcSizeRecordIds);
                            res.RemovedRows = oldPartIds.Count;
                            if (oldPartIds.Count > 0)
                            {
                                DeleteExistingParts(dst, tx, dstTables, oldPartIds);
                            }

                            // 3b. 计算目标库安全起始 PnPID（避免与任何原厂记录冲突）
                            long nextId = GetNextBaseId(dst, tx, dstTables);
                            var idMap = new Dictionary<long, long>();
                            foreach (var row in srcRowsByTable["PnPBase"])
                            {
                                var cols = srcColsByTable["PnPBase"];
                                int idx = cols.FindIndex(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase));
                                var oldId = Convert.ToInt64(row[idx], CultureInfo.InvariantCulture);
                                idMap[oldId] = nextId++;
                            }

                            // 3c. 插入 PnPBase
                            InsertMappedRows(dst, tx, "PnPBase", srcColsByTable["PnPBase"], GetColumns(dst, "PnPBase"),
                                srcRowsByTable["PnPBase"], idMap, null, null);

                            // 3d. 插入 EngineeringItems（支持可选覆写 CatalogId）
                            InsertMappedRows(dst, tx, "EngineeringItems", srcColsByTable["EngineeringItems"], GetColumns(dst, "EngineeringItems"),
                                srcRowsByTable["EngineeringItems"], idMap, null, catalogIdOverride);
                            res.InsertedRows = srcRowsByTable["EngineeringItems"].Count;

                            // 3e. 插入各类别子表（只写入目标库已存在的表和共有列）
                            foreach (var kv in srcRowsByTable)
                            {
                                if (string.Equals(kv.Key, "PnPBase", StringComparison.OrdinalIgnoreCase) ||
                                    string.Equals(kv.Key, "EngineeringItems", StringComparison.OrdinalIgnoreCase) ||
                                    string.Equals(kv.Key, "Port", StringComparison.OrdinalIgnoreCase) ||
                                    string.Equals(kv.Key, "PartPort", StringComparison.OrdinalIgnoreCase))
                                {
                                    continue;
                                }
                                if (!dstTables.Contains(kv.Key)) continue;
                                InsertMappedRows(dst, tx, kv.Key, srcColsByTable[kv.Key], GetColumns(dst, kv.Key),
                                    kv.Value, idMap, null, null);
                            }

                            // 3f. 若目标库与源库均含 Port / PartPort，则同步写入多端口拓扑与关系
                            if (srcRowsByTable.ContainsKey("Port") && dstTables.Contains("Port") &&
                                srcRowsByTable.ContainsKey("PartPort") && dstTables.Contains("PartPort"))
                            {
                                InsertMappedRows(dst, tx, "Port", srcColsByTable["Port"], GetColumns(dst, "Port"),
                                    srcRowsByTable["Port"], idMap, null, null);
                                InsertPartPorts(dst, tx, dstTables, idMap, srcPartPorts);
                            }

                            // 3g. 同步更新 PnPSys_PnPBase_PnPID 与 sqlite_sequence 防止后续在 Spec Editor 内 ID 冲突
                            SyncSequenceTables(dst, tx, dstTables, nextId);

                            tx.Commit();
                        }
                        catch
                        {
                            try { tx.Rollback(); } catch { }
                            throw;
                        }
                    }

                    // 3h. 完整性校验（异常时自动从备份尽力回滚，确保不损坏原厂库）
                    using (var icCmd = dst.CreateCommand())
                    {
                        icCmd.CommandText = "PRAGMA integrity_check";
                        var ic = Convert.ToString(icCmd.ExecuteScalar(), CultureInfo.InvariantCulture) ?? string.Empty;
                        if (!string.Equals(ic, "ok", StringComparison.OrdinalIgnoreCase))
                        {
                            res.ErrorMessage = "目标库写入后 integrity_check 失败：" + ic + "（备份位于 " + res.BackupPath + "）";
                            TryRestoreFromBackup(res.BackupPath, targetDbPath);
                            return res;
                        }
                    }
                }

                // 4. 合并四档缩略图目录（按文件名覆盖，不删原厂缩略图；单张被锁时跳过不中断）
                if (!string.IsNullOrEmpty(sourceThumbDir) && Directory.Exists(sourceThumbDir) && !string.IsNullOrEmpty(targetThumbDir))
                {
                    foreach (var sz in new[] { "32", "64", "200", "640" })
                    {
                        var sDir = Path.Combine(sourceThumbDir, sz);
                        if (!Directory.Exists(sDir)) continue;
                        try
                        {
                            var dDir = Path.Combine(targetThumbDir, sz);
                            Directory.CreateDirectory(dDir);
                            foreach (var png in Directory.EnumerateFiles(sDir, "*.png", SearchOption.TopDirectoryOnly))
                            {
                                try
                                {
                                    File.Copy(png, Path.Combine(dDir, Path.GetFileName(png)), true);
                                    res.ThumbFilesCopied++;
                                }
                                catch { }
                            }
                        }
                        catch { }
                    }
                }

                res.Success = true;
                return res;
            }
            catch (Exception ex)
            {
                res.ErrorMessage = ex.GetBaseException().Message
                    + (string.IsNullOrEmpty(res.BackupPath) ? string.Empty : "（原厂备份：" + res.BackupPath + "）");
                return res;
            }
        }

        private static void TryRestoreFromBackup(string backupPath, string targetDbPath)
        {
            if (string.IsNullOrEmpty(backupPath) || !File.Exists(backupPath)) return;
            try { File.Copy(backupPath, targetDbPath, true); } catch { }
        }

        private static HashSet<string> GetTableNames(DbConnection conn)
        {
            var set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            using (var cmd = conn.CreateCommand())
            {
                cmd.CommandText = "SELECT name FROM sqlite_master WHERE type='table'";
                using (var rdr = cmd.ExecuteReader())
                {
                    while (rdr.Read())
                    {
                        if (!rdr.IsDBNull(0)) set.Add(rdr.GetString(0));
                    }
                }
            }
            return set;
        }

        private static List<string> GetColumns(DbConnection conn, string table)
        {
            var list = new List<string>();
            using (var cmd = conn.CreateCommand())
            {
                cmd.CommandText = "PRAGMA table_info(\"" + table.Replace("\"", "\"\"") + "\")";
                using (var rdr = cmd.ExecuteReader())
                {
                    while (rdr.Read())
                    {
                        if (!rdr.IsDBNull(1)) list.Add(rdr.GetString(1));
                    }
                }
            }
            return list;
        }

        private static List<string> ReadDistinctTemplates(DbConnection conn)
        {
            var list = new List<string>();
            using (var cmd = conn.CreateCommand())
            {
                cmd.CommandText =
                    "SELECT DISTINCT ContentGeometryTemplate FROM EngineeringItems " +
                    "WHERE ContentGeometryTemplate IS NOT NULL AND TRIM(ContentGeometryTemplate) != ''";
                using (var rdr = cmd.ExecuteReader())
                {
                    while (rdr.Read())
                    {
                        if (!rdr.IsDBNull(0)) list.Add(rdr.GetString(0).Trim());
                    }
                }
            }
            return list;
        }

        private static List<object[]> ReadTableRows(DbConnection conn, string table, List<string> cols, string whereClause)
        {
            var rows = new List<object[]>();
            var colSql = string.Join(", ", cols.Select(c => "\"" + c.Replace("\"", "\"\"") + "\""));
            using (var cmd = conn.CreateCommand())
            {
                cmd.CommandText = "SELECT " + colSql + " FROM \"" + table.Replace("\"", "\"\"") + "\"" +
                    (string.IsNullOrEmpty(whereClause) ? string.Empty : " " + whereClause);
                using (var rdr = cmd.ExecuteReader())
                {
                    while (rdr.Read())
                    {
                        var vals = new object[cols.Count];
                        rdr.GetValues(vals);
                        rows.Add(vals);
                    }
                }
            }
            return rows;
        }

        private static List<long> FindExistingPartIds(DbConnection dst, DbTransaction tx, List<string> templates, HashSet<string> sizeRecordIds)
        {
            var ids = new HashSet<long>();
            // 分批 IN 查询（SQLite 默认最多 999 个参数）
            foreach (var chunk in Chunk(templates, 400))
            {
                using (var cmd = dst.CreateCommand())
                {
                    cmd.Transaction = tx;
                    var marks = new List<string>();
                    for (int i = 0; i < chunk.Count; i++)
                    {
                        var p = cmd.CreateParameter();
                        p.ParameterName = "@t" + i;
                        p.Value = chunk[i];
                        cmd.Parameters.Add(p);
                        marks.Add(p.ParameterName);
                    }
                    cmd.CommandText = "SELECT PnPID FROM EngineeringItems WHERE ContentGeometryTemplate IN (" + string.Join(",", marks) + ")";
                    using (var rdr = cmd.ExecuteReader())
                    {
                        while (rdr.Read())
                        {
                            if (!rdr.IsDBNull(0)) ids.Add(rdr.GetInt64(0));
                        }
                    }
                }
            }

            if (sizeRecordIds.Count > 0 && GetColumns(dst, "EngineeringItems").Any(c => string.Equals(c, "SizeRecordId", StringComparison.OrdinalIgnoreCase)))
            {
                foreach (var chunk in Chunk(sizeRecordIds.ToList(), 400))
                {
                    using (var cmd = dst.CreateCommand())
                    {
                        cmd.Transaction = tx;
                        var marks = new List<string>();
                        for (int i = 0; i < chunk.Count; i++)
                        {
                            var p = cmd.CreateParameter();
                            p.ParameterName = "@s" + i;
                            p.Value = chunk[i];
                            cmd.Parameters.Add(p);
                            marks.Add(p.ParameterName);
                        }
                        cmd.CommandText = "SELECT PnPID FROM EngineeringItems WHERE SizeRecordId IN (" + string.Join(",", marks) + ")";
                        using (var rdr = cmd.ExecuteReader())
                        {
                            while (rdr.Read())
                            {
                                if (!rdr.IsDBNull(0)) ids.Add(rdr.GetInt64(0));
                            }
                        }
                    }
                }
            }

            return ids.ToList();
        }

        private static void DeleteExistingParts(DbConnection dst, DbTransaction tx, HashSet<string> dstTables, List<long> oldPartIds)
        {
            var oldPortIds = new List<long>();
            if (dstTables.Contains("PartPort"))
            {
                foreach (var chunk in Chunk(oldPartIds, 400))
                {
                    var inSql = string.Join(",", chunk);
                    using (var cmd = dst.CreateCommand())
                    {
                        cmd.Transaction = tx;
                        cmd.CommandText = "SELECT Port FROM PartPort WHERE Part IN (" + inSql + ")";
                        using (var rdr = cmd.ExecuteReader())
                        {
                            while (rdr.Read())
                            {
                                if (!rdr.IsDBNull(0)) oldPortIds.Add(rdr.GetInt64(0));
                            }
                        }
                    }
                    ExecNonQuery(dst, tx, "DELETE FROM PartPort WHERE Part IN (" + inSql + ")");
                }
            }

            var allBaseIds = new HashSet<long>(oldPartIds);
            foreach (var pid in oldPortIds) allBaseIds.Add(pid);
            var idList = allBaseIds.ToList();

            if (dstTables.Contains("PnPRowRelations"))
            {
                var relCols = GetColumns(dst, "PnPRowRelations");
                var rowIdCol = relCols.FirstOrDefault(c => string.Equals(c, "RowId", StringComparison.OrdinalIgnoreCase));
                if (!string.IsNullOrEmpty(rowIdCol))
                {
                    foreach (var chunk in Chunk(idList, 400))
                    {
                        var inSql = string.Join(",", chunk);
                        ExecNonQuery(dst, tx, "DELETE FROM PnPRowRelations WHERE \"" + rowIdCol + "\" IN (" + inSql + ")");
                    }
                }
            }

            // 删除所有含 PnPID 列的类别表旧行
            var skip = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
            {
                "PnPBase", "RepositoryDescriptor", "PnPDatabase", "PnPTables", "PnPTombstone",
                "PnPProperties", "PnPRelationshipTypes", "PnPRoleTypes",
                "PnPRelationshipProperties", "PnPTableAttributes", "PnPColumnAttributes",
                "PnPRowRelations", "PnPIndexes", "PnPIndexColumns",
                "PnPSys_PnPBase_PnPID", "PnPSys_RelationshipSystem_PnPID",
                "sqlite_sequence", "MigratePartSizeRecordIds", "PartPort"
            };
            foreach (var tbl in dstTables)
            {
                if (skip.Contains(tbl)) continue;
                var cols = GetColumns(dst, tbl);
                if (!cols.Any(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase))) continue;
                foreach (var chunk in Chunk(idList, 400))
                {
                    ExecNonQuery(dst, tx, "DELETE FROM \"" + tbl.Replace("\"", "\"\"") + "\" WHERE PnPID IN (" + string.Join(",", chunk) + ")");
                }
            }

            foreach (var chunk in Chunk(idList, 400))
            {
                ExecNonQuery(dst, tx, "DELETE FROM PnPBase WHERE PnPID IN (" + string.Join(",", chunk) + ")");
            }
        }

        private static long GetNextBaseId(DbConnection dst, DbTransaction tx, HashSet<string> dstTables)
        {
            long maxId = 1;
            using (var cmd = dst.CreateCommand())
            {
                cmd.Transaction = tx;
                cmd.CommandText = "SELECT COALESCE(MAX(PnPID), 0) FROM PnPBase";
                maxId = Math.Max(maxId, Convert.ToInt64(cmd.ExecuteScalar(), CultureInfo.InvariantCulture));
            }
            if (dstTables.Contains("PnPSys_PnPBase_PnPID"))
            {
                var seqCol = ResolveSequenceColumn(dst, tx, "PnPSys_PnPBase_PnPID");
                if (!string.IsNullOrEmpty(seqCol))
                {
                    using (var cmd = dst.CreateCommand())
                    {
                        cmd.Transaction = tx;
                        cmd.CommandText = "SELECT COALESCE(MAX(\"" + seqCol + "\"), 0) FROM PnPSys_PnPBase_PnPID";
                        maxId = Math.Max(maxId, Convert.ToInt64(cmd.ExecuteScalar(), CultureInfo.InvariantCulture));
                    }
                }
            }
            if (dstTables.Contains("sqlite_sequence"))
            {
                using (var cmd = dst.CreateCommand())
                {
                    cmd.Transaction = tx;
                    cmd.CommandText = "SELECT COALESCE(MAX(seq), 0) FROM sqlite_sequence WHERE name='PnPSys_PnPBase_PnPID'";
                    var val = cmd.ExecuteScalar();
                    if (val != null && val != DBNull.Value)
                        maxId = Math.Max(maxId, Convert.ToInt64(val, CultureInfo.InvariantCulture));
                }
            }
            return maxId + 1;
        }

        private static void InsertMappedRows(
            DbConnection dst,
            DbTransaction tx,
            string table,
            List<string> srcCols,
            List<string> dstCols,
            List<object[]> rows,
            Dictionary<long, long> idMap,
            Dictionary<string, object> unused,
            string catalogIdOverride)
        {
            if (rows == null || rows.Count == 0) return;

            var dstSet = new HashSet<string>(dstCols, StringComparer.OrdinalIgnoreCase);
            var commonCols = new List<string>();
            var srcIndices = new List<int>();
            for (int i = 0; i < srcCols.Count; i++)
            {
                if (dstSet.Contains(srcCols[i]))
                {
                    commonCols.Add(srcCols[i]);
                    srcIndices.Add(i);
                }
            }
            if (commonCols.Count == 0) return;

            int pnpOutIdx = commonCols.FindIndex(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase));
            int catOutIdx = string.IsNullOrEmpty(catalogIdOverride)
                ? -1
                : commonCols.FindIndex(c => string.Equals(c, "CatalogId", StringComparison.OrdinalIgnoreCase));

            var colList = string.Join(",", commonCols.Select(c => "\"" + c.Replace("\"", "\"\"") + "\""));
            var paramList = string.Join(",", commonCols.Select((_, i) => "@p" + i));
            using (var cmd = dst.CreateCommand())
            {
                cmd.Transaction = tx;
                cmd.CommandText = "INSERT INTO \"" + table.Replace("\"", "\"\"") + "\" (" + colList + ") VALUES (" + paramList + ")";
                var parms = new DbParameter[commonCols.Count];
                for (int i = 0; i < commonCols.Count; i++)
                {
                    var p = cmd.CreateParameter();
                    p.ParameterName = "@p" + i;
                    cmd.Parameters.Add(p);
                    parms[i] = p;
                }
                // 兼容旧版 System.Data.SQLite (1.0.65.0) 对无参数值 Prepare() 的偶发异常
                try { cmd.Prepare(); } catch { }

                foreach (var row in rows)
                {
                    for (int i = 0; i < commonCols.Count; i++)
                    {
                        var val = row[srcIndices[i]];
                        if (i == pnpOutIdx && val != null && val != DBNull.Value)
                        {
                            var oldId = Convert.ToInt64(val, CultureInfo.InvariantCulture);
                            val = idMap.ContainsKey(oldId) ? idMap[oldId] : oldId;
                        }
                        else if (i == catOutIdx)
                        {
                            val = catalogIdOverride;
                        }
                        parms[i].Value = val ?? DBNull.Value;
                    }
                    cmd.ExecuteNonQuery();
                }
            }
        }

        private static void InsertPartPorts(
            DbConnection dst,
            DbTransaction tx,
            HashSet<string> dstTables,
            Dictionary<long, long> idMap,
            List<Tuple<long, long>> srcPartPorts)
        {
            if (srcPartPorts.Count == 0) return;

            long nextRelId = 1;
            if (dstTables.Contains("PnPSys_RelationshipSystem_PnPID"))
            {
                var relSeqCol = ResolveSequenceColumn(dst, tx, "PnPSys_RelationshipSystem_PnPID");
                if (!string.IsNullOrEmpty(relSeqCol))
                {
                    using (var cmd = dst.CreateCommand())
                    {
                        cmd.Transaction = tx;
                        cmd.CommandText = "SELECT COALESCE(MAX(\"" + relSeqCol + "\"), 0) FROM PnPSys_RelationshipSystem_PnPID";
                        nextRelId = Math.Max(nextRelId, Convert.ToInt64(cmd.ExecuteScalar(), CultureInfo.InvariantCulture) + 1);
                    }
                }
            }

            var ppCols = GetColumns(dst, "PartPort");
            bool hasPnPID = ppCols.Any(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase));
            using (var cmd = dst.CreateCommand())
            {
                cmd.Transaction = tx;
                cmd.CommandText = hasPnPID
                    ? "INSERT INTO PartPort (PnPID, Part, Port) VALUES (@r, @part, @port)"
                    : "INSERT INTO PartPort (Part, Port) VALUES (@part, @port)";
                var pR = hasPnPID ? cmd.CreateParameter() : null;
                if (pR != null) { pR.ParameterName = "@r"; cmd.Parameters.Add(pR); }
                var pPart = cmd.CreateParameter(); pPart.ParameterName = "@part"; cmd.Parameters.Add(pPart);
                var pPort = cmd.CreateParameter(); pPort.ParameterName = "@port"; cmd.Parameters.Add(pPort);
                // 兼容旧版 System.Data.SQLite (1.0.65.0) 对无参数值 Prepare() 的偶发异常
                try { cmd.Prepare(); } catch { }

                foreach (var pair in srcPartPorts)
                {
                    if (!idMap.ContainsKey(pair.Item1) || !idMap.ContainsKey(pair.Item2)) continue;
                    if (pR != null) pR.Value = nextRelId++;
                    pPart.Value = idMap[pair.Item1];
                    pPort.Value = idMap[pair.Item2];
                    cmd.ExecuteNonQuery();
                }
            }

            if (dstTables.Contains("sqlite_sequence"))
            {
                ExecNonQuery(dst, tx,
                    "UPDATE sqlite_sequence SET seq=" + (nextRelId - 1) +
                    " WHERE name='PnPSys_RelationshipSystem_PnPID' AND seq < " + (nextRelId - 1));
            }
        }

        private static string ResolveSequenceColumn(DbConnection dst, DbTransaction tx, string table)
        {
            // Plant 3D 2019–2026 均为 cnt；兼容探测 PnPID，避免未来版本更名导致写入报错
            var cols = new List<string>();
            using (var cmd = dst.CreateCommand())
            {
                cmd.Transaction = tx;
                cmd.CommandText = "PRAGMA table_info(\"" + table.Replace("\"", "\"\"") + "\")";
                using (var rdr = cmd.ExecuteReader())
                {
                    while (rdr.Read())
                    {
                        if (!rdr.IsDBNull(1)) cols.Add(rdr.GetString(1));
                    }
                }
            }
            if (cols.Any(c => string.Equals(c, "cnt", StringComparison.OrdinalIgnoreCase))) return "cnt";
            if (cols.Any(c => string.Equals(c, "PnPID", StringComparison.OrdinalIgnoreCase))) return "PnPID";
            return null;
        }

        private static void SyncSequenceTables(DbConnection dst, DbTransaction tx, HashSet<string> dstTables, long nextId)
        {
            long lastId = nextId - 1;
            if (dstTables.Contains("PnPSys_PnPBase_PnPID"))
            {
                var seqCol = ResolveSequenceColumn(dst, tx, "PnPSys_PnPBase_PnPID");
                if (!string.IsNullOrEmpty(seqCol))
                {
                    ExecNonQuery(dst, tx, "INSERT INTO PnPSys_PnPBase_PnPID (\"" + seqCol + "\") VALUES (" + lastId + ")");
                }
            }
            if (dstTables.Contains("sqlite_sequence"))
            {
                ExecNonQuery(dst, tx,
                    "UPDATE sqlite_sequence SET seq=" + lastId +
                    " WHERE name='PnPSys_PnPBase_PnPID' AND seq < " + lastId);
            }
        }

        private static void ExecNonQuery(DbConnection dst, DbTransaction tx, string sql)
        {
            using (var cmd = dst.CreateCommand())
            {
                cmd.Transaction = tx;
                cmd.CommandText = sql;
                cmd.ExecuteNonQuery();
            }
        }

        private static List<List<T>> Chunk<T>(List<T> items, int size)
        {
            var result = new List<List<T>>();
            for (int i = 0; i < items.Count; i += size)
            {
                result.Add(items.GetRange(i, Math.Min(size, items.Count - i)));
            }
            return result;
        }
    }
}
