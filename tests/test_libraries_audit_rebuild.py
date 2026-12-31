"""Self-contained unit tests for ``tools/rebuild_libraries.py`` and ``tools/audit_libraries.py``.

Does not require an external AutoCAD Plant 3D installation: constructs a minimal
standards-compliant Plant 3D SQLite donor catalog/spec and sample scripts/CSVs/PNGs
inside ``tmp_path`` so the tests run cleanly in any local or CI checkout.
"""

from __future__ import annotations

import base64
import json
import sqlite3
import sys
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

from plant3d_manifold.catalog import store as catalog_store
import audit_libraries
import rebuild_libraries

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def _create_minimal_donor_db(db_path: Path, is_spec: bool) -> None:
    """Create a minimal Plant 3D schema donor SQLite DB compatible with ``store.py``."""
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(str(db_path))
    try:
        cur = con.cursor()
        cur.executescript(
            """
            CREATE TABLE RepositoryDescriptor (
                PnPID INTEGER PRIMARY KEY,
                Name VARCHAR(255),
                RepositoryID VARCHAR(255),
                Description VARCHAR(255),
                Type VARCHAR(255),
                ContentType VARCHAR(64),
                Version VARCHAR(32),
                OriginalVersion VARCHAR(32)
            );
            CREATE TABLE PnPBase (
                PnPID INTEGER PRIMARY KEY,
                PnPClassName VARCHAR(100),
                PnPStatus INTEGER,
                PnPRevision INTEGER,
                PnPGuid BLOB,
                PnPTimestamp BIGINT
            );
            CREATE TABLE PnPDataLinks (
                RowId INTEGER,
                DwgId INTEGER,
                DwgSubIndex INTEGER
            );
            CREATE TABLE PnPRowRelations (
                "ROWID" INTEGER,
                RELID INTEGER,
                RelationshipTypeName VARCHAR(100)
            );
            CREATE TABLE PnPDatabase (
                DBID BLOB,
                DBType VARCHAR(32),
                Version INTEGER,
                MetadataRevision INTEGER,
                DataRevision INTEGER
            );
            CREATE TABLE PnPRelationshipTypes (RelationshipTypeName VARCHAR(100));
            CREATE TABLE PnPRoleTypes (RoleTypeName VARCHAR(100));
            CREATE TABLE PnPRelationshipProperties (RelationshipTypeName VARCHAR(100), PropertyName VARCHAR(100));
            CREATE TABLE PnPTableAttributes (TableName VARCHAR(100), AttributeName VARCHAR(100), AttributeValue VARCHAR(255));
            CREATE TABLE PnPColumnAttributes (TableName VARCHAR(100), ColumnName VARCHAR(100), AttributeName VARCHAR(100), AttributeValue VARCHAR(255));
            CREATE TABLE PnPIndexes (IndexName VARCHAR(100), TableName VARCHAR(100));
            CREATE TABLE PnPIndexColumns (IndexName VARCHAR(100), ColumnName VARCHAR(100));
            CREATE TABLE PnPTombstone (PnPID INTEGER, PnPGuid BLOB);
            CREATE TABLE PnPSys_PnPBase_PnPID (cnt INTEGER);
            CREATE TABLE PnPSys_RelationshipSystem_PnPID (cnt INTEGER);
            CREATE TABLE PnPProperties (
                TableName VARCHAR(100),
                PropertyName VARCHAR(100),
                PropertyType VARCHAR(50),
                DefaultValue VARCHAR(255)
            );
            CREATE TABLE PnPTables (
                TableName VARCHAR(100),
                BaseTable VARCHAR(100)
            );
            CREATE TABLE PartPort (
                PnPID INTEGER PRIMARY KEY,
                PnPGuid BLOB,
                PnPTimestamp BIGINT,
                Part INTEGER,
                Port INTEGER,
                Name VARCHAR(64)
            );
            CREATE TABLE Port (
                PnPID INTEGER PRIMARY KEY,
                SizeRecordId BLOB,
                PortName VARCHAR(64),
                NominalDiameter DOUBLE,
                NominalUnit VARCHAR(16),
                MatchingPipeOd DOUBLE,
                EndType VARCHAR(32),
                FlangeStd VARCHAR(64),
                GasketStd VARCHAR(64),
                Facing VARCHAR(32),
                FlangeThickness DOUBLE,
                PressureClass VARCHAR(32),
                Schedule VARCHAR(32),
                WallThickness DOUBLE,
                EngagementLength DOUBLE,
                LengthUnit VARCHAR(16)
            );
            """
        )

        spec_extra = (
            ", CatalogPartId BLOB, CatalogId VARCHAR(255)" if is_spec else ""
        )
        cur.execute(
            f"""
            CREATE TABLE EngineeringItems (
                PnPID INTEGER PRIMARY KEY,
                PartFamilyId BLOB,
                CatalogPartFamilyId BLOB,
                SizeRecordId BLOB,
                PartCategory VARCHAR(64),
                PartFamilyLongDesc VARCHAR(255),
                PartSizeLongDesc VARCHAR(255),
                ShortDescription VARCHAR(255),
                ComponentDesignation VARCHAR(64),
                PartType VARCHAR(64),
                PartSubType VARCHAR(64),
                PortName VARCHAR(32),
                ConnectionPortCount INTEGER,
                NominalDiameter DOUBLE,
                NominalUnit VARCHAR(16),
                MatchingPipeOd DOUBLE,
                EndType VARCHAR(32),
                PressureClass VARCHAR(32),
                Facing VARCHAR(32),
                Schedule VARCHAR(32),
                WallThickness DOUBLE,
                FlangeThickness DOUBLE,
                FlangeStd VARCHAR(64),
                GasketStd VARCHAR(64),
                DesignStd VARCHAR(64),
                CompatibleStandard VARCHAR(64),
                Material VARCHAR(128),
                MaterialCode VARCHAR(64),
                Manufacturer VARCHAR(128),
                ItemCode VARCHAR(128),
                Weight DOUBLE,
                WeightUnit VARCHAR(16),
                LinearWeight DOUBLE,
                LinearWeightUnit VARCHAR(16),
                SKEY VARCHAR(64),
                IsoSymbolType VARCHAR(64),
                IsoSymbolSKEY VARCHAR(64),
                ContentDomain VARCHAR(64),
                ContentIsoSymbolDefinition TEXT,
                ContentGeometryParamDefinition TEXT,
                ContentGeometryTemplate VARCHAR(128),
                LengthUnit VARCHAR(16)
                {spec_extra}
            )
            """
        )
        cur.execute("CREATE TABLE PipeRunComponent (PnPID INTEGER PRIMARY KEY)")
        cur.execute("CREATE TABLE Pipe (PnPID INTEGER PRIMARY KEY, Length DOUBLE, UseFixedLength INTEGER)")
        cur.execute("CREATE TABLE Elbow (PnPID INTEGER PRIMARY KEY)")
        cur.execute("CREATE TABLE Flange (PnPID INTEGER PRIMARY KEY)")
        cur.execute("CREATE TABLE Gasket (PnPID INTEGER PRIMARY KEY)")
        cur.execute("CREATE TABLE PipeInlineAsset (PnPID INTEGER PRIMARY KEY)")
        cur.execute(catalog_store._VALVE_CATALOG_SQL)
        cur.execute("CREATE TABLE Strainer (PnPID INTEGER PRIMARY KEY)")
        cur.execute("CREATE TABLE Support (PnPID INTEGER PRIMARY KEY)")

        rd_type = (
            audit_libraries.VALID_PSPC_TYPE
            if is_spec
            else audit_libraries.VALID_PCAT_TYPE
        )
        cur.execute(
            "INSERT INTO RepositoryDescriptor VALUES (1, ?, '{00000000-0000-0000-0000-000000000001}', 'Donor', ?, 'Standard', '5_0', '5_0')",
            ("DonorSpec" if is_spec else "DonorCatalog", rd_type),
        )
        # 初始化 PnPDatabase 元数据行与计数表、基础属性行
        cur.execute(
            "INSERT INTO PnPDatabase VALUES (?, 'Regular', 2, 2, 0)",
            (bytes(range(16)),),
        )
        cur.execute("INSERT INTO PnPSys_PnPBase_PnPID VALUES (2)")
        cur.execute("INSERT INTO PnPSys_RelationshipSystem_PnPID VALUES (1)")
        cur.execute(
            "INSERT INTO PnPProperties VALUES ('EngineeringItems', 'PartFamilyId', 'GUID', NULL)"
        )
        # Seed PnPBase + EngineeringItems_PNP view
        cur.execute(
            "INSERT INTO PnPBase VALUES (1, 'RepositoryDescriptor', 0, 0, X'01000000000000000000000000000000', 0)"
        )
        for child_tbl, parent_tbl in [
            ("EngineeringItems", "PnPBase"),
            ("PipeRunComponent", "EngineeringItems"),
            ("PipeInlineAsset", "PipeRunComponent"),
            ("Pipe", "PipeRunComponent"),
            ("Elbow", "PipeRunComponent"),
            ("Flange", "PipeRunComponent"),
            ("Gasket", "PipeRunComponent"),
            ("Valve", "PipeInlineAsset"),
            ("Strainer", "PipeInlineAsset"),
            ("Support", "EngineeringItems"),
            ("Port", "PnPBase"),
            ("RepositoryDescriptor", "PnPBase"),
        ]:
            cur.execute("INSERT INTO PnPTables VALUES (?, ?)", (child_tbl, parent_tbl))
        cur.execute(
            "CREATE VIEW PnPBase_PNP AS SELECT * FROM PnPBase"
        )
        cur.execute(
            "CREATE VIEW EngineeringItems_PNP AS "
            "SELECT b.PnPClassName, b.PnPGuid, ei.* FROM EngineeringItems ei "
            "JOIN PnPBase b ON b.PnPID = ei.PnPID"
        )
        cur.execute(
            "CREATE VIEW Port_PNP AS "
            "SELECT b.PnPClassName, b.PnPGuid, p.* FROM Port p "
            "JOIN PnPBase b ON b.PnPID = p.PnPID"
        )
        cur.execute(
            "CREATE VIEW PartPort_PNP AS SELECT * FROM PartPort"
        )
        cur.execute(
            "CREATE VIEW RepositoryDescriptor_PNP AS "
            "SELECT b.PnPClassName, b.PnPGuid, r.* FROM RepositoryDescriptor r "
            "JOIN PnPBase b ON b.PnPID = r.PnPID"
        )
        con.commit()
    finally:
        con.close()


