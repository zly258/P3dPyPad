# -*- coding: utf-8 -*-
"""写入 Plant 3D 元件库和等级库。

功能区「添加支吊架」默认打开 PipeSupportsSpec。规格查看器可以打开任意等级，
例如项目里的 PipeSupports。原厂公制元件库的 Name 是 SUPPORTS Catalog metric，
已有零件靠这个名字找库；新建元件库可以用别的 Name，只要等级行的 CatalogId 一致。
原厂库只追加，不整库替换。

端口行（Plant 3D 2026 原厂 ASME/DIN 已核对，不要改）：
没有 S0。S1 只写在 EngineeringItems.PortName 及口径/端面/外径上。
PartPort 从 S2 起，行数 = ConnectionPortCount - 1。单口零件（支吊架、管帽、
盲板）没有 PartPort 行；支吊架 EndType 用 Undefined_ET。禁止把 S1 补进 PartPort。
配管等级仍必须带有 Port/PartPort 表，否则规格编辑器尺寸列表为空。
"""
import datetime
import math
import os
import shutil
import sqlite3
import uuid
import zipfile

from .model import braced_guid, guid_blob, guid_text, stable_uuid

def detect_plant_content_dir():
    """本机最新一份 CPak Common。先读注册表 PLANTCONTENTFOLDER，再扫磁盘。"""
    from .content_dirs import list_cpak_common_dirs
    found = list_cpak_common_dirs()
    return found[0]["path"] if found else ""


def _default_plant_content():
    env = os.environ.get("PLANT3D_CONTENT_DIR")
    if env and os.path.isdir(env):
        return env
    cfg_file = os.path.expanduser("~/.plant3d_catalog_config.json")
    if os.path.isfile(cfg_file):
        try:
            import json
            with open(cfg_file, "r", encoding="utf-8") as fp:
                saved = json.load(fp).get("content_dir")
                if saved and os.path.isdir(saved):
                    return saved
        except Exception:
            pass
    # 未配置时按版本探测 C 盘安装目录，不要求用户先手动指定
    return detect_plant_content_dir()

PLANT_CONTENT = _default_plant_content()

CATALOG_TYPE = "Autodesk.ProcessPower.PartsRepository.Catalog.PipePartCatalog"
SPEC_TYPE = "Autodesk.ProcessPower.PartsRepository.Specification.PipePartSpecification"

# Plant 3D 原厂 .pcat（元件库）的 Valve 表为 17 列，.pspc（等级库）为 23 列（多出 6 个等级专有列）。
# 物理表列必须与当前库 PnPProperties 完全对齐，否则 Spec Editor 打开元件库时会隐藏全部 Valve 族。
_VALVE_EXTRA_COLS = (
    ("ValveCode", "VarChar (255) collate nocase"),
    ("Normally", "VarChar (255) collate nocase"),
    ("Failure", "VarChar (255) collate nocase"),
    ("EndConnections", "VarChar (255) collate nocase"),
    ("Number", "VarChar (255) collate nocase"),
    ("Code", "VarChar (255) collate nocase"),
)
_VALVE_CATALOG_SQL = (
    'CREATE TABLE "Valve"("PnPID" integer,"Length" double,'
    '"ValveAlignment" VarChar (255) collate nocase,'
    '"ValveDetail" VarChar (255) collate nocase,'
    '"ValveBodyType" VarChar (255) collate nocase,'
    '"FlowDependent" bit,"Offset" bit,'
    '"ValveBodyFamilyId" GUID,"ValveBodyPartSizeId" GUID,'
    '"ActuatorFamilyName" VarChar (255) collate nocase,'
    '"ActuatorFamilyId" GUID,"ActuatorPartSizeId" GUID,'
    '"OperatorType" VarChar (255) collate nocase,'
    '"ActuatorType" VarChar (255) collate nocase,'
    '"ActuatorHeight" double,"ActuatorWidth" double,'
    '"ControlValve" bit,'
    'Primary key ("PnPID"))'
)
_VALVE_SQL = (
    'CREATE TABLE "Valve"("PnPID" integer,"Length" double,'
    '"ValveAlignment" VarChar (255) collate nocase,'
    '"ValveDetail" VarChar (255) collate nocase,'
    '"ValveBodyType" VarChar (255) collate nocase,'
    '"FlowDependent" bit,"Offset" bit,'
    '"ValveBodyFamilyId" GUID,"ValveBodyPartSizeId" GUID,'
    '"ActuatorFamilyName" VarChar (255) collate nocase,'
    '"ActuatorFamilyId" GUID,"ActuatorPartSizeId" GUID,'
    '"OperatorType" VarChar (255) collate nocase,'
    '"ActuatorType" VarChar (255) collate nocase,'
    '"ActuatorHeight" double,"ActuatorWidth" double,'
    '"ControlValve" bit,'
    '"ValveCode" VarChar (255) collate nocase,'
    '"Normally" VarChar (255) collate nocase,'
    '"Failure" VarChar (255) collate nocase,'
    '"EndConnections" VarChar (255) collate nocase,'
    '"Number" VarChar (255) collate nocase,'
    '"Code" VarChar (255) collate nocase,'
    'Primary key ("PnPID"))'
)

_DOMAINS = {
    "support": {
        # 内容目录里的支吊架等级母本仍是 PipeSupportsSpec.pspc。
        # 项目里用哪一份（PipeSupports、PipeSupportsSpec 或其他）由发布时的等级选择决定。
        # 原厂公制元件库 Name 是 SUPPORTS Catalog metric。
        "catalog_name": "SUPPORTS Catalog metric",
        "catalog_file": "SUPPORTS Catalog metric.acat",
        "spec_file": "PipeSupportsSpec.pspc",
        "pspx_file": "PipeSupportsSpec.pspx",
        "catalog_donor": ("CPak Common", "SUPPORTS Catalog metric.acat"),
        "spec_donor": ("CPak Common", "PipeSupportsSpec.pspc"),
        "pspx_donor": ("CPak Common", "PipeSupportsSpec.pspx"),
        "schema_donor": ("CPak Common", "SUPPORTS Catalog metric.acat"),
        "catalog_content": "Pipe Supports",
        "spec_content": "Supports",
        "append": True,
        # 同一个 CPak 里有英制与公制两个支吊架元件库，发布时两份都要写；
        # 等级库只有一份（文件名可由 support_spec 配置覆盖），不重复写。
        "extra_catalogs": [
            {"catalog_file": "SUPPORTS Catalog.acat",
             "catalog_name": "SUPPORTS Catalog",
             "catalog_content": "Pipe Supports"},
        ],
    },
    "instrumentation": {
        # 仪表进 Plant 自带的仪表库，append 模式：在现有库里追加零件 (纯元件库模式)
        "catalog_name": "Instrumentation Metric",
        "catalog_file": "Instrumentation Metric.pcat",
        "spec_file": "Instrumentation Metric.pspc",
        "pspx_file": "Instrumentation Metric.pspx",
        "catalog_donor": ("CPak Common", "Instrumentation Metric.pcat"),
        "spec_donor": ("CPak Common", "Instrumentation Metric.pspc"),
        "pspx_donor": ("CPak Common", "Instrumentation Metric.pspx"),
        "schema_donor": ("CPak Common", "Instrumentation Metric.pcat"),
        "catalog_content": "Standard",
        "spec_content": "Standard",
        "append": True,
        "catalog_only": True,
    },
    "piping": {
        # 官方原生管件/管道/阀门自定义元件库：CustomParts Metric Catalog.pcat，追加模式写入 (纯元件库模式)
        "catalog_name": "CustomParts Metric Catalog",
        "catalog_file": "CustomParts Metric Catalog.pcat",
        "spec_file": "CustomParts Metric.pspc",
        "pspx_file": "CustomParts Metric.pspx",
        "catalog_donor": ("CPak Common", "CustomParts Metric Catalog.pcat"),
        "spec_donor": ("CPak Common", "CustomPartsSpecs", "CustomParts Metric.pspc"),
        "pspx_donor": ("CPak Common", "CustomPartsSpecs", "CustomParts Metric.pspx"),
        "schema_donor": ("CPak Common", "CustomParts Metric Catalog.pcat"),
        "catalog_content": "Standard",
        "spec_content": "Standard",
        "append": True,
        "catalog_only": True,
    },
    "nozzle": {
        # 设备管嘴/人孔/手孔强制写入原厂 NOZZLE Catalog.acat (ContentType=Equipment)，不写常规 .pspc
        "catalog_name": "NOZZLE Catalog",
        "catalog_file": "NOZZLE Catalog.acat",
        "spec_file": "NOZZLE Catalog.pspc",
        "pspx_file": "NOZZLE Catalog.pspx",
        "catalog_donor": ("CPak Common", "NOZZLE Catalog.acat"),
        "spec_donor": ("CPak Common", "NOZZLE Catalog.acat"),
        "pspx_donor": ("CPak Common", "NOZZLE Catalog.acat"),
        "schema_donor": ("CPak Common", "NOZZLE Catalog.acat"),
        "catalog_content": "Equipment",
        "spec_content": "Equipment",
        "append": True,
        "catalog_only": True,
    },
    "actuator": {
        # 阀门执行机构强制写入原厂 Actuator Catalog.acat (ContentType=Valve Actuators)
        "catalog_name": "Actuator Catalog",
        "catalog_file": "Actuator Catalog.acat",
        "spec_file": "Actuator Catalog.pspc",
        "pspx_file": "Actuator Catalog.pspx",
        "catalog_donor": ("CPak Common", "Actuator Catalog.acat"),
        "spec_donor": ("CPak Common", "Actuator Catalog.acat"),
        "pspx_donor": ("CPak Common", "Actuator Catalog.acat"),
        "schema_donor": ("CPak Common", "Actuator Catalog.acat"),
        "catalog_content": "Valve Actuators",
        "spec_content": "Valve Actuators",
        "append": True,
        "catalog_only": True,
    },
}


class PublishError(Exception):
    pass


def domain_info(domain):
    info = _DOMAINS.get(domain)
    if info is None:
        raise PublishError("未知库类型: " + str(domain))
    return info


_FALLBACK_DONORS = {
    ("CPak DIN", "DIN Pipes and Fittings Catalog.pcat"): ("CPak Common", "Instrumentation Metric.pcat"),
    ("CPak DIN", "10HC01.pspc"): ("CPak Common", "Instrumentation Metric.pspc"),
}

_FALLBACK_TABLE_SQL = {
    "Elbow": 'CREATE TABLE "Elbow"("PnPID" integer, "Angle" double, "Radius" double, Primary key ("PnPID"))',
    "Pipe": 'CREATE TABLE "Pipe"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "SingleBranchFitting": 'CREATE TABLE "SingleBranchFitting"("PnPID" integer, "BranchAngle1" double, Primary key ("PnPID"))',
    "Olet": 'CREATE TABLE "Olet"("PnPID" integer, "PartSubType" VarChar(255), "Length" double, "CurveRadius" double, Primary key ("PnPID"))',
    "Tee": 'CREATE TABLE "Tee"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Reducer": 'CREATE TABLE "Reducer"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Cross": 'CREATE TABLE "Cross"("PnPID" integer, "Length" double, "BranchAngle1" double, Primary key ("PnPID"))',
    "Cap": 'CREATE TABLE "Cap"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "BlindFlange": 'CREATE TABLE "BlindFlange"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
    "Support": 'CREATE TABLE "Support"("PnPID" integer, "PartSubType" VarChar(255) collate nocase, Primary key ("PnPID"))',
    "Nozzle": 'CREATE TABLE "Nozzle"("PnPID" integer, "PartSubType" VarChar(255) collate nocase, "Length" float, "CurveRadius" float, Primary key ("PnPID"))',
    "ValveActuator": 'CREATE TABLE "ValveActuator"("PnPID" integer, "OperatorType" VarChar(255), "ActuatorType" VarChar(255), "ActuatorHeight" double, "ActuatorWidth" double, "ControlValve" bit, Primary key ("PnPID"))',
    "Instrument": 'CREATE TABLE "Instrument"("PnPID" integer, "PartSubType" VarChar(255) collate nocase, Primary key ("PnPID"))',
    "Sleeve": 'CREATE TABLE "Sleeve"("PnPID" integer, "Length" double, Primary key ("PnPID"))',
}

