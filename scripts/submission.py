"""Inspect offline evidence for the directory submission of a verified ZIP."""

from dataclasses import dataclass
from datetime import date
from ipaddress import ip_address
import json
import os
from pathlib import Path
import re
import stat
from urllib.parse import urlsplit


SUPPORT_URL = "https://github.com/yutokure/japanese-writing-toolkit/issues"
EVALUATION_CASES = Path(__file__).resolve().parents[1] / "tests/eval/cases.json"
ACCEPTANCE_SURFACES = {
    "chatgpt_desktop": ("chatgpt-desktop",),
    "chatgpt_mobile": ("chatgpt-mobile",),
    "codex": ("codex-cli", "codex-desktop"),
}
SKILL_NAMES = {
    "japanese-writing-workflow", "natural-japanese", "nihongo", "yomiyasu",
}
MAX_EVIDENCE_BYTES = 128 * 1024
MAX_CASES_BYTES = 1024 * 1024
SOURCE_SHA = re.compile(r"[0-9a-f]{40}")
ZIP_SHA = re.compile(r"[0-9a-f]{64}")
REFERENCE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:/#-]{6,255}")
CASE_ID = re.compile(r"[a-z][a-z0-9-]{2,63}")


@dataclass(frozen=True)
class Finding:
    label: str
    status: str
    detail: str
    stage: str = "draft"


@dataclass(frozen=True)
class PreflightReport:
    findings: tuple[Finding, ...]

    @property
    def draft_ready(self):
        return all(f.status != "BLOCKED" for f in self.findings if f.stage == "draft")

    @property
    def ready(self):
        return all(f.status != "BLOCKED" for f in self.findings)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key in owner evidence.")
        result[key] = value
    return result


def reject_constant(_constant):
    raise ValueError("Invalid JSON number in owner evidence.")


def open_evidence(path, flags):
    return os.open(path, flags | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0))


def load_versioned_json(path, max_bytes):
    original = path.lstat()
    if not stat.S_ISREG(original.st_mode):
        raise ValueError
    with open(path, "rb", opener=open_evidence) as handle:
        current = os.fstat(handle.fileno())
        if not stat.S_ISREG(current.st_mode) or not os.path.samestat(original, current):
            raise ValueError
        raw = handle.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError
    record = json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant,
    )
    if not isinstance(record, dict) or type(record.get("schema_version")) is not int or record["schema_version"] != 1:
        raise ValueError
    return record


def load_evidence(path):
    if path is None:
        return None, "Supply the owner's evidence file with --evidence."
    try:
        record = load_versioned_json(path, MAX_EVIDENCE_BYTES)
    except (OSError, ValueError, RecursionError):
        return None, "Supply a regular UTF-8 JSON evidence file using schema_version 1, at most 128 KiB."
    return record, None


def evaluation_case_ids():
    try:
        cases = load_versioned_json(EVALUATION_CASES, MAX_CASES_BYTES).get("cases")
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(cases, list) or not cases:
        return None
    ids = set()
    for case in cases:
        slug = case.get("id") if isinstance(case, dict) else None
        if not isinstance(slug, str) or not CASE_ID.fullmatch(slug) or slug in ids:
            return None
        ids.add(slug)
    return ids


def safe_public_https(value):
    if (
        not isinstance(value, str) or not 1 <= len(value) <= 1024
        or any(c.isspace() or not c.isprintable() or c == "\\" for c in value)
    ):
        return False
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").lower().rstrip(".")
        # Access port to reject malformed ports.
        port = parts.port
    except ValueError:
        return False
    if parts.scheme != "https" or not host or parts.username is not None or port == 0:
        return False
    try:
        return ip_address(host).is_global
    except ValueError:
        pass
    try:
        domain = host.encode("idna").decode("ascii")
    except UnicodeError:
        return False
    return (
        "." in domain and all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in domain.split(".")
        )
        and host not in {"example.com", "example.org", "example.net", "localhost.localdomain"}
        and not host.endswith((".example", ".invalid", ".local", ".localhost", ".test",
                               ".example.com", ".example.org", ".example.net"))
    )


