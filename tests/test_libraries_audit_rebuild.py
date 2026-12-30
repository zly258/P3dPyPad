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
        cur.execute("CREATE TABLE Pipe (PnPID INTEGER PRIMARY KEY)")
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
        "PartNumber,DN,D,L,EndType,PressureClass,Material,DataSource",
        [
            "DN50,50,60.3,45,FL,PN16,Q235B,Test",
            "DN80,80,88.9,52,FL,PN16,Q235B,Test",
        ],
        ports=2,
    )
    # 2. Custom valve
    _write_script_and_csv(
        scripts / "03_valves",
        "TEST_VALVE_BALL",
        "Valve",
        "PartNumber,DN,D,L,EndType,PressureClass,Material,DataSource",
        [
            "DN50,50,60.3,180,FL,PN16,SUS304,Test",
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
        "PartNumber,D,L,EndType,Material,DataSource",
        ["DN50_PN10_40,63,30,FL,PE100,PERK"],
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
        "PartNumber,DN,D,L,EndType,MaterialCode,Weight,Weight_UPVC,DataSource",
        [
            "DN25,25,32,3,FL,EPDM,0.02,0.02,YOULI",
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

    # Build minimal Plant 3D donor dir
    donor = tmp_path / "plant_donor"
    donor.mkdir(parents=True)
    _create_minimal_donor_db(donor / "DIN Pipes and Fittings Catalog.pcat", is_spec=False)
    _create_minimal_donor_db(donor / "CS150.pspc", is_spec=True)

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

    # Verify PE_RK_BACKING_FLANGE has positive NominalDiameter and Port 2 inherited S1
    con = sqlite3.connect(str(libs / "P3dPyPadPERK.pcat"))
    try:
        nds = [r[0] for r in con.execute("SELECT NominalDiameter FROM EngineeringItems").fetchall()]
        assert len(nds) == 1 and nds[0] > 0
        port_nds = [r[0] for r in con.execute("SELECT NominalDiameter FROM Port").fetchall()]
        assert all(v > 0 for v in port_nds)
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

    # 3. Corrupt CatalogId in P3dPyPadPESF.pspc to a legacy CatalogId
    con = sqlite3.connect(str(libs / "P3dPyPadPESF.pspc"))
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

    pesf_errs = " ".join(rep["specs"]["P3dPyPadPESF.pspc"]["errors"])
    assert "CustomParts Metric Catalog" in pesf_errs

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