def donor_file(plant_root, parts, content_dir=None):
    """智能解析模板库真实路径，优先命中当前 content_dir，杜绝 CPak Common 重复拼接。"""
    target_fn = parts[-1]

    # 1. 优先直接在当前使用的 content_dir 根目录下寻找
    if content_dir and os.path.isfile(os.path.join(content_dir, target_fn)):
        return os.path.join(content_dir, target_fn)

    # 2. 如果当前 content_dir 带有子目录 (如 CustomPartsSpecs/)
    if content_dir and len(parts) > 1 and parts[0] == "CPak Common":
        sub_cand = os.path.join(content_dir, *parts[1:])
        if os.path.isfile(sub_cand):
            return sub_cand

    # 3. 如果 plant_root 自身就是 CPak Common，去除重复的 parts[0]
    if plant_root:
        if os.path.isfile(os.path.join(plant_root, target_fn)):
            return os.path.join(plant_root, target_fn)
        base = os.path.basename(os.path.normpath(plant_root)).lower()
        if len(parts) > 1 and base == parts[0].lower():
            cand = os.path.join(plant_root, *parts[1:])
            if os.path.isfile(cand):
                return cand

        cand = os.path.join(plant_root, *parts)
        if os.path.isfile(cand):
            return cand

        # 4. 如果 plant_root 是 Content 根目录的子级，尝试退回父级拼接
        parent_d = os.path.dirname(os.path.normpath(plant_root))
        parent_cand = os.path.join(parent_d, *parts)
        if os.path.isfile(parent_cand):
            return parent_cand

    alt = _FALLBACK_DONORS.get(tuple(parts))
    if alt and plant_root:
        alt_cand = os.path.join(plant_root, *alt)
        if os.path.isfile(alt_cand):
            return alt_cand

    return os.path.join(content_dir or plant_root or "", target_fn)


def copy_family_previews(src_root, src_guid, dst_root, dst_guid, prefix):
    """把元件库预览图复制到规格编辑器按零件族 GUID 查找的目录。

    文件名是 ``{类名}_{guid}_{尺寸}.png``，尺寸目录为 32/64/200/640。
    规格编辑器用等级里的 PartFamilyId，不是元件库的 CatalogPartFamilyId。
    """
    src_guid = str(src_guid).strip("{}")
    dst_guid = str(dst_guid).strip("{}")
    copied = 0
    for size in (32, 64, 200, 640):
        folder = os.path.join(src_root, str(size))
        want = "%s_%s_%d.png" % (prefix, src_guid, size)
        src = os.path.join(folder, want)
        if not os.path.isfile(src) and os.path.isdir(folder):
            want_l = want.lower()
            for name in os.listdir(folder):
                if name.lower() == want_l:
                    src = os.path.join(folder, name)
                    break
        if not os.path.isfile(src):
            continue
        out_dir = os.path.join(dst_root, str(size))
        if not os.path.isdir(out_dir):
            os.makedirs(out_dir)
        dst = os.path.join(out_dir, "%s_%s_%d.png" % (prefix, dst_guid, size))
        if not os.path.isfile(dst):
            shutil.copy2(src, dst)
        copied += 1
    return copied


def preview_paths(content_dir, catalog_file, image_prefix, family_uuid):
    stem = os.path.splitext(catalog_file)[0]
    text = guid_text(family_uuid)
    paths = {}
    for size in (640, 200, 64, 32):
        name = "%s_%s_%d.png" % (image_prefix, text, size)
        paths[size] = os.path.join(content_dir, stem, str(size), name)
    return paths


def _factory_database(path):
    """原厂库（描述里没有 P3dPyPad）只能追加，不能清空重写。"""
    if not path or not os.path.isfile(path):
        return False
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True)
        try:
            row = con.execute("SELECT Description FROM RepositoryDescriptor").fetchone()
        finally:
            con.close()
    except sqlite3.Error:
        return True
    text = row[0] if row and row[0] else ""
    return "P3dPyPad" not in str(text)


class LibrarySession(object):
    """一次发布里打开的一对元件库和等级库。

    spec_file_override：可选，覆盖该领域的等级库文件名。
    catalog_file_override：可选，任意领域（配管/阀门/仪表/支吊架）均可写入用户指定的元件库，
    不强制锁定到固定原厂库；指定后只写该元件库，不改写等级库。
    """

    def __init__(self, content_dir, plant_root, domain, spec_file_override=None,
                 catalog_file_override=None, catalog_name_override=None,
                 catalog_only=None):
        info = dict(domain_info(domain))
        if catalog_only is not None:
            info["catalog_only"] = bool(catalog_only)
        if spec_file_override:
            info["spec_file"] = spec_file_override
            info["pspx_file"] = os.path.splitext(spec_file_override)[0] + ".pspx"
        if catalog_file_override:
            from .policies import check_catalog_compatibility, read_catalog_content_type
            dest = os.path.join(content_dir or "", catalog_file_override)
            actual_ct = read_catalog_content_type(dest)
            ok, reason, _rec = check_catalog_compatibility(
                domain, catalog_file_override, actual_content_type=actual_ct
            )
            if not ok:
                raise PublishError(reason)
            info["catalog_file"] = catalog_file_override
            info["catalog_name"] = catalog_name_override or os.path.splitext(catalog_file_override)[0]
            # 原厂库或外部库没有 P3dPyPad 印记，按追加模式写入；新建或本工具建的库直接续写。
            info["append"] = _factory_database(dest)
            info["catalog_only"] = True
        self.info = info
        self.domain = domain
        self.catalog_path = os.path.join(content_dir, info["catalog_file"])
        self.spec_path = os.path.join(content_dir, info["spec_file"])
        self.pspx_path = os.path.join(content_dir, info["pspx_file"])
        self.catalog_donor = donor_file(plant_root, info["catalog_donor"], content_dir)
        self.spec_donor = donor_file(plant_root, info.get("spec_donor", info["catalog_donor"]), content_dir)
        self.pspx_donor = donor_file(plant_root, info.get("pspx_donor", info["catalog_donor"]), content_dir)
        self.schema_donor = donor_file(plant_root, info["schema_donor"], content_dir)
        self._schema_sql = {}
        self.catalog = None
        self.spec = None
        self.catalog_ids = None
        self.spec_ids = None

    def open(self):
        try:
            append = bool(self.info.get("append"))
            self.catalog = _ensure_database(
                self.catalog_path,
                self.catalog_donor,
                self.info["catalog_name"],
                CATALOG_TYPE,
                self.info["catalog_content"],
                "catalog",
                append,
            )
            if self.info.get("catalog_only"):
                # 只写元件库（额外的 .acat），等级库由主会话负责
                self.spec = None
                self._load_schema_sql()
                self.catalog.execute("BEGIN IMMEDIATE")
                self.catalog_ids = _IdAllocator(self.catalog)
                return

            self.spec = _ensure_database(
                self.spec_path,
                self.spec_donor,
                self.info["catalog_name"],
                SPEC_TYPE,
                self.info["spec_content"],
                "spec",
                append,
            )
            if not append:
                _write_pspx(self.pspx_path, self.pspx_donor, self.info["spec_file"])
            self._load_schema_sql()
            self.catalog.execute("BEGIN IMMEDIATE")
            self.spec.execute("BEGIN IMMEDIATE")
            self.catalog_ids = _IdAllocator(self.catalog)
            self.spec_ids = _IdAllocator(self.spec)
        except Exception:
            self._abort()
            raise

    def _abort(self):
        for con in (self.catalog, self.spec):
            if con is None:
                continue
            try:
                con.close()
            except sqlite3.Error:
                pass
        self.catalog = None
        self.spec = None

    def close(self):
        for con, alloc in ((self.catalog, self.catalog_ids), (self.spec, self.spec_ids)):
            if con is None:
                continue
            try:
                if alloc is not None:
                    alloc.flush(con)
                con.execute("COMMIT")
            except sqlite3.Error:
                try:
                    con.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
            finally:
                con.close()
        self.catalog = None
        self.spec = None

    def mark(self):
        self.catalog.execute("SAVEPOINT fam")
        if self.spec is not None:
            self.spec.execute("SAVEPOINT fam")

    def release(self):
        self.catalog.execute("RELEASE fam")
        if self.spec is not None:
            self.spec.execute("RELEASE fam")

    def undo(self):
        for con in (self.catalog, self.spec):
            if con is None:
                continue
            con.execute("ROLLBACK TO fam")
            con.execute("RELEASE fam")

    def write_family(self, job):
        dom = job.get("domain") or self.domain
        family = stable_uuid("catalog:%s:%s" % (dom, job["stem"]))
        spec_family = stable_uuid("spec:%s:%s" % (dom, job["stem"]))
        self._write_one(self.catalog, self.catalog_ids, job, family, None, False)
        if self.spec is not None:
            self._write_one(self.spec, self.spec_ids, job, spec_family, family, True)
        return family

    def _write_one(self, con, alloc, job, family_uuid, catalog_family, is_spec):
        dom = job.get("domain") or self.domain
        _ensure_chain(con, job["chain"], self._schema_sql)
        if job["ports"] > 1 and not _table_exists(con, "Port"):
            raise PublishError("该库没有端口表，不能写入多端口零件")
        _delete_template(con, job["stem"])
        for size in job["sizes"]:
            part_id = alloc.next_base()
            size_uuid = stable_uuid(
                "%s:%s:%s:%s" % ("specsize" if is_spec else "size", dom, job["stem"], size["preset"])
            )
            _insert_part(con, job, size, part_id, family_uuid, size_uuid, catalog_family, is_spec, self.info["catalog_name"])
            # Plant 没有 S0。主端口 S1 写在 EngineeringItems（PortName/口径/端面），
            # 不进 PartPort。PartPort 从 S2 起，和原厂 ASME/DIN 等级库一致。
            # 单端口零件（支吊架、管帽、盲板）因此没有 PartPort 行，这是对的。
            if job["ports"] <= 1:
                continue
            for index in range(2, job["ports"] + 1):
                port_id = alloc.next_base()
                rel_id = alloc.next_rel()
                port_uuid = stable_uuid(
                    "port:%s:%s:%s:%s:S%d" % (
                        "spec" if is_spec else "cat", dom, job["stem"], size["preset"], index,
                    )
                )
                _insert_port(con, job, size, part_id, port_id, rel_id, index, port_uuid)

    def _load_schema_sql(self):
        if not os.path.isfile(self.schema_donor):
            raise PublishError("找不到表结构来源: " + self.schema_donor)
        donors = [self.schema_donor]
        # 混域写入同一自定义元件库时，同时补充加载其他领域模板库的建表语句
        donor_dir = os.path.dirname(self.schema_donor)
        for extra_name in (
            "CustomParts Metric Catalog.pcat",
            "Instrumentation Metric.pcat",
            "SUPPORTS Catalog metric.acat",
            "NOZZLE Catalog.acat",
            "Actuator Catalog.acat",
        ):
            cand = os.path.join(donor_dir, extra_name)
            if os.path.isfile(cand) and os.path.normcase(cand) != os.path.normcase(self.schema_donor):
                donors.append(cand)
        for donor_path in donors:
            try:
                src = sqlite3.connect(donor_path)
                try:
                    for name, sql in src.execute("SELECT name, sql FROM sqlite_master WHERE type='table'"):
                        if sql:
                            self._schema_sql.setdefault(name, sql)
                finally:
                    src.close()
            except sqlite3.Error:
                pass
        for k, v in _FALLBACK_TABLE_SQL.items():
            self._schema_sql.setdefault(k, v)
        self._schema_sql["Valve"] = _VALVE_CATALOG_SQL


_SCRIPT_CATEGORY_PREFIXES = (
    ("custom_scripts/01_flanges/", "p3d_flanges"),
    ("custom_scripts/02_pipe_fittings/", "p3d_fittings"),
    ("custom_scripts/03_valves/", "p3d_valves"),
    ("custom_scripts/04_instruments/", "p3d_instruments"),
    ("custom_scripts/05_supports/", "p3d_supports"),
    ("custom_scripts/06_equipment/", "p3d_equipment"),
    ("custom_scripts/07_specialty/", "p3d_specials"),
    ("custom_scripts/08_shxi_lok/", "p3d_shxi_lok"),
    ("custom_scripts/09_cable_tray/", "p3d_cable_tray"),
    ("custom_scripts/10_pe_socket_fusion/", "p3d_pe_sf"),
    ("custom_scripts/11_pe_pipe_rack/", "p3d_pe_rk"),
    ("custom_scripts/12_frp_hgt21633/", "p3d_frp"),
    ("custom_scripts/13_gf_hershey/", "p3d_gf_hershey"),
    ("supports/", "p3d_supports"),
    ("custom_scripts/", "p3d_others"),
)


