import json
from pathlib import Path
import subprocess
import sys
import unittest


CHECKER = (
    Path(__file__).resolve().parents[1] / "plugins" / "japanese-writing-toolkit" / "skills"
    / "japanese-writing-workflow" / "scripts" / "check_localization.py"
)


class LocalizationTests(unittest.TestCase):
    def run_checker(self, request=None, *, raw=None, args=()):
        if raw is None:
            raw = json.dumps(request, ensure_ascii=False).encode("utf-8")
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(CHECKER), *args],
            input=raw, capture_output=True, timeout=8,
        )
        self.assertEqual(result.stderr, b"")
        self.assertLess(len(result.stdout), 160)
        report = json.loads(result.stdout)
        self.assertEqual(report.keys(), {"status", "reason"})
        self.assertEqual(
            result.returncode,
            {"verified": 0, "mismatch": 1, "invalid_input": 2, "manual_review": 3}[report["status"]],
        )
        return report

    def compare(self, before, after, *, format_name="json", **options):
        return self.run_checker({"format": format_name, "before": before, "after": after, **options})

    def test_json_edits_only_selected_strings(self):
        before = ('{\r\n  "labels": [{"a/b~":"{user}の保存を行うことができます。\\n"}],'
                  '\r\n  "mode":"internal", "active":true, "size":1e2\r\n}\r\n')
        after = before.replace("保存を行うことができます", "保存ができます")
        report = self.compare(before, after, targets=["/labels/0/a~1b~0"])
        self.assertEqual(report["status"], "verified")

    def test_json_root_string_and_empty_key_pointer(self):
        self.assertEqual(self.compare('"保存を行う"', '"保存する"', targets=[""])["status"], "verified")
        self.assertEqual(
            self.compare('{"":"保存を行う"}', '{"":"保存する"}', targets=["/"])["status"], "verified",
        )

    def test_json_rejects_changed_key_layout_order_type_and_noneditable_values(self):
        before = '{"labels":[{"text":"保存です","id":1},{"text":"削除です","id":2}],"active":true}'
        targets = ["/labels/0/text", "/labels/1/text"]
        candidates = (
            before.replace('"labels"', '"strings"'),
            before.replace('"保存です"', 'true'),
            before.replace('"id":1', '"id":1.0'),
            before.replace('"active":true', '"active":"true"'),
            before.replace(',"active"', ', "active"'),
            '{"active":true,' + before[1:before.index(',"active"')] + '}',
            '{"labels":[{"text":"削除です","id":2},{"text":"保存です","id":1}],"active":true}',
            before.replace('},{"text":"削除です","id":2}', '}'),
        )
        for candidate in candidates:
            with self.subTest(candidate=candidate):
                self.assertEqual(self.compare(before, candidate, targets=targets)["status"], "mismatch")

    def test_json_rejects_duplicate_keys_in_both_documents_and_escaped_aliases(self):
        valid = '{"text":"文案","meta":{"a":1}}'
        duplicate = r'{"text":"文案","meta":{"a":1,"\u0061":2}}'
        for before, after in ((valid, duplicate), (duplicate, valid)):
            with self.subTest(before=before):
                self.assertEqual(
                    self.compare(before, after, targets=["/text"]),
                    {"status": "invalid_input", "reason": "duplicate_key"},
                )

    def test_json_rejects_invalid_json_in_either_document(self):
        valid = '{"text":"文案","extra":1}'
        for invalid in (
            '{"text":"未終了}', '{"text":"文案","extra":NaN}',
            '{"text":"文案","extra":01}', '{"text":"文案",}', valid + "null",
            r'{"text":"\uD800"}',
        ):
            for before, after in ((valid, invalid), (invalid, valid)):
                with self.subTest(invalid=invalid, before=before):
                    self.assertEqual(self.compare(before, after, targets=["/text"])["status"], "invalid_input")

    def test_json_rejects_unknown_or_malformed_target_selection(self):
        before = '{"labels":["日本語"],"visible":true}'
        for targets in ([], ["/labels/01"], ["/labels"], ["/visible"], ["/labels/~2"],
                        ["/labels/0", "/labels/0"], [123], None):
            with self.subTest(targets=targets):
                self.assertEqual(self.compare(before, before, targets=targets)["status"], "invalid_input")

    def test_json_preserves_lexical_escapes_and_protected_token_spelling(self):
        before = r'{"text":"\uD83D\uDE00{name}を保存することができます。\n\u3042\\"}'
        valid = before.replace("保存することができます", "保存できます")
        self.assertEqual(self.compare(before, valid, targets=["/text"])["status"], "verified")
        for invalid in (
            valid.replace(r"\n", r"\\n"), valid.replace(r"\n", r"\u000A"),
            valid.replace(r"\u3042", "あ"), valid.replace(r"\uD83D", r"\ud83d"),
            valid.replace("{name}", r"{\u006eame}"),
        ):
            with self.subTest(invalid=invalid):
                self.assertEqual(self.compare(before, invalid, targets=["/text"])["status"], "mismatch")
        literal = r'{"text":"開始\\n終了"}'
        self.assertEqual(
            self.compare(literal, literal.replace(r"\\n", r"\n"), targets=["/text"])["status"], "mismatch",
        )

    def test_protected_placeholders_printf_tags_urls_and_code(self):
        before = '<b>{user}と{{count}}を保存</b> %1$s / %2$d%% %{name} ${value} https://example.test `ＡＰＩ`'
        valid = before.replace("を保存", "を記録")
        self.assertEqual(self.compare(before, valid, format_name="text")["status"], "verified")
        for invalid in (
            valid.replace("{user}", ""), valid + " {user}", valid.replace("%2$d", "%2$s"),
            valid.replace("{{count}}", "{{counter}}"), valid.replace("b>", "i>"),
            valid.replace("https://example.test", "https://example.net"),
            valid.replace("`ＡＰＩ`", "`API`"),
        ):
            with self.subTest(invalid=invalid):
                self.assertEqual(self.compare(before, invalid, format_name="text")["status"], "mismatch")

    def test_html_entities_preserve_spelling_with_and_without_semicolons(self):
        for entity in ("&copy;", "&#169;", "&#xA9;", "&copy", "&AMP", "&#169", "&#xA9"):
            before = f'<b title="概要">{entity} 2026 について確認することができます。</b>'
            revised = before.replace("確認することができます", "確認できます")
            with self.subTest(entity=entity):
                self.assertEqual(self.compare(before, revised, format_name="text")["status"], "verified")
                for value in ("&reg", "©"):
                    self.assertEqual(
                        self.compare(before, revised.replace(entity, value), format_name="text")["status"],
                        "mismatch",
                    )
        self.assertEqual(
            self.compare("<b>&copy 2026</b>", "<b>&reg 2026</b>", format_name="text")["status"],
            "mismatch",
        )
        self.assertEqual(
            self.compare("<b>&copy; 2026</b>", "<b>&copy 2026</b>", format_name="text")["status"],
            "mismatch",
        )

    def test_html_entity_protection_applies_to_selected_json_values(self):
        before = '{"body":"<b>&copy 2026 をご確認ください。</b>","locked":"編集対象外"}'
        revised = before.replace("をご確認ください", "を参照してください")
        self.assertEqual(self.compare(before, revised, targets=["/body"])["status"], "verified")
        self.assertEqual(
            self.compare(before, revised.replace("&copy", "&reg"), targets=["/body"])["status"],
            "mismatch",
        )
        attribute = '<b title="&copy">文案</b>'
        self.assertEqual(
            self.compare(attribute, attribute.replace("&copy", "&reg"), format_name="text")["status"],
            "mismatch",
        )

    def test_ambiguous_entity_candidates_require_review(self):
        for entity in ("&copycat", "&copy=brief", "&NotEqual", "&#xZZ", "&#xA9tail"):
            with self.subTest(entity=entity):
                before = f"<b>{entity} を確認してください。</b>"
                after = before.replace("確認", "参照")
                self.assertEqual(self.compare(before, after, format_name="text")["status"], "manual_review")

    def test_code_input_output_and_custom_tags_require_review(self):
        for name, old, new in (
            ("kbd", "KEY_A", "KEY_B"), ("samp", "EXIT_OK", "EXIT_ERROR"), ("var", "player", "actor"),
            ("key", "KEY_A", "KEY_B"), ("sprite", "coin", "gem"), ("game-label", "default", "rare"),
        ):
            with self.subTest(name=name):
                before = f"<{name}>{old}</{name}> を確認"
                revised = f"<{name}>{new}</{name}> を確認"
                self.assertEqual(self.compare(before, revised, format_name="text")["status"], "manual_review")
                self.assertEqual(
                    self.compare(
                        json.dumps({"label": before}), json.dumps({"label": revised}), targets=["/label"],
                    )["status"],
                    "manual_review",
                )
        ruby = "<em><ruby>漢字<rt>かんじ</rt></ruby></em><br>読み方を確認してください。"
        self.assertEqual(
            self.compare(ruby, ruby.replace("確認してください", "確かめます"), format_name="text")["status"],
            "verified",
        )

    def test_ordinary_ampersands_and_url_queries_still_verify(self):
        plain = "　R&D と AT&T、料理&旅行について説明することができます。面白いですねwww。"
        self.assertEqual(
            self.compare(plain, plain.replace("説明することができます", "説明します"), format_name="text")["status"],
            "verified",
        )
        url = "https://example.test/search?a=1&copy=2&reg=3"
        before = f"{url} を開いてください。"
        revised = f"{url} を参照してください。"
        self.assertEqual(self.compare(before, revised, format_name="text")["status"], "verified")
        self.assertEqual(
            self.compare(before, revised.replace("&copy=2", "&copy=4"), format_name="text")["status"],
            "mismatch",
        )

    def test_urls_preserve_balanced_parentheses_and_defer_ambiguous_boundaries(self):
        before = "説明は https://example.test/wiki/Page_(old) を開いて確認してください。"
        revised = before.replace("を開いて確認してください", "を参照してください")
        changed_url = revised.replace("(old)", "(new)")
        self.assertEqual(self.compare(before, revised, format_name="text")["status"], "verified")
        self.assertEqual(self.compare(before, changed_url, format_name="text")["status"], "mismatch")
        self.assertEqual(
            self.compare(
                json.dumps({"help": before}), json.dumps({"help": changed_url}), targets=["/help"],
            )["status"],
            "mismatch",
        )
        ambiguous = before.replace("Page_(old)", "Page_(old")
        self.assertEqual(self.compare(ambiguous, ambiguous, format_name="text")["status"], "manual_review")
        custom_scheme = before.replace("https://", "customhttps://")
        self.assertEqual(self.compare(custom_scheme, before, format_name="text")["status"], "manual_review")

    def test_ambiguous_uri_templates_and_internationalized_paths_require_manual_review(self):
        for trailing_path in ("{name}/old", "${name}/old", "{{name}}/old", "項目、old"):
            old = f"参照先 https://example.test/{trailing_path}"
            new = old.removesuffix("old") + "new"
            with self.subTest(trailing_path=trailing_path):
                self.assertEqual(self.compare(old, new, format_name="text")["status"], "manual_review")
                self.assertEqual(
                    self.compare(
                        json.dumps({"help": old}), json.dumps({"help": new}), targets=["/help"],
                    )["status"],
                    "manual_review",
                )

        for uri in (
            "{base_url}/old", "/items/{id}/old", "%s/old", "//example.test/old",
            "tel:+81-1234", "www.example.test/old", "WWW.例.test/old",
        ):
            with self.subTest(uri=uri):
                before = f"{uri} を参照してください。"
                revised = before.replace("old", "new").replace("1234", "5678")
                self.assertEqual(self.compare(before, revised, format_name="text")["status"], "manual_review")
        self.assertEqual(
            self.compare("{current}/{total} 件です。", "{current}/{total} 件", format_name="text")["status"],
            "verified",
        )

    def test_requested_reordering_allows_named_and_numbered_placeholders(self):
        before = '{"text":"{user}に{count}件を表示: %1$s %2$d"}'
        after = '{"text":"{count}件を{user}に表示: %2$d %1$s"}'
        self.assertEqual(self.compare(before, after, targets=["/text"])["status"], "mismatch")
        self.assertEqual(
            self.compare(before, after, targets=["/text"], allow_reorder=True)["status"], "verified",
        )
        for previous, updated in (
            ("{user} %s {count}", "{count} %s {user}"),
            ("<b>{user}</b> {count}", "<b>{count}</b> {user}"),
            ('{"text":"{user}\\n{count}"}', '{"text":"{count}\\n{user}"}'),
        ):
            with self.subTest(previous=previous):
                options = {"targets": ["/text"]} if previous.startswith('{"text"') else {"format_name": "text"}
                self.assertEqual(
                    self.compare(previous, updated, allow_reorder=True, **options)["status"], "mismatch",
                )

    def test_unsupported_syntax_goes_to_manual_review(self):
        for before, after in (
            ("{user:>5}の設定です", "{user:>5}の設定"),
            ("[[actor]]を選んでください", "[[actor]]を選択"),
            ("<b><i>説明</b></i>", "<b><i>案内</b></i>"),
            ("[color=red]説明[/color]", "[color=blue]案内[/color]"),
            ("[url=/docs/a]説明[/url]", "[url=/docs/b]案内[/url]"),
            ("[img src=coin.png]", "[img src=gem.png]"),
            ("説明 @actor と :count", "案内 @player と :total"),
            ("'{name}' を表示", "{name} を表示"),
            ("<pre>old()</pre>", "<pre>new()</pre>"),
            ("<script>item = 'old'</script>", "<script>item = 'new'</script>"),
            ('<b title=&copy>説明</b>', '<b title=&reg>案内</b>'),
            ("~~~sh\nold\n~~~", "~~~sh\nnew\n~~~"),
            ("説明\r~~~sh\rold\r~~~", "案内\r~~~sh\rnew\r~~~"),
            ("説明\n\n    old()", "案内\n\n    new()"),
            ("%%PLAYER%%を選択", "%%ACTOR%%を選択"),
            ("#player#を選択", "#actor#を選択"),
        ):
            with self.subTest(before=before):
                self.assertEqual(self.compare(before, after, format_name="text")["status"], "manual_review")
        self.assertEqual(
            self.compare('{"text":"{user:>5}"}', '{"text":"{user:>5}を設定"}', targets=["/text"])["status"],
            "manual_review",
        )

    def test_large_json_is_checked_whole_until_the_document_limit(self):
        template = '{"locked":"%s","help":"{user}を保存することができます。"}'
        before = template % ("x" * (64 * 1024 - len((template % "").encode("utf-8"))))
        revised = before.replace("保存することができます", "保存できます")
        self.assertEqual(len(before.encode("utf-8")), 64 * 1024)
        self.assertEqual(self.compare(before, revised, targets=["/help"])["status"], "verified")
        self.assertEqual(
            self.compare(before, revised.replace('"locked":"x', '"locked":"z'), targets=["/help"])["status"],
            "mismatch",
        )
        self.assertEqual(
            self.compare(before + "\n", revised, targets=["/help"]),
            {"status": "invalid_input", "reason": "document_too_large"},
        )

    def test_partial_formats_detect_supported_changes_without_issuing_full_verdict(self):
        cases = (
            ("yaml", "base: &copy\n  help: ここにある説明です。\nreuse: *copy\n", "*copy", "*other"),
            ("yaml", "base: &copy\n  help: ここにある説明です。\nreuse: *copy\n", "&copy", "&other"),
            ("po", '#, c-format\nmsgid "%1$s files"\nmsgstr "%1$sの説明です。\\n"\n', "files", "items"),
            ("po", 'msgctxt "label"\nmsgid "files"\nmsgstr "%1$sの説明です。\\n"\n', "label", "menu"),
            ("markdown", "説明です。\n```sh\necho 'ＡＰＩ  {{label}}'\n```\n", "ＡＰＩ  ", "API "),
            ("icu", "{count, plural, one {説明です。} other {#件}}", " other {#件}", ""),
        )
        for format_name, before, fixed, change in cases:
            with self.subTest(format=format_name, fixed=fixed):
                revised = before.replace("説明です。", "案内です。")
                self.assertEqual(
                    self.compare(before, revised, format_name=format_name)["status"], "manual_review",
                )
                self.assertEqual(
                    self.compare(before, revised.replace(fixed, change), format_name=format_name)["status"],
                    "mismatch",
                )

    def test_malformed_and_overlarge_stdin_fails_without_echoing_original(self):
        for raw, reason in (
            (b"\xff", "invalid_utf8"), (b'{"data": secret}', "invalid_request_json"),
            (b'{"format":"text","format":"json"}', "duplicate_key"),
            (b"x" * (512 * 1024 + 1), "request_too_large"),
            (b"[" * 1000 + b"]" * 1000, "too_deep"),
        ):
            with self.subTest(reason=reason):
                self.assertEqual(self.run_checker(raw=raw), {"status": "invalid_input", "reason": reason})
        large = self.compare("x" * (64 * 1024 + 1), "文案", format_name="text")
        self.assertEqual(large, {"status": "invalid_input", "reason": "document_too_large"})
        deep = self.compare("[" * 33 + '"文案"' + "]" * 33, "[]", targets=["/0"])
        self.assertEqual(deep, {"status": "invalid_input", "reason": "too_deep"})

    def test_arguments_are_rejected_and_path_values_are_never_opened(self):
        self.assertEqual(
            self.run_checker(raw=b"", args=("/etc/private-source",)),
            {"status": "invalid_input", "reason": "unexpected_arguments"},
        )
        self.assertEqual(
            self.run_checker({"format": "text", "before_path": "/etc/private-source", "after": "文案"}),
            {"status": "invalid_input", "reason": "invalid_request_shape"},
        )

    def test_long_malformed_lexical_input_is_bounded(self):
        previous = "%" + "0" * 60000 + "!"
        self.assertEqual(
            self.compare(previous, previous, format_name="text")["status"], "manual_review",
        )

    def test_waiting_for_incomplete_stdin_has_a_deadline(self):
        code = """
from pathlib import Path
import runpy
import sys

checker = Path(sys.argv[1])
sys.path.insert(0, str(checker.parent))
import tool_guard
tool_guard.TIME_LIMIT = 0.25
namespace = runpy.run_path(str(checker), run_name="__localization_test__")
sys.argv = [str(checker)]
raise SystemExit(namespace["supervise_main"]())
"""
        with subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", code, str(CHECKER)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as process:
            try:
                process.stdin.write(b'{"format"')
                process.stdin.flush()
                self.assertEqual(process.wait(timeout=4), 3)
                self.assertEqual(json.load(process.stdout), {"status": "manual_review", "reason": "time_limit"})
                self.assertEqual(process.stderr.read(), b"")
            finally:
                if process.poll() is None:
                    process.kill()


if __name__ == "__main__":
    unittest.main()