def valid_date(value):
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def valid_reference(value):
    if not isinstance(value, str) or not REFERENCE.fullmatch(value):
        return False
    if value.startswith(("http://", "https://")):
        return safe_public_https(value)
    if value.startswith("sha256:"):
        return ZIP_SHA.fullmatch(value.removeprefix("sha256:")) is not None
    return True


def recorded_check(checks, key, label, *, validate=None, stage="draft"):
    proof = checks.get(key)
    if not isinstance(proof, dict):
        return Finding(label, "BLOCKED", f"Missing owner record: {key}.", stage)
    if proof.get("status") != "PASS":
        return Finding(label, "BLOCKED", "Owner record has no PASS result.", stage)
    if not valid_date(proof.get("date")) or not valid_reference(proof.get("reference")):
        return Finding(label, "BLOCKED", "Provide an ISO date and a traceable evidence reference.", stage)
    if validate is not None:
        problem = validate(proof)
        if problem:
            return Finding(label, "BLOCKED", problem, stage)
    return Finding(label, "RECORDED", f"Owner record {proof['reference']} ({proof['date']}).", stage)


def url_check(checks, key, label, url):
    if not safe_public_https(url):
        return Finding(label, "BLOCKED", "Configure a public HTTPS URL in the submitted manifest.")

    def validate(proof):
        if (
            proof.get("url") != url or proof.get("public_https") is not True
            or proof.get("owner_control") is not True
            or type(proof.get("http_status")) is not int or not 200 <= proof["http_status"] <= 299
        ):
            return "Record owner control and a successful signed-out HTTPS check for the exact manifest URL."
        return None

    return recorded_check(checks, key, label, validate=validate)


def acceptance_problem(proof, surfaces, known_case_ids):
    surface = proof.get("surface")
    if surface not in surfaces:
        return f"Record the accepted surface identifier ({', '.join(surfaces)})."
    environment = proof.get("environment")
    if not nonblank_text(environment) or len(environment) > 240:
        return "Describe the tested environment, including product version and execution context."
    if known_case_ids is None:
        return "Cannot validate case IDs without the repository's tests/eval/cases.json."
    cases = proof.get("case_ids")
    if (
        not isinstance(cases, list) or not cases
        or any(not isinstance(case, str) or case not in known_case_ids for case in cases)
        or len(set(cases)) != len(cases)
    ):
        return "Record the unique IDs of accepted test cases from tests/eval/cases.json."
    return None


def independent_review_problem(proof):
    count = proof.get("unresolved_major_findings")
    if type(count) is not int or count != 0:
        return "Record zero unresolved major findings in the independent review of this release."
    return None


def nonblank_text(value):
    return isinstance(value, str) and bool(value.strip())


def publication_limits_problem(proof):
    unverified = proof.get("unverified_surfaces")
    constraints = proof.get("known_constraints")
    if not (
        isinstance(unverified, list)
        and all(
            isinstance(item, dict) and nonblank_text(item.get("surface")) and nonblank_text(item.get("reason"))
            for item in unverified
        )
        and isinstance(constraints, list) and all(nonblank_text(item) for item in constraints)
    ):
        return "List unverified surfaces with reasons and known publication constraints, using empty lists if none."
    return None


def portal_problem(proof):
    if proof.get("package_validation") != "PASS":
        return "Record successful dashboard validation of the uploaded ZIP before checking skill scans."
    skills = proof.get("skill_scans")
    if (
        not isinstance(skills, dict) or set(skills) != SKILL_NAMES
        or any(outcome != "PASS" for outcome in skills.values())
    ):
        return "Record a passing automated scan for each of the four packaged skills."
    return None