def category_folder_for_script(script_path):
    """按脚本源路径映射到 CustomScripts 下的纯 ASCII 分类子目录（与 C# OneClickDeployService 对齐）。

    使用 p3d_* 纯英文目录名，避免 Plant 3D 2026 Python 3 在中文 Windows 下以 GBK 写 variants.map 导致乱码；
    用户外部自定义脚本返回空串，保持落在 CustomScripts 根目录。
    """
    if not script_path:
        return ""
    norm = str(script_path).replace("\\", "/").lower()
    for prefix, folder in _SCRIPT_CATEGORY_PREFIXES:
        needle = "/" + prefix
        if needle in norm or norm.startswith(prefix):
            return folder
    return ""


def script_target_dir(custom_scripts_dir, script_path):
    """返回脚本在 CustomScripts 下的目标落盘目录（分类子目录或根目录）。"""
    category = category_folder_for_script(script_path)
    if category:
        return os.path.join(custom_scripts_dir, category)
    return custom_scripts_dir


def copy_script(content_dir, script_path):
    cs_root = os.path.join(content_dir, "CustomScripts")
    folder = script_target_dir(cs_root, script_path)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    base_name = os.path.basename(script_path)
    dest = os.path.join(folder, base_name)
    shutil.copy2(script_path, dest)
    # 落入分类子目录时清掉根目录同名旧副本，防止 PLANTREGISTERCUSTOMSCRIPTS 重复注册
    if os.path.normcase(os.path.abspath(folder)) != os.path.normcase(os.path.abspath(cs_root)):
        stem = os.path.splitext(base_name)[0]
        for dup in (base_name, stem + ".xml", stem + ".pyc"):
            root_dup = os.path.join(cs_root, dup)
            if os.path.isfile(root_dup):
                try:
                    os.remove(root_dup)
                except OSError:
                    pass
    return dest


def _ensure_database(dest, donor, name, repo_type, content_type, kind, append=False):
    if append:
        if not os.path.isfile(dest):
            raise PublishError("找不到软件指定的库: " + dest)
        _backup_once(dest)
        con = _connect(dest)
        con.execute("COMMIT")
        return con
    if _same_path(dest, donor):
        raise PublishError("拒绝覆盖原始库: " + donor)
    if not os.path.isfile(donor):
        raise PublishError("找不到原始库: " + donor)
    brand_new = not os.path.isfile(dest)
    if brand_new:
        folder = os.path.dirname(dest)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        shutil.copy2(donor, dest)
    else:
        _backup(dest)
    con = _connect(dest)
    try:
        desc = con.execute("SELECT Description FROM RepositoryDescriptor").fetchone()
        text = desc[0] if desc and desc[0] else ""
        if not brand_new and "P3dPyPad" not in text:
            con.close()
            raise PublishError("目标已存在但不是本工具生成的库，已停止: " + dest)
        if brand_new:
            _wipe_parts(con)
            _stamp(con, name, repo_type, content_type, kind)
            con.execute("COMMIT")
            try:
                con.execute("VACUUM")
            except sqlite3.Error:
                pass
        else:
            con.execute("COMMIT")
        return con
    except PublishError:
        raise
    except Exception:
        try:
            con.close()
        except sqlite3.Error:
            pass
        raise


def _connect(path):
    try:
        con = sqlite3.connect(path, timeout=5, isolation_level=None)
        con.execute("PRAGMA busy_timeout=5000")
        con.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        raise PublishError("文件被占用，请关闭规格编辑器后再发布: " + path + " (" + str(exc) + ")")
    return con


def _backup(path):
    try:
        shutil.copy2(path, path + ".bak")
    except OSError:
        pass


def _backup_once(path):
    """原厂库只在第一次追加前留一份，避免每次发布都覆盖备份。"""
    kept = path + ".pypad-orig"
    if os.path.isfile(kept):
        return
    try:
        shutil.copy2(path, kept)
    except OSError:
        pass


def _wipe_parts(con):
    tables = [row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    if "PnPRowRelations" in tables:
        con.execute("DELETE FROM PnPRowRelations")
    if "PnPTombstone" in tables:
        con.execute("DELETE FROM PnPTombstone")
    for name in tables:
        if name.startswith("PnP") or name.startswith("sqlite") or name == "RepositoryDescriptor":
            continue
        con.execute('DELETE FROM "%s"' % name.replace('"', ""))
    con.execute("DELETE FROM PnPBase WHERE PnPClassName!='RepositoryDescriptor'")
    _set_counter(con, "PnPSys_PnPBase_PnPID", 2)
    _set_counter(con, "PnPSys_RelationshipSystem_PnPID", 1)


def _stamp(con, name, repo_type, content_type, kind):
    repo = uuid.uuid4()
    description = "P3dPyPad %s %s" % (kind, name)
    con.execute(
        "UPDATE RepositoryDescriptor SET Name=?, RepositoryID=?, Description=?, Type=?, ContentType=?, Version='5_0', OriginalVersion='5_0'",
        (name, braced_guid(repo), description, repo_type, content_type),
    )
    cols = _columns(con, "PnPDatabase")
    if cols:
        try:
            con.execute('UPDATE PnPDatabase SET "%s"=?' % cols[0], (uuid.uuid4().bytes_le,))
        except sqlite3.Error:
            pass


def _pnp_properties(con, table):
    if not _table_exists(con, "PnPProperties"):
        return set()
    return {
        row[0] for row in con.execute(
            "SELECT PropertyName FROM PnPProperties WHERE TableName=?", (table,)
        )
    }


def _view_exists(con, name):
    return con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='view' AND name=?", (name,)
    ).fetchone() is not None


def _ensure_pnp_view(con, table, force_recreate=False):
    """确保 PnP 物理表对应的 <Table>_PNP 视图存在且列定义与物理表一致。

    Spec Editor 通过 PnPDataAccess 查询 <PnPClassName>_PNP 视图；若缺失任意视图
    （例如 Support_PNP 或 Valve_PNP），Spec Editor 会直接报 no such table 并渲染为空表。
    """
    if not table or table == "PnPBase" or not _table_exists(con, table):
        return
    view_name = table + "_PNP"
    if _view_exists(con, view_name) and not force_recreate:
        return
    base = None
    if _table_exists(con, "PnPTables"):
        row = con.execute("SELECT BaseTable FROM PnPTables WHERE TableName=?", (table,)).fetchone()
        if row and row[0]:
            base = row[0]
    if not base:
        return
    base_view = base + "_PNP"
    if not _view_exists(con, base_view):
        _ensure_pnp_view(con, base, force_recreate=False)
    if not _view_exists(con, base_view):
        return
    cols = [c for c in _columns(con, table) if c != "PnPID"]
    if _view_exists(con, view_name):
        con.execute('DROP VIEW "%s"' % view_name.replace('"', ""))
    select_parts = ['"%s".*' % base_view]
    for c in cols:
        select_parts.append('"%s"."%s" "%s"' % (table, c, c))
    sql = (
        'CREATE VIEW "%s" as select %s from "%s",%s where "%s"."PnPID"="%s"."PnPID"'
        % (view_name, ",".join(select_parts), table, base_view, base_view, table)
    )
    con.execute(sql)


def _ensure_chain(con, chain, schema_sql):
    for name in chain:
        if _table_exists(con, name):
            added_col = False
            if name == "Valve":
                # 仅补充当前库 PnPProperties 中已声明的列（.pspc 为 23 列，.pcat 为 17 列）
                props = _pnp_properties(con, "Valve")
                existing = set(_columns(con, "Valve"))
                for col_name, col_type in _VALVE_EXTRA_COLS:
                    if col_name in props and col_name not in existing:
                        con.execute('ALTER TABLE "Valve" ADD COLUMN "%s" %s' % (col_name, col_type))
                        added_col = True
            _ensure_pnp_view(con, name, force_recreate=added_col)
            continue
        if name == "Valve":
            props = _pnp_properties(con, "Valve")
            sql = _VALVE_SQL if "ValveCode" in props else _VALVE_CATALOG_SQL
        else:
            sql = schema_sql.get(name)
        if not sql:
            raise PublishError("目标库缺少表 " + name + "，原始库里也没有这张表")
        con.execute(sql)
        _ensure_pnp_view(con, name, force_recreate=True)


def _delete_template(con, template):
    """只删这个脚本自己的尺寸和它的端口。

    零件 PnPID 和 PartPort.PnPID 是两套编号，不能拿零件号去 Port/PartPort 里一刀切。
    """
    columns = _columns(con, "EngineeringItems")
    if "ContentGeometryTemplate" not in columns:
        return
    _delete_orphan_ports(con)
    part_ids = [row[0] for row in con.execute(
        "SELECT PnPID FROM EngineeringItems WHERE ContentGeometryTemplate=?", (template,)
    )]
    if not part_ids:
        return
    marks = ",".join("?" for _ in part_ids)
    port_ids = []
    if _table_exists(con, "PartPort"):
        rel_ids = [row[0] for row in con.execute(
            "SELECT PnPID FROM PartPort WHERE Part IN (%s)" % marks, part_ids
        )]
        port_ids = [row[0] for row in con.execute(
            "SELECT Port FROM PartPort WHERE Part IN (%s)" % marks, part_ids
        )]
        if rel_ids:
            rel_marks = ",".join("?" for _ in rel_ids)
            con.execute(
                "DELETE FROM PnPRowRelations WHERE RelationshipTypeName='PartPort' AND RELID IN (%s)" % rel_marks,
                rel_ids,
            )
        con.execute("DELETE FROM PartPort WHERE Part IN (%s)" % marks, part_ids)
    if port_ids:
        port_marks = ",".join("?" for _ in port_ids)
        if _table_exists(con, "Port"):
            con.execute("DELETE FROM Port WHERE PnPID IN (%s)" % port_marks, port_ids)
        con.execute(
            "DELETE FROM PnPBase WHERE PnPClassName='Port' AND PnPID IN (%s)" % port_marks,
            port_ids,
        )
    for name in _pnpid_tables(con):
        if name in ("RepositoryDescriptor", "PnPBase", "Port", "PartPort") or name.startswith("PnP"):
            continue
        con.execute('DELETE FROM "%s" WHERE PnPID IN (%s)' % (name, marks), part_ids)
    con.execute(
        "DELETE FROM PnPBase WHERE PnPClassName!='RepositoryDescriptor' AND PnPClassName!='Port' AND PnPID IN (%s)" % marks,
        part_ids,
    )


def _delete_orphan_ports(con):
    """清掉残缺的端口关系，避免 SizeRecordId 唯一约束被残留行挡住。

    两类残留都要清：
    1. Port 没有 PartPort 指向（纯粹的孤儿端口）；
    2. PartPort 指向的 Part 已不在 PnPBase 里（半孤儿——以前发布中途失败或
       端口写入成功但零件行丢失留下的）。这类 Port 仍在 PartPort 里，
       只按第 1 类清理永远删不掉，其 SizeRecordId 会永久挡住同一构件的
       重新发布 (UNIQUE constraint failed: Port.SizeRecordId)。
    """
    if not _table_exists(con, "Port") or not _table_exists(con, "PartPort"):
        return
    # 先清半孤儿 PartPort（指向的 Part 已不存在），连带其 Port 与关系行
    half = [row[0] for row in con.execute(
        "SELECT PnPID FROM PartPort "
        "WHERE Part IS NOT NULL AND Part NOT IN (SELECT PnPID FROM PnPBase)"
    )]
    if half:
        marks = ",".join("?" for _ in half)
        orphan_port_ids = [row[0] for row in con.execute(
            "SELECT Port FROM PartPort WHERE PnPID IN (%s) AND Port IS NOT NULL" % marks, half
        )]
        con.execute("DELETE FROM PartPort WHERE PnPID IN (%s)" % marks, half)
        if orphan_port_ids:
            pm = ",".join("?" for _ in orphan_port_ids)
            con.execute("DELETE FROM Port WHERE PnPID IN (%s)" % pm, orphan_port_ids)
            con.execute(
                "DELETE FROM PnPBase WHERE PnPClassName='Port' AND PnPID IN (%s)" % pm,
                orphan_port_ids,
            )
        con.execute(
            "DELETE FROM PnPRowRelations WHERE RelationshipTypeName='PartPort' AND RELID IN (%s)" % marks,
            half,
        )
    # 再清没有 PartPort 指向的 Port
    con.execute("DELETE FROM Port WHERE PnPID NOT IN (SELECT Port FROM PartPort WHERE Port IS NOT NULL)")
    con.execute("DELETE FROM PnPBase WHERE PnPClassName='Port' AND PnPID NOT IN (SELECT PnPID FROM Port)")
    con.execute(
        "DELETE FROM PnPRowRelations WHERE RelationshipTypeName='PartPort' AND RELID NOT IN (SELECT PnPID FROM PartPort)"
    )