def _write_script_and_csv(
    folder: Path,
    stem: str,
    group: str,
    csv_header: str,
    csv_rows: list[str],
    ports: int = 2,
    param_names: tuple[str, ...] = ("D", "L"),
) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    param_decs = "".join(f'@param({pn}=LENGTH, TooltipShort="{pn}")\n' for pn in param_names)
    param_args = ", ".join(f"{pn}=50.0" for pn in param_names)
    py_text = (
        "from varmain.primitiv import *\n"
        "from varmain.custom import *\n"
        f'@activate(Group="{group}", TooltipShort="{stem}", TooltipLong="{stem} long", '
        f'LengthUnit="mm", Ports="{ports}")\n'
        '@group("MainDimensions")\n'
        + param_decs
        + f"def {stem}(s, {param_args}, ID='{stem}', **kw):\n"
        "    pass\n"
    )
    (folder / f"{stem}.py").write_text(py_text, encoding="utf-8")
    (folder / f"{stem}.csv").write_text(
        csv_header + "\n" + "\n".join(csv_rows) + "\n",
        encoding="utf-8",
    )
    for sz in ("32", "64", "200", "640"):
        (folder / f"{stem}_{sz}.png").write_bytes(PNG_1X1)


def _setup_mini_repo(tmp_path: Path) -> tuple[Path, Path]:
    """Create a miniature repo + donor directory covering Custom, SHXI, CableTray, YOULI, and GF."""
    repo = tmp_path / "repo"
    scripts = repo / "pyscripts" / "custom_scripts"

    # 1. Custom pipe fitting (Flange)
    _write_script_and_csv(
        scripts / "01_flanges",
        "TEST_FLANGE_WN",
        "Flange",
        "PartNumber,DN,D,L,EndType,PressureClass,Facing,Material,DataSource",
        [
            "DN50,50,60.3,45,FL,PN16,RF,Q235B,Test",
            "DN80,80,88.9,52,FL,PN16,RF,Q235B,Test",
        ],
        ports=2,
    )
    # 2. Custom valve
    _write_script_and_csv(
        scripts / "03_valves",
        "TEST_VALVE_BALL",
        "Valve",
        "PartNumber,DN,D,L,EndType,PressureClass,Facing,Material,DataSource",
        [
            "DN50,50,60.3,180,FL,PN16,RF,SUS304,Test",
        ],
        ports=2,
    )
    # 3. SHXI_CV with explicit NominalDiameter/MatchingPipeOd (no zero-DN exemption)
    _write_script_and_csv(
        scripts / "08_shxi_lok",
        "SHXI_CV",
        "Valve",
        "PartNumber,A,L,NominalDiameter,MatchingPipeOd,EndType,Material,DataSource",
        [
            "SHXI_CV_6,6,50,6,6,PL,SUS316L,SHXI",
        ],
        ports=2,
        param_names=("A", "L"),
    )
    # 4. CableTray
    _write_script_and_csv(
        scripts / "09_cable_tray",
        "CT_STRAIGHT_MINI",
        "Pipe",
        "PartNumber,DN,D,L,EndType,Material,DataSource",
        [
            "CT_200x100,200,200,2000,PL,Q235B,CT",
        ],
        ports=2,
    )
    # 5. PESF / PERK / FRP
    _write_script_and_csv(
        scripts / "10_PE_socket_fusion",
        "PE_SF_ELBOW_MINI",
        "Elbow",
        "PartNumber,DN,D,L,EndType,Material,DataSource",
        ["DN50,50,63,80,SW,PE100,PE"],
        ports=2,
    )
    _write_script_and_csv(
        scripts / "11_PE_pipe_rack",
        "PE_RK_BACKING_FLANGE",
        "Flange",
        "PartNumber,DN,D,L,EndType,PressureClass,Facing,Material,DataSource",
        ["DN50_PN10_40,50,63,30,FL,PN16,FF,PE100,PERK"],
        ports=2,
    )
    _write_script_and_csv(
        scripts / "12_FRP_HGT21633",
        "FRP_ELBOW_MINI",
        "Elbow",
        "PartNumber,DN,D,L,EndType,Material,DataSource",
        ["DN100,100,110,150,BW,FRP,FRP"],
        ports=2,
    )
    # 6. YOULI: 1 CPVC/UPVC variant + 1 shared gasket
    _write_script_and_csv(
        scripts / "02_pipe_fittings",
        "YOULI_ELBOW90_GB",
        "Elbow",
        "PartNumber,DN,D,L,EndType,Weight,Weight_UPVC,DataSource",
        [
            "DN25,25,32,48,SW,0.12,0.10,YOULI",
            "DN50,50,63,76,SW,0.35,0.29,YOULI",
        ],
        ports=2,
    )
    _write_script_and_csv(
        scripts / "01_flanges",
        "YOULI_GASKET_GB",
        "Gasket",
        "PartNumber,DN,D,L,EndType,PressureClass,Facing,MaterialCode,Weight,Weight_UPVC,DataSource",
        [
            "DN25,25,32,3,FL,PN16,FF,EPDM,0.02,0.02,YOULI",
        ],
        ports=2,
    )

    # Seed existing _libs with a stale manifest and an untouched GF dummy file
    libs = repo / "pyscripts" / "_libs"
    libs.mkdir(parents=True, exist_ok=True)
    (libs / "10_PE_socket_fusion.manifest.json").write_text(
        json.dumps({"files": {"nonexistent.py": "deadbeef"}}),
        encoding="utf-8",
    )

    # Build minimal Plant 3D donor dir matching CPak DIN / CPak ASME layout
    donor = tmp_path / "plant_donor"
    (donor / "CPak DIN").mkdir(parents=True)
    (donor / "CPak ASME").mkdir(parents=True)
    _create_minimal_donor_db(donor / "CPak DIN" / "DIN Pipes and Fittings Catalog.pcat", is_spec=False)
    _create_minimal_donor_db(donor / "CPak ASME" / "CS150.pspc", is_spec=True)

    return repo, donor


