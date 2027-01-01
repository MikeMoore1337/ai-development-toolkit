"""Cross-check the RU and EN setup guides against the actual local packages."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from integrations.build_packages import source_version

ROOT = Path(__file__).resolve().parents[1]
GUIDES = (ROOT / "docs", ROOT / "docs/ru")
SERVER = ROOT / "scripts/toolkit_mcp.py"
PLUGIN = ROOT / "integrations/chatgpt-plugin/ai-development-toolkit/plugin.json"
PERSONAL = ROOT / "integrations/personal-mcp/adt-personal/mcp/adt_mcp.py"


class SetupGuidesTests(unittest.TestCase):
    def test_examples_are_advertised_by_project_mcp(self):
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-11-25"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        ]
        proc = subprocess.run(
            [sys.executable, str(SERVER), "serve"], cwd=ROOT, timeout=30, check=True,
            text=True, encoding="utf-8", capture_output=True,
            input="".join(json.dumps(item) + "\n" for item in requests),
        )
        replies = {item["id"]: item for item in map(json.loads, proc.stdout.splitlines())}
        tools = {item["name"] for item in replies[2]["result"]["tools"]}
        for directory in GUIDES:
            with self.subTest(locale=directory.name):
                guide = (directory / "MCP_INSTALL.md").read_text(encoding="utf-8")
                self.assertIn("`tools/list`", guide)
                # The inventory is dynamic. Do not copy its size into prose.
                self.assertNotRegex(guide, r"(?i)\b(?:[0-9]+|eight|восемь)\s+(?:tools?\b|инструмент)")
                examples = {name for name in re.findall(r"`(toolkit_\w+)`", guide)
                            if name not in {"toolkit_info", "toolkit_prepare_task"}}
                self.assertTrue({"toolkit_catalog", "toolkit_read_skill"} <= examples)
                self.assertFalse(examples - tools, examples - tools)
                for token in ("qa-strategy", "INSTALL", "ALREADY_INSTALLED", "applied", "false",
                              "SOURCE_READ_NOT_CLIENT_ACTIVATION"):
                    self.assertIn(token, guide)

    def test_versions_follow_their_own_sources_and_links(self):
        sources = {
            "ChatGPT": (PLUGIN, json.loads(PLUGIN.read_text(encoding="utf-8"))["version"]),
            "Personal MCP": (PERSONAL, source_version(PERSONAL)),
        }
        for directory in GUIDES:
            guide = (directory / "ONE_COMMAND_SETUP.md").read_text(encoding="utf-8")
            for label, (source, version) in sources.items():
                with self.subTest(locale=directory.name, package=label):
                    link = re.search(r"\[" + re.escape(label) + r" `([^`]+)`\]\(([^)]+)\)", guide)
                    self.assertIsNotNone(link, label)
                    self.assertEqual(link[1], version)
                    self.assertEqual((directory / link[2]).resolve(), source)
            # Do not publish a third version from a private installation.
            self.assertCountEqual(re.findall(r"\b\d+\.\d+\.\d+\b", guide),
                                  [version for _, version in sources.values()])

    def test_doctor_reports_plan_without_writing_or_overwriting_conflicts(self):
        for client, filename, foreign in (
            ("claude", ".mcp.json", '{"mcpServers":{"ai-development-toolkit":{"command":"other"}}}'),
            ("codex", ".codex/config.toml", '[mcp_servers.ai-development-toolkit]\ncommand = "other"\n'),
        ):
            with self.subTest(client=client), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp).resolve()
                config = project / filename

                def run(action, *flags):
                    return subprocess.run(
                        [sys.executable, str(SERVER), action, "--client", client,
                         "--project", str(project), *flags], cwd=ROOT,
                        capture_output=True, timeout=30,
                    )

                def expect(action, expected, applied=False):
                    result = run(action, *(["--apply"] if action != "doctor" else []))
                    self.assertEqual(0, result.returncode, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(expected, report["action"])
                    self.assertIs(report["applied"], applied)

                expect("doctor", "INSTALL")
                self.assertFalse(config.exists())
                expect("install", "INSTALL", True)
                installed = config.read_bytes()
                expect("doctor", "ALREADY_INSTALLED")
                expect("install", "ALREADY_INSTALLED")
                self.assertEqual(config.read_bytes(), installed)
                expect("uninstall", "REMOVE", True)
                expect("doctor", "INSTALL")
                config.write_bytes(foreign.encode())
                for action, flags in (("doctor", []), ("install", ["--apply"])):
                    error = run(action, *flags)
                    self.assertEqual(error.returncode, 2)
                    self.assertIn(b"Existing Toolkit MCP entry differs", error.stderr)
                    self.assertEqual(config.read_bytes(), foreign.encode())
