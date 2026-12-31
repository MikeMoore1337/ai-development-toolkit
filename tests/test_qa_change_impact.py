"""QA test-selection contract: synthetic risk oracles, not executed project tests."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import qa_change_impact as qa


class ChangeImpactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(
            (ROOT / "fixtures/qa_change_impact_cases.json").read_text(encoding="utf-8")
        )["cases"]

    def test_critical_check_oracles_never_omitted(self):
        for case in self.fixture:
            with self.subTest(case=case["id"]):
                result = qa.plan(case["changed_paths"])
                actual = {c["id"] for c in result["recommendations"]}
                self.assertTrue(set(case["required_checks"]) <= actual,
                                (case["id"], actual))
                self.assertEqual("INSUFFICIENT_EVIDENCE", result["gate"])
                self.assertEqual(0, result["executed_tests"])
                for item in result["recommendations"]:
                    self.assertEqual("NOT_RUN", item["status"])
                    self.assertEqual("PATH_HEURISTIC_ONLY", item["evidence"])
                    self.assertIsNone(item["execution_receipt"])
                    self.assertIsNone(item["test_command"])

    def test_every_check_has_safe_catalog_backed_scenario(self):
        manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(set(qa.CHECKS), set(qa.CHECK_GUIDANCE))
        for check_id, (profile, skill, scenario) in qa.CHECK_GUIDANCE.items():
            with self.subTest(check=check_id):
                self.assertIn(profile, manifest["profiles"])
                self.assertIn(skill, manifest["profiles"][profile])
                self.assertGreater(len(scenario), 22)

        for paths in (
            ["backend/auth/session.py", "frontend/components/LoginForm.tsx"],
            ["backend/api/routes.py", "db/migrations/002.sql"],
            ["src/queue/worker.py", "src/security/pii.py"],
            [".github/workflows/release.yml", "misc/unknown.extension"],
            ["docs/README.md"],
        ):
            for item in qa.plan(paths)["recommendations"]:
                with self.subTest(paths=paths, check=item["id"]):
                    hint = item["guidance"]
                    self.assertIn(hint["profile_hint"], manifest["profiles"])
                    self.assertIn(hint["skill_hint"],
                                  manifest["profiles"][hint["profile_hint"]])
                    self.assertEqual("STATIC_MANIFEST_CATALOG_HINT", hint["source"])
                    self.assertEqual("NOT_VERIFIED", hint["client_skill_activation"])
                    self.assertEqual("NOT_RUN", hint["test_execution"])
                    self.assertEqual("NOT_RUN", item["status"])
                    self.assertIsNone(item["test_command"])
                    self.assertIsNone(item["execution_receipt"])

    def test_content_enrichment_adds_hints_without_execution_claim(self):
        path = "src/misc/feature.py"
        report = qa.plan([path])
        inspected = {
            "files": {path: {"signals": ["AUTH", "API"],
                             "binary_or_unparsed": False}},
            "requires_manual_review": False,
        }
        enriched = qa.add_content_evidence(report, inspected)
        by_id = {item["id"]: item for item in enriched["recommendations"]}
        for check_id in ("auth-boundary", "api-contract", "privacy-boundary"):
            self.assertEqual("CONTENT_TOKEN_HINT_ONLY", by_id[check_id]["evidence"])
            self.assertEqual("NOT_RUN", by_id[check_id]["guidance"]["test_execution"])
            self.assertIsNone(by_id[check_id]["test_command"])
        self.assertEqual("INSUFFICIENT_EVIDENCE", enriched["gate"])
        self.assertEqual(0, enriched["executed_tests"])

    def test_path_inventory_deduplicated_deterministically(self):
        a = qa.plan(["backend/db/schema.sql", "frontend/components/SetForm.tsx",
                     "backend/db/schema.sql"])
        b = qa.plan(["frontend/components/SetForm.tsx", "backend/db/schema.sql"])
        self.assertEqual(a, b)
        self.assertEqual(2, len(a["changed_paths"]))
        self.assertIn("cross-layer", {r["id"] for r in a["recommendations"]})

    def test_public_pr_328_path_only_pilot_has_explicit_evidence_limit(self):
        # Actual public PR #328 path inventory, inspected separately on GitHub:
        # https://github.com/MikeMoore1337/ai-development-toolkit/pull/328/files
        # The exact base/head SHAs are identifiers, not local Git-diff evidence.
        paths = ["SHA256SUMS.txt", "scripts/skill_routing_eval.py",
                 "tests/test_skill_routing_eval.py"]
        report = qa.plan(
            paths,
            repository="MikeMoore1337/ai-development-toolkit",
            base="4ce69a4f27331bf57a8a5644ae22f24c096ba5a8",
            head="0cef0c90563f5b58ff376eef90f203d63c7d5249",
            source="SUPPLIED_PATH_LIST",
        )
        checks = {row["id"]: row for row in report["recommendations"]}
        self.assertEqual(sorted(paths), report["changed_paths"])
        self.assertTrue({"change-review", "targeted-unit", "test-review",
                         "unmapped-impact"} <= set(checks))
        self.assertIn("scripts/skill_routing_eval.py", report["unmapped_paths"])
        self.assertIn("SHA256SUMS.txt", report["unmapped_paths"])
        self.assertEqual("SUPPLIED_PATH_LIST", report["source_verification"])
        self.assertEqual("INSUFFICIENT_EVIDENCE", report["gate"])
        self.assertEqual(0, report["executed_tests"])
        self.assertTrue(all(item["status"] == "NOT_RUN"
                            and item["execution_receipt"] is None
                            for item in checks.values()))
        # The nested-negation regression was reviewed from the real PR diff;
        # the path-only classifier does not claim to understand it.
        self.assertEqual("NOT_TESTED", report["client_effectiveness"])

    def test_docs_only_requires_review_without_runtime_test_claims(self):
        p = qa.plan([".agents/README.md", "ai/README.md"])
        checks = {x["id"] for x in p["recommendations"]}
        self.assertEqual({"change-review", "documentation-review"}, checks)
        self.assertEqual([], p["unmapped_paths"])
        self.assertEqual([], p["surfaces"] if isinstance(p["surfaces"], list) else list(p["surfaces"]))
        self.assertEqual([], p["required_critical_check_ids"])
        self.assertEqual("INSUFFICIENT_EVIDENCE", p["gate"])

    def test_unknown_source_still_requires_human_inspection(self):
        p = qa.plan(["misc/custom_extension.xyz"])
        self.assertIn("unmapped-impact", {x["id"] for x in p["recommendations"]})
        self.assertEqual(["misc/custom_extension.xyz"], p["unmapped_paths"])

    def test_docs_mixed_with_source_never_create_false_runtime_paths(self):
        p = qa.plan(["docs/API.md", "backend/api/routes.py"])
        rec = {r["id"]: r for r in p["recommendations"]}
        self.assertEqual(["docs/API.md"], rec["documentation-review"]["changed_paths"])
        self.assertEqual(["backend/api/routes.py"], rec["targeted-unit"]["changed_paths"])
        self.assertEqual(["backend/api/routes.py"], rec["api-contract"]["changed_paths"])
        self.assertNotIn("docs/API.md", p["unmapped_paths"])

    def test_changed_tests_are_reviewed_without_unknown_file_alarm(self):
        p = qa.plan(["backend/tests/test_workout_noop_patch.py"])
        rec = {r["id"]: r for r in p["recommendations"]}
        self.assertIn("test-review", rec)
        self.assertIn("targeted-unit", rec)
        self.assertNotIn("unmapped-impact", rec)
        self.assertEqual([], p["unmapped_paths"])
        self.assertTrue(all(r["status"] == "NOT_RUN" for r in rec.values()))

    def test_agent_service_and_legacy_web_are_path_hints_only(self):
        p = qa.plan(["control_center/server.py", "control_center/web/app.js",
                     ".github/workflows/control-center-ui.yml"])
        rec = {r["id"]: r for r in p["recommendations"]}
        self.assertIn("api-contract", rec)
        self.assertIn("api-negative", rec)
        self.assertIn("ui-state", rec)
        self.assertIn("cross-layer", rec)
        self.assertIn("deployment-safety", p["required_critical_check_ids"])
        self.assertTrue(all(r["evidence"] == "PATH_HEURISTIC_ONLY" for r in rec.values()))
        self.assertEqual("INSUFFICIENT_EVIDENCE", p["gate"])

    def test_high_risk_never_dropped_from_critical_set(self):
        p = qa.plan(["backend/auth/permissions.py",
                     "db/migrations/2025_account.sql",
                     ".github/workflows/deploy.yml"])
        self.assertEqual(
            {"auth-boundary", "privacy-boundary", "db-migration",
             "db-rollback", "deployment-safety"},
            set(p["required_critical_check_ids"]),
        )
        self.assertFalse(any(r["status"] == "PASS" for r in p["recommendations"]))

    def test_untrusted_paths_rejected_instead_of_normalized_away(self):
        bad = [
            ["../passwd"], ["/tmp/secret"], ["C:\\Windows\\secret"],
            ["frontend//component.py"], [".hidden/../file"], [""],
            ["--output"], ["https://evil.test/p.py"],
            ["repo/\x00secret"], ["space\nname"], ["a" * 301],
        ]
        for paths in bad:
            with self.subTest(paths=paths):
                with self.assertRaises(qa.ImpactInputError):
                    qa.plan(paths)
        with self.assertRaises(qa.ImpactInputError):
            qa.plan([])
        with self.assertRaises(qa.ImpactInputError):
            qa.plan(["file" + str(i) for i in range(201)])

    def test_revision_labels_are_not_automatically_git_evidence(self):
        shas = ("a" * 40, "b" * 40)
        report = qa.plan(["backend/api/routes.py"], base=shas[0], head=shas[1])
        self.assertEqual("SUPPLIED_PATH_LIST", report["source_verification"])
        with self.assertRaisesRegex(qa.ImpactInputError, "requires exact SHA"):
            qa.plan(["backend/api/routes.py"], source="LOCAL_GIT_DIFF")

    def test_local_git_diff_uses_only_exact_sha_and_checked_result(self):
        with tempfile.TemporaryDirectory() as dirname:
            root = Path(dirname)
            (root / ".git").mkdir()
            payload = b"backend/api/auth/session.py\x00frontend/views/workout.py\x00"
            with patch.object(qa.subprocess, "run", return_value=subprocess.CompletedProcess(
                args=[], returncode=0, stdout=payload, stderr=b""
            )) as call:
                result = qa.changed_paths_by_git(root, "a" * 40, "b" * 40)
            self.assertEqual(2, len(result))
            argv = call.call_args.args[0]
            self.assertIn("--no-ext-diff", argv)
            self.assertEqual(["a" * 40, "b" * 40, "--"], argv[-3:])
            with self.assertRaises(qa.ImpactInputError):
                qa.changed_paths_by_git(root, "HEAD~1", "b" * 40)
            with patch.object(qa.subprocess, "run", return_value=subprocess.CompletedProcess(
                args=[], returncode=128, stdout=b"", stderr=b"error"
            )):
                with self.assertRaisesRegex(qa.ImpactInputError, "Cannot verify"):
                    qa.changed_paths_by_git(root, "a" * 40, "b" * 40)

    def test_cli_never_overwrites_existing_report(self):
        with tempfile.TemporaryDirectory() as dirname:
            path = Path(dirname) / "impact.json"
            args = ["--paths", "backend/api/routes.py", "--output", str(path)]
            self.assertEqual(0, qa.main(args))
            original = path.read_bytes()
            self.assertEqual(2, qa.main(args))
            self.assertEqual(original, path.read_bytes())
            report = json.loads(original)
            self.assertEqual("SUPPLIED_PATH_LIST", report["source_verification"])
            self.assertEqual("NOT_TESTED", report["client_effectiveness"])

    def test_scope_conflicts_fail_closed(self):
        with tempfile.TemporaryDirectory() as dirname:
            with patch.object(sys, "argv", ["qa_change_impact.py", "--paths",
                                            "backend/api/routes.py", "--git-head", "a" * 40]):
                self.assertEqual(2, qa.main(sys.argv[1:]))
        with self.assertRaises(qa.ImpactInputError):
            qa.plan(["x"], source="INFERRED_AGENT_OUTPUT")

    def test_source_diff_is_heuristic_not_a_call_graph(self):
        result = qa.plan(["frontend/views/login.py", "backend/db/migrations/100.sql"])
        self.assertIn("cross-layer", {x["id"] for x in result["recommendations"]})
        self.assertTrue(any("not inspected" in x.lower() for x in result["limitations"]))
        self.assertTrue(all(x["changed_paths"] for x in result["recommendations"]))


    def test_declared_mapping_keeps_every_test_not_run(self):
        mapping = qa.load_test_map(ROOT / "fixtures/qa_change_impact_test_map.json")
        result = qa.plan(["frontend/views/workout.tsx", "backend/api/schema.py"],
                         test_map=mapping)
        chosen = result["declared_test_candidates"]
        self.assertTrue(chosen)
        self.assertEqual("OWNER_DECLARED_NOT_VERIFIED", result["test_mapping_source"])
        self.assertIn("targeted-unit", result["unmapped_check_ids"])
        self.assertTrue(all(item["status"] == "NOT_RUN" for item in chosen))
        self.assertTrue(all(item["source"] == "OWNER_DECLARED_NOT_VERIFIED" for item in chosen))
        self.assertTrue(all(item["execution_receipt"] is None for item in chosen))
        self.assertIn("tests/e2e/workout.spec.ts::restore_after_unlock",
                      {item["test_id"] for item in chosen})
        self.assertEqual("INSUFFICIENT_EVIDENCE", result["gate"])
        self.assertEqual(0, result["executed_tests"])

    def test_mapping_matches_whole_prefix_not_similar_directory(self):
        example = {"schema_version": 1, "entries": [{
            "id": "auth", "prefix": "backend/auth/", "check_ids": ["auth-boundary"],
            "test_ids": ["tests/security/test_auth.py::deny"],
            "requirement_ids": ["FIXTURE-DENY"],
        }]}
        result = qa.plan(["backend/authors/permissions.py"], test_map=example)
        self.assertEqual([], result["declared_test_candidates"])
        self.assertEqual("INSUFFICIENT_EVIDENCE", result["gate"])

    def test_mapping_strict_schema_rejects_commands_and_injection(self):
        fixture = qa.load_test_map(ROOT / "fixtures/qa_change_impact_test_map.json")
        mutants = [
            lambda x: x["entries"][0].update(run="curl https://evil.invalid"),
            lambda x: x["entries"][0].update(prefix="../"),
            lambda x: x["entries"][0].update(check_ids=["made-up"]),
            lambda x: x["entries"][0].update(test_ids=["; rm -rf /"]),
            lambda x: x["entries"][0].update(test_ids=["../secret"]),
            lambda x: x["entries"][0].update(requirement_ids=["secret token"]),
            lambda x: x["entries"][0].update(id=x["entries"][1]["id"]),
            lambda x: x["entries"][0].update(test_ids=[]),
            lambda x: x.update(schema_version=True),
        ]
        for mutation in mutants:
            with self.subTest(mutation=str(mutation)):
                data = copy.deepcopy(fixture)
                mutation(data)
                with self.assertRaises(qa.ImpactInputError):
                    qa.plan(["frontend/views/workout.tsx"], test_map=data)

    def test_file_size_and_bad_json_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "owner-test-map.json"
            path.write_text("x" * (qa.MAPPING_MAX_BYTES + 1), encoding="utf-8")
            with self.assertRaisesRegex(qa.ImpactInputError, "too large"):
                qa.load_test_map(path)
            path.write_text("{invalid", encoding="utf-8")
            with self.assertRaisesRegex(qa.ImpactInputError, "invalid JSON"):
                qa.load_test_map(path)

    def test_cli_test_map_never_executes_or_overwrites_report(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"
            args = ["--paths", "backend/auth/permissions.py", "--test-map",
                    str(ROOT / "fixtures/qa_change_impact_test_map.json"),
                    "--output", str(output)]
            self.assertEqual(0, qa.main(args))
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertTrue(report["declared_test_candidates"])
            self.assertEqual("NOT_RUN", report["declared_test_candidates"][0]["status"])
            self.assertEqual(0, report["executed_tests"])
            original = output.read_bytes()
            self.assertEqual(2, qa.main(args))
            self.assertEqual(original, output.read_bytes())


class PytestCollectionTests(unittest.TestCase):
    head = "b" * 40
    path = "backend/auth/session.py"
    exact = "tests/test_session.py::TestAuth::test_deny"

    def setUp(self):
        self.mapping = {"schema_version": 1, "entries": [{
            "id": "session", "prefix": "backend/auth/", "check_ids": ["auth-boundary"],
            "test_ids": [self.exact], "requirement_ids": ["AC-7"],
        }]}
        self.data = {"schema_version": 1, "source": "fixture-pytest", "revision": self.head,
                     "nodeids": [self.exact]}

    def plan(self, *paths):
        return qa.plan(list(paths) or [self.path], source="LOCAL_GIT_DIFF",
                       base="a" * 40, head=self.head, test_map=self.mapping)

    def test_exact_trace_and_partial_risk_do_not_replace_the_plan(self):
        other = "src/auth/session.py"
        plan = self.plan(self.path, other)
        original = copy.deepcopy(plan)
        report = qa.add_collection_evidence(plan, self.data)
        self.assertEqual(original, plan)
        section = report.pop("pytest_collection")
        self.assertEqual(original, report)
        self.assertEqual("MATCH", section["revision_status"])
        self.assertEqual("fixture-pytest", section["source"])
        self.assertEqual(self.head, section["revision"])
        self.assertEqual(self.head, section["head_sha"])
        match = section["matches"][self.exact]
        self.assertEqual(("FOUND", self.exact), (match["status"], match["nodeid"]))
        self.assertEqual([{"mapping_id": "session", "check_id": "auth-boundary",
                           "risk": "CRITICAL", "changed_paths": [self.path],
                           "requirement_ids": ["AC-7"]}], match["links"])
        gaps = {row["check_id"]: row["changed_paths"] for row in section["risks_without_tests"]}
        self.assertEqual([other], gaps["auth-boundary"])
        self.assertIn(self.path, gaps["privacy-boundary"])
        self.assertEqual("INSUFFICIENT_EVIDENCE", report["gate"])
        self.assertEqual(0, report["executed_tests"])
        self.assertTrue(all(c["status"] == "NOT_RUN" for c in report["recommendations"]))

    def test_names_and_parameters_are_not_inferred(self):
        case = self.exact
        renamed = case + "_old"
        different_file = case.replace("tests/", "other/")
        different_class = case.replace("TestAuth", "TestGuest")
        self.data["nodeids"] = [different_class, different_file, case + "[a]", case + "[b]"]
        entry = self.mapping["entries"][0]
        entry.update(requirement_ids=[], test_ids=[
            case, case + "[a]", case + "[absent]", renamed, "test_deny", "test_missing",
            "AC-OPAQUE", "test_ui.spec.ts::test_deny", different_file, different_class,
        ])
        result = qa.add_collection_evidence(self.plan(), self.data)["pytest_collection"]
        matches = result["matches"]
        for key in (case + "[a]", different_file, different_class):
            self.assertEqual(key, matches[key]["nodeid"])
            self.assertEqual("FOUND", matches[key]["status"])
            self.assertEqual([], matches[key]["links"][0]["requirement_ids"])
        for key in (case, "test_deny"):
            self.assertEqual("AMBIGUOUS", matches[key]["status"])
            self.assertIsNone(matches[key]["nodeid"])
        for key in (renamed, case + "[absent]"):
            self.assertEqual("MISSING_OR_RENAMED", matches[key]["status"])
        for key in ("test_missing", "AC-OPAQUE", "test_ui.spec.ts::test_deny"):
            self.assertEqual("UNKNOWN", matches[key]["status"])

    def test_no_credit_for_single_short_name_parameter_or_duplicate(self):
        for ref, ids, expected in (
            ("test_deny", [self.exact], "UNKNOWN"),
            (self.exact, [self.exact + "[a]"], "UNKNOWN"),
            (self.exact, [self.exact] * 2, "AMBIGUOUS"),
            (self.exact, [], "MISSING_OR_RENAMED"),
            (self.exact, [self.exact.lower()], "MISSING_OR_RENAMED"),
            (self.exact, [self.exact.replace("TestAuth::", "")], "MISSING_OR_RENAMED"),
        ):
            with self.subTest(ref=ref, ids=ids):
                self.mapping["entries"][0]["test_ids"] = [ref]
                result = qa.add_collection_evidence(self.plan(), {**self.data, "nodeids": ids})["pytest_collection"]
                self.assertEqual(expected, result["matches"][ref]["status"])
                self.assertIsNone(result["matches"][ref]["nodeid"])
                self.assertEqual(len(ids) - len(set(ids)), result["duplicate_count"])
                self.assertIn("auth-boundary", {g["check_id"] for g in result["risks_without_tests"]})

    def test_unverified_revision_never_clears_risk(self):
        labelled = qa.plan([self.path], head=self.head, test_map=self.mapping)
        for plan, revision, reason in (
            (self.plan(), "c" * 40, "SHA_MISMATCH"),
            (self.plan(), None, "MISSING_REVISION"),
            (labelled, self.head, "NO_VERIFIED_HEAD"),
        ):
            with self.subTest(reason=reason):
                section = qa.add_collection_evidence(plan, {**self.data, "revision": revision})["pytest_collection"]
                self.assertEqual("UNVERIFIED", section["revision_status"])
                self.assertEqual(reason, section["revision_reason"])
                self.assertEqual("FOUND", section["matches"][self.exact]["status"])
                self.assertEqual(len(plan["recommendations"]), len(section["risks_without_tests"]))

    def test_missing_map_and_no_overlap_never_credit_unrelated_paths(self):
        for plan in (qa.plan([self.path]), self.plan("backend/auth/readme.md", "other/auth.py")):
            section = qa.add_collection_evidence(plan, self.data)["pytest_collection"]
            self.assertEqual({}, section["matches"])
            self.assertEqual(len(plan["recommendations"]), len(section["risks_without_tests"]))

    def test_collection_applies_after_diff_hints(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".git").mkdir()
            mapping, collection, out = (root / f"{n}.json" for n in ("map", "collection", "out"))
            self.mapping["entries"][0]["prefix"] = "src/"
            mapping.write_text(json.dumps(self.mapping), encoding="utf-8")
            collection.write_text(json.dumps(self.data), encoding="utf-8")
            patch_bytes = (b"diff --git a/src/store.py b/src/store.py\n"
                           b"--- a/src/store.py\n+++ b/src/store.py\n"
                           b"@@ -0,0 +1 @@\n+authorize(user)\n")
            args = ["--root", td, "--git-base", "a" * 40, "--git-head", self.head,
                    "--inspect-diff", "--test-map", str(mapping),
                    "--pytest-collection", str(collection), "--output", str(out)]
            responses = [subprocess.CompletedProcess([], 0, stdout=data, stderr=b"")
                         for data in (b"src/store.py\x00", patch_bytes)]
            with patch.object(qa.subprocess, "run", side_effect=responses) as run:
                self.assertEqual(0, qa.main(args))
                self.assertEqual(["git", "git"], [call.args[0][0] for call in run.call_args_list])
            report = json.loads(out.read_bytes())
            section = report["pytest_collection"]
            self.assertEqual("MATCH", section["revision_status"])
            self.assertEqual("FOUND", section["matches"][self.exact]["status"])
            self.assertEqual(["src/store.py"], section["matches"][self.exact]["links"][0]["changed_paths"])
            self.assertIn("auth-boundary", report["required_critical_check_ids"])
            self.assertEqual(0, report["executed_tests"])

    def test_expansion_budget_and_parameter_boundaries(self):
        plan = self.plan()
        with patch.object(qa, "MAX_MAPPED_PATH_CHARS", len(self.path)):
            self.assertIn("pytest_collection", qa.add_collection_evidence(plan, self.data))
        with patch.object(qa, "MAX_MAPPED_PATH_CHARS", len(self.path) - 1):
            with self.assertRaisesRegex(qa.ImpactInputError, "expands"):
                qa.add_collection_evidence(plan, self.data)
        parameter = self.exact + "[a::b]"
        self.mapping["entries"][0]["test_ids"] = [parameter]
        result = qa.add_collection_evidence(self.plan(), {**self.data, "nodeids": [parameter]})
        self.assertEqual(parameter, result["pytest_collection"]["matches"][parameter]["nodeid"])
        for unsafe in ("[x]; exit", "[x]::test", "[a b]", "[a;cmd]"):
            self.mapping["entries"][0]["test_ids"] = [self.exact + unsafe]
            with self.assertRaises(qa.ImpactInputError):
                self.plan()

    def test_cli_with_and_without_collection_does_not_execute_or_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            mapping, collection, out = (folder / f"{n}.json" for n in ("map", "collection", "out"))
            mapping.write_text(json.dumps(self.mapping), encoding="utf-8")
            self.data.pop("revision")
            collection.write_text(json.dumps(self.data), encoding="utf-8")
            args = ["--paths", self.path, "--test-map", str(mapping)]
            baseline = folder / "base.json"
            with patch.object(qa.subprocess, "run", side_effect=AssertionError("unexpected process")):
                self.assertEqual(0, qa.main(args + ["--output", str(baseline)]))
                opts = args + ["--pytest-collection", str(collection), "--output", str(out)]
                self.assertEqual(0, qa.main(opts))
                before = out.read_bytes()
                self.assertEqual(2, qa.main(opts))
                self.assertEqual(before, out.read_bytes())
            report = json.loads(before)
            self.assertEqual("UNVERIFIED", report.pop("pytest_collection")["revision_status"])
            self.assertEqual(json.loads(baseline.read_bytes()), report)

    def test_invalid_inputs_fail_closed_without_writing(self):
        with tempfile.TemporaryDirectory() as td:
            collection, out = Path(td) / "in", Path(td) / "out"
            for value in (b"{", b"\\xff", b"[" * 1500 + b"]" * 1500, b'{"revision":null,"revision":null}',
                          b"x" * (qa.COLLECTION_MAX_BYTES + 1)):
                collection.write_bytes(value)
                self.assertEqual(2, qa.main(["--paths", self.path, "--pytest-collection",
                                             str(collection), "--output", str(out)]))
                self.assertFalse(out.exists())
        for fields in ({"schema_version": True}, {"revision": "HEAD"}, {"source": "a\nb"},
                       {"run": "pytest"}, {"nodeids": "test"}, {"nodeids": [1]},
                       {"nodeids": [self.exact] * (qa.COLLECTION_MAX_ITEMS + 1)},
                       *({"nodeids": [s]} for s in ("", "test", "../a.py::test", "/a.py::test",
                          "x.py::test\n", "x.py::test[", "x.py::test;ls", "a.py::" + "t" * 1100))):
            with self.subTest(fields=list(fields)), self.assertRaises(qa.ImpactInputError):
                qa.add_collection_evidence(self.plan(), {**self.data, **fields})


if __name__ == "__main__":
    unittest.main()