def test_dry_run_does_not_write_or_backup(tmp_path: Path) -> None:
    repo, donor = _setup_mini_repo(tmp_path)
    libs = repo / "pyscripts" / "_libs"
    before = sorted(p.name for p in libs.iterdir())

    rc = rebuild_libraries.main([
        "--repo", str(repo),
        "--plant", str(donor),
    ])
    assert rc == 0
    after = sorted(p.name for p in libs.iterdir())
    assert after == before
    assert not list((repo / ".tmp" / "gemini_libs").glob("backup_*"))


def test_apply_rebuild_and_audit_end_to_end(tmp_path: Path) -> None:
    repo, donor = _setup_mini_repo(tmp_path)
    libs = repo / "pyscripts" / "_libs"

    rc = rebuild_libraries.main([
        "--repo", str(repo),
        "--plant", str(donor),
        "--apply",
    ])
    assert rc == 0

    # Backup must be created before writing
    backups = list((repo / ".tmp" / "gemini_libs").glob("backup_*"))
    assert len(backups) == 1
    assert (backups[0] / "10_PE_socket_fusion.manifest.json").is_file()
    # Stale manifest removed from _libs
    assert not (libs / "10_PE_socket_fusion.manifest.json").exists()

    # rebuild_report.json must exist and contain YOULI + Custom + independent libs
    report_path = repo / ".tmp" / "gemini_libs" / "rebuild_report.json"
    assert report_path.is_file()
    report_data = json.loads(report_path.read_text(encoding="utf-8"))
    assert report_data["mode"] == "apply"

    # Verify YOULI standard format: 2 CPVC + 2 UPVC + 1 shared gasket + 28 CPP pipes = 33 rows in pcat, 17 each in specs
    assert report_data["libraries"]["P3dPyPadYLPVC.pcat"]["after"]["rows"] == 33
    assert report_data["libraries"]["P3dPyPadYLCPVC.pspc"]["after"]["rows"] == 17
    assert report_data["libraries"]["P3dPyPadYLUPVC.pspc"]["after"]["rows"] == 17

    # Verify all .pspx are valid OPC ZIPs
    for pspx in libs.glob("*.pspx"):
        assert zipfile.is_zipfile(pspx), f"{pspx.name} must be a valid OPC ZIP"

    # Verify PE_RK_BACKING_FLANGE has positive NominalDiameter and Port 2 inherited S1,
    # and verify injected CPP pipe rows are variable-length (Length=0, UseFixedLength=0) with TYPE=PIPE
    con = sqlite3.connect(str(libs / "P3dPyPadPE.pcat"))
    try:
        nds = [r[0] for r in con.execute(
            "SELECT NominalDiameter FROM EngineeringItems WHERE ContentGeometryTemplate = 'PE_RK_BACKING_FLANGE'"
        ).fetchall()]
        assert len(nds) == 1 and nds[0] > 0
        port_nds = [r[0] for r in con.execute("SELECT NominalDiameter FROM Port").fetchall()]
        assert all(v > 0 for v in port_nds)
        cpp_bad = con.execute(
            "SELECT COUNT(*) FROM EngineeringItems e JOIN Pipe p ON p.PnPID = e.PnPID "
            "WHERE e.ContentGeometryTemplate = 'CPP' AND (p.UseFixedLength != 0 OR p.Length != 0 OR e.ContentIsoSymbolDefinition != 'TYPE=PIPE')"
        ).fetchone()[0]
        assert cpp_bad == 0
    finally:
        con.close()

    # Strict audit (without full-408 exact count expectations) must pass with 0 errors
    audit_rep = audit_libraries.audit_libraries(
        repo_root=repo,
        strict_coverage=False,
    )
    assert audit_rep["ok"], f"Unexpected audit errors: {audit_rep}"
    assert audit_rep["summary"]["errors"] == 0
    assert not any("SHXI_CV" in ex for ex in audit_rep["known_exemptions"])