def _face_length(call, param_types=None, pnp_class=""):
    """端面到端面的长度。和原厂规格里 Valve/Reducer/Cross/Coupling.Length 用的是同一个数。"""
    if not isinstance(call, dict):
        return None
    for key in ("L", "L_FACE", "H_LEN", "L_LEN", "L_BODY", "L_TOT", "H_TOT"):
        if key not in call:
            continue
        try:
            value = float(call[key])
        except (TypeError, ValueError):
            continue
        if value > 0.0:
            return value
    if "L_OUT" in call and "H_IN" in call:
        try:
            return math.hypot(float(call["L_OUT"]), float(call["H_IN"]))
        except (TypeError, ValueError):
            pass
    if "C_LEN" in call:
        try:
            return 2.0 * float(call["C_LEN"])
        except (TypeError, ValueError):
            pass
    # 针对卡套四通（K/A）、垂直桥架四通（L1）及卡套直通/变径（A 为 LENGTH）补齐端到端长度
    if pnp_class == "Cross":
        for key in ("K", "L1"):
            val = _pos_float(call, key)
            if val is not None:
                return val
    if pnp_class in ("Reducer", "Coupling", "Sleeve"):
        a_type = (param_types or {}).get("A")
        if a_type in ("LENGTH", "LENGTH0"):
            val = _pos_float(call, "A")
            if val is not None:
                return val
    return None


def _pos_float(call, *keys):
    """返回 call 字典中首个大于 0 的浮点数值（mm），无匹配返回 None。"""
    if not isinstance(call, dict):
        return None
    for key in keys:
        if key not in call:
            continue
        try:
            val = float(call[key])
        except (TypeError, ValueError):
            continue
        if math.isfinite(val) and val > 0.0:
            return val
    return None


def _valve_face_length(call):
    """阀门与在线特殊件的端面长度（mm，保证 > 0，避免 Plant 3D 按 0 缩放导致外形异常）。"""
    base = _face_length(call)
    if isinstance(base, (int, float)) and base > 0.0:
        return float(base)
    if not isinstance(call, dict):
        return None
    val = _pos_float(
        call,
        "L_TOTAL", "L_HDR", "L_SPAN", "L_RING", "L_ACT", "W_SPAN",
        "H_TOTAL", "H_VALVE", "H_SHELL", "H_BOX", "H_DROP",
    )
    if val is not None:
        return val
    if "L_OUT" in call and "H_DROP" in call:
        try:
            v = math.hypot(float(call["L_OUT"]), float(call["H_DROP"]))
            if v > 0.0:
                return v
        except (TypeError, ValueError):
            pass
    # 卡套球阀等使用 A 作为端面总长（仅在存在管外径 T 且无角度歧义时启用）
    if "T" in call and "A" in call:
        v = _pos_float(call, "A")
        if v is not None:
            return v
    return _pos_float(call, "L_OUT", "D_FL", "D_BODY", "D_COVER", "D_BASE", "D")


def parse_param_definition(param_def):
    """解析 Plant 3D ContentGeometryParamDefinition（如 'D=114.3,L_FACE=229'）为参数字典。"""
    out = {}
    if not param_def:
        return out
    for token in str(param_def).split(","):
        token = token.strip()
        if "=" not in token:
            continue
        k, v = token.split("=", 1)
        k = k.strip()
        v = v.strip()
        if not k or k.upper() == "TYPE":
            continue
        try:
            out[k] = float(v)
        except ValueError:
            out[k] = v
    return out


def derive_valve_actuator_fields(stem, call, subtype=None):
    """为 Valve 表推导与脚本几何一致的操作机构/外形字段（统一 mm，保证 ActuatorHeight/Width > 0）。

    Plant 3D 放置 PnPClassName='Valve' 构件时会读取 Valve.ActuatorHeight 与 Valve.ActuatorWidth；
    当两列为 NULL 或 <=0 时，命令行会报 'Missing ActuatorWidht or ActuatorHeight. Calculated the two values.'
    并触发内置估算/缩放，导致阀门三维外形异常。
    本库阀门脚本均自带一体化手轮/手柄/气动头几何，因此不绑定外部 ActuatorFamilyName/Id，
    只填入与脚本实际尺寸一致的 mm 值。
    """
    st = str(stem or "").upper()
    call = call if isinstance(call, dict) else {}

    # 1. ActuatorHeight (mm): 优先取脚本显式操作机构/顶部总高参数
    height = _pos_float(
        call,
        "H_OPEN", "H_OPER", "H_LEVER", "H_TOTAL", "H_TOT", "H_TOP",
        "H_STEM_TUBE", "H_STEM", "H_NECK", "H_VALVE", "H_BODY",
        "H_EXT", "H_BYP", "H_DROP", "H_BOX", "H_SHELL", "H_PLATE",
        "H_TAG", "H_TAB", "L_STEM", "H1", "H",
    )
    if height is None and "H_DOME" in call:
        h_dome = _pos_float(call, "H_DOME") or 0.0
        h_adj = _pos_float(call, "H_ADJ") or 0.0
        if h_dome + h_adj > 0.0:
            height = h_dome + h_adj
    if height is None and "T" in call and "C" in call:
        # SHXI_BV 等卡套球阀用 C 表示手柄高度
        height = _pos_float(call, "C")
    if height is None:
        # 止回阀/过滤器等无独立阀杆高度时，取阀体/法兰外半径包络高度
        env_d = _pos_float(
            call,
            "D_FL", "D_FL_OUT", "D_FL_IN", "D_BELLY", "D_CORE", "D_BODY",
            "D_PLATE", "D_HOLDER", "D_RING", "D_LEG", "L_LEG", "D",
        )
        if env_d is not None:
            height = round(max(env_d * 0.5, 25.0), 2)
    if height is None:
        fl = _valve_face_length(call)
        height = round(max((fl or 100.0) * 0.5, 50.0), 2)

    # 2. ActuatorWidth (mm): 优先取手轮直径 / 手柄长度 / 气动头长度或宽幅
    width = _pos_float(
        call,
        "D_HW", "L_LEVER", "L_HANDLE", "L_ACT", "L_BAR",
        "D_ACT", "D_DIAPH", "D_DOME", "D_MOTOR", "D_CYL",
        "W_TOTAL", "W_SPAN", "W_BOX", "W_PLATE", "W_TAG", "W_TAB",
        "D_COVER", "D_CAP", "D_WEIGHT", "D_TRAP", "D_POT", "D_BUCKET",
    )
    if width is None and "T" in call and "D" in call:
        # SHXI_BV / SHXI_NVF 等卡套阀中 D 表示手柄长度/宽度
        width = _pos_float(call, "D")
    if width is None:
        # 无独立操作手轮/手柄时，取阀体/法兰外径或结构长度作为有效宽度包络
        width = _pos_float(
            call,
            "D_FL", "D_FL_OUT", "D_FL_IN", "D_BODY", "D_BELLY", "D_CORE",
            "D_PLATE", "D_HOLDER", "D_RING", "D_TC", "D_HDR", "D", "L_FACE",
        )
    if width is None:
        fl = _valve_face_length(call)
        width = round(max((fl or 100.0) * 0.5, 50.0), 2)

    # 3. ActuatorType / OperatorType
    if "ACTUATOR_ELECTRIC" in st or "D_MOTOR" in call:
        act_type, op_type = "Electric", "Motor"
    elif "ACTUATOR_GEAR" in st:
        act_type, op_type = "Gear", "Gear"
    elif "PNEU" in st or "L_ACT" in call or "D_ACT" in call:
        act_type, op_type = "Pneumatic", "Pneumatic"
    elif "D_HW" in call:
        act_type, op_type = "Handwheel", "Handwheel"
    elif any(k in call for k in ("L_LEVER", "L_HANDLE", "L_BAR")) or st in ("SHXI_BV", "SHXI_NVF"):
        act_type, op_type = "Lever", "Lever"
    elif "D_DIAPH" in call or "D_DOME" in call or "PRV" in st or "REDUCING" in st:
        act_type, op_type = "Diaphragm", "Diaphragm"
    elif any(k in st for k in ("CHECK", "PSV", "SAFETY", "TRAP", "STRAINER", "SPEC_", "HYDRAULIC")):
        act_type, op_type = "None", "None"
    else:
        act_type, op_type = "Manual", "Manual"

    # 4. ControlValve & ValveAlignment
    control_valve = 1 if any(k in st for k in ("CONTROL", "PRV", "REDUCING", "PNEU_SDV")) else 0
    if any(k in st for k in ("ANGLE", "PSV", "SAFETY", "TANK_BOTTOM")):
        alignment = "Angle"
    else:
        alignment = "Inline"

    return {
        "ValveBodyType": subtype or "Valve",
        "ValveAlignment": alignment,
        "ValveDetail": "Continuous",
        "ActuatorType": act_type,
        "OperatorType": op_type,
        "ActuatorHeight": round(float(height), 2),
        "ActuatorWidth": round(float(width), 2),
        "ControlValve": control_valve,
    }


def backfill_valve_actuator_fields(db_path_or_con):
    """修补已有 .pcat/.pspc 中 Valve 表缺失的 ActuatorHeight/ActuatorWidth/Length 等字段。

    返回已更新的行数。兼容 17 列（.pcat）与 23 列（.pspc）Valve 表，仅更新表中真实存在的列。
    """
    owns = isinstance(db_path_or_con, (str, os.PathLike))
    con = sqlite3.connect(str(db_path_or_con)) if owns else db_path_or_con
    updated = 0
    try:
        if not _table_exists(con, "Valve") or not _table_exists(con, "EngineeringItems"):
            return 0
        vcols = set(_columns(con, "Valve"))
        # 旧库或精简库可能没有 ContentIsoSymbolDefinition 列；缺失时按空值处理，不做角阀纠正。
        iso_expr = (
            "e.ContentIsoSymbolDefinition"
            if "ContentIsoSymbolDefinition" in set(_columns(con, "EngineeringItems"))
            else "NULL"
        )
        rows = con.execute(
            "SELECT v.PnPID, e.ContentGeometryTemplate, e.ContentGeometryParamDefinition, "
            "v.Length, v.ActuatorHeight, v.ActuatorWidth, v.ActuatorType, v.OperatorType, "
            "v.ValveAlignment, v.ValveDetail, v.ValveBodyType, v.ControlValve, "
            + iso_expr + " "
            "FROM Valve v JOIN EngineeringItems e ON v.PnPID = e.PnPID"
        ).fetchall()
        for row in rows:
            (
                pid, tmpl, param_def, cur_len, cur_h, cur_w,
                cur_act, cur_op, cur_align, cur_det, cur_body, cur_ctrl, iso_def,
            ) = row
            call = parse_param_definition(param_def)
            derived = derive_valve_actuator_fields(tmpl, call, subtype=cur_body or "Valve")
            new_len = _valve_face_length(call)
            sets = []
            params = []
            # 角式阀（ISO 符号 TYPE=VALVE-ANGLE：角式截止阀、各类安全阀）按 ASME 惯例写 Angle。
            # 旧数据已写成 Inline，不是空值，普通回填不会改；这里按 ISO 符号纠正。
            iso_angle = "VALVE-ANGLE" in str(iso_def or "").upper()
            if (iso_angle and "ValveAlignment" in vcols and derived.get("ValveAlignment") == "Angle"
                    and str(cur_align or "").strip().lower() != "angle"):
                sets.append('"ValveAlignment"=?')
                params.append("Angle")
                cur_align = "Angle"

            def _maybe(col, cur_val, new_val, positive_num=False):
                if col not in vcols or new_val is None:
                    return
                need = cur_val is None or (isinstance(cur_val, str) and not cur_val.strip())
                if positive_num and not need:
                    try:
                        need = float(cur_val) <= 0.0
                    except (TypeError, ValueError):
                        need = True
                if need:
                    sets.append('"%s"=?' % col)
                    params.append(new_val)

            _maybe("Length", cur_len, new_len, positive_num=True)
            _maybe("ActuatorHeight", cur_h, derived["ActuatorHeight"], positive_num=True)
            _maybe("ActuatorWidth", cur_w, derived["ActuatorWidth"], positive_num=True)
            _maybe("ActuatorType", cur_act, derived["ActuatorType"])
            _maybe("OperatorType", cur_op, derived["OperatorType"])
            _maybe("ValveAlignment", cur_align, derived["ValveAlignment"])
            _maybe("ValveDetail", cur_det, derived["ValveDetail"])
            _maybe("ValveBodyType", cur_body, derived["ValveBodyType"])
            _maybe("ControlValve", cur_ctrl, derived["ControlValve"])

            if sets:
                params.append(pid)
                con.execute('UPDATE "Valve" SET %s WHERE PnPID=?' % ",".join(sets), params)
                updated += 1
        if owns and updated:
            con.commit()
    finally:
        if owns:
            con.close()
    return updated


