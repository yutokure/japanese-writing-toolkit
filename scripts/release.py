"""Validate the source plugin and build or check its directory submission ZIP."""

from __future__ import annotations

import argparse
from hashlib import new as new_hash, sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unicodedata
from urllib.parse import unquote, urlsplit
import zipfile

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError as SchemaError
import yaml


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIRECTORY = Path("plugins/japanese-writing-toolkit")
PLUGIN_ROOT = ROOT / PLUGIN_DIRECTORY
MANIFEST_SCHEMA = ROOT / "tests/schemas/plugin.schema.json"
SKILLS = {"japanese-writing-workflow", "natural-japanese", "nihongo", "yomiyasu"}
WORKFLOW = "japanese-writing-workflow"
ROOT_FILES = {
    "plugin.json", "THIRD_PARTY_NOTICES.md",
    "assets/icon.png", "upstream-lock.json",
}
SUPPORT_FILES = {"LICENSE", "PRIVACY.md"}
WORKFLOW_FILES = {
    "LICENSE", "SKILL.md", "references/document-design.md",
    "references/localization.md", "references/review.md", "references/checks.md",
    "scripts/check_localization.py", "scripts/check_writing.py", "scripts/tool_guard.py",
}
REFERENCE_COPIES = {
    "nihongo": (
        "business-email.md", "keigo.md", "messaging.md", "translation.md",
        "ui-copy.md", "essays-and-promotion.md", "ai-patterns.md",
        "technical-writing.md", "review.md",
    ),
    "yomiyasu": (
        "rephrase-test.md", "calques.md", "doc-types/manual.md", "review-points.md",
    ),
    "natural-japanese": ("writing-principles.md", "revision-guide.md", "doctypes/guide.md"),
}
TOOL_GUARD_PATH = "scripts/tool_guard.py"
SAFE_SKILL_FILE = re.compile(r"[a-zA-Z0-9_./-]+")
SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SHA256 = re.compile(r"[0-9a-f]{64}")
MARKDOWN_LINK = re.compile(r"!?\[[^\]\n]+\]\(([^\s)]+)\)")
SKILL_RESOURCE = re.compile(r"`((?:references|scripts|assets)/[\w./-]+\.(?:md|py))`")
SECRET = re.compile(
    rb"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|"
    rb"(?:gh[pousr]_[A-Za-z0-9]{28,}|github_pat_[A-Za-z0-9_]{50,}|"
    rb"sk-(?:proj-)?[A-Za-z0-9_-]{40,}|(?:AKIA|ASIA)[A-Z0-9]{16})"
)


class ValidationError(ValueError):
    """A file or package does not meet a release constraint."""


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def unique_mapping(entries):
    mapping = {}
    for key, value in entries:
        require(key not in mapping, f"Duplicate key: {key}")
        mapping[key] = value
    return mapping


def invalid_constant(constant):
    raise ValidationError(f"Invalid JSON constant: {constant}")


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_mapping,
        parse_constant=invalid_constant,
    )


class FrontmatterLoader(yaml.SafeLoader):
    pass


def yaml_mapping(loader, node):
    return unique_mapping(loader.construct_pairs(node))


FrontmatterLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, yaml_mapping
)


def safe_member(name):
    path = PurePosixPath(name)
    parts = name.split("/")
    return (
        bool(name) and name == name.strip() and not path.is_absolute()
        and len(parts) <= 20 and len(name.encode("utf-8")) <= 1024
        and all(part and part not in {".", ".."} for part in parts)
        and not any(c in name for c in "\\:\0")
        and not any(unicodedata.category(c).startswith("C") for c in name)
    )


def regular_file(root, name):
    require(safe_member(name), f"Invalid package path: {name}")
    file = root / name
    for entry in (file, *file.parents):
        if entry == root:
            break
        require(not entry.is_symlink(), f"Symlink in package path: {name}")
    require(file.is_file(), f"Missing or non-regular file: {name}")
    return file


