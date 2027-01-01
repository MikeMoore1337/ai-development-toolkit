<div align="center">

[![AI Development Toolkit · Skills, roles and verification](docs/visuals/hero-evidence.svg)](docs/BEGINNER_START.md)

**AI Development Toolkit** helps you brief a coding agent, choose instructions for the task and verify the resulting changes.

**English** · [Русский](README.ru.md) · [Website](https://adt.mikemoore.top/) · [Catalog](docs/SKILLS_CATALOG.md) · [Installation](#quick-start) · [Releases](https://github.com/MikeMoore1337/ai-development-toolkit/releases/latest)

[![CI](https://github.com/MikeMoore1337/ai-development-toolkit/actions/workflows/validate.yml/badge.svg)](https://github.com/MikeMoore1337/ai-development-toolkit/actions/workflows/validate.yml)

</div>

## Start with the task

Choose one route. The first two work without installation.

| Where you work | First step |
| --- | --- |
| [In a chat](docs/BEGINNER_START.md) | Describe the outcome and share a sanitized example. |
| [In an open project](docs/EXISTING_PROJECT.md) | Check that the agent can read your files. Copy the request below and replace the first line. |
| [Locally with installed skills](#quick-start) | Pick a profile and preview the files before applying changes. |

### First request for an open project

```text
Fix the failing API test in this project.
Use MikeMoore1337/ai-development-toolkit on GitHub as a reference only.
Do not install tools or connect paid services.
Reproduce the failure, explain the cause, make a minimal fix
and run the relevant tests. Show the files you changed and the results.
List anything you could not verify separately.
```

A link to Toolkit gives the agent no extra access. Keep code and reports in your project. Check [permissions and costs](docs/CLIENT_ROUTE_SECURITY_MATRIX.md) before connecting tools.

[Integrations and experiments](#integrations-and-experiments) · [Profile selection](#choose-your-workflow) · [Documentation](#documentation)

## What this looks like in practice

These examples show what to ask for. Run the actual checks in your own project.

| Starting request | Relevant path | Check before calling it done |
| :--- | :--- | :--- |
| “Design a distinctive fitness-club website.” | [UX/UI Design Orchestra](docs/UX_UI_DESIGN.md): compare concepts, critique, present actual previews | Owner reviews the visuals **before** UI implementation |
| “Find and fix a failing API test.” | [QA Engineering Pack](docs/CURATED_SKILL_PACKS.md): reproduce, diagnose, make a focused change | Test results and the exact changed files are reported |
| “Help me prepare a release.” | [Release quality and gates](docs/RELEASE_PROCESS.md): risks, traceability, evidence | A human decides whether publication is authorized |

## What's inside?

A **skill** describes how to do a task. A **role** defines an agent’s responsibilities. A **profile** groups skills for installation. Browse the [catalog](docs/SKILLS_CATALOG.md) and check the [compatibility matrix](docs/CLIENT_COMPATIBILITY.md) for evidence from specific clients.

[Curated engineering and QA packs](docs/CURATED_SKILL_PACKS.md) · [How skills are evaluated](docs/SKILL_EVALS.md) · [Make Feature](docs/MAKE_FEATURE_INTEGRATION.md) · [Clear Voice](docs/CLEAR_VOICE_INTEGRATION.md)

<details>
<summary>Inventory counters (automatically checked in CI)</summary>

[![Skills](https://img.shields.io/badge/skills-98-0E7A6B?style=flat-square)](docs/SKILLS_CATALOG.md)
[![Roles](https://img.shields.io/badge/roles-16-5162A9?style=flat-square)](docs/SKILLS_CATALOG.md)
[![Profiles](https://img.shields.io/badge/profiles-62-0E7A6B?style=flat-square)](docs/SKILLS_CATALOG.md)

| Group | Inventory |
| :--- | ---: |
| **Core skills** | 25 |
| **Frontend / Backend / Fullstack** | 14 |
| **QA Engineering Pack** | 27 |

</details>

## Integrations and experiments

Use only tools you have permission to connect. Check the [client and cost matrix](docs/CLIENT_ROUTE_SECURITY_MATRIX.md) before enabling a paid service, sharing files or changing client settings.

- **Clients** - [ChatGPT plugin](integrations/chatgpt-plugin/README.md) · [Codex MCP](integrations/personal-mcp/README.md) · [Cursor plugin](integrations/cursor-plugin/README.md) · [DeepSeek Chat](integrations/deepseek-chat/README.md) · [DeepSeek Harness](integrations/deepseek-harness/README.md).
- **Setup** - [Windows, Linux and macOS](docs/INTEGRATIONS.md) · [Instructions for coding agents](AGENT_START.md).
- **Local code navigation** - [Graphify](docs/GRAPHIFY.md) is optional and works offline on code only.
- **[Experiments](docs/CLIENT_CAPABILITIES.md#experimental-feature-support)** - the [manual Issue Orchestrator queue](docs/ISSUE_ORCHESTRATOR.md) handles one issue at a time in an active session. [Skill Evals](docs/SKILL_EVALS.md) and [real-agent trials](docs/REAL_AGENT_PILOT.md) require a separate decision to run.

## Local MCP for coding agents

**Fast start:** [Personal MCP - one-paste setup on Windows/Linux/macOS, plus ChatGPT/Codex local plugin marketplace](docs/ONE_COMMAND_SETUP.md). This reuses existing installers; public ChatGPT directory publication is a separate review.

[Install Toolkit MCP on Windows, Linux or macOS](docs/MCP_INSTALL.md) - project-scoped Codex / Claude Code integration, read-only skill discovery and explicit config approval. ChatGPT plugin installation is separate.

## Platform installation

**[Choose the AI client and interface](docs/INSTALLATION.md)** first: Codex Desktop/CLI/IDE/Cloud, Claude Code Desktop/CLI, ChatGPT/Claude chat, and other documented compatible coding clients. Then use the matching OS commands below.

[Windows](docs/INSTALL_WINDOWS.md) · [Linux](docs/INSTALL_LINUX.md) · [macOS (Apple Silicon / Intel)](docs/INSTALL_MACOS.md) · [Safe updates](docs/UPDATING.md)

All three platforms use the same Skill Manager; commands and Python launchers differ. macOS is tested on hosted CI runners, not a personal Mac or a live AI client.

## Quick start

Local setup requires Git, Python 3.12+ and a project directory. Choose your client in the [installation guide](docs/INSTALLATION.md) and replace `/path/to/your-project` with your project path. Preview changes first. Writing files requires your approval.

For new installations, use **Skill Manager v2** to keep ownership records, preview changes, detect local edits, and support update, rollback and recovery.

```bash
# 1. Clone the existing repository
git clone https://github.com/MikeMoore1337/ai-development-toolkit.git
cd ai-development-toolkit

# 2. Browse profiles (read-only)
python scripts/skill_manager.py catalog

# 3. Preview changes (no files written)
python scripts/skill_manager.py install --target /path/to/your-project --profile general
```

Check the destination and file list. Run the following commands only if you approve the changes.

```bash
# 4. Apply after reviewing the preview
python scripts/skill_manager.py install --target /path/to/your-project --profile general --apply

# 5. Inspect the managed installation
python scripts/skill_manager.py status --target /path/to/your-project
```

The default layout is Codex (`.agents/skills/`). For Claude Code, add `--layout claude` to install and status commands (`.claude/skills/`). Existing unmanaged skills and project `AGENTS.md` / `CLAUDE.md` are preserved. Install success proves a filesystem copy, **not** live client discovery or skill activation. Read [installation and safe updates](docs/INSTALLATION.md) for the legacy one-time copier, custom paths, diff previews, rollback and recovery.

<details>
<summary><strong>Windows / PowerShell example</strong></summary>

Preview the example path first.

```powershell
python scripts/skill_manager.py install --target "C:\Work\my-app" --profile qa-python
```

Only if you approve the preview, apply and inspect the result.

```powershell
python scripts/skill_manager.py install --target "C:\Work\my-app" --profile qa-python --apply
python scripts/skill_manager.py status --target "C:\Work\my-app"
```

</details>

Open the project in your client and try the [first request](#first-request-for-an-open-project). Ask which files the agent could read and which tests it ran.

## Choose your workflow

These profiles are for local setup. In an open project you can simply describe the task.

| Task | Suggested profile | More information |
| :--- | :--- | :--- |
| Implement an existing feature | `codex-feature` | [Feature workflows](docs/END_TO_END_WORKFLOW.md) |
| Frontend, backend or integration | `frontend` / `backend` / `fullstack` | [Engineering guide](docs/UNIVERSAL_ENGINEERING.md) |
| UX/UI exploration or redesign | `ui-orchestra` | [Design guide](docs/UX_UI_DESIGN.md) |
| Test design, flaky CI or release QA | `qa-python` / `qa-ci` / `qa-release` | [QA pack](docs/CURATED_SKILL_PACKS.md) |
| Security, accessibility and incidents | Task-specific profile | [All profiles](docs/SKILLS_CATALOG.md) |

See the [complete catalog](docs/SKILLS_CATALOG.md) and [safe client migration](docs/CLIENT_MIGRATION.md). Profiles select relevant instructions; they do not grant permissions or prove activation.

## How the parts fit

The diagram shows the optional local installation path.

```mermaid
flowchart TD
    A["Task"] --> B["Preview a profile"]
    B --> C["Install approved skills"]
    C --> D["Agent edits and tests"]
    P["Project rules"] -.-> D
    D --> R["Review the diff and results"]
    R --> H["Human release decision"]
    P -.-> H
```

**Project-specific instructions and explicit approval gates always take precedence.** Do not enable `feature-delivery` and `make-feature` as simultaneous controllers for the same task. Validation of a skill's metadata is not evidence of its safety or performance in a real agent session.

## Validate the collection

```bash
python -m pip install -r requirements-dev.txt
python scripts/validate_pack.py
python scripts/check_public_package.py
python -m unittest discover -s tests -v
```

The existing required Ubuntu/Python 3.12 CI job additionally runs the official
[Agent Skills reference validator](docs/AGENT_SKILLS_SPEC.md) on every
manifest-declared skill (the current manifest-defined inventory), including QA, Make Feature and engineering extensions. Local
reproduction in an isolated virtual environment:

```bash
python -m pip install "git+https://github.com/agentskills/agentskills.git@69ef37e9424c0a7ea9dd2293b559e43ec8176379#subdirectory=skills-ref"
python scripts/validate_with_skills_ref.py --scope all
```

The CLI is installed from the pinned upstream source, **not** the unrelated
PyPI package. Neither metadata validation nor these tests proves real-agent
effectiveness, execution safety or client compatibility.

## Release history

**Latest published release:** [v5.5.10](https://github.com/MikeMoore1337/ai-development-toolkit/releases/tag/v5.5.10) (2026-11-08), exact source `1960ff03bc9bd9552621646f3965e280d33fbf34`. [Release scope and limits](docs/releases/v5.5.10.md), [CHANGELOG](CHANGELOG.md), [release process](docs/RELEASE_PROCESS.md). The source archive does not automatically install or update MCP, ChatGPT or Codex clients. Client E2E and trusted external receipt witnessing remain NOT_VERIFIED.

## Documentation

- [Start without a terminal](docs/BEGINNER_START.md) - choose Codex, ChatGPT, Claude Code or Claude and copy a request
- [Four verified offline examples](docs/VERIFIED_EXAMPLES.md) - reproducible source-only commands, with explicit evidence limits
- [Full skills & roles catalog](docs/SKILLS_CATALOG.md) - discover exactly what's included
- [Installation](docs/INSTALLATION.md) - safety, options and client layouts
- [Adaptation guide](docs/ADAPTATION.md) - apply skills to an existing project
- [Quality rubric](docs/QUALITY_RUBRIC.md) - evaluate usefulness and risk
- [Skill Evals (experimental)](docs/SKILL_EVALS.md) - score paired trials without inventing outcomes
- [Real-agent pilot protocol](docs/REAL_AGENT_PILOT.md) - opt-in Codex/Claude CLI experiments; no real results published yet
- [Publication policy](docs/PUBLICATION_POLICY.md) - provenance, licensing and private data
- [Roadmap](docs/ROADMAP.md) - planned improvements, not shipped features

## Contributing

Ideas, corrections, portability reports and focused skill contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a PR; report sensitive issues via [SECURITY.md](SECURITY.md).

Core files are MIT-licensed. Some bundled material has separate author credits and notices, including Make Feature. See each component's license and [publication policy](docs/PUBLICATION_POLICY.md). This repository is community tooling and is **not** an official distribution of Codex, Claude Code or Agent Skills.

**Distribution rights:** Provenance is recorded in [the audit](docs/PROVENANCE_AUDIT.md) and [registry](provenance/skills.json). Owner reports permission under ID1337 for the current Make Feature, QA and branding files; their byte hashes are frozen in the registry. Independent legal verification is **not claimed**. A new release requires separate owner sign-off for its exact artifact. A passing CI run does not establish publication rights.