def clear_custom_designations(con, keep_classes=("Sleeve",)):
    """仅清空非保留类的 ComponentDesignation='Custom'，保留 Sleeve 等需要自定义长度的类别。"""
    if not _table_exists(con, "EngineeringItems"):
        return 0
    cols = set(_columns(con, "EngineeringItems"))
    if "ComponentDesignation" not in cols:
        return 0
    keep_tables = [
        str(cls).strip().replace('"', "")
        for cls in (keep_classes or ())
        if cls and _table_exists(con, str(cls).strip())
    ]
    if keep_tables:
        subqueries = " UNION ".join('SELECT PnPID FROM "%s"' % tbl for tbl in keep_tables)
        cur = con.execute(
            "UPDATE EngineeringItems SET ComponentDesignation=NULL "
            "WHERE ComponentDesignation='Custom' AND PnPID NOT IN (%s)" % subqueries
        )
    else:
        cur = con.execute(
            "UPDATE EngineeringItems SET ComponentDesignation=NULL "
            "WHERE ComponentDesignation='Custom'"
        )
    return cur.rowcount if cur.rowcount is not None and cur.rowcount > 0 else 0


_AUTOFLANGE_EXEMPT_TEMPLATES = frozenset({
    "FLANGE_EQ_NBT47021_22",
    "GASKET_BOLT_ENVELOPE_EXT",
    "GASKET_CAMPROFILE_20611",
    "GASKET_GRAPHITE_20609",
    "GASKET_NONMETAL_HGT20606",
    "GASKET_PTFE_ENVELOPE_20607",
    "GASKET_PTFE_FLAT",
    "GASKET_RTJ_OCTAGONAL",
    "GASKET_SPIRAL_HGT20610",
})


def normalize_flange_ports_and_autoflange(con, spec_name, is_spec=True):
    """修复 2 口 Flange 的 S2 端型（严禁 S1/S2 同为 FL）并补齐缺失的 AutoFlange 匹配法兰。

    背景：AutoCAD Plant 3D 的 AutoFlange 要求匹配 Flange 的 S1.EndType='FL' 且 S2 连接管道端型
    （PL/BV/SW/SO/THDF），若 S1/S2 均为 FL 则会报 "AutoFlange 无法对两个简单式法兰进行连接"。
    """
    if not (
        _table_exists(con, "EngineeringItems")
        and _table_exists(con, "Port")
        and _table_exists(con, "PartPort")
    ):
        return {"s2_fixed": 0, "blinds_fixed": 0, "autoflange_added": 0, "pn_fixed": 0}

    s2_fixed = 0
    blinds_fixed = 0
    autoflange_added = 0
    pn_fixed = 0

    # 1. 统一欧洲逗号小数压力等级（如 PN2,5 -> PN2.5）
    c1 = con.execute("UPDATE EngineeringItems SET PressureClass='PN2.5' WHERE PressureClass='PN2,5'")
    c2 = con.execute("UPDATE Port SET PressureClass='PN2.5' WHERE PressureClass='PN2,5'")
    pn_fixed = max(c1.rowcount or 0, 0) + max(c2.rowcount or 0, 0)

    # 2. GF 盲板（Blindflansche 误放 Flange 类且带 2 端口）：删 S2 并改为单端口，避免被 AutoFlange 误选
    ei_cols_set = set(_columns(con, "EngineeringItems"))
    blind_ids = []
    if "ConnectionPortCount" in ei_cols_set:
        blind_ids = [
            r[0] for r in con.execute(
                "SELECT e.PnPID FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                "WHERE b.PnPClassName='Flange' AND e.ContentGeometryTemplate='GF_BlindFlange_Gasket' "
                "AND (e.ShortDescription LIKE '%Blindflansch%' OR e.PartFamilyLongDesc LIKE '%Blindflansch%') "
                "AND COALESCE(e.ConnectionPortCount, 0) > 1"
            ).fetchall()
        ]
    if blind_ids:
        marks = ",".join("?" for _ in blind_ids)
        rel_ids = [r[0] for r in con.execute(f"SELECT PnPID FROM PartPort WHERE Part IN ({marks})", blind_ids).fetchall()]
        port_ids = [r[0] for r in con.execute(f"SELECT Port FROM PartPort WHERE Part IN ({marks})", blind_ids).fetchall()]
        if rel_ids:
            rm = ",".join("?" for _ in rel_ids)
            con.execute(f"DELETE FROM PnPRowRelations WHERE RelationshipTypeName='PartPort' AND RELID IN ({rm})", rel_ids)
        con.execute(f"DELETE FROM PartPort WHERE Part IN ({marks})", blind_ids)
        if port_ids:
            pm = ",".join("?" for _ in port_ids)
            con.execute(f"DELETE FROM Port WHERE PnPID IN ({pm})", port_ids)
            con.execute(f"DELETE FROM PnPBase WHERE PnPClassName='Port' AND PnPID IN ({pm})", port_ids)
        con.execute(f"UPDATE EngineeringItems SET ConnectionPortCount=1 WHERE PnPID IN ({marks})", blind_ids)
        blinds_fixed = len(blind_ids)

    # 3. 判定当前库默认管道端型（含 PL Pipe 用 PL，否则 BV）
    pipe_ets = {
        str(r[0] or "").upper()
        for r in con.execute(
            "SELECT DISTINCT e.EndType FROM EngineeringItems e "
            "JOIN PnPBase b ON b.PnPID=e.PnPID WHERE b.PnPClassName='Pipe'"
        ).fetchall()
    }
    target_pipe_end = "PL" if "PL" in pipe_ets else "BV"
    if str(spec_name or "").startswith(("P3dPyPadGF", "P3dPyPadHS", "P3dPyPadYL")):
        target_pipe_end = "PL"

    # 3a. 纠正 HSCPVC 等反向法兰（S1='SW', S2='FL' -> S1='FL', S2='PL'）
    rev_rows = con.execute(
        "SELECT e.PnPID, pr.PnPID FROM EngineeringItems e "
        "JOIN PnPBase b ON b.PnPID=e.PnPID "
        "JOIN PartPort pp ON pp.Part=e.PnPID JOIN Port pr ON pr.PnPID=pp.Port "
        "WHERE b.PnPClassName='Flange' AND e.EndType IN ('SW','PL','BV') AND pr.EndType='FL'"
    ).fetchall()
    for pid, port_id in rev_rows:
        con.execute("UPDATE EngineeringItems SET EndType='FL' WHERE PnPID=?", (pid,))
        # S2 改为非密封面端后同步清空 S2 端口的 Facing，避免接管端残留 FF/RF/LENS
        con.execute(
            "UPDATE Port SET EndType=?, Facing=CASE WHEN ? IN ('FL','LFL','WF','LUG') THEN Facing ELSE NULL END WHERE PnPID=?",
            (target_pipe_end, target_pipe_end, port_id),
        )
        s2_fixed += 1

    # 3b. 纠正所有 2 口非豁免 Flange（S1='FL' 且 S2='FL' -> S1='FL', S2=target_pipe_end）
    exempt_marks = ",".join("?" for _ in _AUTOFLANGE_EXEMPT_TEMPLATES)
    fl_fl_rows = con.execute(
        "SELECT pr.PnPID FROM EngineeringItems e "
        "JOIN PnPBase b ON b.PnPID=e.PnPID "
        "JOIN PartPort pp ON pp.Part=e.PnPID JOIN Port pr ON pr.PnPID=pp.Port "
        f"WHERE b.PnPClassName='Flange' AND e.EndType='FL' AND pr.EndType='FL' "
        f"AND e.ContentGeometryTemplate NOT IN ({exempt_marks})",
        tuple(_AUTOFLANGE_EXEMPT_TEMPLATES),
    ).fetchall()
    if fl_fl_rows:
        p_ids = [r[0] for r in fl_fl_rows]
        con.executemany(
            "UPDATE Port SET EndType=?, Facing=CASE WHEN ? IN ('FL','LFL','WF','LUG') THEN Facing ELSE NULL END WHERE PnPID=?",
            [(target_pipe_end, target_pipe_end, pid) for pid in p_ids],
        )
        s2_fixed += len(p_ids)

    # 4. 仅在含 Pipe 的等级库中补齐缺失的 AutoFlange 匹配法兰（从同库真实法兰行克隆，保留合法 CatalogId/CatalogPartFamilyId）
    if is_spec and (pipe_ets & {"PL", "BV", "UNIVERSAL_ET"}):
        pipe_nds = {
            round(float(r[0]), 3)
            for r in con.execute(
                "SELECT DISTINCT e.NominalDiameter FROM EngineeringItems e "
                "JOIN PnPBase b ON b.PnPID=e.PnPID "
                "WHERE b.PnPClassName='Pipe' AND e.NominalDiameter IS NOT NULL AND e.NominalDiameter > 0"
            ).fetchall()
        }
        fl_avail = set(con.execute(
            "SELECT DISTINCT ROUND(e.NominalDiameter,3), e.PressureClass, e.Facing "
            "FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
            "JOIN PartPort pp ON pp.Part=e.PnPID JOIN Port pr ON pr.PnPID=pp.Port "
            "WHERE b.PnPClassName='Flange' AND e.EndType='FL' "
            "AND pr.EndType IN ('PL','BV','SW','SO','THDF','Universal_ET')"
        ).fetchall())
        vl_need = sorted(
            {
                (round(float(r[0]), 3), r[1], r[2])
                for r in con.execute(
                    "SELECT DISTINCT e.NominalDiameter, e.PressureClass, e.Facing "
                    "FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                    "WHERE b.PnPClassName='Valve' AND e.EndType IN ('FL','WF','LUG') "
                    "AND e.NominalDiameter IS NOT NULL AND e.NominalDiameter > 0"
                ).fetchall()
                if round(float(r[0]), 3) in pipe_nds
            },
            key=lambda k: (k[0], str(k[1] or ""), str(k[2] or "")),
        )
        missing = [k for k in vl_need if k not in fl_avail]
        if missing:
            ei_cols = _columns(con, "EngineeringItems")
            fl_tbl_exists = _table_exists(con, "Flange")
            fl_cols = _columns(con, "Flange") if fl_tbl_exists else []
            # 读取同库全部可用 2 口法兰作为克隆母本（优先 GF_StubEnd_BackingFlange / YOULI_FLANGE_LJ_GB）
            donors = con.execute(
                "SELECT e.PnPID, ROUND(e.NominalDiameter,3), e.ContentGeometryTemplate, pr.PnPID "
                "FROM EngineeringItems e JOIN PnPBase b ON b.PnPID=e.PnPID "
                "JOIN PartPort pp ON pp.Part=e.PnPID JOIN Port pr ON pr.PnPID=pp.Port "
                "WHERE b.PnPClassName='Flange' AND e.EndType='FL' "
                "AND pr.EndType IN ('PL','BV','SW','SO','THDF','Universal_ET') "
                "AND COALESCE(e.ItemCode,'') NOT LIKE 'PYPAD_AF_%' "
                "ORDER BY CASE "
                "  WHEN e.ContentGeometryTemplate='GF_StubEnd_BackingFlange' THEN 0 "
                "  WHEN e.ContentGeometryTemplate='YOULI_FLANGE_LJ_GB' THEN 0 "
                "  ELSE 1 END, e.PnPID"
            ).fetchall()
            if donors:
                alloc = _IdAllocator(con)
                now = _ticks()
                for nd_val, pc_val, fc_val in missing:
                    # 优先同口径母本，无则取最接近口径
                    donor = next((d for d in donors if abs(d[1] - nd_val) < 1e-3), None)
                    if donor is None:
                        donor = min(donors, key=lambda d: abs(d[1] - nd_val))
                    src_pid, _, src_tmpl, src_port_id = donor
                    src_ei = dict(zip(
                        ei_cols,
                        con.execute("SELECT * FROM EngineeringItems WHERE PnPID=?", (src_pid,)).fetchone(),
                    ))
                    pc_tag = str(pc_val) if pc_val else "NONE"
                    fc_tag = str(fc_val) if fc_val else "NULL"
                    af_tag = f"DN{nd_val:g}_{pc_tag}_{fc_tag}"
                    part_id = alloc.next_base()
                    size_uuid = stable_uuid(f"specsize:{spec_name}:AUTOFLANGE:{af_tag}")
                    part_guid = stable_uuid(f"pnp:{spec_name}:AUTOFLANGE:{af_tag}")
                    _insert(con, "PnPBase", {
                        "PnPID": part_id,
                        "PnPClassName": "Flange",
                        "PnPStatus": 0,
                        "PnPRevision": 0,
                        "PnPGuid": guid_blob(part_guid),
                        "PnPTimestamp": now,
                    })
                    src_ei["PnPID"] = part_id
                    src_ei["SizeRecordId"] = guid_blob(size_uuid)
                    src_ei["NominalDiameter"] = nd_val
                    src_ei["EndType"] = "FL"
                    src_ei["PressureClass"] = pc_val
                    src_ei["Facing"] = fc_val
                    src_ei["ConnectionPortCount"] = 2
                    src_ei["ItemCode"] = f"PYPAD_AF_{af_tag}"[:255]
                    if src_ei.get("PartSizeLongDesc"):
                        src_ei["PartSizeLongDesc"] = (f"{src_ei['PartSizeLongDesc']} [AutoFlange {pc_tag}]")[:255]
                    _insert(con, "EngineeringItems", src_ei)
                    if _table_exists(con, "PipeRunComponent"):
                        _insert(con, "PipeRunComponent", {"PnPID": part_id})
                    if fl_tbl_exists:
                        fl_row = con.execute("SELECT * FROM Flange WHERE PnPID=?", (src_pid,)).fetchone()
                        if fl_row:
                            fl_dict = dict(zip(fl_cols, fl_row))
                            fl_dict["PnPID"] = part_id
                            _insert(con, "Flange", fl_dict)
                        else:
                            _insert(con, "Flange", {"PnPID": part_id})
                    # 写入 S2 端口（连接管道端 target_pipe_end）
                    port_cols = _columns(con, "Port")
                    src_pr = dict(zip(
                        port_cols,
                        con.execute("SELECT * FROM Port WHERE PnPID=?", (src_port_id,)).fetchone(),
                    ))
                    port_id = alloc.next_base()
                    rel_id = alloc.next_rel()
                    port_uuid = stable_uuid(f"port:{spec_name}:AUTOFLANGE:{af_tag}:S2")
                    _insert(con, "PnPBase", {
                        "PnPID": port_id,
                        "PnPClassName": "Port",
                        "PnPStatus": 0,
                        "PnPRevision": 0,
                        "PnPGuid": guid_blob(stable_uuid(f"pnpport:{spec_name}:AUTOFLANGE:{af_tag}:S2")),
                        "PnPTimestamp": now,
                    })
                    src_pr["PnPID"] = port_id
                    src_pr["SizeRecordId"] = guid_blob(port_uuid)
                    src_pr["PortName"] = "S2"
                    src_pr["NominalDiameter"] = nd_val
                    src_pr["EndType"] = target_pipe_end
                    src_pr["PressureClass"] = pc_val
                    # S2 为接管焊接/承插/平端时不得携带法兰密封面 Facing
                    src_pr["Facing"] = fc_val if target_pipe_end in _FACING_ALLOWED_ENDS else None
                    _insert(con, "Port", src_pr)
                    _insert(con, "PartPort", {
                        "PnPID": rel_id,
                        "PnPGuid": guid_blob(stable_uuid(f"rel:{spec_name}:AUTOFLANGE:{af_tag}:S2")),
                        "PnPTimestamp": now,
                        "Part": part_id,
                        "Port": port_id,
                        "Name": "S2",
                    })
                    con.execute(
                        'INSERT INTO PnPRowRelations ("ROWID", RELID, RelationshipTypeName) VALUES (?,?,?)',
                        (part_id, rel_id, "PartPort"),
                    )
                    con.execute(
                        'INSERT INTO PnPRowRelations ("ROWID", RELID, RelationshipTypeName) VALUES (?,?,?)',
                        (port_id, rel_id, "PartPort"),
                    )
                    autoflange_added += 1
                alloc.flush(con)

    return {
        "s2_fixed": s2_fixed,
        "blinds_fixed": blinds_fixed,
        "autoflange_added": autoflange_added,
        "pn_fixed": pn_fixed,
    }


