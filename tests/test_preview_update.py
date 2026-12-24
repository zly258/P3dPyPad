# -*- coding: utf-8 -*-
"""Unit tests for preview-only update (1 representative spec x 32/64/200/640 per script) and GUI wiring."""

import hashlib
import os
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

from plant3d_manifold.catalog.model import inspect_script
from plant3d_manifold.catalog.preview_update import (
    PREVIEW_SIZES,
    custom_script_preview_paths,
    update_script_previews,
)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHXI_DIR = os.path.join(REPO_ROOT, "pyscripts", "custom_scripts", "08_shxi_lok")
SHXI_U_SCRIPT = os.path.join(SHXI_DIR, "SHXI_U.py")
SHXI_UE_SCRIPT = os.path.join(SHXI_DIR, "SHXI_UE.py")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        h.update(fp.read())
    return h.hexdigest()


class _DummyDisplay(object):
    def __init__(self):
        self.closed = False


def _stub_renderer(
    display,
    shapes,
    custom_scripts_dir,
    stem,
    session=None,
    params_meta=None,
    call_values=None,
):
    paths = custom_script_preview_paths(custom_scripts_dir, stem)
    os.makedirs(custom_scripts_dir, exist_ok=True)
    for out_path in paths.values():
        with open(out_path, "wb") as fp:
            fp.write(b"\x89PNG\r\n\x1a\nSTUB")
    return paths


