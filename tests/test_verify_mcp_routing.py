"""Fault injection is confined to the verifier, never to the adapters."""
import asyncio
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_mcp_routing as v


class RoutingCheck(unittest.TestCase):
    def invoke(self, *args):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "report.json"
            with patch.object(v.os, "getenv", return_value=None):
                code = v.main(["--json", str(path), *args])
            report = json.loads(path.read_bytes())
            self.assertEqual(report["status"], "FAIL" if code else "PASS")
            return code, report

    def test_bad_processes(self):
        for command, reason in [
            (("import sys; sys.exit(7)",), "rpc EOF"),
            (("print('{')",), "JSONDecodeError"),
            (("print('{\"jsonrpc\":\"2.0\",\"id\":2,\"result\":{}}')",), "rpc envelope"),
            (("import time; time.sleep(20)",), "TimeoutError"),
        ]:
            with self.subTest(reason=reason), patch.dict(v.SERVERS, project=("-c", *command)):
                code, report = self.invoke("--timeout", "1")
                self.assertEqual(2, code)
                self.assertEqual(reason, report["technical"][0][1])
        with patch.object(asyncio, "create_subprocess_exec", side_effect=FileNotFoundError):
            self.assertEqual(2, self.invoke()[0])

    def test_bad_data_and_protocol(self):
        data = v.cases({"datasets": {}})
        self.assertEqual(272, len(data))
        with patch.object(v, "GOLD", []):
            self.assertEqual(2, self.invoke()[0])
        with patch.object(v, "GOLD", v.GOLD[:-1]):
            self.assertEqual(2, self.invoke()[0])
        with patch.object(v, "GOLD", [("", *v.GOLD[0][1:]), *v.GOLD[1:]]):
            with self.assertRaisesRegex(v.Failure, "gold target"):
                v.cases({"datasets": {}})
        original = Path.read_bytes

        def duplicate(path):
            if path.name != "skill_routing_holdout.json":
                return original(path)
            fixture = json.loads(original(path))
            fixture["cases"][1] = fixture["cases"][0]
            return json.dumps(fixture).encode()

        with patch.object(Path, "read_bytes", duplicate):
            code, report = self.invoke()
            self.assertEqual(2, code)
            self.assertIn("duplicate", report["technical"][0][1])
        with self.assertRaises(v.Failure):
            v.unpack(b'{"jsonrpc":"2.0","id":true,"result":{}}\n', 1)
        with self.assertRaises(v.Failure):
            v.unpack(b'{"jsonrpc":"2.0","id":1,"error":{}}\n', 1)

    def test_ambiguous_rpc(self):
        for message in (b'{"jsonrpc":"2.0","id":9,"id":1,"result":{}}\n',
                        b'{"jsonrpc":"2.0","id":1,"result":{"v":NaN}}\n'):
            with self.subTest(message=message), self.assertRaises(v.Failure):
                v.unpack(message, 1)

    def test_text_must_be_single_and_match_json_types(self):
        block = {"type": "text", "text": '{"ok":true}'}
        for blocks, data in [([block, {"type": "text", "text": '{"skills":["seo-audit"]}'}], {"ok": True}),
                             ([block], {"ok": 1})]:
            with self.subTest(data=data), self.assertRaises(v.Failure):
                v.result({"content": blocks, "structuredContent": data})

    def test_mutated_responses(self):
        original = v.Client.call
        load = v.cases

        def subset(report):
            data = load(report)
            if fault == "diagnostic":
                return {k: data[k] for k in ("holdout/h01", "pairs/N10en")}
            key = "gold/4en"
            return {key: data[key]}

        async def altered(client, name, *args, **kw):
            body = await original(client, name, *args, **kw)
            if name == "info" and fault == "catalog":
                body["skills"] -= 1
            if name == "route_task":
                d = body["routing_decision"]
                if fault == "missing":
                    del body["priority_skills"]
                if fault == "type":
                    body["priority_skills"] = "code-review"
                if fault == "mode":
                    d["intent_mode"] = "EXPORT_PROMPT"
                if fault == "skill":
                    body["priority_skills"].append("seo-audit")
                if fault == "profile":
                    body["secondary_profiles"].append("seo-audit")
                if fault == "general":
                    body["profile"] = d["primary_profile"] = "general"
                if fault == "diagnostic" and body.get("status") == "ADVISORY_ONLY":
                    body["priority_skills"] = ["test-review"]
            if name == "prepare_stage" and fault == "general":
                body["stage_profile"] = "general"
            if name == "prepare_task":
                if fault == "setup":
                    body["routing_decision"]["setup_restriction"] = "USER_OPT_OUT"
                    body["required_setup"]["status"] = "INSTALL_MISSING"
                if fault == "general":
                    body["primary_profile"] = body["routing_decision"]["primary_profile"] = "general"
            return body

        async def skip_auxiliary(*args):
            pass

        with patch.object(v, "cases", subset), patch.object(v.Client, "call", altered), \
                patch.object(v, "boundaries", skip_auxiliary), patch.object(v, "inventory", skip_auxiliary), \
                patch.object(v, "explain", skip_auxiliary):
            for fault in ("skill", "profile", "mode", "general", "missing", "type", "setup", "catalog", "diagnostic"):
                with self.subTest(fault=fault):
                    code, report = self.invoke()
                    if fault == "diagnostic":
                        self.assertEqual(0, code, report["technical"])
                        self.assertEqual(2, report["metrics"]["priority_mismatch"])
                    else:
                        self.assertNotEqual(0, code)
                        if fault in ("skill", "profile"):
                            self.assertIn("project forbidden", report["rows"]["gold/4en"]["errors"])
                        if fault == "general":
                            self.assertIn("personal profile", report["rows"]["gold/4en"]["errors"])
                        if fault == "setup":
                            self.assertEqual(1, report["unjustified_setup"])

    def test_schema_and_negative_response(self):
        original = v.Client.rpc

        async def corrupt(client, method, *args, **kw):
            body = await original(client, method, *args, **kw)
            if method == "tools/list":
                for t in body["tools"]:
                    if t["name"] == "toolkit_route_task":
                        t["inputSchema"]["properties"]["task"]["maxLength"] = 500
            return body

        with patch.object(v.Client, "rpc", corrupt):
            self.assertEqual(2, self.invoke()[0])
        async def accept_invalid(client, method, *args, **kw):
            body = await original(client, method, *args, **kw)
            if method == "tools/call" and body.get("isError"):
                body["isError"] = False
            return body

        with patch.object(v.Client, "rpc", accept_invalid):
            code, report = self.invoke()
            self.assertEqual(2, code)
            self.assertIn("expected rejection", report["technical"][0][1])
        with self.assertRaises(v.Failure):
            v.result({"content": [{"type": "text", "text": "internal error"}], "isError": True}, "task")

    def test_comparison(self):
        row = dict(hash="1", differences=["mode"], errors=[], project=dict(profile="a"))
        old = dict(schema=1, rows={"x": row}, datasets={}, seconds=3)
        new = dict(old, rows={"x": dict(row, differences=[], errors=["intent"], project=dict(profile="b"))})
        delta = v.compare(old, new)
        self.assertEqual({"x": ["intent"]}, delta["new_errors"])
        self.assertEqual({"x": ["mode"]}, delta["resolved_differences"])
        self.assertEqual(["a", "b"], delta["profiles"]["x/project"])
        self.assertFalse(any(v.compare(old, dict(old, seconds=4)).values()))
        with self.assertRaises(v.Failure):
            v.compare(old, dict(new, schema=2))

    def test_pair_language_is_the_authored_column_even_for_mixed_text(self):
        pairs = [row for row in v.cases({"datasets": {}}).values() if row["group"] == "pairs"]
        self.assertEqual(24, sum(row["language"] == "en" for row in pairs))
        self.assertEqual(24, sum(row["language"] == "ru" for row in pairs))

    def test_incomplete_pairs_do_not_shrink_the_diagnostic_denominator(self):
        counts = v.metrics([dict(hypothesis="backend", errors=["personal setup"],
                                 project=dict(violations=[], hypothesis_match=True))])
        for side in v.SERVERS:
            self.assertEqual(1, counts.get(side + "_hypothesis_total"))
        self.assertEqual(1, counts.get("project_hypothesis_match"))
        self.assertEqual(1, counts.get("personal_hypothesis_unmeasured"))

    def test_wrong_semantics_are_diagnostic_even_when_the_adapters_agree(self):
        original, load = v.Client.call, v.cases
        ids = ["R01en", "N04en", "N03en", "R02ru", "R04ru", "R01ru", "U03en", "U04ru",
               "N11en", "N11ru", "N06ru", "P02en"]
        rows = load({"datasets": {}})
        queries = {rows["pairs/" + key]["query"]: key for key in ids}

        def subset(report):
            return {k: row for k, row in load(report).items() if row["query"] in queries}

        async def altered(client, name, *args, **kw):
            body = await original(client, name, *args, **kw)
            key = queries.get(kw.get("task"))
            if name == "route_task":
                if key == "R01en":
                    body["roles"] = []
                if key == "R04ru":
                    body["priority_skills"] = ["code-review"]
                if key in ("U03en", "U04ru"):
                    body["required_setup_policy"] = {}
            if name in ("route_task", "prepare_task"):
                if key == "N04en":
                    body["visual_phase"] = "none"
                if key == "N03en":
                    body["routing_decision"]["intent_mode"] = "EXPORT_PROMPT"
                if key == "R02ru":
                    body["secondary_profiles"].append("accessibility-qa")
            if name == "prepare_stage" and key == "R01ru":
                body["review_only"] = False
            if name == "prepare_stage" and key == "P02en":
                body["visual_gate"] = "APPROVAL_REQUIRED"
            if name == "prepare_stage" and key == "N11en":
                body["loaded_skills"][0]["name"] = "implementation"
            if name == "prepare_task" and key == "N11ru":
                body["loaded_roles"][0]["name"] = "implementer"
            if name == "prepare_task" and key == "N06ru":
                body["loaded_skills"][0]["name"] = "code-review"
            return body

        with patch.object(v, "cases", subset), patch.object(v.Client, "call", altered):
            code, report = self.invoke("--mode", "diagnostic")
        self.assertEqual(0, code, report["technical"])
        for key in ids:
            for side in v.SERVERS:
                with self.subTest(key=key, side=side):
                    # Only Personal has prepare_task. Its bad load must not penalize Project.
                    expected = side == "project" and key in ("N11ru", "N06ru")
                    self.assertIs(report["rows"]["pairs/" + key][side]["hypothesis_match"], expected)