_FLANGED_END_TYPES = ("FL", "LFL", "WF", "LUG")

# 依据 DIN 2501 / HG/T 20592 PN10/PN16 公称通径推导双头螺柱规格（规格名、数量、法兰对夹长度 mm）
_METRIC_BOLT_TABLE = (
    (15.0, "M12", 4, 65.0),
    (25.0, "M12", 4, 70.0),
    (32.0, "M16", 4, 75.0),
    (40.0, "M16", 4, 80.0),
    (50.0, "M16", 4, 85.0),
    (65.0, "M16", 4, 85.0),
    (80.0, "M16", 8, 90.0),
    (100.0, "M16", 8, 95.0),
    (125.0, "M16", 8, 100.0),
    (150.0, "M20", 8, 110.0),
    (200.0, "M20", 12, 115.0),
    (250.0, "M24", 12, 130.0),
    (300.0, "M24", 12, 135.0),
    (350.0, "M24", 16, 145.0),
    (400.0, "M27", 16, 155.0),
    (500.0, "M30", 20, 170.0),
    (600.0, "M33", 20, 185.0),
    (800.0, "M36", 24, 210.0),
    (1000.0, "M39", 28, 230.0),
    (1200.0, "M45", 32, 255.0),
    (1600.0, "M52", 36, 290.0),
    (2000.0, "M56", 44, 320.0),
)


def _metric_bolt_spec(nd):
    nd_val = float(nd)
    for limit_nd, bolt_size, count, length in _METRIC_BOLT_TABLE:
        if nd_val <= limit_nd + 1e-6:
            return bolt_size, count, length
    return "M64", 48, 360.0


