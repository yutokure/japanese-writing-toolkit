from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import submission


SOURCE_SHA = "a" * 40
ZIP_SHA = "b" * 64
PRIVACY_URL = "https://github.com/yutokure/japanese-writing-toolkit/blob/main/PRIVACY.md"
TERMS_URL = "https://github.com/yutokure/japanese-writing-toolkit/blob/main/TERMS.md"


def record(reference, **details):
    return {"status": "PASS", "date": "2026-11-28", "reference": reference, **details}


def public_record(reference, url):
    return record(reference, url=url, http_status=200, public_https=True, owner_control=True)


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "owner-evidence.json"
        self.interface = {
            "privacyPolicyURL": PRIVACY_URL, "supportURL": submission.SUPPORT_URL, "developerName": "Yuto Lab",
        }
        self.manifest = {"version": "1.0.0", "extensions": {"com.openai": {"interface": self.interface}}}
        self.evidence = {
            "schema_version": 1,
            "version": "1.0.0",
            "source_commit": SOURCE_SHA,
            "archive_sha256": ZIP_SHA,
            "checks": {
                "privacy": public_record("owner:privacy-check-1", PRIVACY_URL),
                "support": public_record("owner:support-check-1", submission.SUPPORT_URL),
                "official_requirements": record("owner:official-check-1", terms_required=False),
                "developer_identity": record("owner:identity-1", developer_name="Yuto Lab", role="owner"),
                "chatgpt_desktop": record(
                    "owner:desktop-run-1", surface="chatgpt-desktop",
                    environment="Desktop app, macOS, test workspace", case_ids=["business-mail"],
                ),
                "chatgpt_mobile": record(
                    "owner:mobile-run-1", surface="chatgpt-mobile",
                    environment="Mobile app, iOS, test workspace", case_ids=["casual-answer"],
                ),
                "codex": record(
                    "owner:codex-run-1", surface="codex-cli",
                    environment="CLI v0.172.0, Linux, active test catalog", case_ids=["json-placeholders"],
                ),
                "independent_review": record(
                    "sha256:" + "d" * 64, unresolved_major_findings=0,
                ),
                "publication_limits": record(
                    "owner:publication-limits-1",
                    unverified_surfaces=[{"surface": "Codex Cloud", "reason": "Test workspace unavailable"}],
                    known_constraints=["An installed dictionary is needed for optional morphology checks."],
                ),
                "portal_scans": record(
                    "portal:scan-1", package_validation="PASS",
                    skill_scans={skill: "PASS" for skill in submission.SKILL_NAMES},
                ),
                "policy_attestations": record("owner:attestation-review-1"),
            },
        }

    def use_evidence(self, *, commit=SOURCE_SHA):
        self.path.write_text(json.dumps(self.evidence), encoding="utf-8")
        return submission.check_preflight(self.manifest, ZIP_SHA, self.path, source_commit=commit)

    def test_complete_evidence_is_reported_as_recorded_not_verified(self):
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertTrue(report.ready)
        result = submission.format_report(report)
        self.assertIn("[VALIDATED] ZIP:", result)
        self.assertIn("[RECORDED] ChatGPT mobile acceptance:", result)
        self.assertIn("[RECORDED] Independent review:", result)
        self.assertIn("[RECORDED] Publication limits and unverified surfaces:", result)
        self.assertIn("Submit-for-review prerequisites: OWNER EVIDENCE RECORDED", result)
        self.assertIn("does not verify remote evidence", result)

    def test_missing_privacy_and_owner_evidence_block_without_affecting_zip(self):
        del self.interface["privacyPolicyURL"]
        report = submission.check_preflight(self.manifest, ZIP_SHA, None, source_commit=SOURCE_SHA)
        self.assertFalse(report.ready)
        self.assertFalse(report.draft_ready)
        result = submission.format_report(report)
        self.assertIn("[VALIDATED] ZIP:", result)
        self.assertIn("[BLOCKED] Owner evidence:", result)
        self.assertIn("[BLOCKED] Published privacy policy:", result)

    def test_product_acceptance_and_portal_results_are_required_only_for_filing(self):
        for key in ("portal_scans", "policy_attestations", "chatgpt_desktop", "chatgpt_mobile", "codex"):
            del self.evidence["checks"][key]
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertFalse(report.ready)
        self.assertIn("Submit-for-review prerequisites: BLOCKED", submission.format_report(report))

    def test_version_zip_and_commit_must_all_match(self):
        original = deepcopy(self.evidence)
        for field, value in (
            ("version", "1.0.1"), ("source_commit", "c" * 40), ("archive_sha256", "c" * 64),
        ):
            with self.subTest(field=field):
                self.evidence = deepcopy(original)
                self.evidence[field] = value
                report = self.use_evidence()
                self.assertFalse(report.draft_ready)
                self.assertIn("[BLOCKED] Owner evidence:", submission.format_report(report))
        self.evidence = original
        self.assertIn("[BLOCKED] Release source:", submission.format_report(self.use_evidence(commit=None)))

    def test_privacy_needs_exact_owned_public_url_and_successful_check(self):
        original = deepcopy(self.evidence["checks"]["privacy"])
        for key, invalid in (
            ("url", TERMS_URL), ("owner_control", False), ("public_https", False), ("http_status", 403),
        ):
            with self.subTest(key=key):
                self.evidence["checks"]["privacy"] = {**original, key: invalid}
                self.assertFalse(self.use_evidence().draft_ready)
        for invalid_url in (
            "https://example.com/privacy", "https://127.0.0.1/privacy",
            "https://account@example.org/policy", "http://github.com/privacy",
        ):
            with self.subTest(url=invalid_url):
                self.interface["privacyPolicyURL"] = invalid_url
                self.evidence["checks"]["privacy"] = public_record("owner:privacy-test-1", invalid_url)
                self.assertFalse(self.use_evidence().draft_ready)

    def test_terms_are_conditional_and_require_evidence_when_in_manifest(self):
        self.assertTrue(self.use_evidence().ready)
        self.evidence["checks"]["official_requirements"]["terms_required"] = True
        self.assertFalse(self.use_evidence().draft_ready)
        self.interface["termsOfServiceURL"] = TERMS_URL
        self.assertFalse(self.use_evidence().draft_ready)
        self.evidence["checks"]["terms"] = public_record("owner:terms-check-1", TERMS_URL)
        self.assertTrue(self.use_evidence().ready)
        self.evidence["checks"]["official_requirements"]["terms_required"] = False
        self.assertTrue(self.use_evidence().ready)
        del self.evidence["checks"]["terms"]
        self.assertFalse(self.use_evidence().draft_ready)

    def test_unobserved_cases_or_malformed_portal_outcomes_block_the_relevant_stage(self):
        self.evidence["checks"]["portal_scans"]["skill_scans"]["nihongo"] = []
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertFalse(report.ready)
        self.evidence["checks"]["chatgpt_mobile"]["case_ids"] = []
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertIn("[BLOCKED] ChatGPT mobile acceptance:", submission.format_report(report))

    def test_product_acceptance_rejects_wrong_surface_unknown_case_or_missing_context(self):
        checks = self.evidence["checks"]
        mobile = deepcopy(checks["chatgpt_mobile"])
        for field, invalid in (
            ("surface", "codex-cli"), ("environment", " "), ("case_ids", ["invented-case-id"]),
            ("case_ids", ["casual-answer", "casual-answer"]),
        ):
            with self.subTest(field=field, value=invalid):
                checks["chatgpt_mobile"] = {**mobile, field: invalid}
                report = self.use_evidence()
                self.assertTrue(report.draft_ready)
                self.assertFalse(report.ready)
                self.assertIn("[BLOCKED] ChatGPT mobile acceptance:", submission.format_report(report))
        checks["chatgpt_mobile"] = mobile
        checks["codex"]["surface"] = "codex-desktop"
        self.assertTrue(self.use_evidence().ready)

    def test_product_acceptance_is_blocked_without_the_evaluation_dataset(self):
        with patch.object(submission, "EVALUATION_CASES", self.path.with_name("missing.json")):
            report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertFalse(report.ready)
        self.assertIn("Cannot validate case IDs", submission.format_report(report))

    def test_independent_review_requires_a_result_reference_and_zero_major_findings(self):
        checks = self.evidence["checks"]
        review = checks.pop("independent_review")
        self.assertIn("[BLOCKED] Independent review:", submission.format_report(self.use_evidence()))
        for field, invalid in (
            ("unresolved_major_findings", 1), ("unresolved_major_findings", False),
            ("unresolved_major_findings", None), ("reference", ""),
        ):
            with self.subTest(field=field, value=invalid):
                checks["independent_review"] = {**review, field: invalid}
                self.assertFalse(self.use_evidence().draft_ready)
        checks["independent_review"] = review
        self.assertTrue(self.use_evidence().draft_ready)

    def test_noted_publication_limits_allow_optional_unverified_surfaces(self):
        checks = self.evidence["checks"]
        self.assertTrue(self.use_evidence().ready)
        limits = checks.pop("publication_limits")
        self.assertIn("[BLOCKED] Publication limits", submission.format_report(self.use_evidence()))
        checks["publication_limits"] = {**limits, "unverified_surfaces": [{"surface": "Codex Cloud"}]}
        self.assertFalse(self.use_evidence().draft_ready)
        checks["publication_limits"] = {**limits, "known_constraints": ["  "]}
        self.assertFalse(self.use_evidence().draft_ready)
        checks["publication_limits"] = {**limits, "unverified_surfaces": [], "known_constraints": []}
        self.assertTrue(self.use_evidence().draft_ready)
        checks["publication_limits"]["unverified_surfaces"] = [
            {"surface": "ChatGPT mobile", "reason": "Test device unavailable"},
        ]
        del checks["chatgpt_mobile"]
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertFalse(report.ready)

    def test_duplicates_unreadable_and_oversize_evidence_block(self):
        report = submission.check_preflight(self.manifest, ZIP_SHA, self.path, source_commit=SOURCE_SHA)
        self.assertFalse(report.ready)
        for payload in (b'{"schema_version":1,"schema_version":1}', b" " * (128 * 1024 + 1)):
            with self.subTest(length=len(payload)):
                self.path.write_bytes(payload)
                report = submission.check_preflight(self.manifest, ZIP_SHA, self.path, source_commit=SOURCE_SHA)
                self.assertFalse(report.ready)
                self.assertIn("[BLOCKED] Owner evidence:", submission.format_report(report))


if __name__ == "__main__":
    unittest.main()
