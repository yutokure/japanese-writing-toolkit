import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts import tool_guard


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/japanese-writing-toolkit/skills"


class CheckerSafetyTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        parent = Path(temporary.name).resolve()
        self.workspace = parent / "workspace"
        self.workspace.mkdir()
        self.scratch = parent / "temporary"
        self.scratch.mkdir()
        self.environment = dict(os.environ, TMPDIR=str(self.scratch), TEMP=str(self.scratch), TMP=str(self.scratch))
        (self.workspace / "text.md").write_text("準備ができました。", encoding="utf-8")
        (parent / "outside.md").write_text("対象外の文書です。", encoding="utf-8")

    def check(self, skill, script, *args, data=None):
        path = SKILLS / skill / "scripts" / script
        return subprocess.run(
            [sys.executable, "-I", "-B", str(path), *args], cwd=self.workspace,
            env=self.environment, input=data, capture_output=True, timeout=25,
        )

    def assert_refused(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout)
        self.assertNotIn(b"Traceback", result.stderr)

    def check_file_rejected(self, candidate):
        self.assert_refused(self.check("nihongo", "check_meaning.py", str(candidate), "text.md"))
        for script in ("paragraphs.py", "lint.py", "terms.py", "outline.py", "calques.py", "newfacts.py"):
            with self.subTest(script=script, candidate=candidate):
                rest = ("text.md",) if script == "newfacts.py" else ()
                self.assert_refused(self.check("natural-japanese", script, str(candidate), *rest))

    def test_file_entrypoints_reject_oversized_invalid_and_unselected_inputs(self):
        (self.workspace / "huge.md").write_bytes(b"a" * (256 * 1024 + 1))
        (self.workspace / "binary.md").write_bytes(b"\xff\xff\xfe")
        (self.workspace / ".hidden.md").write_text("編集中のメモ", encoding="utf-8")
        (self.workspace / "control.md").write_bytes(b"\x1b[31mtext")
        for name in ("huge.md", "binary.md", "control.md", ".hidden.md", "../outside.md", self.workspace.parent / "outside.md", "."):
            self.check_file_rejected(name)

    def test_file_entrypoints_reject_file_and_directory_symlinks(self):
        target = self.workspace / "target"
        target.mkdir()
        (target / "guide.md").write_text("資料", encoding="utf-8")
        try:
            (self.workspace / "file-link.md").symlink_to("text.md")
            (self.workspace / "folder-link").symlink_to("target", target_is_directory=True)
        except OSError:
            if os.name == "nt":
                self.skipTest("Symlinks are unavailable for this account")
            raise
        self.check_file_rejected("file-link.md")
        self.check_file_rejected("folder-link/guide.md")

    @unittest.skipUnless(os.name == "nt", "Requires Windows junctions")
    def test_regular_file_entrypoints_reject_windows_junction(self):
        target = self.workspace / "folder"
        target.mkdir()
        (target / "text.md").write_text("資料", encoding="utf-8")
        junction = self.workspace / "junction"
        command = Path(os.environ["SystemRoot"]) / "System32/cmd.exe"
        created = subprocess.run([str(command), "/d", "/c", "mklink", "/J", str(junction), str(target)],
                                 capture_output=True, timeout=10)
        if created.returncode != 0:
            self.skipTest("This filesystem does not allow directory junctions")
        self.check_file_rejected("junction/text.md")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "Requires named pipes")
    def test_regular_file_only(self):
        os.mkfifo(self.workspace / "pipe.md")
        self.check_file_rejected("pipe.md")

    def test_baseline_rejects_invalid_json_before_lint_runs(self):
        baseline = self.workspace / "baseline.json"
        for payload in (b"not JSON", b'\xff', b"[" * 100 + b"0" + b"]" * 100, b'{"findings": [], "findings": []}'):
            with self.subTest(payload=payload[:30]):
                baseline.write_bytes(payload)
                self.assert_refused(self.check("natural-japanese", "lint.py", "--baseline", "baseline.json", "text.md"))

    def test_yomiyasu_rejects_untrusted_json_and_direct_cli_arguments(self):
        for data in (b"\xff", b"not JSON", b"[" * 100 + b"0" + b"]" * 100, b'{"final":"x","final":"y"}',
                     b'{"final":"\\ud800"}', b'{"final":"x","reader": "--no-record"}', b" " * 65537):
            with self.subTest(data=data[:30]):
                self.assert_refused(self.check("yomiyasu", "check_text.py", data=data))
        for script, args in (
            ("yomiyasu_check.py", ("run", "--no-record", "--no-words", "--stdin")),
            ("yomiyasu_check.py", ("verify", "--final", "text.md")),
            ("yomiyasu_check.py", ("start", "--source", "text.md")),
            ("yomiyasu_diff.py", ("--no-words", "text.md", "text.md")),
            ("yomiyasu_lint.py", ("--no-words", "text.md")),
        ):
            with self.subTest(script=script, args=args):
                self.assert_refused(self.check("yomiyasu", script, *args, data=b"test"))
        self.assert_refused(self.check("yomiyasu", "check_text.py", "--original", "text.md", data=b"{}"))
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_bad_cli_arguments_do_not_echo_user_text(self):
        marker = "--invalid-argument-is-document-data"
        result = self.check("natural-japanese", "lint.py", marker, "text.md")
        self.assert_refused(result)
        self.assertNotIn(marker.encode(), result.stderr)

    def test_yomiyasu_ignores_implicit_profiles_and_state(self):
        words = self.workspace / ".yomiyasu-words"
        words.mkdir()
        (words / "flag.txt").write_text("検査期限\tworkspace-profile", encoding="utf-8")
        self.environment["YOMIYASU_STATE_DIR"] = str(self.workspace / "state")
        self.environment["PYTHONPATH"] = str(self.workspace)
        request = {"original": "検査期限は24時間です。", "final": "検査期限は48時間です。"}
        result = self.check("yomiyasu", "check_text.py", data=json.dumps(request).encode())
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "unrecorded")
        self.assertGreater(report["meaning_risk_count"], 0)
        self.assertIsNone(report["record_path"])
        self.assertNotIn(b"workspace-profile", result.stdout)
        self.assertFalse((self.workspace / "state").exists())
        self.assertFalse((self.workspace / ".yomiyasu").exists())
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_timeout_and_output_caps_stop_worker(self):
        for program, timeout, expected in (
            ("import time; time.sleep(10)", 0.25, subprocess.TimeoutExpired),
            ("import sys; sys.stdout.buffer.write(b'a' * 1048577)", 3, tool_guard.CheckLimit),
            ("import sys; sys.stderr.buffer.write(b'a' * 65537)", 3, tool_guard.CheckLimit),
        ):
            with self.subTest(expected=expected):
                process = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", program],
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                           start_new_session=os.name == "posix")
                with self.assertRaises(expected):
                    tool_guard.capture_process(process, timeout, group=True)
                self.assertIsNotNone(process.returncode)


if __name__ == "__main__":
    unittest.main()