def seed_flange_fasteners(con, spec_name, is_spec=True):
    """为等级库中的全部 FL/LFL/WF/LUG 端口补齐缺失的 Gasket 与 BoltSet（IsLugSet=0/1）。

    匹配条件严格对齐 DefaultConnectorsConfig.xml：
      - Flanged: Gasket(ND, Facing, PressureClass) + BoltSet(ND, IsLugSet=0, Facing, PressureClass)
      - Lug: Gasket(ND, Facing, PressureClass) + BoltSet(ND, IsLugSet=1, Facing, PressureClass)
      - WaferFlanged / WaferWafer: Gasket(ND, Facing, PressureClass)
    幂等写入：使用 SQLite `IS` 运算符比较可空列（PressureClass / Facing），避免 NULL 漏判重复。
    """
    if not is_spec:
        return {"combos": 0, "gaskets_added": 0, "boltsets_added": 0}
    if not (
        _table_exists(con, "EngineeringItems")
        and _table_exists(con, "Fasteners")
        and _table_exists(con, "Gasket")
        and _table_exists(con, "BoltSet")
    ):
        return {"combos": 0, "gaskets_added": 0, "boltsets_added": 0}

    ei_cols = set(_columns(con, "EngineeringItems"))
    ft_expr = "FlangeThickness" if "FlangeThickness" in ei_cols else "NULL"
    marks = ",".join("?" for _ in _FLANGED_END_TYPES)

    # 汇总主端口 S1 与副端口 S2..S4 的全部法兰端型组合（按 (ND, PressureClass, Facing) 归一）
    combo_meta = {}
    for nd, od, pc, facing, fl_thk in con.execute(
        "SELECT NominalDiameter, MatchingPipeOd, PressureClass, Facing, %s "
        "FROM EngineeringItems "
        "WHERE EndType IN (%s) AND NominalDiameter IS NOT NULL AND NominalDiameter > 0"
        % (ft_expr, marks),
        _FLANGED_END_TYPES,
    ).fetchall():
        key = (round(float(nd), 4), pc, facing)
        rec = combo_meta.setdefault(key, {"od": None, "fl_thk": None})
        if od is not None and float(od) > 0.0:
            if rec["od"] is None or float(od) > rec["od"]:
                rec["od"] = float(od)
        if fl_thk is not None and float(fl_thk) > 0.0:
            if rec["fl_thk"] is None or float(fl_thk) > rec["fl_thk"]:
                rec["fl_thk"] = float(fl_thk)

    if _table_exists(con, "Port"):
        port_cols = set(_columns(con, "Port"))
        p_ft_expr = "FlangeThickness" if "FlangeThickness" in port_cols else "NULL"
        for nd, od, pc, facing, fl_thk in con.execute(
            "SELECT NominalDiameter, MatchingPipeOd, PressureClass, Facing, %s "
            "FROM Port "
            "WHERE EndType IN (%s) AND NominalDiameter IS NOT NULL AND NominalDiameter > 0"
            % (p_ft_expr, marks),
            _FLANGED_END_TYPES,
        ).fetchall():
            key = (round(float(nd), 4), pc, facing)
            rec = combo_meta.setdefault(key, {"od": None, "fl_thk": None})
            if od is not None and float(od) > 0.0:
                if rec["od"] is None or float(od) > rec["od"]:
                    rec["od"] = float(od)
            if fl_thk is not None and float(fl_thk) > 0.0:
                if rec["fl_thk"] is None or float(fl_thk) > rec["fl_thk"]:
                    rec["fl_thk"] = float(fl_thk)

    if not combo_meta:
        return {"combos": 0, "gaskets_added": 0, "boltsets_added": 0}

    alloc = _IdAllocator(con)
    gaskets_added = 0
    boltsets_added = 0
    has_port_tables = _table_exists(con, "Port") and _table_exists(con, "PartPort")
    ei_cols = _columns(con, "EngineeringItems")
    primary_catalog_id = None
    if is_spec and "CatalogId" in ei_cols:
        cid_row = con.execute(
            "SELECT CatalogId FROM EngineeringItems "
            "WHERE CatalogId IS NOT NULL AND TRIM(CatalogId) != '' LIMIT 1"
        ).fetchone()
        primary_catalog_id = (cid_row[0] if cid_row and cid_row[0] else spec_name)
    now = _ticks()

    for (nd, pc, facing) in sorted(combo_meta, key=lambda k: (k[0], str(k[1] or ""), str(k[2] or ""))):
        meta = combo_meta[(nd, pc, facing)]
        od = meta["od"] if meta["od"] and meta["od"] > 0.0 else nd
        fl_thk = meta["fl_thk"]
        pc_tag = str(pc) if pc is not None and str(pc).strip() else "NONE"
        face_tag = str(facing) if facing is not None and str(facing).strip() else "NULL"
        pc_label = str(pc).strip() if pc is not None and str(pc).strip() else ""
        face_label = str(facing).strip() if facing is not None and str(facing).strip() else ""
        tag = f"DN{nd:g}_{pc_tag}_{face_tag}"

        # 1. 补齐 Gasket（PartCategory='Fasteners'，CPMGP 双口垫片，S1/S2 口径一致）
        g_exists = con.execute(
            "SELECT 1 FROM EngineeringItems e "
            "JOIN PnPBase b ON b.PnPID = e.PnPID "
            "WHERE b.PnPClassName='Gasket' AND e.PartCategory='Fasteners' "
            "AND ABS(e.NominalDiameter - ?) < 1e-4 "
            "AND e.PressureClass IS ? AND e.Facing IS ? LIMIT 1",
            (nd, pc, facing),
        ).fetchone()
        if not g_exists:
            part_id = alloc.next_base()
            fam_uuid = stable_uuid(f"spec:{spec_name}:FASTENER:GASKET:{pc_tag}:{face_tag}")
            size_uuid = stable_uuid(f"specsize:{spec_name}:FASTENER:GASKET:{tag}")
            part_guid = stable_uuid(f"pnp:{spec_name}:FASTENER:GASKET:{tag}")
            d2 = round(max(nd, 1.0), 2)
            d1 = round(max(od, nd) + max(24.0, nd * 0.12), 2)
            if d1 <= d2:
                d1 = round(d2 + 24.0, 2)
            desc_suffix = " ".join(x for x in (pc_label, face_label) if x)
            _insert(con, "PnPBase", {
                "PnPID": part_id,
                "PnPClassName": "Gasket",
                "PnPStatus": 0,
                "PnPRevision": 0,
                "PnPGuid": guid_blob(part_guid),
                "PnPTimestamp": now,
            })
            _insert(con, "EngineeringItems", {
                "PnPID": part_id,
                "PartFamilyId": guid_blob(fam_uuid),
                "PartFamilyLongDesc": (f"法兰密封垫片 {desc_suffix}" if desc_suffix else "法兰密封垫片")[:255],
                "PartSizeLongDesc": (f"法兰密封垫片 DN{nd:g} {desc_suffix} L=2mm".replace("  ", " ").strip())[:255],
                "ShortDescription": "法兰密封垫片",
                "ItemCode": f"PYPAD_GSK_{tag}"[:255],
                "ConnectionPortCount": 2,
                "SizeRecordId": guid_blob(size_uuid),
                "PortName": "S1",
                "NominalDiameter": nd,
                "NominalUnit": "mm",
                "MatchingPipeOd": od,
                "EndType": "Undefined_ET",
                "EngagementLength": 0.0,
                "LengthUnit": "mm",
                "PartCategory": "Fasteners",
                "ContentDomain": "P3D",
                "ContentGeometryParamDefinition": f"D1={d1:.2f},D2={d2:.2f},L=2.00",
                "ContentIsoSymbolDefinition": "TYPE=GASKET",
                "ContentGeometryTemplate": "CPMGP",
                "CatalogId": primary_catalog_id if primary_catalog_id is not None else None,
                "PartVersion": "4_0",
                "PressureClass": pc,
                "Facing": facing,
                "WallThickness": 0.0,
            })
            _insert(con, "Fasteners", {"PnPID": part_id})
            _insert(con, "Gasket", {"PnPID": part_id, "Shop_Field": "Field"})
            if has_port_tables:
                port_id = alloc.next_base()
                rel_id = alloc.next_rel()
                port_uuid = stable_uuid(f"port:{spec_name}:FASTENER:GASKET:{tag}:S2")
                _insert(con, "PnPBase", {
                    "PnPID": port_id,
                    "PnPClassName": "Port",
                    "PnPStatus": 0,
                    "PnPRevision": 0,
                    "PnPGuid": guid_blob(stable_uuid(f"pnpport:{spec_name}:FASTENER:GASKET:{tag}:S2")),
                    "PnPTimestamp": now,
                })
                _insert(con, "Port", {
                    "PnPID": port_id,
                    "SizeRecordId": guid_blob(port_uuid),
                    "PortName": "S2",
                    "NominalDiameter": nd,
                    "NominalUnit": "mm",
                    "MatchingPipeOd": od,
                    "EndType": "Undefined_ET",
                    "EngagementLength": 0.0,
                    "LengthUnit": "mm",
                    "PressureClass": pc,
                    "Facing": facing,
                })
                _insert(con, "PartPort", {
                    "PnPID": rel_id,
                    "PnPGuid": guid_blob(stable_uuid(f"rel:{spec_name}:FASTENER:GASKET:{tag}:S2")),
                    "PnPTimestamp": now,
                    "Part": part_id,
                    "Port": port_id,
                    "Name": "S2",
                })
                con.execute(
                    'INSERT INTO PnPRowRelations ("ROWID", RELID, RelationshipTypeName) VALUES (?,?,?)',
                    (part_id, rel_id, "PartPort"),
                )
                con.execute(
                    'INSERT INTO PnPRowRelations ("ROWID", RELID, RelationshipTypeName) VALUES (?,?,?)',
                    (port_id, rel_id, "PartPort"),
                )
            gaskets_added += 1

        # 2. 补齐 BoltSet（IsLugSet=0 用于 Flanged，IsLugSet=1 用于 Lug）
        bolt_size, bolt_count, base_len = _metric_bolt_spec(nd)
        for is_lug in (0, 1):
            b_exists = con.execute(
                "SELECT 1 FROM EngineeringItems e "
                "JOIN PnPBase b ON b.PnPID = e.PnPID "
                "JOIN BoltSet bs ON bs.PnPID = e.PnPID "
                "WHERE b.PnPClassName='BoltSet' "
                "AND ABS(e.NominalDiameter - ?) < 1e-4 "
                "AND e.PressureClass IS ? AND e.Facing IS ? "
                "AND COALESCE(bs.IsLugSet, 0) = ? LIMIT 1",
                (nd, pc, facing, is_lug),
            ).fetchone()
            if b_exists:
                continue
            part_id = alloc.next_base()
            fam_uuid = stable_uuid(f"spec:{spec_name}:FASTENER:BOLTSET:{is_lug}:{pc_tag}:{face_tag}")
            size_uuid = stable_uuid(f"specsize:{spec_name}:FASTENER:BOLTSET:{is_lug}:{tag}")
            part_guid = stable_uuid(f"pnp:{spec_name}:FASTENER:BOLTSET:{is_lug}:{tag}")
            bolt_len = round(max(base_len * 0.55, 35.0), 1) if is_lug else float(base_len)
            kind_label = "支耳螺栓副" if is_lug else "法兰螺栓副"
            desc_suffix = " ".join(x for x in (pc_label, face_label) if x)
            _insert(con, "PnPBase", {
                "PnPID": part_id,
                "PnPClassName": "BoltSet",
                "PnPStatus": 0,
                "PnPRevision": 0,
                "PnPGuid": guid_blob(part_guid),
                "PnPTimestamp": now,
            })
            _insert(con, "EngineeringItems", {
                "PnPID": part_id,
                "PartFamilyId": guid_blob(fam_uuid),
                "PartFamilyLongDesc": (f"{kind_label} {desc_suffix}" if desc_suffix else kind_label)[:255],
                "PartSizeLongDesc": (f"Stud Bolt {bolt_size} x {bolt_len:g}mm ({bolt_count}x) DN{nd:g} {desc_suffix}".strip())[:255],
                "ShortDescription": kind_label,
                "ItemCode": f"PYPAD_BLT_{'LUG' if is_lug else 'FL'}_{tag}"[:255],
                "SizeRecordId": guid_blob(size_uuid),
                "PortName": "S1",
                "NominalDiameter": nd,
                "NominalUnit": "mm",
                "MatchingPipeOd": od,
                "LengthUnit": "mm",
                "PartCategory": "Fasteners",
                "ContentDomain": "P3D",
                "ContentIsoSymbolDefinition": "TYPE=BOLT",
                "CatalogId": primary_catalog_id if primary_catalog_id is not None else None,
                "PartVersion": "4_0",
                "PressureClass": pc,
                "Facing": facing,
                "FlangeThickness": fl_thk,
            })
            _insert(con, "Fasteners", {"PnPID": part_id})
            _insert(con, "BoltSet", {
                "PnPID": part_id,
                "Shop_Field": "Field",
                "BoltSize": bolt_size,
                "NumberInSet": f"{bolt_count:.2f}",
                "IsLugSet": is_lug,
                "Length": bolt_len,
                "StudTypeDescription": "Stud Bolt",
                "StudDescription": "Lg, ",
                "BoltCompatibleStd": "DIN 976",
            })
            boltsets_added += 1

    if gaskets_added or boltsets_added:
        alloc.flush(con)
        for cls_name in ("Fasteners", "Gasket", "BoltSet"):
            _ensure_pnp_view(con, cls_name, force_recreate=False)

    return {
        "combos": len(combo_meta),
        "gaskets_added": gaskets_added,
        "boltsets_added": boltsets_added,
    }


def _elbow_geometry_fields(job, call):
    """推导 Elbow 物理表的 PathAngle（度）与 CurveRadius（mm），避免 Plant 3D 自动布管因空值插入短管。"""
    stem = str((job or {}).get("stem") or "").upper()
    call = call if isinstance(call, dict) else {}

    angle = None
    for key in ("ANG", "A"):
        val = _pos_float(call, key)
        if val is not None and val <= 180.0:
            angle = val
            break
    if angle is None:
        if "1125" in stem:
            angle = 11.25
        elif "225" in stem:
            angle = 22.5
        elif "180" in stem:
            angle = 180.0
        elif "45" in stem:
            angle = 45.0
        elif "90" in stem or stem.startswith("CT_ELBOW_") or "ELBOW" in stem or stem in (
            "BEND_3D_5D_SHT3408", "FITTING_FRP_HDPE_FUSION", "FITTING_SW_GBT14383"
        ):
            angle = 90.0

    radius = None
    if stem == "ELBOW_180_SR_B169":
        o_dist = _pos_float(call, "O_DIST")
        if o_dist is not None:
            radius = round(o_dist * 0.5, 3)
    if stem in ("CT_ELBOW_H90", "CT_ELBOW_H90_R"):
        l_val = _pos_float(call, "L")
        b_val = _pos_float(call, "B")
        if l_val is not None and b_val is not None and l_val > b_val * 0.5:
            radius = round(l_val - b_val * 0.5, 3)
    elif stem in ("CT_ELBOW_V_UP", "CT_ELBOW_V_DOWN"):
        l_val = _pos_float(call, "L")
        h_val = _pos_float(call, "H")
        if l_val is not None and h_val is not None and l_val > h_val * 0.5:
            radius = round(l_val - h_val * 0.5, 3)
    elif stem.startswith(("CT_ELBOW_VL_", "CT_ELBOW_VR_")):
        l1_val = _pos_float(call, "L1")
        b_val = _pos_float(call, "B")
        if l1_val is not None and b_val is not None and l1_val > b_val * 0.5:
            radius = round(l1_val - b_val * 0.5, 3)

    if radius is None:
        radius = _pos_float(call, "R_BEND", "R", "RADIUS", "CR", "A_LEN", "L1", "L", "H")

    out = {}
    if angle is not None:
        out["PathAngle"] = round(float(angle), 3)
    if radius is not None:
        out["CurveRadius"] = round(float(radius), 3)
    return out


_FACING_ALLOWED_ENDS = frozenset({"FL", "LFL", "WF", "LUG"})
_VALID_FACINGS = frozenset({"RF", "FF", "RTJ", "MFM", "TG", "LENS", "LJ", "FM", "M", "B", "C", "D", "E"})


def _sanitize_pressure_schedule(pressure, schedule):
    """防止壁厚代号 SCH40/SCH80/STD/XS/XXS 误写入 PressureClass。"""
    pc = (pressure or "").strip() or None
    sch = (schedule or "").strip() or None
    if pc:
        pc_up = pc.upper()
        if pc_up.startswith("SCH") or pc_up in ("STD", "XS", "XXS"):
            if not sch:
                sch = pc
            pc = None
    return pc, sch


def _sanitize_facing(pnp_class, end_type, facing):
    """仅允许法兰/对夹/支耳端口或垫片保留合法密封面 Facing，防止 BW/SW/NPT 污染。"""
    fc = (facing or "").strip()
    if not fc:
        return None
    et_up = (end_type or "").strip().upper()
    if pnp_class != "Gasket" and et_up not in _FACING_ALLOWED_ENDS:
        return None
    if fc.upper() not in _VALID_FACINGS:
        return None
    return fc


