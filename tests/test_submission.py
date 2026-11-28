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


def product_record(key):
    surface = key.replace("_", "-")
    return record(
        f"owner:{surface}-run-1",
        surface=surface,
        distribution_route="workspace",
        environment="Test build, test workspace",
        installation={"status": "PASS", "reference": f"owner:{surface}-install"},
        discovery={"status": "PASS", "reference": f"owner:{surface}-discovery",
                   "skills": sorted(submission.SKILL_NAMES)},
        machine_check={
            "availability": "UNAVAILABLE", "status": "BLOCKED", "reference": f"owner:{surface}-tool-capability",
            "reason": "Execution tools are disabled in this test workspace.",
        },
        case_results={
            case: {
                "status": "PASS", "reference": f"owner:{surface}-{case}", "major_failure": False,
                "rubric": {axis: 2 for axis in submission.RUBRIC_AXES},
            }
            for case in submission.PRODUCT_CASES[key]
        },
    )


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
                **{key: product_record(key) for key in submission.PRIMARY_PRODUCTS | submission.HIGH_PRIORITY_PRODUCTS},
                "independent_review": record(
                    "sha256:" + "d" * 64, unresolved_major_findings=0,
                ),
                "publication_limits": record(
                    "owner:publication-limits-1",
                    unverified_surfaces=[{"surface": "codex-desktop", "reason": "Test device unavailable"}],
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
        self.assertTrue(report.post_upload_ready)
        self.assertTrue(report.ready)
        self.assertFalse(report.publish_ready)
        self.assertTrue(report.product_ready)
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

    def test_portal_stages_are_independent_of_gate_c(self):
        checks = self.evidence["checks"]
        scans = checks.pop("portal_scans")
        attestations = checks.pop("policy_attestations")
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertFalse(report.post_upload_ready)
        self.assertFalse(report.ready)
        self.assertTrue(report.product_ready)
        checks["portal_scans"] = scans
        report = self.use_evidence()
        self.assertTrue(report.post_upload_ready)
        self.assertFalse(report.ready)
        checks["policy_attestations"] = attestations
        report = self.use_evidence()
        self.assertTrue(report.ready)
        self.assertFalse(report.publish_ready)
        checks["portal_approval"] = record("portal:approved-1", decision="APPROVED")
        self.assertTrue(self.use_evidence().publish_ready)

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
        self.assertTrue(report.product_ready)
        self.evidence["checks"]["chatgpt_mobile"]["case_results"] = {}
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertFalse(report.product_ready)
        self.assertIn("[BLOCKED] ChatGPT mobile acceptance:", submission.format_report(report))

    def test_product_acceptance_rejects_wrong_surface_unknown_case_or_missing_context(self):
        checks = self.evidence["checks"]
        mobile = deepcopy(checks["chatgpt_mobile"])
        for field, invalid in (
            ("surface", "codex-cli"), ("environment", " "), ("case_results", {"invented-case-id": {}}),
            ("distribution_route", "local-marketplace"),
        ):
            with self.subTest(field=field, value=invalid):
                checks["chatgpt_mobile"] = {**mobile, field: invalid}
                report = self.use_evidence()
                self.assertTrue(report.draft_ready)
                self.assertTrue(report.ready)
                self.assertFalse(report.product_ready)
                self.assertIn("[BLOCKED] ChatGPT mobile acceptance:", submission.format_report(report))
        checks["chatgpt_mobile"] = mobile
        self.assertTrue(self.use_evidence().product_ready)

    def test_product_acceptance_is_blocked_without_the_evaluation_dataset(self):
        with patch.object(submission, "EVALUATION_CASES", self.path.with_name("missing.json")):
            report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertTrue(report.ready)
        self.assertFalse(report.product_ready)
        self.assertIn("Cannot verify required case coverage", submission.format_report(report))

    def test_each_required_case_needs_its_observed_result_rubric_and_reference(self):
        results = self.evidence["checks"]["chatgpt_web"]["case_results"]
        original = deepcopy(results)
        self.evidence["checks"]["chatgpt_web"]["case_results"] = {
            "lite-substantive-answer": original["lite-substantive-answer"],
        }
        report = self.use_evidence()
        self.assertTrue(report.ready)
        self.assertFalse(report.product_ready)
        self.assertIn("Missing required case results: direct-workflow", submission.format_report(report))

        for field, value in (
            ("status", "CHANGES REQUESTED"), ("reference", ""), ("major_failure", True), ("rubric", {}),
            ("rubric", {**original["direct-workflow"]["rubric"], "skill_selection": "N/A"}),
        ):
            with self.subTest(field=field, value=value):
                results = deepcopy(original)
                results["direct-workflow"][field] = value
                self.evidence["checks"]["chatgpt_web"]["case_results"] = results
                report = self.use_evidence()
                self.assertFalse(report.product_ready)
                self.assertIn("Failed or incomplete case records: direct-workflow", submission.format_report(report))

    def test_product_observation_and_conditional_machine_checks_are_required(self):
        cloud = self.evidence["checks"]["codex_cloud"]
        cloud["machine_check"]["status"] = "FAIL"
        self.assertFalse(self.use_evidence().product_ready)
        cloud["machine_check"]["status"] = "BLOCKED"
        self.assertTrue(self.use_evidence().product_ready)
        cloud["machine_check"] = {"availability": "AVAILABLE", "reference": "owner:machine-run", "tool": "meaning"}
        self.assertFalse(self.use_evidence().product_ready)
        cloud["machine_check"]["status"] = "PASS"
        self.assertTrue(self.use_evidence().product_ready)
        skills = cloud["discovery"]["skills"]
        cloud["discovery"]["skills"] = skills[:-1]
        self.assertFalse(self.use_evidence().product_ready)
        cloud["discovery"]["skills"] = skills
        del cloud["installation"]
        self.assertFalse(self.use_evidence().product_ready)

    def test_case_rubric_allows_not_applicable_only_for_nonessential_axes(self):
        results = self.evidence["checks"]["chatgpt_web"]["case_results"]
        for case_id, axis in (
            ("lite-substantive-answer", "naturalness"), ("missed-blog-intent", "usefulness"),
            ("standard-overlap-email", "meaning"), ("deep-manual-flow", "accuracy"),
            ("localize-json-valid-nested", "meaning"), ("slop-redundancy", "accuracy"),
            ("fallback-inspection-unavailable", "accuracy"), ("no-trigger-debug", "skill_selection"),
        ):
            with self.subTest(case=case_id, axis=axis):
                results[case_id]["rubric"][axis] = "N/A"
                self.assertFalse(self.use_evidence().product_ready)
                results[case_id]["rubric"][axis] = 2
        results["localize-json-valid-nested"]["rubric"]["voice"] = "N/A"
        results["no-trigger-debug"]["rubric"] = {
            axis: 2 if axis in {"skill_selection", "instruction_compliance"} else "N/A"
            for axis in submission.RUBRIC_AXES
        }
        self.assertTrue(self.use_evidence().product_ready)

    def test_post_publication_and_auxiliary_proof_cannot_clear_major_product_blocks(self):
        checks = self.evidence["checks"]
        checks["codex_cli"] = product_record("codex_cli")
        checks["chatgpt_desktop"] = product_record("chatgpt_desktop")
        checks["codex_cloud"] = record(
            "owner:cloud-route", surface="codex-cloud", distribution_route="post-publication-only",
            status="BLOCKED", reason="No approved test catalog is available.",
        )
        del checks["chatgpt_web"]
        report = self.use_evidence()
        self.assertTrue(report.ready)
        self.assertFalse(report.product_ready)
        result = submission.format_report(report)
        self.assertIn("[RECORDED] Codex CLI acceptance:", result)
        self.assertIn("[RECORDED] ChatGPT desktop acceptance:", result)
        self.assertIn("[BLOCKED] ChatGPT Web Chat acceptance:", result)
        self.assertIn("[BLOCKED] Codex Cloud acceptance: Primary. Post-publication only", result)
        checks["codex_cloud"]["reason"] = ""
        self.assertNotIn("Post-publication only", submission.format_report(self.use_evidence()))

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
                report = self.use_evidence()
                self.assertTrue(report.draft_ready)
                self.assertIn("[BLOCKED] Independent review:", submission.format_report(report))
        checks["independent_review"] = review
        self.assertTrue(self.use_evidence().draft_ready)

    def test_noted_publication_limits_allow_optional_unverified_surfaces(self):
        checks = self.evidence["checks"]
        self.assertTrue(self.use_evidence().ready)
        limits = checks.pop("publication_limits")
        self.assertIn("[BLOCKED] Publication limits", submission.format_report(self.use_evidence()))
        checks["publication_limits"] = {**limits, "unverified_surfaces": [{"surface": "Codex Cloud"}]}
        self.assertFalse(self.use_evidence().product_ready)
        checks["publication_limits"] = {**limits, "known_constraints": ["  "]}
        self.assertFalse(self.use_evidence().product_ready)
        checks["publication_limits"] = {
            **limits, "unverified_surfaces": [{"surface": "Codex Cloud", "reason": "No workspace"}],
        }
        self.assertIn("Reconcile surfaces marked unverified", submission.format_report(self.use_evidence()))
        checks["publication_limits"] = {**limits, "unverified_surfaces": [], "known_constraints": []}
        self.assertTrue(self.use_evidence().product_ready)
        checks["publication_limits"]["unverified_surfaces"] = [
            {"surface": "ChatGPT mobile", "reason": "Test device unavailable"},
        ]
        del checks["chatgpt_mobile"]
        report = self.use_evidence()
        self.assertTrue(report.draft_ready)
        self.assertTrue(report.ready)
        self.assertFalse(report.product_ready)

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