def test_audit_catches_broken_pspx_orphans_legacy_ids_and_bad_links(tmp_path: Path) -> None:
    repo, donor = _setup_mini_repo(tmp_path)
    libs = repo / "pyscripts" / "_libs"

    assert rebuild_libraries.main(["--repo", str(repo), "--plant", str(donor), "--apply"]) == 0

    # 1. Corrupt a .pspx into legacy plain XML
    (libs / "P3dPyPadFRP.pspx").write_text("<SpecSheet />", encoding="utf-8")

    # 2. Inject an orphan thumbnail PNG and delete a valid one
    ct_32 = libs / "P3dPyPadCableTray" / "32"
    existing_png = next(ct_32.glob("*.png"))
    existing_png.unlink()
    (ct_32 / "Pipe_11111111-2222-3333-4444-555555555555_32.png").write_bytes(PNG_1X1)

    # 3. Corrupt CatalogId in P3dPyPadPE_SW.pspc to a legacy CatalogId
    con = sqlite3.connect(str(libs / "P3dPyPadPE_SW.pspc"))
    try:
        con.execute("UPDATE EngineeringItems SET CatalogId = 'CustomParts Metric Catalog'")
        con.commit()
    finally:
        con.close()

    # 4. Inject a stale manifest back into _libs
    (libs / "stale.manifest.json").write_text(
        json.dumps({"files": {"missing_file.py": "0000"}}),
        encoding="utf-8",
    )

    rep = audit_libraries.audit_libraries(repo_root=repo, strict_coverage=False)
    assert not rep["ok"]
    assert rep["summary"]["errors"] >= 4

    frp_errs = " ".join(rep["specs"]["P3dPyPadFRP.pspc"]["errors"])
    assert "OPC ZIP" in frp_errs

    pe_errs = " ".join(rep["specs"]["P3dPyPadPE_SW.pspc"]["errors"])
    assert "CustomParts Metric Catalog" in pe_errs

    ct_thumb = rep["thumbnails"]["P3dPyPadCableTray"]
    assert ct_thumb["missing_count"] == 1
    assert ct_thumb["orphan_count"] == 1

    global_errs = " ".join(rep["global_errors"])
    assert "stale.manifest.json" in global_errs