def _insert_part(con, job, size, part_id, family_uuid, size_uuid, catalog_family, is_spec, catalog_name):
    now = _ticks()
    # 基于已含库命名空间（cat:/spec:）的 size_uuid 派生 PnPGuid，确保同包 .pcat/.pspc 零 GUID 冲突
    part_guid = stable_uuid("pnp:%s" % size_uuid)
    _insert(con, "PnPBase", {
        "PnPID": part_id,
        "PnPClassName": job["pnp_class"],
        "PnPStatus": 0,
        "PnPRevision": 0,
        "PnPGuid": guid_blob(part_guid),
        "PnPTimestamp": now,
    })
    is_flange_port1 = (size["ends"][0] or "").upper() in ("FL", "WF", "LUG", "LFL")
    nom_unit = size.get("nominal_unit") or job.get("nominal_unit") or "mm"
    pc_clean, sch_clean = _sanitize_pressure_schedule(size.get("pressure"), size.get("schedule"))
    fc_clean = _sanitize_facing(job.get("pnp_class"), size["ends"][0], size.get("facing"))
    values = {
        "PnPID": part_id,
        "PartFamilyId": guid_blob(family_uuid),
        "PartFamilyLongDesc": job["tooltip"][:255],
        "PartSizeLongDesc": size["long"],
        "ShortDescription": size["short"],
        "ItemCode": size["item_code"],
        "Material": size["material"] or None,
        "MaterialCode": size.get("material_code") or None,
        "Manufacturer": size.get("manufacturer") or None,
        "CompatibleStandard": size["standard"] or None,
        "DesignStd": size.get("design_std") or None,
        "DesignPressureFactor": size.get("design_pressure_factor"),
        "Weight": size["weight"],
        "WeightUnit": size.get("weight_unit") or ("kg" if size["weight"] is not None else None),
        "ConnectionPortCount": job["ports"],
        "SizeRecordId": guid_blob(size_uuid),
        "PortName": "S1",
        "NominalDiameter": size["nominals"][0],
        "NominalUnit": nom_unit,
        "MatchingPipeOd": size["ods"][0],
        "EndType": size["ends"][0],
        "EngagementLength": size.get("engagement_length", 0.0),
        "LengthUnit": "mm",
        "PartCategory": job["category"],
        "ComponentDesignation": size.get("component_designation") or None,
        "ContentDomain": "P3D",
        "ContentGeometryParamDefinition": size["param_def"],
        "ContentIsoSymbolDefinition": size["iso"] or None,
        "ContentGeometryTemplate": job["stem"],
        "PartVersion": "4_0",
        "PressureClass": pc_clean,
        "Facing": fc_clean,
        "Schedule": sch_clean,
        "WallThickness": size.get("wall_thickness"),
        "FlangeThickness": size.get("flange_thickness") if is_flange_port1 else None,
        "FlangeStd": (size.get("flange_std") or None) if is_flange_port1 else None,
        "GasketStd": (size.get("gasket_std") or None) if is_flange_port1 else None,
    }
    if is_spec:
        values["CatalogPartFamilyId"] = guid_blob(catalog_family)
        values["CatalogId"] = catalog_name
    _insert(con, "EngineeringItems", values)
    subtype = size["subtype"] or ("Support" if job["pnp_class"] == "Support" else None)
    # 原厂 CS150：Valve.Length / Reducer.Length 等于脚本端面距离（参数 L）。
    # 空着时 Plant 按 0 缩放，阀门退回系统手轮，大小头被压成对尖双锥。
    call = size.get("call") or {}
    param_types = dict(job.get("params") or ())
    length = _face_length(call, param_types=param_types, pnp_class=job.get("pnp_class") or "")
    valve_length = _valve_face_length(call) if "Valve" in job["chain"] else length
    valve_meta = derive_valve_actuator_fields(job["stem"], call, subtype=subtype) if "Valve" in job["chain"] else None
    for table in job["chain"]:
        extra = {"PnPID": part_id}
        cols = _columns(con, table)
        if table == "Support" and subtype and "PartSubType" in cols:
            extra["PartSubType"] = subtype
        if table == "Nozzle":
            if subtype and "PartSubType" in cols:
                extra["PartSubType"] = subtype
            if "Length" in cols and isinstance(length, (int, float)):
                extra["Length"] = float(length)
        if table == "ValveActuator":
            act_meta = derive_valve_actuator_fields(job["stem"], call, subtype=subtype)
            for col_name in ("OperatorType", "ActuatorType", "ActuatorHeight", "ActuatorWidth", "ControlValve"):
                if col_name in cols and act_meta.get(col_name) is not None:
                    extra[col_name] = act_meta[col_name]
        if table == "Valve" and valve_meta:
            for col_name, col_val in valve_meta.items():
                if col_name in cols and col_val is not None:
                    extra[col_name] = col_val
            if "Length" in cols and isinstance(valve_length, (int, float)):
                extra["Length"] = float(valve_length)
        elif table == "Pipe":
            if "Length" in cols:
                pipe_len = size.get("pipe_length")
                if pipe_len is not None:
                    extra["Length"] = float(pipe_len)
                elif isinstance(length, (int, float)):
                    extra["Length"] = float(length)
            if "UseFixedLength" in cols and size.get("use_fixed_length") is not None:
                extra["UseFixedLength"] = int(size["use_fixed_length"])
        elif table == "Elbow":
            elbow_meta = _elbow_geometry_fields(job, call)
            for col_name, col_val in elbow_meta.items():
                if col_name in cols and col_val is not None:
                    extra[col_name] = col_val
        elif "Length" in cols and isinstance(length, (int, float)):
            extra["Length"] = float(length)
        if table == "SingleBranchFitting" and "BranchAngle1" in cols and "A" in size["call"]:
            try:
                extra["BranchAngle1"] = float(size["call"]["A"])
            except (TypeError, ValueError):
                pass
        if table == "Cross" and "BranchAngle1" in cols:
            try:
                extra["BranchAngle1"] = float(size["call"].get("A", 90.0))
            except (TypeError, ValueError):
                extra["BranchAngle1"] = 90.0
        _insert(con, table, extra)


def _insert_port(con, job, size, part_id, port_id, rel_id, index, port_uuid):
    now = _ticks()
    # 基于已含库命名空间（cat:/spec:）的 port_uuid 派生 Port.PnPGuid，防止 Spec Editor 同时打开库与等级库假死
    _insert(con, "PnPBase", {
        "PnPID": port_id,
        "PnPClassName": "Port",
        "PnPStatus": 0,
        "PnPRevision": 0,
        "PnPGuid": guid_blob(stable_uuid("pnpport:%s" % port_uuid)),
        "PnPTimestamp": now,
    })
    port_end = size["ends"][index - 1]
    is_flange_port = (port_end or "").upper() in ("FL", "WF", "LUG", "LFL")
    nom_unit = size.get("nominal_unit") or job.get("nominal_unit") or "mm"
    pc_clean, sch_clean = _sanitize_pressure_schedule(size.get("pressure"), size.get("schedule"))
    # S2~SN 若非密封面端（如法兰接管端 BV/SW/SO/PL/THDF）强制清空 Facing，防止继承 S1 的 RF
    fc_clean = _sanitize_facing(job.get("pnp_class"), port_end, size.get("facing"))
    _insert(con, "Port", {
        "PnPID": port_id,
        "SizeRecordId": guid_blob(port_uuid),
        "PortName": "S%d" % index,
        "NominalDiameter": size["nominals"][index - 1],
        "NominalUnit": nom_unit,
        "MatchingPipeOd": size["ods"][index - 1],
        "EndType": port_end,
        "EngagementLength": size.get("engagement_length", 0.0),
        "LengthUnit": "mm",
        "PressureClass": pc_clean,
        "Facing": fc_clean,
        "Schedule": sch_clean,
        "WallThickness": size.get("wall_thickness"),
        "FlangeThickness": size.get("flange_thickness") if is_flange_port else None,
        "FlangeStd": (size.get("flange_std") or None) if is_flange_port else None,
        "GasketStd": (size.get("gasket_std") or None) if is_flange_port else None,
    })
    _insert(con, "PartPort", {
        "PnPID": rel_id,
        "PnPGuid": guid_blob(stable_uuid("rel:%s" % port_uuid)),
        "PnPTimestamp": now,
        "Part": part_id,
        "Port": port_id,
        "Name": "S%d" % index,
    })
    con.execute(
        'INSERT INTO PnPRowRelations ("ROWID", RELID, RelationshipTypeName) VALUES (?,?,?)',
        (part_id, rel_id, "PartPort"),
    )
    con.execute(
        'INSERT INTO PnPRowRelations ("ROWID", RELID, RelationshipTypeName) VALUES (?,?,?)',
        (port_id, rel_id, "PartPort"),
    )


def _insert(con, table, values):
    cols = _columns(con, table)
    keys = [key for key in values if key in cols and values[key] is not None]
    if not keys:
        raise PublishError("表 " + table + " 没有可写的列")
    sql = 'INSERT INTO "%s" (%s) VALUES (%s)' % (
        table,
        ",".join('"%s"' % key for key in keys),
        ",".join("?" for _ in keys),
    )
    con.execute(sql, [values[key] for key in keys])


_EMPTY_BRANCHTABLE_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<SpecificationBranchTable xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
    ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
    '  <BranchSymbols />\n  <Branches />\n</SpecificationBranchTable>'
)
_EMPTY_PRIORITIES_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<SpecificationPartUsePriorities xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
    ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
    '  <PartUsePriorites />\n</SpecificationPartUsePriorities>'
)
_EMPTY_NOTES_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<SpecificaitonNotes xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
    ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" />'
)


def _write_pspx(dest, donor, spec_file):
    """生成干净的 .pspx 外壳：绑定目标 .pspc 并清空模板库遗留的支管表与优先级 GUID。"""
    if not os.path.isfile(donor):
        raise PublishError("找不到等级库外壳: " + donor)
    folder = os.path.dirname(dest)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    source = zipfile.ZipFile(donor, "r")
    target = zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED)
    try:
        for info in source.infolist():
            norm = info.filename.replace("\\", "/").lower()
            data = source.read(info.filename)
            if norm.endswith("_rels/.rels"):
                text = data.decode("utf-8")
                import re
                text = re.sub(r'Target="[^"]+\.pspc"', 'Target="%s"' % spec_file, text, count=1)
                data = text.encode("utf-8")
            elif norm.endswith("branchtable.xml"):
                data = _EMPTY_BRANCHTABLE_XML.encode("utf-8")
            elif norm.endswith("partusepriorities.xml"):
                data = _EMPTY_PRIORITIES_XML.encode("utf-8")
            elif norm.endswith("specnotes.xml"):
                data = _EMPTY_NOTES_XML.encode("utf-8")
            target.writestr(info, data)
    finally:
        source.close()
        target.close()


def _columns(con, table):
    return [row[1] for row in con.execute('PRAGMA table_info("%s")' % table.replace('"', ""))]


def _table_exists(con, name):
    return con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def _pnpid_tables(con):
    found = []
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        if name.startswith("sqlite"):
            continue
        cols = _columns(con, name)
        if "PnPID" in cols:
            found.append(name)
    return found


def _set_counter(con, table, value):
    if not _table_exists(con, table):
        return
    con.execute("UPDATE %s SET cnt=?" % table, (value,))


def _ticks():
    epoch = datetime.datetime(1, 1, 1)
    return int((datetime.datetime.utcnow() - epoch).total_seconds() * 10000000)


def _same_path(left, right):
    return os.path.normcase(os.path.abspath(left)) == os.path.normcase(os.path.abspath(right))


class _IdAllocator(object):
    def __init__(self, con):
        self.base = con.execute("SELECT COALESCE(MAX(PnPID),0) FROM PnPBase").fetchone()[0] or 0
        if _table_exists(con, "PartPort"):
            self.rel = con.execute("SELECT COALESCE(MAX(PnPID),0) FROM PartPort").fetchone()[0] or 0
        else:
            self.rel = 0

    def next_base(self):
        self.base += 1
        return self.base

    def next_rel(self):
        self.rel += 1
        return self.rel

    def flush(self, con):
        _set_counter(con, "PnPSys_PnPBase_PnPID", self.base + 1)
        _set_counter(con, "PnPSys_RelationshipSystem_PnPID", self.rel + 1)
