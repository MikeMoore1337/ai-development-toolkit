# Local Toolkit MCP for Codex and Claude Code

[Русский](ru/MCP_INSTALL.md) · [Installation](INSTALLATION.md) · [Updates](UPDATING.md) · [Choose an integration](INTEGRATIONS.md)

## Features and boundaries

Project MCP runs over stdio with Python 3.12+ (`scripts/toolkit_mcp.py`). It needs no paid API or model requests. The MCP request `tools/list` returns the current inventory. Here are a few examples.

- `toolkit_catalog`, `toolkit_search_skills` and `toolkit_read_skill` help you find and read skills.
- `toolkit_list_roles` and `toolkit_read_role` return role instructions. Reading a role does not start an agent.
- `toolkit_preview_install` shows a skill installation plan and `toolkit_status` reports managed skill status.

**All MCP tools are read-only.** They do not install skills or alter a user's project. When an agent needs to add skills, it can show a preview and ask the operator to use Skill Manager with explicit `--apply`. The separate installer below writes only a project-scoped MCP configuration **after the user executes --apply**. Neither process automatically installs an AI client.

## Before you start

1. Install Codex or Claude Code separately. Choose [Desktop, CLI, IDE or cloud instructions](INSTALLATION.md) first. MCP is not an AI client.
2. Open a terminal **in the cloned Toolkit root**. Python 3.12+ is required; `py -3.12` and `python3.12` below are examples. Replace **all** commands with your actual 3.12+ interpreter (for example `py -3.14` or `python3.14`).
3. Replace example project paths with **existing directories**. The installer does not create projects.
4. Choose `--client codex` or `--client claude`. Review the plan **without `--apply`** before authorizing a write.

## Desktop and CLI use the same project installer

- **Codex Desktop:** select the local project, use `--client codex` below, restart Desktop and verify its actual MCP tools. A separately installed Codex CLI is **not required** by this project installer.
- **Codex CLI:** use the same `--client codex` commands, start `codex` from the target project and inspect `/mcp`.
- **Claude Code Desktop:** select the local project in the **Code tab**, use `--client claude`, start a new session and review the project MCP approval.
- **Claude Code CLI:** use the same `--client claude` commands, start `claude` from the target project and inspect `/mcp`.

The installer writes `.codex/config.toml` or `.mcp.json` in that project; it does not invoke either client CLI. In IDE/WSL/SSH/container sessions the interpreter and absolute Toolkit paths must exist in the actual execution host. The command templates below do not set up a cloud host or ordinary Claude/ChatGPT chat.

**Project MCP verification:** request `toolkit_catalog`, then `toolkit_read_skill` for `qa-strategy`, inside the chosen client. `toolkit_info` and `toolkit_prepare_task` belong to the separate [Personal MCP](ONE_COMMAND_SETUP.md); they are not Project MCP tools. Do not install both scopes under the same registration name without resolving the conflict.

## Codex plan checks alongside Personal MCP

If Personal MCP already uses `ai-development-toolkit`, Codex can load a separate project entry named `adt-project`. Check the active client first. If it already exposes the three tools below through an existing registration, keep it. The installer only inspects the chosen project's `.codex/config.toml`. It cannot verify the other configuration layers, trust or the running server.

```bash
python scripts/toolkit_mcp.py install --client codex --parallel-preflight --project "/absolute/project"
python scripts/toolkit_mcp.py doctor --client codex --parallel-preflight --project "/absolute/project"
python scripts/toolkit_mcp.py uninstall --client codex --parallel-preflight --project "/absolute/project"
```

Use the flag for all three commands. Review the preview before repeating `install` or `uninstall` with `--apply`. The default commands still target `ai-development-toolkit`. A conflicting entry stops the operation. Removal requires the exact generated block. Preserve any customized configuration for manual review.