def test_audit_rejects_handcrafted_fake_sqlite_and_pspx(tmp_path: Path) -> None:
    """确保审计器能拦截手写残缺 SQLite 伪库与不合规内嵌 .pspc 的伪 .pspx。"""
    fake_libs = tmp_path / "fake_cpak"
    fake_libs.mkdir(parents=True)

    # 构造缺失 PnPDatabase、文本 GUID、自造 PnPRowRelations 列、缺基础视图的伪元件库
    fake_pcat = fake_libs / "FakeCat.pcat"
    con = sqlite3.connect(str(fake_pcat))
    try:
        con.executescript(
            """
            CREATE TABLE RepositoryDescriptor (
                PnPID INTEGER PRIMARY KEY, Name TEXT, Type TEXT, ContentType TEXT, Description TEXT
            );
            INSERT INTO RepositoryDescriptor VALUES (
                1, 'FakeCat', 'Autodesk.ProcessPower.PartsRepository.Catalog.PipePartCatalog',
                'Standard', 'Fake'
            );
            CREATE TABLE PnPBase (PnPID INTEGER PRIMARY KEY, PnPClassName TEXT, PnPStatus INTEGER);
            INSERT INTO PnPBase VALUES (1, 'RepositoryDescriptor', 0);
            INSERT INTO PnPBase VALUES (2, 'Elbow', 0);
            CREATE TABLE PnPRowRelations (PnPID INTEGER, SourcePnPID INTEGER, TargetPnPID INTEGER);
            CREATE TABLE PnPProperties (TableName TEXT, PropertyName TEXT, PropertyType TEXT);
            CREATE TABLE PnPSystem_RelationshipSystem_PnPID (Value INTEGER);
            CREATE TABLE Port (PnPID INTEGER PRIMARY KEY, NominalDiameter REAL, SizeRecordId TEXT);
            CREATE TABLE EngineeringItems (
                PnPID INTEGER PRIMARY KEY,
                PartFamilyId TEXT,
                PartStatus TEXT,
                ContentGeometryTemplate TEXT,
                ContentGeometryParamDefinition TEXT,
                NominalDiameter REAL
            );
            INSERT INTO EngineeringItems VALUES (
                2, '11111111-2222-3333-4444-555555555555', 'New', 'FAKE_ELBOW', 'D=50', 50
            );
            """
        )
        con.commit()
    finally:
        con.close()

    # 同构伪等级库
    fake_pspc = fake_libs / "FakeSpec.pspc"
    con = sqlite3.connect(str(fake_pspc))
    try:
        con.executescript(
            """
            CREATE TABLE RepositoryDescriptor (
                PnPID INTEGER PRIMARY KEY, Name TEXT, Type TEXT, ContentType TEXT, Description TEXT
            );
            INSERT INTO RepositoryDescriptor VALUES (
                1, 'FakeSpec', 'Autodesk.ProcessPower.PartsRepository.Specification.PipePartSpecification',
                'Standard', 'Fake'
            );
            CREATE TABLE PnPBase (PnPID INTEGER PRIMARY KEY, PnPClassName TEXT, PnPStatus INTEGER);
            INSERT INTO PnPBase VALUES (1, 'RepositoryDescriptor', 0);
            INSERT INTO PnPBase VALUES (2, 'Elbow', 0);
            CREATE TABLE Port (PnPID INTEGER PRIMARY KEY, NominalDiameter REAL);
            CREATE TABLE EngineeringItems (
                PnPID INTEGER PRIMARY KEY,
                PartFamilyId TEXT,
                CatalogId TEXT,
                CatalogPartFamilyId TEXT,
                ContentGeometryTemplate TEXT,
                ContentGeometryParamDefinition TEXT,
                NominalDiameter REAL
            );
            INSERT INTO EngineeringItems VALUES (
                2, '11111111-2222-3333-4444-555555555555', 'FakeCat',
                '11111111-2222-3333-4444-555555555555', 'FAKE_ELBOW', 'D=50', 50
            );
            """
        )
        con.commit()
    finally:
        con.close()

    # 伪 .pspx：内嵌 .pspc + 非原厂关系 Type + 缺失 content/*.xml
    fake_pspx = fake_libs / "FakeSpec.pspx"
    with zipfile.ZipFile(fake_pspx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="utf-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Type="http://schemas.autodesk.com/plant3d/relationships/PlantSpecContent" '
            'Target="/FakeSpec.pspc" Id="rId1"/></Relationships>',
        )
        zf.writestr("FakeSpec.pspc", fake_pspc.read_bytes())

    rep = audit_libraries.audit_libraries(
        repo_root=tmp_path,
        libs_dir=fake_libs,
        strict_coverage=False,
        skip_script_check=True,
    )
    assert not rep["ok"]

    pcat_errs = " | ".join(rep["catalogs"]["FakeCat.pcat"]["errors"])
    assert "Missing native PnP* system tables" in pcat_errs
    assert "PnPSystem_RelationshipSystem_PnPID" in pcat_errs
    assert "PnPProperties table is empty" in pcat_errs
    assert "PnPRowRelations has non-native schema" in pcat_errs
    assert "PnPBase missing native columns" in pcat_errs
    assert "PnPBase_PNP" in pcat_errs
    assert "EngineeringItems.PartFamilyId has 1 non-BLOB(16)" in pcat_errs
    assert "EngineeringItems.PartStatus has 1 text value" in pcat_errs
    assert "RepositoryDescriptor.Version" in pcat_errs

    pspc_errs = " | ".join(rep["specs"]["FakeSpec.pspc"]["errors"])
    assert "must not embed .pspc" in pspc_errs
    assert "missing Plant/Specification/Data" in pspc_errs
    assert "missing required XML part" in pspc_errs