def workflow_copies():
    for skill, references in sorted(REFERENCE_COPIES.items()):
        directory = f"references/upstream/{skill}"
        yield f"{directory}/LICENSE", f"skills/{skill}/LICENSE"
        for reference in references:
            yield f"{directory}/{reference}", f"skills/{skill}/references/{reference}"


def sync_resources():
    copies = [
        (regular_file(PLUGIN_ROOT, source), f"skills/{WORKFLOW}/{target}")
        for target, source in workflow_copies()
    ]
    guard = regular_file(ROOT, TOOL_GUARD_PATH)
    copies.extend((guard, f"skills/{skill}/{TOOL_GUARD_PATH}") for skill in sorted(SKILLS))
    for source, name in copies:
        target = PLUGIN_ROOT / name
        for entry in (target, *target.parents):
            if entry == PLUGIN_ROOT:
                break
            require(not entry.is_symlink(), f"Symlink in generated file path: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_bytes() != source.read_bytes():
            target.write_bytes(source.read_bytes())


def check_resource_copies(paths, support_root):
    for target, source in workflow_copies():
        require(paths[f"skills/{WORKFLOW}/{target}"].read_bytes() == paths[source].read_bytes(),
                f"Generated reference differs from {source}; run sync-resources")
    guards = [paths[f"skills/{skill}/{TOOL_GUARD_PATH}"] for skill in sorted(SKILLS)]
    canonical = regular_file(support_root, TOOL_GUARD_PATH) if support_root is not None else guards[0]
    expected = canonical.read_bytes()
    for guard in guards:
        require(guard.read_bytes() == expected, f"{guard} differs from tool_guard.py; run sync-resources")


def verify_link(root, skill_root, source, target):
    if target.startswith("#") or urlsplit(target).scheme:
        return
    path = unquote(urlsplit(target).path)
    require(bool(path) and not path.startswith(("/", "\\")), f"{source}: invalid local link {target}")
    resolved = (source.parent / path).resolve()
    require(resolved.is_relative_to(skill_root), f"{source}: link leaves its skill: {target}")
    regular_file(root, resolved.relative_to(root).as_posix())


def single_line(text, limit):
    return (
        isinstance(text, str) and bool(text.strip()) and len(text) <= limit
        and all(unicodedata.category(c) not in {"Cc", "Cf", "Zl", "Zp"} for c in text)
    )


def long_text(text, limit):
    return isinstance(text, str) and len(text) <= limit and all(
        single_line(line, limit) or not line for line in text.split("\n")
    ) and bool(text.strip())


def https_url(url):
    if not single_line(url, 1024) or any(c.isspace() for c in url):
        return False
    parts = urlsplit(url)
    return parts.scheme == "https" and bool(parts.hostname) and parts.username is None


def validate_manifest(root):
    manifest = read_json(regular_file(root, "plugin.json"))
    Draft202012Validator(read_json(MANIFEST_SCHEMA)).validate(manifest)
    require(manifest["name"] == "japanese-writing-toolkit", "Unexpected plugin name")
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", manifest["version"]),
            "Expected a stable semantic version")
    require(long_text(manifest.get("description"), 4000), "Invalid manifest description")
    require(manifest["author"]["name"] == "Yuto Lab", "Unexpected publisher")
    require(manifest.get("license") == "MIT AND Unicode-3.0", "Unexpected package license")

    openai = manifest["extensions"]["com.openai"]
    require(set(openai) <= {"interface", "publication"}, "Unexpected OpenAI extension")
    interface = openai["interface"]
    for key, limit in (
        ("displayName", 30), ("shortDescription", 30), ("developerName", 80),
    ):
        require(single_line(interface.get(key), limit), f"Invalid listing field: {key}")
    require(interface["developerName"] == manifest["author"]["name"], "Publisher mismatch")
    require(long_text(interface.get("longDescription"), 4000), "Invalid long description")
    require(interface.get("category") == "Productivity", "Unexpected category")
    for key in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        if key in interface:
            require(https_url(interface[key]), f"{key} must be an HTTPS URL")
    prompts = interface.get("defaultPrompt")
    require(isinstance(prompts, list) and 1 <= len(prompts) <= 3, "Expected one to three starter prompts")
    require(all(single_line(prompt, 128) and "@" not in prompt for prompt in prompts),
            "Invalid starter prompt")
    normalized = {" ".join(unicodedata.normalize("NFKC", p).split()).casefold() for p in prompts}
    require(len(normalized) == len(prompts), "Duplicate starter prompt")
    require(re.fullmatch(r"#[a-fA-F0-9]{6}", interface["brandColor"]), "Invalid brand color")

    for key in ("composerIcon", "logo"):
        require(interface.get(key) == "./assets/icon.png", f"Unexpected icon path: {key}")
    png = regular_file(root, "assets/icon.png").read_bytes()
    require(33 <= len(png) <= 5 * 1024 * 1024, "Unexpected icon file size")
    require(png.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"), "Invalid PNG header")
    width, height = struct.unpack_from(">II", png, 16)
    require(width == height and 48 <= width <= 4096, "Icon must be square, 48–4096 px")

    publication = openai["publication"]
    require(long_text(publication.get("release_notes"), 4000), "Invalid release notes")
    japanese = publication["translations"]["ja-JP"]
    require(single_line(japanese.get("subtitle"), 30), "Invalid Japanese subtitle")
    require(long_text(japanese.get("description"), 4000), "Invalid Japanese description")
    return manifest


def validate_marketplace(root, manifest):
    catalog = read_json(regular_file(root, ".agents/plugins/marketplace.json"))
    require(catalog["name"] == "yuto-lab" and catalog["interface"]["displayName"] == "Yuto Lab",
            "Unexpected marketplace identity")
    require(catalog["plugins"] == [{
        "name": manifest["name"],
        "source": {"source": "local", "path": f"./{PLUGIN_DIRECTORY.as_posix()}"},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": manifest["extensions"]["com.openai"]["interface"]["category"],
    }], "Marketplace entry must identify the isolated plugin directory")


def locked_files(root):
    lock = read_json(regular_file(root, "upstream-lock.json"))
    require(lock["schema_version"] == 1, "Unexpected lock format")
    sources = lock["sources"]
    require(set(sources) == SKILLS - {WORKFLOW}, "Upstream skills must each have a lock entry")
    for name, source in sources.items():
        require(https_url(source["repository"]), f"{name}: invalid source repository")
        require(re.fullmatch(r"[0-9a-f]{40}", source["commit"]), f"{name}: expected a fixed commit")
        require(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", source["tag"]), f"{name}: invalid release tag")
        files = source["files"]
        for license_name in ("LICENSE", "UNICODE-LICENSE.txt") if name == "yomiyasu" else ("LICENSE",):
            require(license_name in files, f"{name}: missing license entry")
        for filename, record in files.items():
            require(SAFE_SKILL_FILE.fullmatch(filename) and safe_member(filename),
                    f"{name}: invalid locked path {filename}")
            upstream = record.get("source")
            require(upstream is None or safe_member(upstream), f"{name}: invalid upstream path")
            require(SHA256.fullmatch(record["sha256"]), f"{name}: invalid file digest for {filename}")
            require(record["status"] in {"unchanged", "adapted", "added"}, f"{name}: invalid file status")
            if upstream is None:
                require(record["status"] == "added", f"{name}: missing provenance for {filename}")
            else:
                require(record["status"] != "added" and SHA256.fullmatch(record["upstream_sha256"]),
                        f"{name}: missing upstream digest for {filename}")
                require((record["sha256"] == record["upstream_sha256"]) == (record["status"] == "unchanged"),
                        f"{name}: incorrect file status for {filename}")
    return sources


def validate_skill(root, name, filenames, paths):
    skill_root = root / "skills" / name
    source = paths[f"skills/{name}/SKILL.md"]
    lines = source.read_text(encoding="utf-8").splitlines()
    require(lines and lines[0] == "---" and "---" in lines[1:], f"{name}: invalid SKILL.md header")
    end = lines.index("---", 1)
    require(any(line.strip() for line in lines[end + 1:]), f"{name}: empty skill instructions")
    data = yaml.load("\n".join(lines[1:end]), Loader=FrontmatterLoader)
    require(isinstance(data, dict), f"{name}: frontmatter must be a mapping")
    require(set(data) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"},
            f"{name}: unknown frontmatter key")
    require(data.get("name") == name and SKILL_NAME.fullmatch(name) and len(name) <= 64,
            f"{name}: invalid skill name")
    require(len(f"japanese-writing-toolkit:{name}") <= 64, f"{name}: combined skill identity too long")
    require(long_text(data.get("description"), 1024), f"{name}: invalid skill description")

    for filename in filenames:
        path = paths[f"skills/{name}/{filename}"]
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
        if path.suffix == ".md":
            text = path.read_text(encoding="utf-8")
            for link in MARKDOWN_LINK.findall(text):
                verify_link(root, skill_root, path, link)
            if filename == "SKILL.md":
                for target in SKILL_RESOURCE.findall(text):
                    verify_link(root, skill_root, path, target)


def validate_package(root, support_root=None):
    root = root.resolve()
    manifest = validate_manifest(root)
    locked = locked_files(root)
    filenames = {name: set(source["files"]) for name, source in locked.items()}
    filenames[WORKFLOW] = WORKFLOW_FILES | {target for target, _ in workflow_copies()}
    names = set(ROOT_FILES)
    for name, files in filenames.items():
        names.update(f"skills/{name}/{filename}" for filename in files)
    if support_root is None:
        names.update(SUPPORT_FILES)
    paths = {name: regular_file(root, name) for name in sorted(names)}
    directories = {
        parent.as_posix() for name in names for parent in PurePosixPath(name).parents
        if parent != PurePosixPath(".")
    }
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        require(not path.is_symlink(), f"Symlink in plugin: {name}")
        allowed = directories if path.is_dir() else names
        require(name in allowed, f"Unexpected path in plugin: {name}")
    if support_root is not None:
        paths.update({name: regular_file(support_root, name) for name in sorted(SUPPORT_FILES)})

    check_resource_copies(paths, support_root)
    for name, files in filenames.items():
        validate_skill(root, name, files, paths)
        for filename, record in locked.get(name, {}).get("files", {}).items():
            path = paths[f"skills/{name}/{filename}"]
            require(sha256(path.read_bytes()).hexdigest() == record["sha256"],
                    f"Upstream lock does not match {path.relative_to(root)}")
    require(paths[f"skills/{WORKFLOW}/LICENSE"].read_bytes() == paths["LICENSE"].read_bytes(),
            "Workflow and root license differ")
    for name, path in paths.items():
        if name != "assets/icon.png":
            require(not SECRET.search(path.read_bytes()), f"Possible credential in {name}")
    return manifest, paths


def inspect_members(archive, expected):
    normalized_names = set()
    for info in archive.infolist():
        name = info.orig_filename
        require(safe_member(name), f"Unsafe ZIP path: {name!r}")
        normalized = unicodedata.normalize("NFC", name).casefold()
        require(normalized not in normalized_names, f"Duplicate ZIP path: {name}")
        normalized_names.add(normalized)
        require(name in expected, f"Unexpected ZIP path: {name}")
        require(info.create_system == 3 and stat.S_ISREG(info.external_attr >> 16),
                f"ZIP member is not a regular file: {name}")
        require(not info.flag_bits & 1 and info.compress_type in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED},
                f"Unsupported ZIP member: {name}")
        require(info.file_size == expected[name].stat().st_size and info.file_size <= 100 * 1024**2,
                f"ZIP member size mismatch: {name}")
    require(len(normalized_names) == len(expected), "Missing ZIP members")
    require(len(normalized_names) <= 5000, "Too many ZIP members")
    require(sum(info.file_size for info in archive.infolist()) <= 512 * 1024**2, "ZIP exceeds expanded limit")


def verify_archive(path, expected):
    maximum = 100_000_000
    require(path.is_file() and path.stat().st_size <= maximum, "Missing ZIP or ZIP exceeds size limit")
    with path.open("rb") as stream:
        data = stream.read(maximum + 1)
    require(len(data) <= maximum, "ZIP exceeds size limit")
    digest = sha256(data).hexdigest()
    with zipfile.ZipFile(BytesIO(data)) as archive, TemporaryDirectory(prefix="jwt-verify-") as temporary:
        inspect_members(archive, expected)
        expanded = Path(temporary)
        for name, original in expected.items():
            data = archive.read(name)
            require(data == original.read_bytes(), f"ZIP is not identical to the source: {name}")
            target = expanded / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        validate_package(expanded)
    return digest


def build_archive(output, expected):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".jwt-build-", dir=output.parent) as temporary:
        candidate = Path(temporary) / output.name
        with zipfile.ZipFile(candidate, "w", compression=zipfile.ZIP_STORED) as archive:
            for name, source in sorted(expected.items()):
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                archive.writestr(info, source.read_bytes())
        digest = verify_archive(candidate, expected)
        candidate.replace(output)
        return digest


