"""Cursor plugin packaging and reversible local installation contracts."""
from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
PLUGIN = REPO / "integrations" / "cursor-plugin"
MANAGER = PLUGIN / "scripts" / "manage.py"
LAUNCHER = PLUGIN / "scripts" / "launch_mcp.py"


def load_manager():
    spec = importlib.util.spec_from_file_location("adt_cursor_manage", MANAGER)
    adapter = importlib.util.module_from_spec(spec)
    with patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(adapter)
    return adapter


def isolated_profile(root):
    return dict(os.environ, HOME=str(root), USERPROFILE=str(root),
                XDG_DATA_HOME=str(root / "data"), LOCALAPPDATA=str(root / "Local"))


def local_server(root):
    server = root / "ADT MCP" / "adt_mcp.py"
    server.parent.mkdir()
    server.write_text("raise SystemExit('doctor must not start the server')\n", encoding="utf-8")
    server.with_name("adt_discovery.py").touch()
    source = root / "Toolkit source"
    source.mkdir()
    (source / "MANIFEST.json").write_text("{}", encoding="utf-8")
    return server, source


class CursorPluginContract(unittest.TestCase):
    def test_manifest_and_mcp(self):
        manifest = json.loads((PLUGIN / ".cursor-plugin" / "plugin.json").read_text(encoding="utf-8"))
        config = json.loads((PLUGIN / "mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "ai-development-toolkit")
        self.assertEqual(manifest["mcpServers"], "./mcp.json")
        self.assertEqual(set(config["mcpServers"]), {"adt-personal"})
        self.assertEqual(config["mcpServers"]["adt-personal"]["args"], ["${CURSOR_PLUGIN_ROOT}/scripts/launch_mcp.py"])
        self.assertEqual(config["mcpServers"]["adt-personal"]["type"], "stdio")
        self.assertNotIn("token", json.dumps(config).lower())
        self.assertEqual(len(list((PLUGIN / "skills").glob("*/SKILL.md"))), 4)
        self.assertEqual(len(list((PLUGIN / "commands").glob("*.md"))), 4)
        for p in (PLUGIN / "skills").glob("*/SKILL.md"):
            value = p.read_text(encoding="utf-8")
            self.assertTrue(value.startswith("---\nname: "))
            self.assertIn("\ndescription:", value)
        for p in (PLUGIN / "commands").glob("*.md"):
            self.assertIn("description:", p.read_text(encoding="utf-8"))

    def test_progressive_auto_routing_source_contract(self):
        # Static contract only: it cannot prove Cursor Agent invoked these tools.
        rule = (PLUGIN / "rules" / "adt-routing.mdc").read_text(encoding="utf-8")
        self.assertLessEqual(len(rule.encode("utf-8")), 1700)
        self.assertIn("alwaysApply: true", rule)
        self.assertIn("even without", rule)
        self.assertIn("max_skills: 1", rule)
        self.assertIn("toolkit_prepare_task", rule)
        self.assertIn("toolkit_prepare_stage", rule)
        self.assertIn("consulted_skills", rule)
        self.assertIn("toolkit_get_skill", rule)
        self.assertIn("toolkit_get_reference", rule)
        self.assertIn("opt-out", rule)
        self.assertIn("external controller", rule)
        self.assertIn("ONE authorized project", rule)
        self.assertIn("no-paid-API", rule)
        self.assertNotIn("When the task explicitly requests AI Development Toolkit", rule)
        self.assertNotIn("Call toolkit_info and toolkit_prepare_task first", rule)

        expected = ("adt-development", "adt-qa", "adt-security", "adt-ux-ui")
        for name in expected:
            skill = (PLUGIN / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("max_skills: 1", skill, name)
            self.assertIn("toolkit_prepare_stage", skill, name)
            self.assertIn("consulted_skills", skill, name)
            self.assertRegex(skill.lower(), r"(?:without|not named|even if|even when)", name)
            self.assertNotIn("when the user requests AI Development Toolkit", skill, name)
        self.assertIn("FastAPI/pytest", (PLUGIN/"skills"/"adt-qa"/"SKILL.md").read_text(encoding="utf-8"))

    def test_progressive_docs_are_explicit_about_evidence_limits(self):
        ru = (PLUGIN / "README.ru.md").read_text(encoding="utf-8")
        en = (PLUGIN / "README.md").read_text(encoding="utf-8")
        for text in (ru, en):
            self.assertIn("toolkit_prepare_task", text)
            self.assertIn("toolkit_prepare_stage", text)
            self.assertIn("max_skills=1", text)
            self.assertIn("READ_ONLY", text)
            self.assertIn("consulted_skills", text)
            self.assertIn("NOT_VERIFIED", text)
        self.assertIn("лимитов Cursor", ru)
        self.assertIn("subscription consumption", en)

    def run_manager(self, *args, source=PLUGIN, target=None, state=None, env=None):
        command = [sys.executable, str(MANAGER), *args, "--source", str(source)]
        if target:
            command.extend(["--target", str(target)])
        if state:
            command.extend(["--state-dir", str(state)])
        p = subprocess.run(command, capture_output=True, text=True, timeout=35, env=env)
        return p.returncode, json.loads(p.stdout)

    def test_install_update_rollback_and_drift(self):
        with tempfile.TemporaryDirectory() as scratch:
            home = Path(scratch)
            target = home / "plugins" / "ai-development-toolkit"
            state = home / "state"
            status, preview = self.run_manager("install", target=target, state=state)
            self.assertEqual((status, preview["status"]), (0, "PREVIEW"))
            self.assertFalse(target.exists())
            status, installed = self.run_manager("install", "--apply", target=target, state=state)
            self.assertEqual((status, installed["status"]), (0, "INSTALLED"))
            status, info = self.run_manager("status", target=target, state=state)
            self.assertEqual((status, info["status"]), (0, "MANAGED_CLEAN"))
            status, repeat = self.run_manager("update", "--apply", target=target, state=state)
            self.assertEqual((status, repeat["status"]), (0, "ALREADY_CURRENT"))
            replacement = home / "new-source"
            shutil.copytree(PLUGIN, replacement)
            (replacement / "README.md").write_text("updated help text\n", encoding="utf-8")
            status, result = self.run_manager("update", "--apply", source=replacement, target=target, state=state)
            self.assertEqual((status, result["status"]), (0, "UPDATED"))
            self.assertEqual((target / "README.md").read_text(encoding="utf-8"), "updated help text\n")
            status, result = self.run_manager("rollback", "--apply", target=target, state=state)
            self.assertEqual((status, result["status"]), (0, "RESTORED_PREVIOUS"))
            self.assertNotEqual((target / "README.md").read_text(encoding="utf-8"), "updated help text\n")
            (target / "README.md").write_text("owner edit\n", encoding="utf-8")
            status, rejected = self.run_manager("update", "--apply", target=target, state=state)
            self.assertEqual((status, rejected["status"]), (2, "BLOCKED"))
            self.assertEqual((target / "README.md").read_text(encoding="utf-8"), "owner edit\n")

    def test_unmanaged_directory_not_overwritten(self):
        with tempfile.TemporaryDirectory() as scratch:
            target = Path(scratch) / "ai-development-toolkit"
            target.mkdir()
            sentinel = target / "owner.txt"
            sentinel.write_text("keep", encoding="utf-8")
            status, body = self.run_manager("install", "--apply", target=target, state=Path(scratch) / "state")
            self.assertEqual((status, body["status"]), (2, "BLOCKED"))
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")

    def test_first_install_rollback_removes_only_managed_package(self):
        with tempfile.TemporaryDirectory() as scratch:
            target = Path(scratch) / "ai-development-toolkit"
            state = Path(scratch) / "state"
            self.assertEqual(self.run_manager("install", "--apply", target=target, state=state)[0], 0)
            status, body = self.run_manager("rollback", "--apply", target=target, state=state)
            self.assertEqual((status, body["status"]), (0, "UNINSTALLED"))
            self.assertFalse(target.exists())

    def test_detects_only_compatible_global_python_registrations(self):
        adapter = load_manager()
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            config = root / ".cursor" / "mcp.json"
            config.parent.mkdir()
            args = [str(root / "ADT MCP" / "adt_mcp.py"), "--source", str(root / "Toolkit")]

            def detected(command, arguments=args, name="ai-development-toolkit", **extra):
                entry = {"command": command, "args": arguments, **extra}
                config.write_text(json.dumps({"mcpServers": {name: entry}}), encoding="utf-8")
                with patch.object(Path, "home", return_value=root):
                    return adapter.has_global_adt_mcp()

            for command in ("python", "python.exe", "py", "py.exe", "python3", "python3.exe",
                            "python3.12", str(root / "Python 3" / "python3.13")):
                with self.subTest(command=command):
                    self.assertTrue(detected(command))
            self.assertTrue(detected("py", ["-3.12", "-u", *args], type="stdio"))
            for flags in (["-X", "utf8", "-u"], ["-u", "-X", "utf8"], ["-Bu"],
                          ["-W", "ignore"], ["-Xutf8", "--"]):
                with self.subTest(flags=flags):
                    self.assertTrue(detected("python3", [*flags, *args]))
            for invalid in ("python2", "python3x", "python3.12.bak", "not-python3", "sh", None):
                with self.subTest(command=invalid):
                    self.assertFalse(detected(invalid))
            self.assertFalse(detected("python3", name="other"))
            self.assertFalse(detected("python3", type="http"))
            for invalid in (None, {}, [1, *args], args[:-1], [*args[:-1], ""], ["-X", *args],
                            ["other.py", *args], ["-c", *args], ["-um", *args], ["-c/adt_mcp.py", *args[1:]],
                            [*args, "--check"]):
                with self.subTest(arguments=invalid):
                    self.assertFalse(detected("python", invalid))

    def test_python3_global_reuse_cli_never_writes_a_second_registration(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            env = isolated_profile(root)
            config = root / ".cursor" / "mcp.json"
            config.parent.mkdir()
            target = config.parent / "plugins" / "local" / "ai-development-toolkit"
            entry = {"command": "python3", "args": [str(root / "adt_mcp.py"), "--source", str(root)]}
            original = json.dumps({"mcpServers": {"ai-development-toolkit": entry}}).encode()
            config.write_bytes(original)
            for flags in ([], ["--apply"]):
                code, result = self.run_manager("install", *flags, env=env)
                self.assertEqual((code, result["status"]), (2, "BLOCKED"))
                self.assertIn("--reuse-global-mcp", result["error"])
                self.assertFalse(target.exists())
            for flags, expected in (([], "PREVIEW"), (["--apply"], "INSTALLED")):
                code, result = self.run_manager("install", "--reuse-global-mcp", *flags, env=env)
                self.assertEqual((code, result["status"], result["mcp_mode"]), (0, expected, "reuse-global"))
                self.assertEqual(target.exists(), bool(flags))
            self.assertEqual(self.run_manager("update", "--apply", env=env)[1]["status"], "ALREADY_CURRENT")
            self.assertFalse((target / "mcp.json").exists())
            manifest = json.loads((target / ".cursor-plugin/plugin.json").read_text(encoding="utf-8"))
            self.assertNotIn("mcpServers", manifest)
            self.assertEqual(config.read_bytes(), original)
            config.unlink()
            self.assertEqual(self.run_manager("update", "--apply", env=env)[0], 2)
            self.assertFalse((target / "mcp.json").exists())
            config.write_bytes(original)
            self.assertEqual(self.run_manager("rollback", "--apply", env=env)[1]["status"], "UNINSTALLED")
            self.assertEqual(config.read_bytes(), original)

    def test_reuse_existing_global_mcp_installs_without_duplicate(self):
        adapter = load_manager()
        with tempfile.TemporaryDirectory() as scratch:
            target = Path(scratch) / "ai-development-toolkit"
            state = Path(scratch) / "state"
            with patch.object(adapter, "has_global_adt_mcp", return_value=True):
                result = adapter.perform_install(PLUGIN, target, state, reuse_global_mcp=True)
                self.assertEqual(result["mcp_mode"], "reuse-global")
                self.assertFalse((target / "mcp.json").exists())
                manifest = json.loads((target / ".cursor-plugin/plugin.json").read_text(encoding="utf-8"))
                self.assertNotIn("mcpServers", manifest)
                status, info = adapter.inspection(target)
                self.assertEqual(status, "MANAGED_CLEAN")
                self.assertEqual(info["mcp_mode"], "reuse-global")
                self.assertEqual(adapter.perform_install(PLUGIN, target, state, reuse_global_mcp=True)["status"], "ALREADY_CURRENT")
                self.assertEqual(adapter.perform_rollback(target, state)["status"], "UNINSTALLED")

    def test_reuse_requires_existing_global_mcp(self):
        adapter = load_manager()
        with tempfile.TemporaryDirectory() as scratch:
            target = Path(scratch) / "ai-development-toolkit"
            with patch.object(adapter, "has_global_adt_mcp", return_value=False):
                with self.assertRaisesRegex(ValueError, "global ADT MCP"):
                    adapter.perform_install(PLUGIN, target, Path(scratch) / "state", reuse_global_mcp=True)
            self.assertFalse(target.exists())

    def test_bundled_command_uses_installing_python_and_handles_legacy_update(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            server, source = local_server(root)
            env = isolated_profile(root)
            bindir = root / "Python bin"
            bindir.mkdir()
            env.update(PATH=str(bindir), ADT_PERSONAL_MCP=str(server), ADT_TOOLKIT_SOURCE=str(source))
            executable = Path(sys.executable)
            if os.name != "nt":
                executable = bindir / "python3"
                executable.symlink_to(sys.executable)
            target = root / ".cursor" / "plugins" / "local" / "ai-development-toolkit"
            config = target / "mcp.json"
            template = (PLUGIN / "mcp.json").read_bytes()
            with patch.object(sys, "executable", str(executable)):
                self.assertEqual(self.run_manager("install", "--apply", env=env)[0], 0)
                self.assertEqual(self.run_manager("update", "--apply", env=env)[1]["status"], "ALREADY_CURRENT")
            entry = json.loads(config.read_bytes())["mcpServers"]["adt-personal"]
            self.assertEqual(Path(entry["command"]), executable)
            self.assertEqual((PLUGIN / "mcp.json").read_bytes(), template)
            args = [arg.replace("${CURSOR_PLUGIN_ROOT}", str(target)) for arg in entry["args"]]
            check = subprocess.run([entry["command"], *args, "--doctor"], env=env,
                                   capture_output=True, text=True, timeout=15, check=True)
            self.assertEqual(json.loads(check.stdout)["status"], "READY")
            self.assertEqual(self.run_manager("doctor", env=env)[1]["mcp"]["status"], "READY")
            if os.name != "nt":
                executable.unlink()
                self.assertEqual(self.run_manager("doctor", env=env)[1]["mcp"]["status"], "BLOCKED")

            # Reproduce an intact pre-upgrade installation that still specifies bare python.
            config.write_bytes(template)
            adapter = load_manager()
            marker = target / adapter.MARKER
            data = json.loads(marker.read_bytes())
            data["files"]["mcp.json"] = adapter.digest(config)
            adapter.write_json(marker, data)
            code, info = self.run_manager("doctor", env=env)
            self.assertEqual((code, info["status"], info["mcp"]["status"]), (0, "MANAGED_CLEAN", "BLOCKED"))
            self.assertIn("update", info["mcp"]["reason"])
            self.assertEqual(self.run_manager("update", env=env)[1]["status"], "PREVIEW")
            self.assertEqual(config.read_bytes(), template)
            self.assertEqual(self.run_manager("update", "--apply", env=env)[1]["status"], "UPDATED")
            self.assertEqual(self.run_manager("doctor", env=env)[1]["mcp"]["status"], "READY")
            self.assertEqual(self.run_manager("rollback", "--apply", env=env)[1]["status"], "RESTORED_PREVIOUS")
            self.assertEqual(config.read_bytes(), template)

    def test_doctor_checks_global_paths_without_launching_registered_command(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            server, source = local_server(root)
            env = isolated_profile(root)
            env.update(ADT_PERSONAL_MCP=str(root / "absent.py"), ADT_TOOLKIT_SOURCE=str(root / "absent"))
            config = root / ".cursor" / "mcp.json"
            config.parent.mkdir()
            entry = {"command": sys.executable, "args": [str(server), "--source", str(source)]}

            def register():
                config.write_text(json.dumps({"mcpServers": {"ai-development-toolkit": entry}}), encoding="utf-8")

            register()
            self.assertEqual(self.run_manager("install", "--reuse-global-mcp", "--apply", env=env)[0], 0)
            code, info = self.run_manager("doctor", env=env)
            self.assertEqual((code, info["mcp"]["status"]), (0, "READY"))
            self.assertEqual(info["mcp"]["mcp_invocation"], "NOT_RUN")
            self.assertEqual(info["cursor_mcp_invocation"], "NOT_VERIFIED")
            self.assertTrue(info["global_adt_mcp_registered"])
            entry["args"][0] = "relative/adt_mcp.py"
            register()
            self.assertIn("absolute", self.run_manager("doctor", env=env)[1]["mcp"]["reason"])
            entry["args"][0] = str(server)
            register()
            server.with_name("adt_discovery.py").unlink()
            self.assertIn("adt_discovery.py", self.run_manager("doctor", env=env)[1]["mcp"]["reason"])
            server.with_name("adt_discovery.py").touch()
            (source / "MANIFEST.json").unlink()
            self.assertEqual(self.run_manager("doctor", env=env)[1]["mcp"]["status"], "BLOCKED")
            (source / "MANIFEST.json").touch()
            entry["command"] = str(root / "missing" / "python3")
            register()
            self.assertEqual(self.run_manager("doctor", env=env)[1]["mcp"]["status"], "BLOCKED")
            config.unlink()
            env.update(ADT_PERSONAL_MCP=str(server), ADT_TOOLKIT_SOURCE=str(source))
            _, info = self.run_manager("doctor", env=env)
            self.assertFalse(info["global_adt_mcp_registered"])
            self.assertEqual(info["mcp"]["status"], "BLOCKED")

    def test_launcher_doctor_does_not_start_server(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            server, source = local_server(root)
            env = os.environ.copy()
            env["ADT_PERSONAL_MCP"] = str(server.resolve())
            env["ADT_TOOLKIT_SOURCE"] = str(source.resolve())
            p = subprocess.run([sys.executable, str(LAUNCHER), "--doctor"], env=env,
                               capture_output=True, text=True, timeout=15)
            self.assertEqual(p.returncode, 0, p.stderr)
            result = json.loads(p.stdout)
            self.assertEqual(result["mcp_invocation"], "NOT_RUN")
            self.assertEqual(result["status"], "READY")

if __name__ == "__main__":
    unittest.main()