def test_audit_rejects_single_port_valve_and_partport_mismatch(tmp_path: Path) -> None:
    """回归测试：审计器必须拒绝单端口 Valve 与多端口 PartPort 数量不一致。"""
    donor_dir = tmp_path / "donors"
    donor_dir.mkdir(parents=True, exist_ok=True)
    cat_donor = donor_dir / "DonorCatalog.pcat"
    _create_minimal_donor_db(cat_donor, is_spec=False)

    fake_libs = tmp_path / "fake_libs"
    fake_libs.mkdir(parents=True, exist_ok=True)
    db_path = fake_libs / "BadPorts.pcat"
    db_path.write_bytes(cat_donor.read_bytes())

    con = sqlite3.connect(str(db_path))
    try:
        guid_1 = bytes.fromhex("11111111222233334444555555555551")
        guid_2 = bytes.fromhex("11111111222233334444555555555552")
        guid_f1 = bytes.fromhex("aaaa1111222233334444555555555551")
        guid_f2 = bytes.fromhex("aaaa1111222233334444555555555552")
        # PnPID 2: 单端口 Valve（违背多口阀门契约）
        con.execute("INSERT INTO PnPBase VALUES (2, 'Valve', 0, 0, ?, 0)", (guid_1,))
        con.execute(
            "INSERT INTO EngineeringItems (PnPID, PartFamilyId, SizeRecordId, ConnectionPortCount, NominalDiameter, "
            "MatchingPipeOd, EndType, ContentDomain, ContentGeometryTemplate, ContentGeometryParamDefinition, LengthUnit) "
            "VALUES (2, ?, ?, 1, 50, 60.3, 'FL', 'P3D', 'BAD_ONE_PORT_VALVE', 'D=60.3', 'mm')",
            (guid_f1, guid_1),
        )
        con.execute("INSERT INTO Valve (PnPID, Length, ActuatorHeight, ActuatorWidth) VALUES (2, 200, 100, 100)")
        # PnPID 3: 声明 5 口但无 PartPort 行（模拟被截断或漏写端口）
        con.execute("INSERT INTO PnPBase VALUES (3, 'Valve', 0, 0, ?, 0)", (guid_2,))
        con.execute(
            "INSERT INTO EngineeringItems (PnPID, PartFamilyId, SizeRecordId, ConnectionPortCount, NominalDiameter, "
            "MatchingPipeOd, EndType, ContentDomain, ContentGeometryTemplate, ContentGeometryParamDefinition, LengthUnit) "
            "VALUES (3, ?, ?, 5, 150, 168.3, 'FL', 'P3D', 'BAD_MULTI_PORT_VALVE', 'D_HDR=168.3', 'mm')",
            (guid_f2, guid_2),
        )
        con.execute("INSERT INTO Valve (PnPID, Length, ActuatorHeight, ActuatorWidth) VALUES (3, 1200, 300, 200)")
        con.commit()
    finally:
        con.close()

    rep = audit_libraries.audit_libraries(
        repo_root=tmp_path,
        libs_dir=fake_libs,
        strict_coverage=False,
        skip_script_check=True,
    )
    assert not rep["ok"]
    cat_errs = " | ".join(rep["catalogs"]["BadPorts.pcat"]["errors"])
    assert "Single-port Valve contract violation" in cat_errs
    assert "BAD_ONE_PORT_VALVE" in cat_errs
    assert "PartPort count != ConnectionPortCount - 1" in cat_errs
    assert "BAD_MULTI_PORT_VALVE" in cat_errs


