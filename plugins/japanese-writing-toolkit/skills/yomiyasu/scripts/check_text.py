"""Run the bundled yomiyasu checks with bounded text input and no saved records."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


MAX_REQUEST_BYTES = 64 * 1024
TOOL_TIMEOUT_SECONDS = 20
DOC_TYPES = (
    "pr", "article", "incident", "proposal", "minutes", "manual", "slides",
    "essay", "formal", "promo", "mail", "paper", "script",
)
READERS = ("expert", "informed", "general")
SCRIPTS = Path(__file__).resolve().parent


def read_request():
    raw = sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1)
    if len(raw) > MAX_REQUEST_BYTES:
        raise ValueError("入力は UTF-8 の JSON で64 KiB以内にしてください。")
    try:
        request = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise ValueError("UTF-8 の JSON オブジェクトを標準入力で渡してください。") from error
    if not isinstance(request, dict) or request.keys() - {"original", "final", "doc_type", "reader"}:
        raise ValueError("入力に使える項目は final、original、doc_type、reader です。")
    if not isinstance(request.get("final"), str):
        raise ValueError("final に検査する文章を文字列で指定してください。")
    if "original" in request and not isinstance(request["original"], str):
        raise ValueError("original には原文を文字列で指定してください。")
    if "doc_type" in request and request["doc_type"] not in DOC_TYPES:
        raise ValueError("doc_type はスキルに記載された文書の種類から選んでください。")
    if "reader" in request and request["reader"] not in READERS:
        raise ValueError("reader は expert、informed、general から選んでください。")
    try:
        request["final"] = request["final"].encode("utf-8")
        if "original" in request:
            request["original"] = request["original"].encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("文章に UTF-8 で表せない文字が含まれています。") from error
    return request


def run_check(request):
    context = []
    if "doc_type" in request:
        context.extend(("--doc-type", request["doc_type"]))
    if "reader" in request:
        context.extend(("--reader", request["reader"]))

    with tempfile.TemporaryDirectory(prefix="jwt-yomiyasu-") as directory:
        if "original" in request:
            # The upstream run command needs two inputs. Use a private file for
            # the original so neither text is parsed as a marker protocol.
            (Path(directory) / "original.txt").write_bytes(request["original"])
            arguments = [str(SCRIPTS / "yomiyasu_check.py"), "run", "--source", "original.txt",
                         "--final", "-", "--no-record", "--timeout", "15"]
        else:
            arguments = [str(SCRIPTS / "yomiyasu_lint.py"), "-"]
        env = {key: value for key, value in os.environ.items() if key.upper() == "SYSTEMROOT"}
        env.update(TMPDIR=directory, TMP=directory, TEMP=directory, PYTHONNOUSERSITE="1")
        return subprocess.run(
            [sys.executable, "-I", "-B", *arguments, "--no-words", "--json", *context],
            cwd=directory,
            env=env,
            input=request["final"],
            capture_output=True,
            timeout=TOOL_TIMEOUT_SECONDS,
            check=False,
        )


def main():
    if len(sys.argv) != 1:
        print("引数は使わず、検査する文章を標準入力に渡してください。", file=sys.stderr)
        return 2
    try:
        request = read_request()
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    try:
        result = run_check(request)
    except (OSError, subprocess.TimeoutExpired):
        print("機械検査を完了できませんでした。", file=sys.stderr)
        return 1
    if result.returncode != 0:
        print("機械検査を完了できませんでした。", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(result.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
