"""Personal MCP 0.1.14 routes only read-only Codex #357 contracts.

All native tool data here are synthetic. No Codex agents, APIs, local project
writes, or spend. The dedicated Toolkit checkout must match SHA256SUMS.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp"))
from adt_mcp import Toolkit, TOOLS, dispatch, process, VERSION  # noqa: E402

AGENT_ID = "01a1736e-e9f8-7132-82a7-23fc02ae6223"


class PersonalCodexOrchestrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tk = Toolkit(ROOT)

    def req(self):
        return dict(task_id="personal-test", locale="ru",
                    current_model="actual-client-primary",
                    available_models=["actual-client-primary", "declared-expert"],
                    inventory_status="VERIFIED", inventory_revision="v1",
                    switching="UNAVAILABLE", delegation="VERIFIED",
                    zero_incremental_cost_verified=True, signals=["architecture"])

    def consent(self):
        return dict(task_id="personal-test", inventory_revision="v1",
                    mode="RECOMMEND_WITH_CONFIRMATION",
                    approved_models=["declared-expert"], max_extra_calls=1)

    def state(self):
        return dict(task_id="personal-test", inventory_revision="v1",
                    calls_used=0, revoked=False)

    def args(self):
        req = self.req()
        return dict(request=req, consent=self.consent(),
                    target_model="declared-expert", state=self.state(),
                    client_snapshot=dict(req), context="Synthetic SQL question",
                    confirmed_for_this_call=True)

    def call(self, name, args):
        result = process(self.tk, {"jsonrpc": "2.0", "id": 73,
                                   "method": "tools/call",
                                   "params": {"name": name, "arguments": args}})
        self.assertEqual(result["id"], 73)
        return result

    def test_version_and_tools_registered_read_only(self):
        self.assertEqual(VERSION, "0.1.19")
        tools = {tool["name"]: tool for tool in TOOLS}
        for name in ("toolkit_codex_prepare_delegation",
                     "toolkit_codex_review_delegation"):
            self.assertIn(name, tools)
            self.assertTrue(tools[name]["annotations"]["readOnlyHint"])
            self.assertFalse(tools[name]["annotations"]["destructiveHint"])
        self.assertEqual(self.tk.info()["mcp_server_version"], "0.1.19")

    def test_manual_same_model_review_requires_explicit_purpose_in_v2(self):
        args = self.args()
        args["target_model"] = args["request"]["current_model"]
        args["consent"]["approved_models"] = [args["target_model"]]
        args["native_runtime"] = "V2"
        args["client_snapshot"].update(native_runtime="V2", native_model_override="VERIFIED")
        prepare = "toolkit_codex_prepare_delegation"
        self.assertTrue(self.call(prepare, args)["result"]["isError"])
        args["consent"]["purpose"] = "INDEPENDENT_REVIEW"
        reply = self.call(prepare, args)
        self.assertFalse(reply["result"].get("isError"), reply)
        plan = reply["result"]["structuredContent"]
        self.assertEqual(plan["purpose"], "INDEPENDENT_REVIEW")
        self.assertEqual(plan["primary_model"], plan["requested_model"])
        self.assertEqual(plan["native_spawn_arguments"]["fork_turns"], "none")
        self.assertFalse(plan["host_executed"])
        self.assertFalse(plan["host_lease_observed"])

    def test_current_model_pr_review_requires_matching_fresh_evidence(self):
        args = self.args()
        target = {"repository": "example/project", "head_sha": "b" * 40}
        model = args["request"]["current_model"]
        args.update(native_runtime="V2", target_model=model)
        args["client_snapshot"].update(native_runtime="V2", native_model_override="VERIFIED")
        args["consent"].update(approved_models=[model], purpose="INDEPENDENT_REVIEW", review_target=target)
        prepare = "toolkit_codex_prepare_delegation"
        plan = self.call(prepare, args)["result"]["structuredContent"]
        ref = plan["native_spawn_arguments"]["task_name"]
        review = "toolkit_codex_review_delegation"
        completed = json.dumps(dict(target, verdict="NO_FINDINGS", summary="Checked the API contract."))
        params = dict(plan=plan, spawn_response={"task_name": ref}, host_claimed_one_shot_lease=True,
                      wait_response={"agents": [{"agent_name": ref, "agent_status": {"completed": completed}}]})
        for supplied, expected in (({}, "NOT_VERIFIED"), ({"current_review_target": target}, "CALLER_TARGET_MATCHED"),
                                   ({"current_review_target": dict(target, head_sha="c" * 40)}, "NOT_VERIFIED")):
            with self.subTest(expected=expected):
                result = self.call(review, {**params, **supplied})["result"]["structuredContent"]
                self.assertEqual(expected, result["revision_review"]["status"])
                self.assertEqual("NOT_GRANTED", result["revision_review"]["approval"])
                self.assertNotIn("Checked the API", json.dumps(result))
        args["consent"]["review_target"] = {"repository": "example/project"}
        self.assertTrue(self.call(prepare, args)["result"]["isError"])

    def test_prepare_denied_without_zero_cost_verified(self):
        args = self.args()
        args["request"]["zero_incremental_cost_verified"] = False
        args["client_snapshot"]["zero_incremental_cost_verified"] = False
        outcome = self.call("toolkit_codex_prepare_delegation", args)
        self.assertTrue(outcome["result"].get("isError", False))
        self.assertIn("ZERO_INCREMENTAL_COST_NOT_VERIFIED",
                      outcome["result"]["content"][0]["text"])

    def test_included_quota_owner_approval_is_not_independent_cost_proof(self):
        args = self.args()
        args["request"]["zero_incremental_cost_verified"] = False
        args["client_snapshot"]["zero_incremental_cost_verified"] = False
        args["subscription_guard"] = {
            "task_id": args["request"]["task_id"],
            "inventory_revision": args["request"]["inventory_revision"],
            "requested_model": args["target_model"],
            "route": "CODEX_CHATGPT_SUBSCRIPTION",
            "owner_confirmed_this_call": True,
            "paid_api_route_disabled": True,
            "credit_balance_zero_observed": True,
            "automatic_topup_disabled_observed": True,
            "included_allowance_remaining_observed": True,
            "unknown_per_call_usage_acknowledged": True,
        }
        reply = self.call("toolkit_codex_prepare_delegation", args)
        self.assertFalse(reply["result"].get("isError", False), reply)
        p = reply["result"]["structuredContent"]
        self.assertEqual(p["billing_attestation"],
                         "OWNER_DECLARED_INCLUDED_USAGE_NOT_ATTESTED")
        self.assertFalse(p["host_executed"])
        self.assertFalse(p["host_lease_observed"])
        self.assertEqual(p["observed_model"], "UNKNOWN")

        args["consent"]["mode"] = "AUTO_OPT_IN"
        refused = self.call("toolkit_codex_prepare_delegation", args)
        self.assertTrue(refused["result"].get("isError", False))
        self.assertIn("CONSENT_OR_STATE_DENIED",
                      refused["result"]["content"][0]["text"])

    def test_prepare_uses_real_source_contract_without_native_execution(self):
        response = self.call("toolkit_codex_prepare_delegation", self.args())
        self.assertFalse(response["result"].get("isError", False), response)
        plan = response["result"]["structuredContent"]
        self.assertEqual(plan["status"], "PREFLIGHT_ONLY_NOT_EXECUTED")
        self.assertEqual(plan["observed_model"], "UNKNOWN")
        self.assertFalse(plan["host_executed"])
        self.assertFalse(plan["host_lease_observed"])
        self.assertEqual(plan["native_spawn_arguments"],
                         {"model": "declared-expert",
                          "message": "Synthetic SQL question",
                          "fork_context": False})
        self.assertEqual(plan["native_wait_tool"], "multi_agent_v1__wait_agent")

    def test_review_native_wait_shape_and_unknown_backend_model(self):
        plan = dispatch(self.tk, "toolkit_codex_prepare_delegation", self.args())
        args = dict(plan=plan, spawn_response={"agent_id": AGENT_ID, "nickname": "Synthetic"},
                    wait_response={"status": {AGENT_ID: {"completed": "SQL answer"}},
                                   "timed_out": False})
        response = self.call("toolkit_codex_review_delegation", args)
        self.assertFalse(response["result"].get("isError", False), response)
        result = response["result"]["structuredContent"]
        self.assertEqual(result["status"], "HOST_COMPLETED_MODEL_UNVERIFIED")
        self.assertEqual(result["observed_model"], "UNKNOWN")
        self.assertEqual(result["host_lease_evidence"], "NOT_OBSERVED")

    def test_native_v2_contract_via_personal_mcp_is_read_only(self):
        args = self.args()
        args["native_runtime"] = "V2"
        args["client_snapshot"].update(
            native_runtime="V2", native_model_override="VERIFIED")
        response = self.call("toolkit_codex_prepare_delegation", args)
        self.assertFalse(response["result"].get("isError", False), response)
        plan = response["result"]["structuredContent"]
        self.assertEqual(plan["schema_version"], 2)
        self.assertEqual(plan["native_spawn_tool"], "spawn_agent")
        self.assertEqual(plan["native_wait_tool"], "list_agents")
        self.assertEqual(plan["native_spawn_arguments"]["fork_turns"], "none")
        name = plan["native_spawn_arguments"]["task_name"]
        reviewed = self.call("toolkit_codex_review_delegation", {
            "plan": plan,
            "spawn_response": {"task_name": name},
            "wait_response": {"agents": [{"agent_name": name,
                                          "agent_status": {"completed": "Synthetic review"}}]},
        })
        self.assertFalse(reviewed["result"].get("isError", False), reviewed)
        self.assertEqual(reviewed["result"]["structuredContent"]["observed_model"],
                         "UNKNOWN")

        missing_override = self.args()
        missing_override["native_runtime"] = "V2"
        refused = self.call("toolkit_codex_prepare_delegation", missing_override)
        self.assertTrue(refused["result"].get("isError", False))
        self.assertIn("V2_MODEL_OVERRIDE_NOT_VERIFIED",
                      refused["result"]["content"][0]["text"])

    def test_invalid_consent_and_native_response_fail_closed(self):
        args = self.args()
        args["consent"] = {**self.consent(), "inventory_revision": "different"}
        result = self.call("toolkit_codex_prepare_delegation", args)
        self.assertTrue(result["result"].get("isError", False))
        plan = dispatch(self.tk, "toolkit_codex_prepare_delegation", self.args())
        bad = dict(plan=plan, spawn_response={"agent_id": AGENT_ID},
                   wait_response={"status": {"other": {"completed": "spoof"}},
                                  "timed_out": False})
        outcome = self.call("toolkit_codex_review_delegation", bad)
        self.assertTrue(outcome["result"].get("isError", False))
        self.assertIn("MISMATCHED_WAIT_TARGET",
                      outcome["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