def test_inspect_script_preserves_multiport_and_branch_dims(tmp_path: Path) -> None:
    """回归测试：Ports>4 不被截断，且支管端口 S2..SN 正确解析 BR_DN / BR_D。"""
    from plant3d_manifold.catalog.model import inspect_script

    folder = tmp_path / "07_specialty"
    folder.mkdir(parents=True, exist_ok=True)

    # 9 口蒸汽集管（BR_DN 反查标准外径）
    hdr_py = folder / "MOCK_HEADER_8BR.py"
    hdr_py.write_text(
        "from varmain.primitiv import *\n"
        "from varmain.custom import *\n"
        '@activate(Group="Valve", TooltipShort="Header", LengthUnit="mm", Ports="9")\n'
        '@group("MainDimensions")\n'
        '@param(D_HDR=LENGTH, TooltipShort="D_HDR")\n'
        '@param(BR_DN=LENGTH, TooltipShort="BR_DN")\n'
        "def MOCK_HEADER_8BR(s, D_HDR=457.0, BR_DN=100.0, **kw):\n"
        "    pass\n",
        encoding="utf-8",
    )
    (folder / "MOCK_HEADER_8BR.csv").write_text(
        "PartNumber,DN,D_HDR,BR_DN,EndType,DataSource\n"
        "HDR-DN450,450,457.0,100.0,FL,Test\n",
        encoding="utf-8",
    )
    hdr_job = inspect_script(str(hdr_py), auto_generate_sizes=False)
    assert hdr_job["ports"] == 9
    hdr_sz = hdr_job["sizes"][0]
    assert len(hdr_sz["nominals"]) == 9
    assert len(hdr_sz["ods"]) == 9
    assert hdr_sz["nominals"][0] == pytest.approx(450.0)
    assert hdr_sz["ods"][0] == pytest.approx(457.0)
    assert all(n == pytest.approx(100.0) for n in hdr_sz["nominals"][1:])
    assert all(o == pytest.approx(114.3) for o in hdr_sz["ods"][1:])

    # 13 口伴热分配站（BR_D 反查公称直径）
    mf_py = folder / "MOCK_MANIFOLD_12BR.py"
    mf_py.write_text(
        "from varmain.primitiv import *\n"
        "from varmain.custom import *\n"
        '@activate(Group="Valve", TooltipShort="Manifold", LengthUnit="mm", Ports="13")\n'
        '@group("MainDimensions")\n'
        '@param(D=LENGTH, TooltipShort="D")\n'
        '@param(BR_D=LENGTH, TooltipShort="BR_D")\n'
        "def MOCK_MANIFOLD_12BR(s, D=88.9, BR_D=26.9, **kw):\n"
        "    pass\n",
        encoding="utf-8",
    )
    (folder / "MOCK_MANIFOLD_12BR.csv").write_text(
        "PartNumber,DN,D,BR_D,EndType,DataSource\n"
        "MF-DN80-12W,80,88.9,26.9,FL,Test\n",
        encoding="utf-8",
    )
    mf_job = inspect_script(str(mf_py), auto_generate_sizes=False)
    assert mf_job["ports"] == 13
    mf_sz = mf_job["sizes"][0]
    assert len(mf_sz["nominals"]) == 13
    assert len(mf_sz["ods"]) == 13
    assert mf_sz["nominals"][0] == pytest.approx(80.0)
    assert mf_sz["ods"][0] == pytest.approx(88.9)
    assert all(n == pytest.approx(20.0) for n in mf_sz["nominals"][1:])
    assert all(o == pytest.approx(26.9) for o in mf_sz["ods"][1:])