The [Codex allow list](https://learn.chatgpt.com/docs/extend/mcp?surface=app) in `enabled_tools` selects `toolkit_catalog`, `toolkit_read_skill` and `toolkit_preflight_parallel_plan`. A direct stdio connection still sees the full Project MCP inventory. After the trusted project loads, confirm both registrations in the client. Call the catalog, read `qa-strategy` and [check a plan](FEATURE_DELIVERY_ORCHESTRA.md) through `adt-project`. A valid static plan returns `STATIC_PLAN_VALIDATED`, `authorization=NOT_GRANTED` and `model_execution=NOT_RUN`.

## Windows PowerShell

Set `$toolkit` to the ADT checkout containing `scripts\toolkit_mcp.py` and `$project` to an existing project. Use the same path only when developing Toolkit itself.

**1. Check Python first.** Run `py --list-paths` and `py -3 --version` in PowerShell. The selected Python must be **3.12 or newer**. `py -3.12` works only if that exact version is installed; `py -3` selects the available Python 3 runtime. If `py` is unavailable, check `python --version` and use `python` instead of `py -3` in the examples below, provided the version is 3.12+. Otherwise install Python from [python.org](https://www.python.org/downloads/windows/), reopen PowerShell and repeat the check. A `No suitable Python runtime found` message means the installer **has not started**.

**2. Set the paths and validate them.** The examples below use Windows folders; replace both with your actual paths. You may run this block from **any** PowerShell directory because the installer script is referenced by its absolute path.

~~~powershell
$toolkit = 'C:\path\to\ai-development-toolkit'
$project = 'C:\path\to\my-project'
$script = Join-Path $toolkit 'scripts\toolkit_mcp.py'
if (-not (Test-Path -LiteralPath $script -PathType Leaf)) { throw 'Toolkit not found: check $toolkit' }
if (-not (Test-Path -LiteralPath $project -PathType Container)) { throw 'Project not found: check $project' }
py -3 -c "import sys; print(sys.version); sys.exit(0 if sys.version_info >= (3, 12) else 'Python 3.12+ required')"
if ($LASTEXITCODE -ne 0) { throw 'Check Python before continuing' }
~~~

**3. Preview the changes (read-only).** In the **same PowerShell session**, run:

~~~powershell
py -3 $script install --client codex --project $project
~~~

Check `client`, `project`, `path` and `action`. The preview writes nothing.

**4. Apply only if the preview is correct.**

~~~powershell
py -3 $script install --client codex --project $project --apply
~~~

This writes the project-scoped `.codex/config.toml` while preserving unrelated configuration.

**5. Validate the configuration.**

~~~powershell
py -3 $script doctor --client codex --project $project
~~~

Then restart **Codex Desktop** with the chosen project open and request `toolkit_catalog` followed by `toolkit_read_skill` for `qa-strategy`. The `doctor` result verifies configuration, not live client discovery. The project-scoped installer does **not** require Codex CLI. If you open a new terminal between steps, repeat step 2 to restore the variables.

If you want Toolkit available across **all** your Codex projects instead of configuring each one separately, see [Personal MCP](ONE_COMMAND_SETUP.md); it has different installation commands and tool names.

## Linux bash

~~~bash
project="$HOME/projects/existing-project"
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project"
~~~

**Review the plan.** Check the client, project and config file path before running the next step separately.

~~~bash
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project" --apply
python3.12 scripts/toolkit_mcp.py doctor --client codex --project "$project"
~~~

## macOS (Apple Silicon and Intel)

~~~bash
python3.12 --version
project="$HOME/Projects/existing-project"
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project"
~~~

**Review the plan.** Check the client, project and config file path before running the next step separately.

~~~bash
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project" --apply
python3.12 scripts/toolkit_mcp.py doctor --client codex --project "$project"
~~~

For **Claude Code**, replace `--client codex` with `--client claude`. Codex uses project `.codex/config.toml`, Claude Code project `.mcp.json`. The installer preserves unrelated entries, refuses conflicts or linked paths, and never edits global settings. Restart/reconnect your client, enable project trust as needed and inspect its MCP tool list. `codex mcp list` may assist, but config existence alone **does not prove client activation**.

## Reading doctor results

Run `doctor` with the same Python, checkout, client and project used for installation. Exit code 0 means the check completed. A successful `doctor` report always has `"applied": false` because the check writes nothing.

| Result excerpt | Next step |
| --- | --- |
| `"action": "INSTALL"` | The entry is absent. This is expected before setup and after removal. To connect, check `client`, `project` and `path` in the install preview, then run the install command separately with `--apply`. |
| `"action": "ALREADY_INSTALLED"` | The entry matches. Skip reinstallation. Restart the client and verify the calls. |
| `Existing Toolkit MCP entry differs` | Exit code 2. The conflicting entry is preserved. Check the original Python and ADT paths and back up your config. Leave unrelated entries intact. When moving a setup, use the original Python and checkout to preview removal first. |

## Verify in the client

Open the same project in a new session. Approve project trust and MCP access if prompted and appropriate. Inspect the client's tools and request two calls.

1. Call `toolkit_catalog` with `{}`. Expect a `version` and a `skills` list containing `qa-strategy`.
2. Call `toolkit_read_skill` with `{"skill":"qa-strategy"}`. Expect `reference` to be `SKILL.md`, a nonempty `text` and status `SOURCE_READ_NOT_CLIENT_ACTIVATION`.

Check both calls and results in the client's tool trace. A stdio test confirms the server responded. If calls are missing in the client, check project trust, the Python path and the Toolkit directory on the execution host.

## Removal and updating

For Codex, uninstall removes only the three lines generated for `[mcp_servers.ai-development-toolkit]`. It preserves adjacent comments and other tables, including indented headers. If you added keys, changed the formatting or copied the block into a multiline string, removal can stop without writing. Review the project file and remove only the intended entry manually in that case.

First preview; then, only if correct, remove a matching Toolkit entry with `--apply`:

~~~bash
python3.12 scripts/toolkit_mcp.py uninstall --client codex --project /absolute/existing-project
~~~

**Review the plan.** Check the client, project and config file path before running the next step separately.

~~~bash
python3.12 scripts/toolkit_mcp.py uninstall --client codex --project /absolute/existing-project --apply
~~~

On Windows use the same Python command as during installation, such as `py -3` and a real Windows project path. Removing the MCP entry does not remove copied skills.

The generated config contains **absolute paths** to the existing Toolkit checkout. Before moving it, remove the matching entry with the original interpreter and checkout. Then install from the new path. The MCP server **never fetches updates in the background**. Update the approved Toolkit checkout with the reviewed Git fast-forward instructions in [UPDATING.md](UPDATING.md), then reconnect the client; separately preview/update managed skills through Skill Manager.

The server implements MCP stdio JSON-RPC (2025-11-25/legacy initialization). It does **not** provide an HTTP endpoint for ChatGPT web, OAuth, daemon, OS package manager or remotely downloaded skills. The separately installed ChatGPT plugin is independent. CI checks the stdio handshake and safe local configuration; live Codex/Claude Code activation must be independently tested.
