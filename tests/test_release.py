from hashlib import sha256
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from scripts import release


class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.files = release.validate_package(release.PLUGIN_ROOT, release.ROOT)

    def test_marketplace_targets_portable_package(self):
        release.validate_marketplace(release.ROOT, self.manifest)
        self.assertEqual(self.manifest["name"], "japanese-writing-toolkit")
        self.assertEqual(
            {Path(path).parts[1] for path in self.files if path.startswith("skills/")},
            release.SKILLS,
        )

    def test_zip_is_reproducible_and_excludes_development_files(self):
        with TemporaryDirectory() as temporary:
            first = Path(temporary) / "first.zip"
            second = Path(temporary) / "second.zip"
            release.build_archive(first, self.files)
            release.build_archive(second, self.files)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(release.verify_archive(first, self.files), sha256(first.read_bytes()).hexdigest())
            with ZipFile(first) as archive:
                self.assertEqual(archive.namelist(), sorted(self.files))
                self.assertIn("skills/yomiyasu/UNICODE-LICENSE.txt", archive.namelist())
                self.assertFalse(any(name.startswith((".", "tests/", "scripts/")) for name in archive.namelist()))

    def test_archive_rejects_unsafe_and_unrecognized_entries_before_extraction(self):
        for name in ("../outside.txt", "/outside.txt", "assets\\icon.png", "extra.txt"):
            with self.subTest(name=name), TemporaryDirectory() as temporary:
                path = Path(temporary) / "invalid.zip"
                with ZipFile(path, "w") as archive:
                    archive.writestr(name, "test")
                with self.assertRaises(release.ValidationError):
                    release.verify_archive(path, self.files)

    def test_archive_rejects_symlink_entry(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "invalid.zip"
            info = ZipInfo("plugin.json")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            with ZipFile(path, "w") as archive:
                archive.writestr(info, "a-target")
            with self.assertRaisesRegex(release.ValidationError, "regular file"):
                release.verify_archive(path, self.files)

    def test_archive_rejects_modified_content_even_if_size_matches(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "modified.zip"
            with ZipFile(path, "w") as archive:
                for name, source in self.files.items():
                    info = ZipInfo(name)
                    info.create_system = 3
                    info.external_attr = (stat.S_IFREG | 0o644) << 16
                    data = source.read_bytes()
                    if name == "PRIVACY.md":
                        data = b" " + data[1:]
                    archive.writestr(info, data)
            with self.assertRaisesRegex(release.ValidationError, "identical to the source"):
                release.verify_archive(path, self.files)

    def test_release_rejects_out_of_sync_skill_local_resources(self):
        resources = list(release.workflow_copies())
        target, _ = next((target, name) for target, name in resources if target.endswith(".md"))
        name = f"skills/{release.WORKFLOW}/{target}"
        with TemporaryDirectory() as temporary:
            altered = Path(temporary) / "altered.md"
            altered.write_bytes(self.files[name].read_bytes() + b"\n")
            paths = dict(self.files)
            paths[name] = altered
            with self.assertRaisesRegex(release.ValidationError, "Generated reference differs"):
                release.check_resource_copies(paths, release.ROOT)
            paths[name] = self.files[name]
            guard = f"skills/{release.WORKFLOW}/{release.TOOL_GUARD_PATH}"
            paths[guard] = altered
            with self.assertRaisesRegex(release.ValidationError, "differs from tool_guard.py"):
                release.check_resource_copies(paths, release.ROOT)

    def test_release_parser_rejects_duplicate_json_keys(self):
        with TemporaryDirectory() as temporary:
            source = Path(temporary) / "duplicate.json"
            source.write_text('{"name":"one","name":"two"}', encoding="utf-8")
            with self.assertRaisesRegex(release.ValidationError, "Duplicate key"):
                release.read_json(source)


class PreflightSourceTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"), "Requires Git")
    def test_package_bytes_must_match_head_blobs(self):
        with TemporaryDirectory() as temporary:
            repo = Path(temporary)
            source = repo / "source.txt"
            paths = {"source.txt": source}
            source.write_text("original", encoding="utf-8")

            def git(*args):
                return subprocess.check_output([
                    "git", "-C", temporary, "-c", "user.email=test@example.test",
                    "-c", "user.name=Test", "-c", f"core.hooksPath={repo / 'fixture-hooks'}", *args,
                ], stderr=subprocess.DEVNULL)

            git("init", "-q")
            git("add", "source.txt")
            git("commit", "-qm", "fixture", "--no-gpg-sign")
            commit = git("rev-parse", "HEAD").decode("ascii").strip()

            with patch.object(release, "ROOT", repo):
                self.assertEqual(release.committed_package(paths), commit)
                source.write_text("changed!", encoding="utf-8")
                self.assertIsNone(release.committed_package(paths))
                git("add", "source.txt")
                self.assertIsNone(release.committed_package(paths))


class CheckerTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.workspace = Path(folder.name)

    def run_checker(self, name, script, *args, input_bytes=None, isolated=False):
        path = release.PLUGIN_ROOT / "skills" / name / "scripts" / script
        options = ["-I", "-B"] if isolated else ["-B"]
        return subprocess.run(
            [sys.executable, *options, str(path), *args],
            input=input_bytes, capture_output=True, cwd=self.workspace, timeout=24,
        )

    def test_nihongo_preserves_files_and_reports_only_candidate_labels(self):
        source, target = self.workspace / "before.md", self.workspace / "after.md"
        before = "11月28日に公開しない。 https://example.test/before"
        after = "11月30日に公開する。 https://example.test/after"
        source.write_text(before, encoding="utf-8")
        target.write_text(after, encoding="utf-8")
        result = self.run_checker("nihongo", "check_meaning.py", "before.md", "after.md", isolated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout.decode(), r"候補は[1-9][0-9]*件")
        self.assertNotIn(b"example.test", result.stdout)
        self.assertEqual(source.read_text(encoding="utf-8"), before)
        self.assertEqual(target.read_text(encoding="utf-8"), after)

    def test_nihongo_rejects_oversize_inputs(self):
        (self.workspace / "before.md").write_bytes(b"a" * 65537)
        (self.workspace / "after.md").write_bytes(b"a")
        result = self.run_checker("nihongo", "check_meaning.py", "before.md", "after.md", isolated=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)

    def test_yomiyasu_compares_or_lints_through_bounded_stdin(self):
        final = "検査期限は48時間です。"
        for original in (None, "検査期限は24時間です。"):
            with self.subTest(original=original):
                fixture = {"final": final, "doc_type": "manual", "reader": "general"}
                if original:
                    fixture["original"] = original
                result = self.run_checker(
                    "yomiyasu", "check_text.py",
                    input_bytes=json.dumps(fixture, ensure_ascii=False).encode(), isolated=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                if original:
                    self.assertEqual(report["status"], "unrecorded")
                    self.assertEqual(report["format"], "yomiyasu-check-result")
                else:
                    self.assertEqual(report["format"], "yomiyasu-lint")
                self.assertEqual(list(self.workspace.iterdir()), [])

    def test_yomiyasu_rejects_unknown_fields_and_oversize_requests(self):
        for data in (b'{"final":"text","source":"another-file"}', b" " * 65537):
            with self.subTest(data_size=len(data)):
                result = self.run_checker("yomiyasu", "check_text.py", input_bytes=data, isolated=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)

    def test_yomiyasu_upstream_entry_points_disable_unsafe_defaults(self):
        commands = (
            ("yomiyasu_check.py", "start"),
            ("yomiyasu_check.py", "run", "--no-words"),
            ("yomiyasu_lint.py", "-"),
            ("yomiyasu_diff.py", "original.md", "revised.md"),
        )
        for script, *arguments in commands:
            with self.subTest(script=script, arguments=arguments):
                result = self.run_checker(
                    "yomiyasu", script, *arguments, input_bytes=b"test input", isolated=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(b"check_text.py", result.stderr)
        self.assertEqual(list(self.workspace.iterdir()), [])

    def test_natural_japanese_lists_prose_without_fenced_code(self):
        source = self.workspace / "guide.md"
        source.write_text("# 準備\n\n鍵を確認する。\n\n```text\n検査対象外\n```\n", encoding="utf-8")
        result = self.run_checker("natural-japanese", "paragraphs.py", "--json", "guide.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        objects = report if isinstance(report, list) else report["units"]
        self.assertEqual([item["line"] for item in objects], [1, 3])
        self.assertNotIn("検査対象外", result.stdout.decode())

    @unittest.skipUnless(hasattr(Path, "symlink_to"), "Requires symlinks")
    def test_natural_japanese_rejects_symlink_inputs(self):
        (self.workspace / "source.md").write_text("入力", encoding="utf-8")
        (self.workspace / "alias.md").symlink_to("source.md")
        result = self.run_checker("natural-japanese", "paragraphs.py", "--json", "alias.md")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout)


class EvaluationTests(unittest.TestCase):
    def test_dataset_covers_every_mode_and_comparison_is_opt_in(self):
        dataset = release.read_json(release.ROOT / "tests/eval/cases.json")
        self.assertEqual(dataset["schema_version"], 1)
        cases = dataset["cases"]
        self.assertEqual(len(cases), len({case["id"] for case in cases}))
        self.assertEqual(
            {case["mode"] for case in cases},
            {"conversation", "writing", "editing", "technical", "localization",
             "slop-review", "quality-review", "activation", "non-activation"},
        )
        for case in cases:
            self.assertTrue(case["prompt"].strip())
            self.assertTrue(case["required"] and case["fail_if"])
            if case["mode"] in {"activation", "non-activation"}:
                self.assertNotIn("compare", case["tags"])
        self.assertTrue(any("compare" in case["tags"] for case in cases))


if __name__ == "__main__":
    unittest.main()