def test_audit_rejects_pipe_contract_and_cross_db_pnpguid_collisions(tmp_path: Path) -> None:
    """回归测试：审计器必须拒绝跨库 PnPGuid 冲突、Native CPP 文本、SW/SKEY=PL/定长 CPP、GR 端型及 NULL CatalogId。"""
    donor_dir = tmp_path / "donors"
    donor_dir.mkdir(parents=True, exist_ok=True)
    cat_donor = donor_dir / "Cat.pcat"
    spec_donor = donor_dir / "Spec.pspc"
    _create_minimal_donor_db(cat_donor, is_spec=False)
    _create_minimal_donor_db(spec_donor, is_spec=True)

    fake_libs = tmp_path / "fake_libs"
    fake_libs.mkdir(parents=True, exist_ok=True)
    pcat = fake_libs / "BadPipeCat.pcat"
    pspc = fake_libs / "BadPipeSpec.pspc"
    pcat.write_bytes(cat_donor.read_bytes())
    pspc.write_bytes(spec_donor.read_bytes())

    shared_guid = bytes.fromhex("22222222333344445555666666666601")
    fam_guid = bytes.fromhex("aaaa2222333344445555666666666601")

    # 写入含违规 Pipe 的元件库
    c1 = sqlite3.connect(str(pcat))
    try:
        c1.execute("UPDATE RepositoryDescriptor SET Name = 'BadPipeCat'")
        c1.execute("INSERT INTO PnPBase VALUES (2, 'Pipe', 0, 0, ?, 0)", (shared_guid,))
        c1.execute(
            "INSERT INTO EngineeringItems (PnPID, PartFamilyId, SizeRecordId, PartFamilyLongDesc, "
            "ConnectionPortCount, NominalDiameter, MatchingPipeOd, EndType, ContentDomain, "
            "ContentIsoSymbolDefinition, ContentGeometryTemplate, ContentGeometryParamDefinition, LengthUnit) "
            "VALUES (2, ?, ?, 'Demo Pipe (Native CPP)', 2, 20, 20, 'SW', 'P3D', "
            "'TYPE=PIPE,SKEY=PL', 'CPP', 'D=20,L=-1,OF=-1', 'mm')",
            (fam_guid, shared_guid),
        )
        c1.execute("INSERT INTO Pipe (PnPID, Length, UseFixedLength) VALUES (2, 4000, NULL)")
        # 再写一条 GR 端型弯头
        g_elb = bytes.fromhex("22222222333344445555666666666602")
        f_elb = bytes.fromhex("aaaa2222333344445555666666666602")
        c1.execute("INSERT INTO PnPBase VALUES (3, 'Elbow', 0, 0, ?, 0)", (g_elb,))
        c1.execute(
            "INSERT INTO EngineeringItems (PnPID, PartFamilyId, SizeRecordId, PartFamilyLongDesc, "
            "ConnectionPortCount, NominalDiameter, MatchingPipeOd, EndType, ContentDomain, "
            "ContentIsoSymbolDefinition, ContentGeometryTemplate, ContentGeometryParamDefinition, LengthUnit) "
            "VALUES (3, ?, ?, 'Grooved Elbow', 2, 50, 60.3, 'GR', 'P3D', "
            "'TYPE=ELBOW,SKEY=ELBW', 'TEST_GR_ELB', 'D=60.3', 'mm')",
            (f_elb, g_elb),
        )
        c1.execute("INSERT INTO Elbow (PnPID) VALUES (3)")
        c1.commit()
    finally:
        c1.close()

    # 写入与元件库共享相同 PnPGuid 且含 NULL CatalogId 的等级库
    c2 = sqlite3.connect(str(pspc))
    try:
        c2.execute("UPDATE RepositoryDescriptor SET Name = 'BadPipeSpec'")
        c2.execute("INSERT INTO PnPBase VALUES (2, 'Pipe', 0, 0, ?, 0)", (shared_guid,))
        c2.execute(
            "INSERT INTO EngineeringItems (PnPID, PartFamilyId, CatalogPartFamilyId, SizeRecordId, "
            "ConnectionPortCount, NominalDiameter, MatchingPipeOd, EndType, ContentDomain, "
            "ContentGeometryTemplate, ContentGeometryParamDefinition, LengthUnit, CatalogId) "
            "VALUES (2, ?, ?, ?, 2, 20, 20, 'PL', 'P3D', 'CPP', 'D=20,L=-1,OF=-1', 'mm', 'BadPipeCat')",
            (fam_guid, fam_guid, bytes.fromhex("33332222333344445555666666666601")),
        )
        c2.execute("INSERT INTO Pipe (PnPID) VALUES (2)")
        # 含 NULL CatalogId 的螺栓行
        g_blt = bytes.fromhex("22222222333344445555666666666609")
        c2.execute("INSERT INTO PnPBase VALUES (3, 'BoltSet', 0, 0, ?, 0)", (g_blt,))
        c2.execute(
            "INSERT INTO EngineeringItems (PnPID, PartFamilyId, SizeRecordId, PartCategory, "
            "NominalDiameter, ContentDomain, LengthUnit, CatalogId) "
            "VALUES (3, ?, ?, 'Fasteners', 20, 'P3D', 'mm', NULL)",
            (bytes.fromhex("aaaa2222333344445555666666666609"), g_blt),
        )
        c2.commit()
    finally:
        c2.close()

    rep = audit_libraries.audit_libraries(
        repo_root=tmp_path,
        libs_dir=fake_libs,
        strict_coverage=False,
        skip_script_check=True,
    )
    assert not rep["ok"]
    cat_errs = " | ".join(rep["catalogs"]["BadPipeCat.pcat"]["errors"])
    assert "Native CPP" in cat_errs
    assert "illegal EndType='SW'" in cat_errs
    assert "illegal SKEY=PL" in cat_errs
    assert "non-variable Length/UseFixedLength" in cat_errs
    assert "GR" in cat_errs
    spec_errs = " | ".join(rep["specs"]["BadPipeSpec.pspc"]["errors"])
    assert "Cross-DB PnPGuid collision" in spec_errs
    assert "NULL/empty CatalogId" in spec_errs

    # 额外验证：冗余自定义 Pipe 模板与 MatchingPipeOd <= 0 / NULL
    extra_cat = fake_libs / "BadOdCat.pcat"
    extra_cat.write_bytes(cat_donor.read_bytes())
    c3 = sqlite3.connect(str(extra_cat))
    try:
        c3.execute("UPDATE RepositoryDescriptor SET Name = 'BadOdCat'")
        c3.execute("INSERT INTO PnPBase VALUES (2, 'Pipe', 0, 0, ?, 0)", (bytes.fromhex("44442222333344445555666666666601"),))
        c3.execute(
            "INSERT INTO EngineeringItems (PnPID, PartFamilyId, SizeRecordId, ConnectionPortCount, "
            "NominalDiameter, MatchingPipeOd, EndType, ContentDomain, ContentGeometryTemplate, "
            "ContentGeometryParamDefinition, LengthUnit) "
            "VALUES (2, ?, ?, 2, 50, 0, 'BV', 'P3D', 'MY_CUSTOM_PIPE', 'D=60.3', 'mm')",
            (bytes.fromhex("bbbb2222333344445555666666666601"), bytes.fromhex("55552222333344445555666666666601")),
        )
        c3.execute("INSERT INTO Pipe (PnPID, Length, UseFixedLength) VALUES (2, 0, 0)")
        c3.commit()
    finally:
        c3.close()
    rep2 = audit_libraries.audit_libraries(
        repo_root=tmp_path, libs_dir=fake_libs, strict_coverage=False, skip_script_check=True
    )
    od_errs = " | ".join(rep2["catalogs"]["BadOdCat.pcat"]["errors"])
    assert "PIPE_REDUNDANT_SCRIPT" in od_errs
    assert "MatchingPipeOd" in od_errs