def committed_package(paths):
    """Return the exact HEAD only when its blobs match the current release inputs."""
    files = {path.relative_to(ROOT).as_posix(): path for path in paths.values()}
    try:
        def git(*args):
            return subprocess.check_output(["git", "-C", str(ROOT), *args], stderr=subprocess.DEVNULL)

        commit = git("rev-parse", "HEAD").decode("ascii").strip()
        algorithm = git("rev-parse", "--show-object-format").decode("ascii").strip()
        entries = git("ls-tree", "-rz", "--full-tree", commit, "--", *sorted(files))
    except (OSError, subprocess.CalledProcessError):
        return None
    committed = set()
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, raw_name = entry.split(b"\t", 1)
        mode, kind, digest = metadata.decode("ascii").split()
        name = raw_name.decode("utf-8")
        require(name in files, "Git returned an unexpected release input")
        data = files[name].read_bytes()
        header = f"blob {len(data)}\0".encode("ascii")
        if kind != "blob" or mode not in {"100644", "100755"}:
            return None
        if new_hash(algorithm, header + data).hexdigest() != digest:
            return None
        committed.add(name)
    return commit if committed == set(files) else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("validate", help="Validate the manifest, skills, licenses and marketplace")
    commands.add_parser("sync-resources", help="Refresh skill-local copies from their canonical sources")
    build = commands.add_parser("build", help="Build and verify the submission ZIP")
    build.add_argument("--output", type=Path)
    verify = commands.add_parser("verify", help="Validate and compare an expanded ZIP with this checkout")
    verify.add_argument("zip", type=Path)
    submit = commands.add_parser("preflight", help="Check a verified ZIP and its submission evidence")
    submit.add_argument("zip", type=Path)
    submit.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "sync-resources":
            sync_resources()
            print("Refreshed the skill-local copies.")
            return 0
        manifest, expected = validate_package(PLUGIN_ROOT, ROOT)
        validate_marketplace(ROOT, manifest)
        if args.action == "validate":
            print(f"Validated {len(SKILLS)} skills and {len(expected)} package files.")
            return 0
        if args.action == "build":
            path = args.output or ROOT / "dist" / f"{manifest['name']}-{manifest['version']}.zip"
            digest = build_archive(path, expected)
        else:
            path = args.zip
            digest = verify_archive(path, expected)
        print(f"{path}\nSHA-256 {digest}")
        if args.action == "preflight":
            if __package__:
                from .submission import check_preflight, format_report
            else:
                from submission import check_preflight, format_report
            report = check_preflight(manifest, digest, args.evidence, source_commit=committed_package(expected))
            print(format_report(report))
            return 0 if report.ready else 2
        return 0
    except (KeyError, OSError, RuntimeError, SyntaxError, TypeError, ValueError,
            SchemaError, yaml.YAMLError, zipfile.BadZipFile) as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
