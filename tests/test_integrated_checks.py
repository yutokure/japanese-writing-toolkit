"""Exercise the integrated skill's supported checks and its text-only fallback."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "japanese-writing-toolkit"
WORKFLOW = Path("skills/japanese-writing-workflow/scripts")
SCRIPT = PLUGIN / WORKFLOW / "check_writing.py"
ORIGINAL = "受付期限は24時間以内です。\n確認が必要です。"
FINAL = (
    "# 手順\n\n受付期限は48時間以内です。\n結論から言うと、"
    "徹底的な対策が重要です。\n\n- HTTPS を設定します。\n"
)


class IntegratedCheckTests(unittest.TestCase):
    def run_cli(self, request, *, script=SCRIPT, args=()):
        data = request if isinstance(request, bytes) else json.dumps(
            request, ensure_ascii=False
        ).encode("utf-8")
        with TemporaryDirectory() as work:
            # A different workspace must not be used to resolve checkers.
            (Path(work) / "plugin.json").write_text('{"name":"different-workspace"}')
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-B", str(script), *args],
                cwd=work, input=data, capture_output=True, timeout=30,
                check=False,
            )
            self.assertEqual({path.name for path in Path(work).iterdir()}, {"plugin.json"})
        self.assertEqual(result.stderr, b"")
        self.assertLessEqual(len(result.stdout), 8192)
        return result.returncode, json.loads(result.stdout)

    def test_meaning_detects_change_without_echoing_the_text(self):
        code, report = self.run_cli({"profile": "meaning", "original": ORIGINAL, "final": FINAL})
        self.assertEqual((code, report["status"], report["engine"]), (0, "ran", "nihongo"))
        self.assertGreater(report["counts"]["数値・日時"], 0)
        self.assertEqual(report["locations"], [])
        rendered = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("受付期限", rendered)
        self.assertNotIn("48時間", rendered)

    def test_editing_composes_lint_and_pair_comparison(self):
        for pair in (False, True):
            with self.subTest(pair=pair):
                request = {"profile": "editing", "final": FINAL, "doc_type": "manual", "reader": "general"}
                if pair:
                    request["original"] = ORIGINAL
                code, report = self.run_cli(request)
                self.assertEqual((code, report["status"], report["engine"]), (0, "ran", "yomiyasu"))
                self.assertIn("lint", report["counts"])
                self.assertEqual("diff" in report["counts"], pair)
                if pair:
                    self.assertGreater(report["counts"]["meaning_risk"], 0)
                    self.assertIn({"source": "final", "line": 3, "category": "number"}, report["locations"])
                self.assertIn({"source": "final", "line": 4, "category": "meta_filler"}, report["locations"])
                self.assertNotIn("徹底的", json.dumps(report, ensure_ascii=False))

    def test_structure_reports_capped_locations_and_complete_count(self):
        document = "\n\n".join(f"日本語の段落{n}。" for n in range(40))
        code, report = self.run_cli({"profile": "structure", "final": document})
        self.assertEqual((code, report["status"], report["engine"]), (0, "ran", "natural-japanese"))
        self.assertEqual(report["counts"], {"units": 40})
        self.assertEqual(len(report["locations"]), 32)
        self.assertEqual(
            report["locations"][0], {"source": "final", "line": 1, "category": "paragraph"}
        )
        self.assertNotIn("日本語の段落", json.dumps(report, ensure_ascii=False))

    def test_optional_natural_checkers_report_real_result_or_missing_dependency(self):
        routes = {
            "outline": "outline_entries",
            "readability": "reading_load",
            "terminology": "terms",
            "calques": "candidates",
            "newfacts": "new_items",
        }
        for profile, stat in routes.items():
            with self.subTest(profile=profile):
                request = {"profile": profile, "final": FINAL}
                if profile == "newfacts":
                    request["original"] = ORIGINAL
                code, report = self.run_cli(request)
                self.assertEqual(report["engine"], "natural-japanese")
                if code == 0:
                    self.assertEqual(report["status"], "ran")
                    self.assertIn(stat, report["counts"])
                    self.assertNotIn("受付期限", json.dumps(report, ensure_ascii=False))
                else:
                    self.assertEqual(
                        (code, report["status"], report.get("reason")), (1, "unavailable", "sudachi")
                    )
                    self.assertNotIn("counts", report)

    def test_rejects_invalid_inputs_before_running_an_engine(self):
        for payload in (
            b"",
            b"\x82",
            b" " * 65537,
            b'{"profile":"structure","profile":"editing","final":"text"}',
            b'{"profile":"structure","final":"\\ud800"}',
            {"profile": ["structure"], "final": "text"},
            {"profile": "structure", "final": "text", "original": "text"},
            {"profile": "meaning", "final": "text"},
            {"profile": "editing", "final": "text", "reader": "arbitrary"},
            {"profile": "editing", "final": "text", "doc_type": ["mail"]},
            {"profile": "editing", "final": "text", "path": "outside"},
        ):
            with self.subTest(payload=repr(payload)[:100]):
                self.assertEqual(self.run_cli(payload), (2, {"status": "invalid_input"}))
        self.assertEqual(
            self.run_cli({"profile": "structure", "final": "text"}, args=("ignored",)),
            (2, {"status": "invalid_input"}),
        )

    def test_open_stdin_expires_without_waiting_for_eof(self):
        launcher = """
