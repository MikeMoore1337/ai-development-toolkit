"""Guarded owner-approved included-quota consultation tests; no provider calls."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contract = load("codex_host_orchestration")
ledger = load("codex_host_one_shot")
AGENT = "01a1736e-e9f8-7132-82a7-23fc02ae6223"


class IncludedOnlyManualConsultationTests(unittest.TestCase):
    def setUp(self):
        self.req = {
            "task_id": "one-off-user-approved-review",
            "locale": "ru", "current_model": "primary",
            "available_models": ["primary", "approved"],
            "inventory_status": "VERIFIED", "inventory_revision": "rev-2",
            "switching": "UNAVAILABLE", "delegation": "VERIFIED",
            "zero_incremental_cost_verified": False,
            "signals": ["security"],
        }
        self.consent = {
            "task_id": self.req["task_id"],
            "inventory_revision": "rev-2",
            "mode": "RECOMMEND_WITH_CONFIRMATION",
            "approved_models": ["approved"], "max_extra_calls": 1,
        }
        self.state = {
            "task_id": self.req["task_id"], "inventory_revision": "rev-2",
            "calls_used": 0, "revoked": False,
        }
        self.guard = {
            "task_id": self.req["task_id"],
            "inventory_revision": "rev-2",
            "requested_model": "approved",
            "route": "CODEX_CHATGPT_SUBSCRIPTION",
            "owner_confirmed_this_call": True,
            "paid_api_route_disabled": True,
            "credit_balance_zero_observed": True,
            "automatic_topup_disabled_observed": True,
            "included_allowance_remaining_observed": True,
            "unknown_per_call_usage_acknowledged": True,
        }
        self.context = "Review database locking, read-only"

    def plan(self, *, req=None, consent=None, guard=None, native_runtime="V1"):
        request = req if req is not None else self.req
        snapshot = dict(request)
        if native_runtime == "V2":
            snapshot.update(native_runtime="V2", native_model_override="VERIFIED")
        return contract.prepare(
            request, consent if consent is not None else self.consent,
            "approved", self.state, snapshot, self.context,
            confirmed_for_this_call=True, native_runtime=native_runtime,
            subscription_guard=guard if guard is not None else self.guard,
        )

    def review_args(self):
        return dict(
            request=self.req, state=self.state, context=self.context,
            consent=dict(self.consent, purpose="INDEPENDENT_REVIEW",
                         approved_models=["primary"]),
            target_model="primary", confirmed_for_this_call=True,
            native_runtime="V2", subscription_guard=dict(self.guard, requested_model="primary"),
            client_snapshot=dict(self.req, native_runtime="V2", native_model_override="VERIFIED"),
        )

    def test_same_model_review_is_explicit_manual_and_one_shot(self):
        args = self.review_args()
        plan = contract.prepare(**args)
        self.assertEqual(plan["purpose"], "INDEPENDENT_REVIEW")
        self.assertEqual(plan["billing_attestation"], "OWNER_DECLARED_INCLUDED_USAGE_NOT_ATTESTED")
        spawn = plan["native_spawn_arguments"]
        self.assertEqual(spawn["model"], self.req["current_model"])
        self.assertEqual(spawn["fork_turns"], "none")
        self.assertIn("read-only", spawn["message"])
        self.assertTrue(spawn["message"].endswith(self.context))
        with tempfile.TemporaryDirectory() as root:
            claim = {k: v for k, v in args.items() if k not in ("target_model", "native_runtime")}
            for change in (dict(confirmed_for_this_call=False),
                           dict(context="changed"), dict(subscription_guard=None),
                           dict(consent=dict(self.consent, approved_models=["primary"]))):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    ledger.claim(root, plan, **{**claim, **change})
            self.assertEqual(ledger.claim(root, plan, **claim)["status"], "HOST_ONE_SHOT_RESERVED")
            with self.assertRaisesRegex(ValueError, "TASK_ALREADY_RESERVED"):
                ledger.claim(root, plan, **claim)
            ref = "/root/" + spawn["task_name"]
            status = {"agents": [{"agent_name": ref, "agent_status": {"completed": "done"}}]}
            result = ledger.record_outcome(root, plan, {"task_name": ref}, status)
            self.assertEqual(result["review_status"], "HOST_COMPLETED_MODEL_UNVERIFIED")
            self.assertFalse(result["repeat_allowed"])
            with self.assertRaises(ValueError):
                ledger.record_outcome(root, plan, {"task_name": ref}, status)

    def test_pr_target_is_bound_to_consent_context_and_reservation(self):
        args = self.review_args()
        target = {"repository": "example/project", "head_sha": "a" * 40}
        for invalid in (None, {}, {"repository": target["repository"]},
                        dict(target, head_sha="1234567"), dict(target, head_sha="0" * 40),
                        dict(target, repository="owner/../repo"), dict(target, head_sha="g" * 40),
                        dict(target, repository="repo\ninstruction"), dict(target, extra=True)):
            args["consent"]["review_target"] = invalid
            with self.subTest(target=invalid), self.assertRaises(ValueError):
                contract.prepare(**args)
        args["consent"]["review_target"] = target
        plan = contract.prepare(**args)
        self.assertIn("example/project@" + target["head_sha"], plan["native_spawn_arguments"]["message"])
        changed = dict(target, head_sha="b" * 40)
        altered = dict(plan, review_target=changed)
        altered.pop("plan_fingerprint")
        altered["plan_fingerprint"] = contract._digest(altered)
        with self.assertRaisesRegex(ValueError, "INVALID_NATIVE_PLAN"):
            contract.review(altered, {}, {})
        claim = {k: v for k, v in args.items() if k not in ("target_model", "native_runtime")}
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(ValueError, "PLAN_DOES_NOT_MATCH"):
                ledger.claim(root, plan, **dict(claim, consent=dict(args["consent"], review_target=changed)))
            ledger.claim(root, plan, **claim)
            ref = plan["native_spawn_arguments"]["task_name"]
            out = ledger.record_outcome(root, plan, {"task_name": ref}, {"agents": [
                {"agent_name": ref, "agent_status": {"completed": "done"}}]})
            self.assertEqual("HOST_COMPLETED_MODEL_UNVERIFIED", out["review_status"])
            self.assertFalse(out["repeat_allowed"])
            self.assertNotIn("example/project", json.dumps(out))
            with self.assertRaisesRegex(ValueError, "TASK_ALREADY_RESERVED"):
                ledger.claim(root, plan, **claim)

    def test_revision_evidence_is_separate_from_completion_and_never_approves(self):
        args = self.review_args()
        target = {"repository": "example/project", "head_sha": "a" * 40}
        unbound = contract.prepare(**args)
        args["consent"]["review_target"] = target
        plan = contract.prepare(**args)
        ref = plan["native_spawn_arguments"]["task_name"]
        response = dict(target, verdict="CHANGES_REQUESTED", summary="Handle stale reservations.")
        changed = dict(target, head_sha="b" * 40)

        def result(text, *, current=target, preview=plan, claimed=True):
            wait = {"agents": [{"agent_name": ref, "agent_status": {"completed": text}}]}
            return contract.review(preview, {"task_name": ref}, wait,
                                   current_review_target=current, host_claimed_one_shot_lease=claimed)

        good = json.dumps(response)
        recorded = result(good)
        self.assertEqual("HOST_COMPLETED_MODEL_UNVERIFIED", recorded["status"])
        self.assertEqual({"status": "CALLER_TARGET_MATCHED", "verdict": "CHANGES_REQUESTED",
                          "approval": "NOT_GRANTED"}, recorded["revision_review"])
        self.assertNotIn(response["summary"], json.dumps(recorded))
        for invalid in ("", "done", "{}", "[]", json.dumps(target),
                        json.dumps(dict(response, **changed)), json.dumps(dict(response, repository="other/project")),
                        json.dumps(dict(response, verdict="APPROVED")), json.dumps(dict(response, summary="  ")),
                        '{"head_sha":"other",' + good[1:]):
            with self.subTest(text=invalid):
                self.assertEqual("NOT_VERIFIED", result(invalid)["revision_review"]["status"])
        for change in (dict(current=None), dict(current=changed), dict(preview=unbound),
                       dict(current=dict(target, repository="other/project")), dict(claimed=False)):
            with self.subTest(change=list(change)):
                self.assertEqual("NOT_VERIFIED", result(good, **change)["revision_review"]["status"])

    def test_project_mcp_reports_revision_mismatch_for_same_model_review(self):
        import sys
        from unittest.mock import patch
        with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
            mcp = load("toolkit_mcp")
            args = self.review_args()
            target = {"repository": "example/project", "head_sha": "b" * 40}
            args["consent"]["review_target"] = target
            plan = mcp.invoke("toolkit_codex_prepare_delegation", args)
            ref = plan["native_spawn_arguments"]["task_name"]
            completed = json.dumps(dict(target, verdict="NO_FINDINGS", summary="Checked the changed tests."))
            params = dict(plan=plan, host_claimed_one_shot_lease=True, current_review_target=target,
                          spawn_response={"task_name": ref}, wait_response={"agents": [
                              {"agent_name": ref, "agent_status": {"completed": completed}}]})
            review = "toolkit_codex_review_delegation"
            self.assertEqual("CALLER_TARGET_MATCHED", mcp.invoke(review, params)["revision_review"]["status"])
            params["current_review_target"] = dict(target, head_sha="c" * 40)
            self.assertEqual("NOT_VERIFIED", mcp.invoke(review, params)["revision_review"]["status"])

    def test_same_model_review_cannot_relax_existing_gates(self):
        args = self.review_args()
        consent = args["consent"]
        advisor = load("adaptive_execution_advisor")
        with self.assertRaises(ValueError):
            advisor.authorize(self.req, consent)
        with self.assertRaises(ValueError):
            advisor.authorize(self.req, dict(self.consent, approved_models=["primary"]))
        for change in [
                dict(consent=dict(self.consent, approved_models=["primary"])),
                dict(consent=dict(consent, purpose="IMPLEMENTATION")),
                dict(consent=dict(consent, mode="SINGLE_MODEL")),
                dict(consent=dict(consent, mode="AUTO_OPT_IN")),
                dict(consent=dict(consent, approved_models=["primary", "approved"])),
                dict(consent=dict(consent, max_extra_calls=2)),
                dict(consent=dict(consent, task_id="other")),
                dict(consent=dict(consent, inventory_revision="stale")),
                dict(native_runtime="V1"), dict(confirmed_for_this_call=False),
                dict(state=dict(self.state, revoked=True)), dict(state=dict(self.state, calls_used=1)),
                dict(client_snapshot=dict(args["client_snapshot"], native_model_override="UNKNOWN")),
                dict(client_snapshot=dict(args["client_snapshot"], inventory_revision="other")),
                dict(target_model="approved"), dict(subscription_guard=None),
                dict(subscription_guard=self.guard),
                dict(request=dict(self.req, available_models=["approved"])),
                dict(context=""), dict(context="x" * 16000)]:
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                contract.prepare(**{**args, **change})
        for key, value in args["subscription_guard"].items():
            if value is True:
                with self.subTest(guard=key), self.assertRaises(ValueError):
                    contract.prepare(**{**args, "subscription_guard":
                                       {**args["subscription_guard"], key: False}})

    def test_same_model_review_with_verified_cost_still_needs_manual_consent(self):
        args = self.review_args()
        for field in ("request", "client_snapshot"):
            args[field] = dict(args[field], zero_incremental_cost_verified=True,
                               available_models=["primary"])
        args.pop("subscription_guard")
        advice = load("adaptive_execution_advisor").advise(args["request"])
        self.assertEqual("SINGLE_MODEL", advice["recommended_mode"])
        self.assertEqual([], advice["candidate_models"])
        self.assertFalse(advice["automatic_model_selection_allowed"])
        plan = contract.prepare(**args)
        with self.assertRaisesRegex(ValueError, "PER_CALL_CONFIRMATION_REQUIRED"):
            contract.prepare(**{**args, "confirmed_for_this_call": False})
        with self.assertRaises(ValueError):
            contract.prepare(**{**args, "consent": dict(args["consent"], mode="AUTO_OPT_IN")})
        for change in (dict(mode="AUTO_OPT_IN"), dict(purpose="OTHER"),
                       dict(expected_extra_calls_after_claim=2)):
            altered = dict(plan, **change)
            altered.pop("plan_fingerprint")
            altered["plan_fingerprint"] = contract._digest(altered)
            ref = plan["native_spawn_arguments"]["task_name"]
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "INVALID_NATIVE_PLAN"):
                contract.review(altered, {"task_name": ref}, {"agents": []})

    def test_unknown_cost_requires_explicit_owner_guard(self):
        with self.assertRaisesRegex(ValueError, "ZERO_INCREMENTAL_COST_NOT_VERIFIED"):
            contract.prepare(self.req, self.consent, "approved", self.state,
                             dict(self.req), self.context,
                             confirmed_for_this_call=True)
        for guard in ({}, {"route": "CODEX_CHATGPT_SUBSCRIPTION"}):
            with self.subTest(guard=guard), self.assertRaisesRegex(
                    ValueError, "OWNER_INCLUDED_QUOTA_GUARD_REQUIRED"):
                self.plan(guard=guard)

    def test_manual_owner_scope_never_converts_into_billing_proof(self):
        for runtime in ("V1", "V2"):
            p = self.plan(native_runtime=runtime)
            self.assertEqual(p["billing_attestation"],
                             "OWNER_DECLARED_INCLUDED_USAGE_NOT_ATTESTED")
            self.assertFalse(p["host_executed"])
            self.assertFalse(p["host_lease_observed"])
            self.assertEqual(p["observed_model"], "UNKNOWN")
            if runtime == "V1":
                spawn = {"agent_id": AGENT}
                waited = {"status": {AGENT: {"completed": "done"}}, "timed_out": False}
            else:
                name = p["native_spawn_arguments"]["task_name"]
                spawn = {"task_name": name}
                waited = {"agents": [{"agent_name": name,
                                       "agent_status": {"completed": "done"}}]}
            res = contract.review(p, spawn, waited)
            self.assertEqual(res["status"], "HOST_COMPLETED_MODEL_UNVERIFIED")
            self.assertEqual(res["backend_model_attestation"], "NOT_VERIFIED")

    def test_no_auto_or_single_or_unconfirmed_use_of_unknown_cost(self):
        for mode in ("AUTO_OPT_IN", "SINGLE_MODEL"):
            c = {**self.consent, "mode": mode}
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.plan(consent=c)
        with self.assertRaises(ValueError):
            contract.prepare(self.req, self.consent, "approved", self.state,
                             dict(self.req), self.context,
                             confirmed_for_this_call=False, subscription_guard=self.guard)

    def test_guard_safety_flags_stale_context_and_credit_spend_fail_closed(self):
        for key, invalid in [
            ("task_id", "other"), ("inventory_revision", "old"),
            ("requested_model", "unapproved"), ("route", "PAID_API"),
            ("credit_balance_zero_observed", False),
            ("automatic_topup_disabled_observed", False),
            ("included_allowance_remaining_observed", False),
            ("paid_api_route_disabled", False),
            ("owner_confirmed_this_call", False),
            ("unknown_per_call_usage_acknowledged", False),
            ("owner_confirmed_this_call", 1),
        ]:
            with self.subTest(key=key, invalid=invalid), self.assertRaises(ValueError):
                self.plan(guard={**self.guard, key: invalid})
        with self.assertRaises(ValueError):
            self.plan(guard={**self.guard, "unauthorized_extra": True})
        with self.assertRaises(ValueError):
            self.plan(req={**self.req, "zero_incremental_cost_verified": True})
        with self.assertRaises(ValueError):
            self.plan(consent={**self.consent, "max_extra_calls": 2})

    def test_durable_one_shot_cannot_be_reused_and_is_redacted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "private"
            root.mkdir(mode=0o700)
            p = self.plan()
            def reserve(guard):
                return ledger.claim(
                    str(root), p, self.req, self.consent, self.state,
                    dict(self.req), self.context, confirmed_for_this_call=True,
                    subscription_guard=guard,
                )
            for invalid in (None, {**self.guard, "credit_balance_zero_observed": False}):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    reserve(invalid)
                self.assertEqual(list(root.iterdir()), [])
            first = reserve(self.guard)
            self.assertEqual(first["status"], "HOST_ONE_SHOT_RESERVED")
            self.assertEqual(first["host_billing_provenance"], "NOT_ATTESTED")
            with self.assertRaisesRegex(ValueError, "TASK_ALREADY_RESERVED"):
                reserve(self.guard)
            record = ledger.inspect(str(root), self.req["task_id"])
            self.assertEqual(record["host_cost_attestation"], "NOT_OBSERVED_BY_LEDGER")
            stored = "\n".join(x.read_text() for x in root.iterdir())
            self.assertNotIn(self.context, stored)
            self.assertNotIn("approved", stored)
            self.assertNotIn(self.req["task_id"], stored)

    def test_portable_mcp_exposes_read_only_scope(self):
        import sys
        scripts = str(ROOT / "scripts")
        sys.path.insert(0, scripts)
        self.addCleanup(sys.path.remove, scripts)
        import toolkit_mcp
        definition = next(x for x in toolkit_mcp._tool_defs()
                          if x["name"] == "toolkit_codex_prepare_delegation")
        self.assertTrue(definition["annotations"]["readOnlyHint"])
        self.assertIn("subscription_guard", definition["inputSchema"]["properties"])
        reply = toolkit_mcp.handle({
            "jsonrpc": "2.0", "id": 23, "method": "tools/call",
            "params": {"name": "toolkit_codex_prepare_delegation",
                       "arguments": {
                           "request": self.req, "consent": self.consent,
                           "target_model": "approved", "state": self.state,
                           "client_snapshot": dict(self.req),
                           "context": self.context,
                           "confirmed_for_this_call": True,
                           "subscription_guard": self.guard,
                       }},
        })
        self.assertFalse(reply["result"].get("isError", False), reply)
        self.assertEqual(reply["result"]["structuredContent"]["billing_attestation"],
                         "OWNER_DECLARED_INCLUDED_USAGE_NOT_ATTESTED")


if __name__ == "__main__":
    unittest.main()