class TestPreviewUpdate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="p3d_test_preview_update_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_shxi_u_one_representative_spec_x_4_sizes_and_preview_only_isolation(self):
        self.assertTrue(os.path.isfile(SHXI_U_SCRIPT), "Missing sample script SHXI_U.py")

        job = inspect_script(SHXI_U_SCRIPT)
        expected_mid = job["sizes"][len(job["sizes"]) // 2]

        # Pre-create sentinel catalog/spec files to prove preview-only never touches them
        sentinel_files = {}
        for fn in ("TestCatalog.pcat", "TestSupport.acat", "TestSpec.pspc"):
            full = os.path.join(self.tmp, fn)
            with open(full, "wb") as fp:
                fp.write(("SENTINEL:" + fn).encode("utf-8"))
            sentinel_files[full] = _sha256(full)

        opened = []
        closed = []
        progress_lines = []
        run_calls = []

        def _open():
            d = _DummyDisplay()
            opened.append(d)
            return d

        def _close(d):
            d.closed = True
            closed.append(d)

        def _runner(script_path, call_values):
            run_calls.append((script_path, dict(call_values)))
            return object(), "SHXI_U", [object()]

        def _forbid_sqlite(*args, **kwargs):
            raise AssertionError("Preview-only update must NEVER open sqlite3 databases!")

        with mock.patch.object(sqlite3, "connect", side_effect=_forbid_sqlite):
            results = update_script_previews(
                [SHXI_U_SCRIPT],
                content_dir=self.tmp,
                on_progress=progress_lines.append,
                runner=_runner,
                renderer=_stub_renderer,
                display_factory=_open,
                display_closer=_close,
            )

        self.assertEqual(len(results), 1)
        res = results[0]
        self.assertEqual(res.status, "updated")
        self.assertEqual(res.stem, "SHXI_U")
        self.assertEqual(res.preset, expected_mid["preset"])

        # Exactly 1 representative spec run (middle row of CSV), NOT 20 runs
        self.assertEqual(len(run_calls), 1)
        self.assertEqual(run_calls[0][1], expected_mid["call"])

        # Single display opened once and closed once
        self.assertEqual(len(opened), 1)
        self.assertEqual(len(closed), 1)
        self.assertTrue(opened[0].closed)

        # Exactly 4 PNGs: SHXI_U_640/200/64/32.png (no <stem>_<preset>_<size>.png)
        self.assertEqual(len(res.written_files), 4)
        cs_dir = os.path.join(self.tmp, "CustomScripts", "p3d_shxi_lok")
        actual_files = sorted(os.listdir(cs_dir))
        expected_files = sorted("SHXI_U_%d.png" % sz for sz in PREVIEW_SIZES)
        self.assertEqual(actual_files, expected_files)

        # Verify NO .py, .csv, .xml, variants.map were written
        forbidden_exts = (".py", ".csv", ".xml", ".map", ".pcat", ".acat", ".pspc")
        self.assertFalse(any(fn.lower().endswith(forbidden_exts) for fn in actual_files))

        # Verify sentinel catalog/spec files are byte-for-byte untouched
        for path, orig_hash in sentinel_files.items():
            self.assertEqual(_sha256(path), orig_hash)

        self.assertGreaterEqual(len(progress_lines), 2)

    def test_multi_script_reuses_single_display_and_continues_on_failure(self):
        opened = []
        closed = []

        def _open():
            d = _DummyDisplay()
            opened.append(d)
            return d

        def _close(d):
            d.closed = True
            closed.append(d)

        def _flaky_runner(script_path, call_values):
            if os.path.basename(script_path) == "SHXI_U.py":
                raise RuntimeError("simulated render failure on SHXI_U")
            return object(), "SHXI_UE", [object()]

        results = update_script_previews(
            [SHXI_U_SCRIPT, SHXI_UE_SCRIPT],
            content_dir=self.tmp,
            runner=_flaky_runner,
            renderer=_stub_renderer,
            display_factory=_open,
            display_closer=_close,
        )

        self.assertEqual(len(opened), 1)
        self.assertEqual(len(closed), 1)
        self.assertEqual([r.status for r in results], ["failed", "updated"])
        self.assertIn("simulated render failure", results[0].message)
        self.assertEqual(len(results[1].written_files), 4)

        cs_dir = os.path.join(self.tmp, "CustomScripts", "p3d_shxi_lok")
        actual_files = sorted(os.listdir(cs_dir))
        self.assertEqual(actual_files, sorted("SHXI_UE_%d.png" % sz for sz in PREVIEW_SIZES))

    def test_gui_button_exists_and_does_not_require_catalog(self):
        try:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            from PySide6 import QtWidgets
            from plant3d_manifold.gui.component_publish_page import ComponentPublishPage
        except Exception as exc:
            self.skipTest("PySide6 offscreen unavailable: %s" % exc)

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        page = ComponentPublishPage(
            scripts_root=SHXI_DIR,
            content_dir=self.tmp,
            lazy_load=True,
        )
        try:
            self.assertTrue(hasattr(page, "btn_update_previews"))
            self.assertEqual(page.btn_update_previews.text(), "只更新脚本预览图")
            self.assertFalse(bool(page.btn_update_previews.property("primary")))
            self.assertEqual(page.combo_catalog.count(), 0)

            page._visible_items = [{"stem": "SHXI_U", "path": SHXI_U_SCRIPT}]
            page._checked_visible_items = lambda: list(page._visible_items)

            started_args = []

            class _FakeWorker(object):
                def __init__(self, paths, content_dir, **kw):
                    started_args.append((paths, content_dir, kw))
                    self.progress = mock.MagicMock()
                    self.finished = mock.MagicMock()
                    self.failed = mock.MagicMock()

                def is_running(self):
                    return False

                def start(self):
                    pass

                def wait(self, msec=1000):
                    return True

            with mock.patch("plant3d_manifold.gui.component_publish_page.PreviewUpdateProcess", _FakeWorker):
                with mock.patch("plant3d_manifold.gui.component_publish_page.save_catalog_config"):
                    page._update_previews_only()

            self.assertEqual(len(started_args), 1)
            self.assertEqual(started_args[0][0], [SHXI_U_SCRIPT])
            self.assertEqual(started_args[0][1], self.tmp)
            self.assertFalse(page.btn_update_previews.isEnabled())
            self.assertFalse(page.btn_run.isEnabled())
        finally:
            page.shutdown()
            page.deleteLater()
            app.processEvents()


if __name__ == "__main__":
    unittest.main()