import runpy
import sys
from pathlib import Path
script = Path(sys.argv.pop())
sys.path.insert(0, str(script.parent))
adapter = runpy.run_path(str(script))
adapter["main"].__globals__["INPUT_TIMEOUT_SECONDS"] = 0.25
raise SystemExit(adapter["main"]())
"""
        with subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", "-c", launcher, str(SCRIPT)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as process:
            process.stdin.write(b'{"profile":"structure","final":')
            process.stdin.flush()
            try:
                self.assertEqual(process.wait(timeout=4), 1)
                self.assertEqual(json.load(process.stdout), {"status": "failed", "reason": "input_timeout"})
                self.assertEqual(process.stderr.read(), b"")
            finally:
                if process.poll() is None:
                    process.kill()

    def test_skill_visible_without_its_siblings_reports_fallback(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            partial = root / WORKFLOW
            partial.parent.mkdir(parents=True)
            shutil.copytree(SCRIPT.parent, partial, ignore=shutil.ignore_patterns("__pycache__", "check_localization.py"))
            (root / "plugin.json").write_bytes((PLUGIN / "plugin.json").read_bytes())
            code, report = self.run_cli(
                {"profile": "structure", "final": FINAL}, script=partial / SCRIPT.name
            )
            self.assertEqual(code, 1)
            self.assertEqual(report, {
                "profile": "structure", "engine": "natural-japanese",
                "status": "unavailable", "reason": "package",
            })

    @unittest.skipUnless(os.name == "posix", "checking symbolic link handling requires symlink support")
    def test_symlinked_checker_is_not_followed(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            partial = root / WORKFLOW
            partial.mkdir(parents=True)
            for name in (SCRIPT.name, "tool_guard.py"):
                shutil.copyfile(SCRIPT.parent / name, partial / name)
            (root / "plugin.json").write_bytes((PLUGIN / "plugin.json").read_bytes())
            checker = root / "skills/natural-japanese/scripts/paragraphs.py"
            checker.parent.mkdir(parents=True)
            checker.symlink_to(PLUGIN / "skills/natural-japanese/scripts/paragraphs.py")
            code, report = self.run_cli(
                {"profile": "structure", "final": FINAL}, script=partial / SCRIPT.name
            )
            self.assertEqual((code, report["status"], report["reason"]), (1, "unavailable", "package"))


if __name__ == "__main__":
    unittest.main()