def check_preflight(
    manifest: dict, archive_sha256: str, evidence_path: Path | None, *, source_commit: str | None = None,
) -> PreflightReport:
    """Check an already verified package's metadata and matching owner evidence."""
    findings = [Finding("ZIP", "VALIDATED", f"Locally verified package SHA-256 {archive_sha256}.")]
    commit_valid = isinstance(source_commit, str) and SOURCE_SHA.fullmatch(source_commit) is not None
    if commit_valid:
        findings.append(Finding("Release source", "VALIDATED", f"Package bytes match Git commit {source_commit}."))
    else:
        findings.append(Finding("Release source", "BLOCKED", "Package bytes must match a committed release source."))

    evidence, problem = load_evidence(evidence_path)
    checks = {}
    if evidence is not None:
        if not (
            commit_valid and ZIP_SHA.fullmatch(archive_sha256)
            and evidence.get("source_commit") == source_commit
            and evidence.get("archive_sha256") == archive_sha256
            and evidence.get("version") == manifest["version"]
            and isinstance(evidence.get("checks"), dict)
        ):
            problem = "Evidence must match the ZIP SHA-256, source commit and version, and contain a checks object."
        else:
            checks = evidence["checks"]
    if problem:
        findings.append(Finding("Owner evidence", "BLOCKED", problem))
    else:
        findings.append(Finding("Owner evidence", "VALIDATED", "Evidence identifiers match this ZIP and source commit."))

    interface = manifest["extensions"]["com.openai"]["interface"]
    findings.append(url_check(checks, "privacy", "Published privacy policy", interface.get("privacyPolicyURL")))
    support_url = interface.get("supportURL")
    if support_url == SUPPORT_URL:
        findings.append(url_check(checks, "support", "Public GitHub Issues support", support_url))
    else:
        findings.append(Finding("Public GitHub Issues support", "BLOCKED", "Use the project's public GitHub Issues URL."))

    findings.append(recorded_check(
        checks, "official_requirements", "Current official requirements",
        validate=lambda proof: (
            None if type(proof.get("terms_required")) is bool
            else "Record whether the portal requires a Terms of Service URL for this submission."
        ),
    ))
    terms_url = interface.get("termsOfServiceURL")
    requirements = checks.get("official_requirements")
    terms_required = isinstance(requirements, dict) and requirements.get("terms_required") is True
    if terms_url or terms_required:
        findings.append(url_check(checks, "terms", "Terms of Service", terms_url))
    else:
        findings.append(Finding(
            "Terms of Service", "CONDITIONAL", "Skills-only packages can omit it when the portal does not require it.",
        ))

    findings.append(recorded_check(
        checks, "developer_identity", "Verified developer identity",
        validate=lambda proof: (
            None if proof.get("developer_name") == interface["developerName"]
            and proof.get("role") in ("owner", "Apps Management Write")
            else "Record the verified dashboard developer name and an authorized submission role."
        ),
    ))
    known_case_ids = evaluation_case_ids()
    for key, label in (
        ("chatgpt_desktop", "ChatGPT desktop acceptance"),
        ("chatgpt_mobile", "ChatGPT mobile acceptance"),
        ("codex", "Codex acceptance"),
    ):
        surfaces = ACCEPTANCE_SURFACES[key]
        findings.append(recorded_check(
            checks, key, label,
            validate=lambda proof: acceptance_problem(proof, surfaces, known_case_ids),
            stage="review",
        ))
    findings.append(recorded_check(
        checks, "independent_review", "Independent review",
        validate=independent_review_problem,
    ))
    findings.append(recorded_check(
        checks, "publication_limits", "Publication limits and unverified surfaces",
        validate=publication_limits_problem,
    ))
    findings.append(recorded_check(
        checks, "portal_scans", "OpenAI portal package and skill scans", validate=portal_problem, stage="review",
    ))
    findings.append(recorded_check(
        checks, "policy_attestations", "Policy attestations reviewed by owner", stage="review",
    ))
    return PreflightReport(tuple(findings))


def format_report(report: PreflightReport) -> str:
    lines = [f"[{f.status}] {f.label}: {f.detail}" for f in report.findings]
    draft = "OWNER EVIDENCE RECORDED" if report.draft_ready else "BLOCKED"
    review = "OWNER EVIDENCE RECORDED" if report.ready else "BLOCKED"
    lines.extend((
        f"Draft upload prerequisites: {draft}",
        f"Submit-for-review prerequisites: {review}",
        "Owner records are checked for completeness and ZIP binding only. "
        "This command does not verify remote evidence or decide OpenAI approval.",
    ))
    return "\n".join(lines)
