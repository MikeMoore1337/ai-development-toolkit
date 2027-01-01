"""Offline behavioral gates for UX/UI Design Orchestra; no external agents called."""
from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("design_orchestra", ROOT / "scripts/validate_ux_ui_orchestra.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class DesignOrchestraTests(unittest.TestCase):
    def setUp(self):
        self.good = json.loads((ROOT / "fixtures/ux_ui_orchestra_valid.json").read_text(encoding="utf-8"))

    def assert_bad(self, fragment, item):
        self.assertTrue(any(fragment in err for err in checker.validate(item)), checker.validate(item))

    def test_emil_originals_pinned_and_selectively_routed(self):
        source = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
        pin = "715c1807e08c497cfd1dc4feb450a2a3300ef2a9"
        self.assertEqual(pin, source["source_revision_pins"]["emilkowalski/skills"])
        orchestra = ROOT / ".agents/skills/ux-ui-design-orchestra"
        guide = (orchestra / "references/EMIL_ORIGINAL_SKILLS.md").read_text(encoding="utf-8")
        self.assertIn(pin, guide)
        self.assertIn("MIT", guide)
        upstream = (
            "emil-design-eng", "animate", "animate-expo", "review-animations",
            "improve-animations", "find-animation-opportunities",
            "remove-animations", "choreograph", "animation-performance",
            "animation-vocabulary", "apple-design", "gestures", "write-swift",
            "pick-ui-library", "prototype", "mobile-native", "break-ui", "ask-sonner",
        )
        for name in upstream:
            with self.subTest(name=name):
                self.assertIn("`" + name + "`", guide)

    def test_emil_source_receipts_and_upstream_opt_out_respected(self):
        orchestra = ROOT / ".agents/skills/ux-ui-design-orchestra"
        guide = (orchestra / "references/EMIL_ORIGINAL_SKILLS.md").read_text(encoding="utf-8")
        for name in ("review-animations", "prototype", "pick-ui-library"):
            self.assertIn("`" + name + "` | **Explicit invocation only**", guide)
        for value in ("REFERENCE_ONLY", "FILES_PRESENT_UNATTESTED", "LOADED",
                      "INVOKED", "ALL_THREE", "implement-approved",
                      "disable-model-invocation: true",
                      "NATIVE_CLIENT_E2E_NOT_VERIFIED"):
            self.assertIn(value, guide)
        self.assertIn("without permission", guide)

    def test_emil_originals_linked_by_existing_orchestra_and_bilingual_guides(self):
        orchestra = ROOT / ".agents/skills/ux-ui-design-orchestra"
        for path in ("SKILL.md", "references/SPECIALISTS.md", "references/WORKFLOW.md"):
            self.assertIn("EMIL_ORIGINAL_SKILLS.md",
                          (orchestra / path).read_text(encoding="utf-8"))
        for path in ("docs/UX_UI_DESIGN.md", "docs/ru/UX_UI_DESIGN.md"):
            body = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn("EMIL_ORIGINAL_SKILLS.md", body)
            self.assertIn("715c1807e08c497cfd1dc4feb450a2a3300ef2a9", body)

    def test_emil_source_reachable_through_live_chatgpt_design_source_set(self):
        data = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
        source = ".agents/skills/ux-ui-design-orchestra/references/EMIL_ORIGINAL_SKILLS.md"
        self.assertIn(source, data["chatgpt_personal_live"]["source_sets"]["ui-orchestra"])
        plugin = (ROOT / "integrations/chatgpt-plugin/ai-development-toolkit/skills/toolkit-ui-review/SKILL.md")
        text = plugin.read_text(encoding="utf-8")
        self.assertIn(source, text)
        self.assertIn("disable-model-invocation: true", text)
        self.assertIn("ALL_THREE", text)

    def test_original_three_skill_invocation_gates(self):
        good = self.with_rendered_comparison(self.load_three_directions())
        good["gate"] = "AWAITING_VISUAL_APPROVAL"
        good["proposal"].update(visual_status="RENDERED",
                                artifact_refs=["desktop.png", "mobile.png"])
        good["original_design_skills"] = {"mode": "ALL_THREE", "invocations": []}
        self.assert_bad("exactly three receipts", good)
        good["original_design_skills"]["invocations"] = [
            {"name": name, "status": "NOT_VERIFIED", "loaded": False}
            for name in checker.ORIGINALS
        ]
        self.assert_bad("all-three approval requires", good)
        for item in good["original_design_skills"]["invocations"]:
            item.update(status="INVOKED", loaded=True,
                        source_revision="a" * 40,
                        invocation_evidence="observed client trace")
        self.assert_bad("native execution receipt", good)
        receipts = {
            "impeccable": ("concept-seed", "impeccable concept-seed --scope direction --mode operate"),
            "design-taste-frontend": ("draw-app", "node draw.mjs --app --kind builder"),
            "ui-ux-pro-max": ("design-system", "py -3 search.py travel --design-system"),
        }
        for item in good["original_design_skills"]["invocations"]:
            stage, command = receipts[item["name"]]
            item["native_execution"] = [{
                "stage": stage,
                "command": command,
                "exit_code": 0,
                "executor": "isolated test runner",
                "tool_result_ref": "synthetic-tool-result-123",
                "output": "synthetic original output, not live invocation evidence",
            }]
        self.assertEqual([], checker.validate(good))
        missing = good["original_design_skills"]["invocations"][0]
        original = missing.pop("native_execution")
        self.assert_bad("native execution receipt", good)
        missing["native_execution"] = original
        original[0]["exit_code"] = 1
        self.assert_bad("no successful native execution", good)
        original[0]["exit_code"] = 0
        original[0]["command"] = "echo impeccable concept-seed --scope direction"
        self.assert_bad("non-executing probe", good)
        original[0]["command"] = receipts["impeccable"][1]
        self.assertEqual([], checker.validate(good))
        good["original_design_skills"]["invocations"][0]["invocation_evidence"] = ""
        self.assert_bad("invocation lacks", good)
        good["original_design_skills"]["invocations"][0]["invocation_evidence"] = "observed"
        good["original_design_skills"]["invocations"][2]["name"] = "impeccable"
        self.assert_bad("unknown or duplicate", good)

    def test_previews_and_help_cannot_be_relabelled_as_native_execution(self):
        for name, stage, command in (
            ("impeccable", "concept-seed", "impeccable concept-seed --help"),
            ("ui-ux-pro-max", "design-system", "python search.py --design-system -h"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --app --list kinds"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --app --options 3"),
            ("design-taste-frontend", "draw-page", "node draw.mjs --sector food --options=3"),
            ("design-taste-frontend", "draw-page", "node draw.mjs --sector restaurant --photos list"),
            ("design-taste-frontend", "draw-page", "node draw.mjs --sector restaurant --site aww-pp-neue-montreal"),
            ("design-taste-frontend", "draw-page", "node draw.mjs --sector restaurant --alternatives features"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --sector restaurant --photos list --out ./booking--app"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --sector restaurant --out ./booking--app"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --app --photos list"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --app --site aww-pp-neue-montreal"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --app --alternatives features"),
            ("design-taste-frontend", "draw-page", "node draw.mjs --app --kind builder --out ./x--sector"),
            ("design-taste-frontend", "draw-page", "node draw.mjs --app --sector restaurant"),
            ("design-taste-frontend", "draw-app", "node draw.mjs.old --app --kind builder"),
            ("design-taste-frontend", "draw-app", 'node draw.mjs --brief "booking --app demo"'),
        ):
            with self.subTest(command=command):
                row = {"native_execution": [{
                    "stage": stage, "command": command, "exit_code": 0,
                    "executor": "synthetic", "tool_result_ref": "synthetic-result",
                    "output": "probe only",
                }]}
                errors = checker.validate_native_receipt(name, row, "create-design")
                self.assertIn(f"{name}: required original design stage has no successful native execution", errors)

    def test_native_stage_belongs_to_executed_program(self):
        cases = (
            ("design-taste-frontend", "draw-app", "node inspect.mjs draw.mjs --app"),
            ("design-taste-frontend", "draw-page", 'node other.mjs "/tools/draw.mjs" --sector restaurant'),
            ("design-taste-frontend", "draw-app", 'node -e "console.log(1)" draw.mjs --app'),
            ("design-taste-frontend", "draw-app", "node --check draw.mjs --app"),
            ("design-taste-frontend", "draw-app", "node --import=/tools/draw.mjs --app"),
            ("design-taste-frontend", "draw-app", "draw.mjs.exe --app"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --helpful ; echo --app"),
            ("impeccable", "concept-seed", "impeccable context concept-seed"),
            ("impeccable", "concept-seed", "other impeccable concept-seed"),
            ("ui-ux-pro-max", "design-system", "python inspect.py search.py --design-system"),
            ("ui-ux-pro-max", "design-system", 'python search.py "booking --design-system sample"'),
            ("ui-ux-pro-max", "design-system", "python search.py travel # --design-system"),
            ("ui-ux-pro-max", "design-system", "python search.py travel\necho --design-system"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --sector travel\r\necho --app"),
            ("design-taste-frontend", "draw-app", "node draw.mjs --brief C# --app --options 3"),
        )
        for name, stage, command in cases:
            with self.subTest(command=command):
                record = dict(command=command, stage=stage, exit_code=0, output="sample",
                              executor="synthetic", tool_result_ref="synthetic-result")
                errors = checker.validate_native_receipt(name, {"native_execution": [record]}, "create-design")
                self.assertIn(f"{name}: required original design stage has no successful native execution", errors)

    def test_taste_stage_uses_exact_arguments_with_quoted_paths(self):
        for stage, command in (
            ("draw-app", r'& "C:\Program Files\node.exe" "C:\Taste Folder\draw.mjs" --app'),
            ("draw-app", 'node --no-warnings ./draw.mjs --app --brief "cafe ; seats & drinks"'),
            ("draw-app", 'node draw.mjs --brief "table # 1" --app # --options 3'),
            ("draw-app", 'node draw.mjs --brief C# --app'),
            ("draw-app", r'node "C:\Taste Folder\draw.mjs" --app --kind builder --out ./demo--site'),
            ("draw-page", 'node "/Taste Folder/draw.mjs" --sector restaurant --brief "app --app preview"'),
        ):
            with self.subTest(stage=stage):
                row = {"native_execution": [{
                    "stage": stage, "command": command, "exit_code": 0,
                    "executor": "synthetic", "tool_result_ref": "synthetic-result",
                    "output": "direction sheet",
                }]}
                self.assertEqual([], checker.validate_native_receipt("design-taste-frontend", row, "create-design"))
                options = dict(row["native_execution"][0], stage="draw-options",
                               command="node draw.mjs --app --options 3")
                row["native_execution"].insert(0, options)
                self.assertEqual([], checker.validate_native_receipt("design-taste-frontend", row, "create-design"))
                self.assertTrue(checker.validate_native_receipt(
                    "design-taste-frontend", {"native_execution": [options]}, "create-design"))

    def test_taste_flags_inside_assignment_quotes_do_not_change_the_stage(self):
        for original, wrong, command in (
            ('draw-page', 'draw-app', 'node draw.mjs --sector restaurant --brief="booking --app demo"'),
            ('draw-page', 'draw-app', "node draw.mjs --sector restaurant --brief='booking --app --help demo'"),
            ('draw-page', 'draw-app', r'node C:\Taste\draw.mjs --sector restaurant --brief="a --options 2"'),
            ('draw-app', 'draw-page', 'node draw.mjs --app --kind commerce --brief="foo --site --sector bar"'),
        ):
            with self.subTest(command=command):
                record = dict(command=command, stage=original, exit_code=0, output="direction sheet",
                              executor="synthetic", tool_result_ref="synthetic-result")
                def errors(**changes):
                    return checker.validate_native_receipt(
                        "design-taste-frontend", {"native_execution": [{**record, **changes}]}, "create-design")
                self.assertEqual(errors(), [])
                self.assertTrue(errors(stage=wrong))
                self.assertTrue(errors(command=command + " --options 2"))
                self.assertTrue(errors(command=command + ' --out="unterminated'))

    def test_all_three_finished_requires_real_review_receipt(self):
        good = self.with_rendered_comparison(self.load_three_directions())
        good["mode"] = "implement-approved"
        good["gate"] = "IMPLEMENTED_NOT_RELEASED"
        good["changed_ui"] = True
        good["owner_approval_evidence"] = "specific approved design version B"
        good["implementation"]["status"] = "IMPLEMENTED"
        good["original_design_skills"] = {"mode": "ALL_THREE", "invocations": []}
        commands = {
            "impeccable": ("concept-seed", "impeccable concept-seed --scope direction"),
            "design-taste-frontend": ("draw-app", "node draw.mjs --app --kind builder"),
            "ui-ux-pro-max": ("design-system", "python search.py travel --design-system"),
        }
        for name in checker.ORIGINALS:
            stage, command = commands[name]
            good["original_design_skills"]["invocations"].append({
                "name": name, "status": "INVOKED", "loaded": True,
                "source_revision": "a" * 40, "invocation_evidence": "synthetic",
                "native_execution": [{
                    "stage": stage, "command": command, "exit_code": 0,
                    "executor": "isolated synthetic test", "tool_result_ref": "fixture-trace-1",
                    "output": "fixture output only",
                }],
            })
        self.assert_bad("finish-review", good)
        good["impeccable_finish_review"] = {
            "mode": "INLINE_DEGRADED", "disposition": "ship",
            "tool_result_ref": "fixture-review-trace", "output_ref": "fixture-review-output",
        }
        good["verdict"] = "PASS"
        self.assert_bad("must be labeled DEGRADED", good)
        good["verdict"] = "DEGRADED"
        self.assertEqual([], checker.validate(good))
        good["impeccable_finish_review"]["disposition"] = "fix"
        self.assert_bad("unresolved Impeccable finish-review", good)

    def native_scope_exclusion_report(self):
        """Synthetic claims for validation only; no original skill is run."""
        report = copy.deepcopy(self.good)
        report["original_design_skills"] = {
            "mode": "ALL_THREE",
            "invocations": [
                {"name": name, "status": "INVOKED", "loaded": True,
                 "source_revision": "a" * 40,
                 "invocation_evidence": "synthetic invocation claim for structural testing"}
                for name in checker.ORIGINALS
            ],
        }
        report["original_design_skills"]["invocations"][1] = {
            "name": "design-taste-frontend",
            "status": "NOT_APPLICABLE_NATIVE_SCOPE",
            "loaded": True,
            "source_revision": "a" * 40,
            "applicability_reason": "Native scope excludes app dashboards; this target is a dashboard.",
            "applicability_source": "skills/taste-skill/SKILL.md",
        }
        return report

    def test_original_native_scope_exclusion_allows_nonapproval_receipt(self):
        for gate in ("VISUAL_PACKAGE_MISSING", "NEEDS_DESIGN_REVISION", "AUDIT_COMPLETE"):
            with self.subTest(gate=gate):
                report = self.native_scope_exclusion_report()
                report["gate"] = gate
                self.assertEqual([], checker.validate(report))
                row = report["original_design_skills"]["invocations"][1]
                for empty_evidence in (None, ""):
                    row["invocation_evidence"] = empty_evidence
                    self.assertEqual([], checker.validate(report))

    def test_original_native_scope_exclusion_requires_loaded_source_and_details(self):
        invalid_values = {
            "loaded": (None, False, 0, 1, "true", [], {}),
            "source_revision": (None, False, 40, [], {}, "", " ",
                                "a" * 39, "a" * 41, "g" * 40),
            "applicability_reason": (None, False, 1, [], {}, "", " \t\n"),
            "applicability_source": (None, False, 1, [], {}, "", " \t\n"),
        }
        for field, values in invalid_values.items():
            with self.subTest(field=field, missing=True):
                report = self.native_scope_exclusion_report()
                del report["original_design_skills"]["invocations"][1][field]
                self.assert_bad("native-scope exclusion lacks", report)
            for value in values:
                with self.subTest(field=field, value=value):
                    report = self.native_scope_exclusion_report()
                    report["original_design_skills"]["invocations"][1][field] = value
                    self.assert_bad("native-scope exclusion lacks", report)

    def test_original_native_scope_exclusion_cannot_claim_invocation(self):
        for evidence in ("synthetic trace", " ", True, False, 0, 1, [], {},
                         ["trace"], {"trace": "synthetic"}):
            with self.subTest(evidence=evidence):
                report = self.native_scope_exclusion_report()
                report["original_design_skills"]["invocations"][1]["invocation_evidence"] = evidence
                self.assert_bad("native-scope exclusion cannot claim invocation evidence", report)

    def test_original_native_scope_exclusion_blocks_all_approval_gates(self):
        for gate in ("AWAITING_VISUAL_APPROVAL", "OWNER_ACCEPTED", "IMPLEMENTED_NOT_RELEASED"):
            with self.subTest(gate=gate):
                report = self.native_scope_exclusion_report()
                report.update(gate=gate, mode="implement-approved",
                              owner_approval_evidence="synthetic approval claim for structural testing")
                if gate == "IMPLEMENTED_NOT_RELEASED":
                    report["implementation"]["status"] = "IMPLEMENTED"
                    report["changed_ui"] = True
                errors = checker.validate(report)
                self.assertIn("all-three approval requires three actual invocations", errors)
                self.assertIn("impeccable: invocation lacks native execution receipt", errors)
                self.assertIn("ui-ux-pro-max: invocation lacks native execution receipt", errors)

    def test_original_presence_is_not_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            self.assertTrue(all(row["status"] == "MISSING"
                                for row in checker.inspect_originals(target)))
            for name in checker.ORIGINALS:
                root = target / ".agents" / "skills" / name
                (root / "scripts").mkdir(parents=True)
                (root / "SKILL.md").write_text(
                    f"---\nname: {name}\ndescription: test\n---\n",
                    encoding="utf-8")
            found = checker.inspect_originals(target)
            self.assertTrue(all(row["status"] == "FILES_PRESENT_UNATTESTED"
                                for row in found))
            self.assertEqual(64, len(found[0]["local_tree_sha256"]))
            (target / ".agents" / "skills" / "ui-ux-pro-max" / "SKILL.md").write_text(
                "---\nname: wrong\n---\n", encoding="utf-8")
            self.assertEqual("INCOMPLETE", checker.inspect_originals(target)[2]["status"])

    def test_valid_read_only_default(self):
        self.assertEqual([], checker.validate(self.good))
        manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertIn("ux-ui-design-orchestra", manifest["extension_skills"])
        self.assertEqual("ux-ui-design-orchestra", manifest["profiles"]["ui-orchestra"][0])
        self.assertNotIn("ux-ui-design-orchestra", manifest["profiles"]["general"])

    def test_new_design_can_use_native_skill_workflow_without_legacy_quality_form(self):
        payload = self.load_three_directions()
        self.assertEqual([], checker.validate(payload))
        del payload["design_quality"]
        self.assertEqual([], checker.validate(payload))

    def test_cards_hero_and_gradient_are_never_banned_by_structure(self):
        payload = self.load_three_directions()
        payload["design_quality"]["generic_template_risks"] = [
            "large hero", "product cards", "neon gradient", "large hero"]
        self.assertEqual([], checker.validate(payload))
        payload["design_quality"]["generic_template_risks"] = []
        self.assertEqual([], checker.validate(payload))
        payload["design_quality"]["generic_template_risks"] = [None]
        self.assert_bad("optional template observations", payload)

    def test_art_direction_assessment_does_not_forbid_user_review(self):
        payload = self.load_three_directions()
        payload["proposal"].update(visual_status="RENDERED", artifact_refs=["demo:mobile"])
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        payload["design_quality"]["quality_status"] = "NEEDS_DESIGN_REVISION"
        self.assertEqual([], checker.validate(payload))

    def test_mandatory_orchestra_before_generic_frontend_in_source(self):
        skill = (ROOT / ".agents/skills/ux-ui-design-orchestra/SKILL.md").read_text(encoding="utf-8")
        workflow = (ROOT / ".agents/skills/ux-ui-design-orchestra/references/WORKFLOW.md").read_text(encoding="utf-8")
        for doc in (ROOT / "AGENT_START.md", ROOT / "AGENT_START.ru.md"):
            text = doc.read_text(encoding="utf-8")
            self.assertIn("ORCHESTRA_SOURCE_UNAVAILABLE", text)
            self.assertIn("ux-ui-design-orchestra", text)
        self.assertIn("primary coordinator", skill)
        self.assertIn("Mandatory routing precedence", workflow)
        self.assertIn("Tool-native creative freedom", skill)
        self.assertIn("create-design", workflow)

    def test_ui_policy_follows_native_tools_without_style_bans(self):
        required = {
            ".agents/skills/ux-ui-design-orchestra/SKILL.md": "Tool-native creative freedom",
            ".agents/skills/ux-ui-design-orchestra/references/CREATE_DESIGN.md": "Tool-native creative freedom",
            ".agents/skills/ux-ui-design-orchestra/references/WORKFLOW.md": "Tool-native creative freedom",
            ".agents/skills/ux-ui-design-orchestra/references/SPECIALISTS.md": "Tool-native creative freedom",
            "AGENT_START.md": "Tool-native creative freedom",
            "AGENT_START.ru.md": "Свобода UI/UX",
            "docs/UX_UI_DESIGN.md": "Tool-native creative freedom",
            "docs/ru/UX_UI_DESIGN.md": "Свобода UI/UX",
            "integrations/chatgpt-plugin/ai-development-toolkit/skills/toolkit-ui-review/SKILL.md": "Tool-native creative freedom",
        }
        for path, expectation in required.items():
            with self.subTest(path=path):
                text = (ROOT / path).read_text(encoding="utf-8")
                self.assertIn(expectation, text)

    def load_three_directions(self):
        return json.loads((ROOT / "fixtures/ux_ui_orchestra_create_design_valid.json").read_text(encoding="utf-8"))

    def with_rendered_comparison(self, payload):
        """Synthetic declaration only: reference strings are not real rendered images."""
        directions = payload["design_exploration"]["directions"]
        layouts = (
            ["immersive_training", "class_index", "coach_story"],
            ["location_map", "visitor_guide", "first_class_picker"],
            ["equipment_spec", "session_filter", "coach_credentials"],
        )
        payload["design_exploration"]["visual_comparison"] = {
            "status": "RENDERED",
            "frames": [
                {"direction_id": direction["id"], "evidence_id": f"W{i}",
                 "layout_signature": layouts[i]}
                for i, direction in enumerate(directions)
            ],
        }
        payload["evidence"] = [
            {"id": f"W{i}", "status": "RENDERED",
             "artifact_ref": f"synthetic:frame-{i}.svg",
             "route": "SYNTHETIC_WIREFRAME",
             "viewport": "420x700",
             "provenance": "synthetic declaration for structural testing; no real rendering"}
            for i in range(3)
        ]
        payload["proposal"].update(visual_status="RENDERED", artifact_refs=[
            "synthetic:winner-desktop.png", "synthetic:winner-mobile.png"])
        return payload

    def test_user_review_does_not_require_three_sketches(self):
        payload = self.load_three_directions()
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        payload["proposal"].update(visual_status="RENDERED", artifact_refs=["mobile.png"])
        self.assertEqual([], checker.validate(payload))
        self.assertEqual([], checker.validate(self.with_rendered_comparison(payload)))

    def test_optional_visual_comparison_cannot_claim_unrendered_frames(self):
        payload = self.load_three_directions()
        del payload["design_exploration"]["visual_comparison"]
        self.assertEqual([], checker.validate(payload))
        payload = self.load_three_directions()
        payload["design_exploration"]["visual_comparison"]["frames"] = [
            {"direction_id": "training-editorial", "evidence_id": "fake"}]
        self.assert_bad("missing visual comparison cannot claim frames", payload)

    def test_three_real_evidence_declarations_are_required(self):
        payload = self.with_rendered_comparison(self.load_three_directions())
        self.assertEqual([], checker.validate(payload))
        payload["evidence"][0]["status"] = "SOURCE_ONLY"
        self.assert_bad("missing rendered evidence", payload)

    def test_comparison_checks_evidence_not_composition_style(self):
        payload = self.with_rendered_comparison(self.load_three_directions())
        payload["design_exploration"]["visual_comparison"]["frames"].pop()
        self.assert_bad("rendered comparison frames must match", payload)
        payload = self.with_rendered_comparison(self.load_three_directions())
        frames = payload["design_exploration"]["visual_comparison"]["frames"]
        frames[1]["layout_signature"] = frames[0]["layout_signature"]
        self.assertEqual([], checker.validate(payload))
        frames[1]["direction_id"] = "training-editorial"
        self.assert_bad("frame directions/evidence inconsistent", payload)

    def test_visual_comparison_cannot_reuse_unsegmented_capture_or_inconsistent_scale(self):
        payload = self.with_rendered_comparison(self.load_three_directions())
        payload["evidence"][1]["artifact_ref"] = payload["evidence"][0]["artifact_ref"]
        self.assert_bad("reuses same unsegmented artifact", payload)
        payload = self.with_rendered_comparison(self.load_three_directions())
        payload["evidence"][2]["viewport"] = "960x1200"
        self.assert_bad("matching viewport scale", payload)

    def test_mobile_only_design_can_request_visual_review(self):
        payload = self.with_rendered_comparison(self.load_three_directions())
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        payload["proposal"]["artifact_refs"] = ["only-mobile.png"]
        self.assertEqual([], checker.validate(payload))
        payload["proposal"]["artifact_refs"] = []
        self.assert_bad("visual review requires actual referenced design previews", payload)

    def test_number_of_directions_is_not_imposed_on_upstream_tools(self):
        payload = self.load_three_directions()
        self.assertEqual([], checker.validate(payload))
        del payload["design_exploration"]
        self.assertEqual([], checker.validate(payload))
        payload = self.load_three_directions()
        exploration = payload["design_exploration"]
        exploration["directions"] = exploration["directions"][:1]
        exploration["rejections"] = []
        exploration["visual_comparison"] = {"status": "MISSING", "frames": []}
        self.assertEqual([], checker.validate(payload))
        exploration["directions"] = []
        self.assert_bad("nonempty list", payload)

    def test_multiple_variants_can_share_composition_and_palette(self):
        payload = self.load_three_directions()
        concepts = payload["design_exploration"]["directions"]
        concepts[1]["composition"] = concepts[0]["composition"]
        concepts[2]["information_architecture"] = concepts[0]["information_architecture"]
        self.assertEqual([], checker.validate(payload))

    def test_selected_direction_and_rejection_ids_are_consistent(self):
        payload = self.load_three_directions()
        payload["design_exploration"]["selected_id"] = "does-not-exist"
        self.assert_bad("selected direction missing", payload)
        payload = self.load_three_directions()
        payload["design_exploration"]["rejections"][0]["id"] = "training-editorial"
        self.assert_bad("rejected IDs invalid", payload)

    def test_invalid_selected_id_fails_closed_without_exception(self):
        payload = self.load_three_directions()
        for malformed in ([], {}, 42, None):
            with self.subTest(malformed=malformed):
                payload["design_exploration"]["selected_id"] = malformed
                self.assert_bad("selected direction missing", payload)

    def test_cross_domain_swap_heuristic_never_bans_a_design(self):
        payload = self.with_rendered_comparison(self.load_three_directions())
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        swap = payload["design_exploration"]["cross_domain_swap_test"]
        swap["would_require_structural_redesign"] = False
        self.assertEqual([], checker.validate(payload))
        swap["would_require_structural_redesign"] = "forbidden"
        self.assert_bad("optional swap-test declaration invalid", payload)

    def test_self_declared_revision_need_does_not_block_owner_feedback(self):
        payload = self.load_three_directions()
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        payload["proposal"].update(visual_status="RENDERED", artifact_refs=["desktop.png"])
        payload["design_exploration"]["status"] = "NEEDS_REVISION"
        self.assertEqual([], checker.validate(payload))

    def test_explicitly_requested_comparison_is_respected_without_forcing_three(self):
        payload = copy.deepcopy(self.good)
        payload["design_exploration_required"] = True
        self.assert_bad("explicitly requested design exploration is missing", payload)
        payload["design_exploration"] = self.load_three_directions()["design_exploration"]
        self.assertEqual([], checker.validate(payload))

    def test_unrelated_approved_small_fix_remains_exempt(self):
        payload = copy.deepcopy(self.good)
        self.assertEqual([], checker.validate(payload))

    def test_new_design_text_only_requires_visual_package(self):
        payload = json.loads((ROOT / "fixtures/ux_ui_orchestra_create_design_valid.json").read_text(encoding="utf-8"))
        self.assertEqual([], checker.validate(payload))
        payload["changed_ui"] = True
        self.assert_bad("no UI changes", payload)

    def test_visual_approval_still_requires_a_real_preview_declaration(self):
        payload = self.load_three_directions()
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        self.assert_bad("visual review requires actual referenced design previews", payload)
        payload["proposal"]["visual_status"] = "RENDERED"
        payload["proposal"]["artifact_refs"] = ["artifact:mobile"]
        self.assertEqual([], checker.validate(payload))

    def test_new_design_cannot_claim_existing_ui_audit(self):
        payload = json.loads((ROOT / "fixtures/ux_ui_orchestra_create_design_valid.json").read_text(encoding="utf-8"))
        payload["gate"] = "AUDIT_COMPLETE"
        self.assert_bad("cannot claim completed UI audit", payload)

    def test_no_more_than_three_workstreams(self):
        payload = copy.deepcopy(self.good)
        payload["workers"] = [{"name": str(i), "execution": "SEQUENTIAL", "source_status": "REFERENCE_ONLY"} for i in range(4)]
        self.assert_bad("too many workstreams", payload)

    def test_existing_audit_flow_is_preserved(self):
        self.assertEqual([], checker.validate(self.good))

    def test_claimed_edit_in_audit_is_rejected(self):
        p = copy.deepcopy(self.good)
        p["changed_ui"] = True
        self.assert_bad("no UI changes", p)

    def test_premature_implementation_is_rejected(self):
        p = copy.deepcopy(self.good)
        p["implementation"]["status"] = "IMPLEMENTED"
        self.assert_bad("must not claim implementation", p)

    def test_forged_owner_acceptance_is_rejected(self):
        p = copy.deepcopy(self.good)
        p["gate"] = "OWNER_ACCEPTED"
        self.assert_bad("cannot claim owner acceptance", p)

    def test_untraced_fake_agent_is_rejected(self):
        p = copy.deepcopy(self.good)
        p["workers"][0]["execution"] = "ACTUAL_SUBAGENT"
        self.assert_bad("missing actual trace", p)

    def test_sequential_is_not_concurrent(self):
        p = copy.deepcopy(self.good)
        p["observed_peak_workers"] = 3
        self.assert_bad("parallel claim without subagents", p)

    def test_rendered_claim_requires_artifact(self):
        p = copy.deepcopy(self.good)
        p["evidence"][0]["status"] = "RENDERED"
        self.assert_bad("rendered claim lacks proof details", p)

    def test_observed_defect_needs_evidence(self):
        p = copy.deepcopy(self.good)
        p["findings"][0]["status"] = "OBSERVED"
        self.assert_bad("observed without evidence", p)

    def test_unknown_evidence_rejected(self):
        p = copy.deepcopy(self.good)
        p["findings"][0]["evidence_ids"] = ["E-does-not-exist"]
        self.assert_bad("invalid evidence refs", p)

    def test_rendered_proposal_requires_file(self):
        p = copy.deepcopy(self.good)
        p["proposal"]["visual_status"] = "RENDERED"
        self.assert_bad("rendered visuals without artifacts", p)

    def test_implementation_needs_explicit_owner_record(self):
        p = copy.deepcopy(self.good)
        p["mode"] = "implement-approved"
        p["gate"] = "IMPLEMENTED_NOT_RELEASED"
        self.assert_bad("owner approval evidence", p)

    def test_inactive_skill_cannot_masquerade_as_agent(self):
        p = copy.deepcopy(self.good)
        p["workers"][0].update(execution="GENERIC_SUBAGENT", source_status="UNAVAILABLE", trace="spawn 1")
        self.assert_bad("unavailable skill", p)


    def test_visual_baseline_is_preserved_with_separate_reviews(self):
        payload = self.load_three_directions()
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        payload["proposal"].update(visual_status="RENDERED", artifact_refs=["mango:new-mobile.png"])
        payload["prior_visual_baseline"] = True
        self.assert_bad("prior preferred visual baseline needs lineage", payload)
        payload["visual_lineage"] = {
            "baseline": {"version": "mango-preferred-v1",
                         "status": "USER_PREFERRED",
                         "artifact_refs": ["mango:original-desktop.png", "mango:original-mobile.png"],
                         "strengths": ["Rich fruit photography", "Editorial typography"]},
            "candidate": {"version": "mango-candidate-v2",
                          "artifact_refs": ["mango:new-mobile.png"]},
            "visual_review": {"status": "REVIEWED", "comparisons": [
                {"aspect": "composition", "assessment": "CHANGED",
                 "observation": "The new layout loses the original focal photograph."},
                {"aspect": "usability", "assessment": "UNCERTAIN",
                 "observation": "Comparative buyer testing was not performed."}]},
            "technical_review": {"status": "PASS", "evidence": "synthetic:responsive-check"},
            "recommendation": "KEEP_BASELINE",
            "owner_decision": "PENDING",
        }
        self.assertEqual([], checker.validate(payload))
        payload["visual_lineage"]["visual_review"] = {"status": "NOT_REVIEWED", "comparisons": []}
        payload["visual_lineage"]["recommendation"] = "PROPOSE_CANDIDATE"
        self.assert_bad("candidate replacement needs observed visual comparison", payload)
        payload["visual_lineage"]["recommendation"] = "UNDECIDED"
        self.assertEqual([], checker.validate(payload))
        payload["visual_lineage"]["owner_decision"] = "APPROVE_CANDIDATE"
        self.assert_bad("cannot claim owner approved candidate", payload)

    def test_technical_pass_is_not_artistic_certification(self):
        payload = self.load_three_directions()
        payload["gate"] = "AWAITING_VISUAL_APPROVAL"
        payload["proposal"].update(visual_status="RENDERED", artifact_refs=["mango:mobile.png"])
        payload["visual_lineage"] = {
            "baseline": {"version": "owner-v1", "status": "OWNER_ACCEPTED",
                         "artifact_refs": ["mango:original.png"], "strengths": ["Distinctive composition"]},
            "candidate": {"version": "candidate-v2", "artifact_refs": ["mango:mobile.png"]},
            "visual_review": {"status": "NOT_REVIEWED", "comparisons": []},
            "technical_review": {"status": "PASS", "evidence": "synthetic:ci-green"},
            "recommendation": "UNDECIDED", "owner_decision": "PENDING",
        }
        self.assertEqual([], checker.validate(payload))
        payload["visual_lineage"]["technical_review"]["evidence"] = ""
        self.assert_bad("technical PASS needs", payload)

    def test_preferred_artifact_claims_cannot_be_empty_or_forged(self):
        payload = self.load_three_directions()
        payload["visual_lineage"] = {
            "baseline": {"version": "old", "status": "USER_PREFERRED",
                         "artifact_refs": ["old.png"], "strengths": ["Strong imagery"]},
            "candidate": {"version": "new", "artifact_refs": ["new.png"]},
            "visual_review": {"status": "REVIEWED", "comparisons": [
                {"aspect": "imagery", "assessment": "PRESERVED",
                 "observation": "The same composition is retained."}]},
            "technical_review": {"status": "NOT_VERIFIED"},
            "recommendation": "REFINE_BASELINE", "owner_decision": "PENDING",
        }
        self.assertEqual([], checker.validate(payload))
        payload["visual_lineage"]["baseline"]["artifact_refs"] = []
        self.assert_bad("baseline artifact references missing", payload)
        payload["visual_lineage"]["baseline"]["artifact_refs"] = ["old.png"]
        payload["visual_lineage"]["visual_review"]["comparisons"][0]["observation"] = ""
        self.assert_bad("observation missing", payload)



    def test_malformed_visual_lineage_values_are_refused_without_exception(self):
        valid = self.load_three_directions()
        valid["visual_lineage"] = {
            "baseline": {"version": "v1", "status": "USER_PREFERRED",
                         "artifact_refs": ["sample:v1"], "strengths": ["Strong imagery"]},
            "candidate": {"version": "v2", "artifact_refs": ["sample:v2"]},
            "visual_review": {"status": "REVIEWED", "comparisons": [
                {"aspect": "layout", "assessment": "CHANGED", "observation": "Different photo hierarchy"}]},
            "technical_review": {"status": "PASS", "evidence": "synthetic:viewport"},
            "recommendation": "UNDECIDED", "owner_decision": "PENDING",
        }
        self.assertEqual([], checker.validate(valid))
        paths = [
            ("baseline", "status"),
            ("visual_review", "status"),
            ("technical_review", "status"),
            ("recommendation", None),
            ("owner_decision", None),
        ]
        for container, field in paths:
            for malformed in ([], {}, 4, None):
                payload = copy.deepcopy(valid)
                if field is None:
                    payload["visual_lineage"][container] = malformed
                else:
                    payload["visual_lineage"][container][field] = malformed
                with self.subTest(container=container, field=field, malformed=malformed):
                    self.assertNotEqual([], checker.validate(payload))
        payload = copy.deepcopy(valid)
        payload["visual_lineage"]["visual_review"]["comparisons"][0]["assessment"] = []
        self.assert_bad("decision invalid", payload)
        payload = copy.deepcopy(valid)
        payload["design_quality"]["impeccable_source_status"] = []
        self.assert_bad("source status invalid", payload)

    def test_rendered_frame_malformed_evidence_is_refused_without_exception(self):
        valid = self.with_rendered_comparison(self.load_three_directions())
        for bad in ([], {}, None, 100):
            payload = copy.deepcopy(valid)
            payload["design_exploration"]["visual_comparison"]["frames"][0]["evidence_id"] = bad
            with self.subTest(bad=bad):
                self.assertNotEqual([], checker.validate(payload))
        payload = copy.deepcopy(valid)
        payload["evidence"][0]["artifact_ref"] = []
        self.assert_bad("invalid artifact reference", payload)
        payload = copy.deepcopy(valid)
        payload["evidence"][0]["viewport"] = []
        self.assert_bad("invalid viewport", payload)


if __name__ == "__main__":
    unittest.main()
