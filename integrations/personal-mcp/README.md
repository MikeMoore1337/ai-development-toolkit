# AI Development Toolkit local Codex MCP for Windows, Linux and macOS

## Personal MCP 0.1.20 - Design Orchestra (#449)

New app interfaces, redesigns and diagnosis-only audits use separate visual phases. The client checks existing design preferences and actual original executions. See [visual handoff](../../docs/UX_UI_DESIGN.md). Updating the source checkout alone does not replace a running adapter.

## Personal MCP 0.1.19 - Native Learning v2 review (#436)
Adds `native-learning-review` and explicitly invoked read-only `toolkit_native_learning_review`. Public GitHub GET requires `allow_public_github_get=true`. No background observer, practice promotion, skill installation or model inference. A separate live Codex Desktop activation check remains required after an owner-approved MCP update.

## Personal MCP 0.1.18 - native project memory and handoff (#433)

The existing Personal MCP now exposes eight read-only native Project MCP
handoff and reviewed-memory tools: `toolkit_prepare_handoff`,
`toolkit_search_handoffs`, `toolkit_verify_handoff`,
`toolkit_verify_portable_handoff`, `toolkit_prepare_reviewed_memory`,
`toolkit_read_reviewed_memory`, `toolkit_search_reviewed_memory` and
`toolkit_verify_owner_reviewed_memory`. This reuses the original native
Project MCP implementation; no second MCP registration, ECC runtime or
memory store is required.

Tool discovery never executes native Project MCP code. An explicit call
loads only a clean, Git-tracked Toolkit source, verifies the read-only
schema and enforces the strict native project, external-file and
same-repository validation. GitHub network access is possible only for
`toolkit_verify_owner_reviewed_memory` and only with explicit
`allow_public_github_fetch=true`. All results remain non-authorizing:
`owner_approval=NOT_GRANTED`, `action_authorized=false`, and
`execution_authorized=false`.

Source delivery is not an installed client update. Update the trusted,
separate Personal MCP package through the existing owner-approved
installer and restart the client before testing native invocation.
No global configuration or unrelated project is changed by this PR.


## Personal MCP 0.1.17 - optional, manually authorized included-usage guard (#401)

When precise per-call subscription quota is unavailable, the Model Advisor
still **recommends** a live available model and asks the owner; no extra
model is executed by advisory tools. For **one** owner-confirmed
`RECOMMEND_WITH_CONFIRMATION` consultation, `subscription_guard` can
carry the owner's current claim of a ChatGPT subscription route, zero
credit balance, auto-topup off, available included allowance, no paid API,
and acknowledgment of unmetered quota consumption. The guard is **not**
independent billing proof. No `AUTO_OPT_IN` cost-gate bypass; no paid
provider call. See [owner instructions](../../docs/PROACTIVE_MODEL_ADVISOR.md).



## Native-first external controller passthrough (#492)

For an explicitly selected original third-party controller, the host must skip Toolkit routing. As a defensive fallback, `toolkit_route_task`, `toolkit_prepare_task` and `toolkit_prepare_stage` accept optional `external_controller="original/tool"`; `NATIVE_UPSTREAM_PASSTHROUGH` returns no Toolkit skills, roles, setup or execution. With no such parameter, routing stays unchanged. A mention of another tool is not a selection. This does not prove native tool invocation. For separately requested Toolkit research use focused read-only `toolkit_get_skill` or `toolkit_get_reference`. See [contract](../../docs/EXTERNAL_NATIVE_BOUNDARY.md).

Unix installer: optional `--skip-global-instructions`; Windows installer: `-SkipGlobalInstructions`. Update existing global instructions/installed hooks separately.

## Personal MCP 0.1.16 - guarded Codex V1/V2 native delegation (#401)

The optional read-only `toolkit_codex_prepare_delegation` accepts
`native_runtime=V2` for a host with a verified V2 native model override.
V2 preflight uses `spawn_agent(task_name, model, fork_turns=none)`;
`list_agents` supplies its completion evidence. The legacy V1 contract
remains the default. A separately invoked local
`scripts/codex_host_one_shot.py init/claim/record` prevents repeated
attempts for the same approved task. None of these modules invokes
native tools, authenticates billing or verifies the actual backend
model. Consult the [host flow](../../docs/PROACTIVE_MODEL_ADVISOR.md).

## Stage-aware guidance (source MCP 0.1.15)

`toolkit_prepare_task` remains compatible: `max_skills` is a batch size (default 3, maximum 8), not a task-wide limit. At a meaningful change of stage, requirements, defects or test results, the client calls `toolkit_prepare_stage` with the original `task`, a concise `stage` and, when it has enough evidence, up to `max_skills` justified `requested_skills`. With no explicit selection the existing heuristic suggests and reads at most its primary skill. Selection is advisory, not semantic completeness; inspect the task, original restrictions and project rules.

`candidate_skills` lists names from the existing matched profiles, at most eight per page; it is a heuristic candidate inventory, not an exhaustive semantic assessment. If more metadata is useful, pass `requested_skills=[]` and the returned `next_candidate_offset`; keep the task, stage, exclusions, controller, approval state and source unchanged while paging. An empty selection reads no skill bodies. The client can also inspect the existing catalog and choose another justified skill.

The client keeps a task-local record of complete instructions actually available in its current context. Send the relevant `name: sha256` entries as `consulted_skills`, not an inventory of installed skills. The digest is over the complete UTF-8 instruction text with normalized line endings. An unchanged complete instruction is omitted; a changed source is returned again. A response can be truncated at `max_chars` (default 16000, maximum 32000 characters across one batch); finish it with `toolkit_get_skill` using `offset` and compare the digest of every chunk before recording it. Read references only as needed. Pass only entries relevant to the current batch, so the input bound does not cap the task. After interruption, resume from a reliable client-held record; if context was lost, reread as needed.

Pass task-specific `excluded_skills` and the already applied `active_controller` where relevant. Explicitly named prohibitions in supported sentence forms are also retained from the original task. This is lexical, not a guarantee that every natural-language prohibition or instruction conflict was understood. An unresolved conflict or unavailable source needs client judgment; never bypass a user rule or approval gate. The visual gate accepts `visual_approved` only as a client assertion, not proof of owner approval. Stop a repeated call when `next_step=STOP_OR_REASSESS`; request another batch only for an actual need. `context_load_metrics` reports returned UTF-8 bytes and repeat loads, not tokens.

For example, `task="Audit SEO", stage="Audit SEO"` can return one primary skill. For `task="Build and test a REST API"`, an implementation stage can request `api-design` and `implementation`; after tests reveal a need, a testing stage can request `api-testing`. Send actual returned digests for previously read instructions when they are relevant again. Repeat-load detection covers only client-reported digests; omitting a digest cannot prove that a prior read never occurred.

The same stage/read contract is exposed by Project MCP. The ChatGPT skills-only plugin can follow the process through whatever targeted reading tools it actually has; it does not start MCP calls by itself. The client must initiate every call. Reading, native installation, client activation, actual application and agent execution are separate evidence. A source update does not update the installed MCP or plugin; restart and real client discovery/invocation must be verified separately.

## Personal MCP 0.1.14 — task-required setup

`toolkit_prepare_task` now returns a bounded `required_setup` plan. The host installs missing task-required skills/tools after source review, within granted permissions, preferring user scope and preserving existing files. MCP remains read-only; inventory, installed files, discovery and invocation stay separate. Explicit no-install requests prevail.

Read `routing_decision` and `required_setup.status` together. Only `INSTALL_MISSING` carries a bounded list for the host to verify. Omitted `existing_skills` gives `DISCOVERY_REQUIRED` for a clear request. An explicit empty list or a partial list can identify missing skills. Full coverage gives `VERIFY_TOOLS`. The client reports `existing_roles` separately. A known role cannot establish the skill inventory.

`INSUFFICIENT_EVIDENCE`, `NO_POSITIVE_INTENT` or a no-install request gives `GUIDANCE_ONLY` with empty setup skills. Ask for the missing task or respect the opt-out. An external controller gives `SKIPPED_EXTERNAL_NATIVE` without guidance. For `review_only`, report findings without edits. For `EXPORT_PROMPT`, return the prompt without running its subject.

## Personal MCP 0.1.13 — newly discovered risk reassessment for opt-in Model Advisor #401

The `toolkit_model_review_checkpoint` read-only tool lets an opted-in
client reassess actual newly discovered risks after inspecting source/diff.
Arguments: original task, up to 8 bounded findings, `stage`, and explicit
`proactive_model_advice=true`. The return is only a lexical risk hint;
no host model inventory, native call, execution or persistent logging.
When native model availability is UNKNOWN, Codex should communicate this
honestly rather than inventing model options or silently suppressing important
risk advice. Others remain opt-out. The installed MCP adapter is updated
separately using `-McpOnly`.
See [#401 guidance](../../docs/PROACTIVE_MODEL_ADVISOR.md).

## Personal MCP 0.1.12 — opt-in proactive Model Advisor #401

`toolkit_prepare_task` now accepts optional `proactive_model_advice` (default
`false`) and returns bounded `model_advisor` risk metadata only for opted-in
clients. It does not attest host model availability, obtain user consent, or
invoke additional models. Install the updated persistent MCP source separately
with `Install-ADT-Personal.ps1 -McpOnly` (no Codex CLI), refresh the existing
user-enabled Advisor managed block and restart Codex Desktop. See
[Proactive Model Advisor](../../docs/PROACTIVE_MODEL_ADVISOR.md).

## Personal MCP 0.1.11 — Codex #357 read-only orchestration

Source version 0.1.11 adds `toolkit_codex_prepare_delegation` and
`toolkit_codex_review_delegation` to the existing ten Personal MCP tools.
Both call the **local Toolkit source** `scripts/codex_host_orchestration.py`
with per-call SHA256SUMS integrity verification. They cannot invoke Codex
Desktop session tools, consume model credits, authorize a host atomic lease,
or independently attest backend model identity or billing.

On Windows, the existing `Install-ADT-Personal.ps1 -McpOnly` mode can upgrade
only the installed user-local MCP module pair with backup/rollback and no Codex
CLI, re-registration, or global instruction edits. Preview with `-WhatIf`.
The dedicated source checkout must also contain the current orchestration
contract and valid checksums. Source updates do not automatically upgrade the
MCP launcher. Restart Codex Desktop and check *live* `toolkit_info` and
`tools/list` before calling the new read-only tools. Unknown incremental
cost must remain blocked, and native host model calls are separate actions.


This is a local read-only stdio MCP for Codex, independent of the [ChatGPT plugin](../chatgpt-plugin/README.md), not a hosted ChatGPT integration. It uses a **separate** Toolkit reference checkout and does not write to your work project.

Prerequisites for **automatic user-level registration**: Codex CLI, Python 3.10+, Git and organization-approved GitHub access. The connected client can be **Codex Desktop or CLI**; verify it in the surface you actually use. Desktop without the CLI can instead use [Project MCP or native skills](../../docs/INSTALLATION.md#codex-desktop). `-McpOnly` only updates package files and does not create a new registration. Copy the installer files outside of your work repository. Your Codex client is responsible for reading project-level skill/role names; the MCP only uses the inventory provided.

## Windows (PowerShell)

```powershell
$package = 'C:\path\to\ai-development-toolkit\integrations\personal-mcp\adt-personal'
powershell.exe -NoProfile -File "$package\Install-ADT-Personal.ps1" -Codex
py -3 "$package\diagnose_mcp.py"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$package\Enable-ADT-AutoUpdate.ps1"
```

The command respects the host execution policy. If it is blocked, use an organization-approved signed/package route; do not weaken policy. Source-update scheduling is an independent opt-in.

## Linux (systemd user timer)

```bash
package="$HOME/ai-development-toolkit/integrations/personal-mcp/adt-personal"
sh "$package/Install-ADT-Personal.sh"
sh "$package/Enable-ADT-AutoUpdate.sh"
python3 "$package/diagnose_mcp.py" \
  --launcher "${XDG_DATA_HOME:-$HOME/.local/share}/adt-personal/mcp/adt_mcp.py" \
  --source "${XDG_DATA_HOME:-$HOME/.local/share}/adt-personal/toolkit-source"
systemctl --user list-timers adt-personal-toolkit-update.timer
```

## macOS (launchd user agent)

```bash
package="$HOME/ai-development-toolkit/integrations/personal-mcp/adt-personal"
sh "$package/Install-ADT-Personal.sh"
sh "$package/Enable-ADT-AutoUpdate.sh"
python3 "$package/diagnose_mcp.py" \
  --launcher "${XDG_DATA_HOME:-$HOME/.local/share}/adt-personal/mcp/adt_mcp.py" \
  --source "${XDG_DATA_HOME:-$HOME/.local/share}/adt-personal/toolkit-source"
launchctl print "gui/$(id -u)/com.ai-development-toolkit.personal-updater"
```

Replace the sample checkout path with the location of the extracted package or repository. The Linux/macOS shell installer registers a global `ai-development-toolkit` MCP and maintains a bounded global `AGENTS.md` block, with backups. The updater is optional: Linux uses systemd --user, macOS uses launchd in an interactive GUI session. On machines without these supported schedulers, do not claim automatic updates; run the updater manually with explicit `--source` and `--state-dir`.

## Check source version or roll back the dedicated reference checkout

From an **installed** Personal MCP package (not the moving development checkout), use its updater in your user data directory:

- **Windows:** `py -3 "$env:LOCALAPPDATA\ADT-Personal\updater\update_toolkit.py" --preflight`
- **Linux/macOS:** `python3 "${XDG_DATA_HOME:-$HOME/.local/share}/adt-personal/updater/update_toolkit.py" --preflight`

The offline `--preflight` command reports actual local Toolkit version/SHA, last known Git revision/version, and whether a previously saved clean revision can be restored. It does not fetch, update the binary, or touch the work project. `--status` shows only the saved update log.

To undo **only** a last successful reference-checkout update, use the same path with `--rollback` to preview, then `--rollback --apply` after reviewing revisions. A dirty or noncanonical checkout, changed state, or missing previous-good revision blocks the operation. Pause its scheduled updater to keep a rollback pinned; otherwise the next permitted refresh can fast-forward again. The separately installed MCP files and ChatGPT plugin are not changed or confirmed compatible by preflight. Hashes and the Git origin are not a cryptographic signature; see [RU/EN updating instructions](../../docs/UPDATING.md).

Finally restart Codex. Run `codex mcp get ai-development-toolkit`, then **actually invoke** `toolkit_info` and `toolkit_prepare_task` in Codex. Direct stdio diagnostics alone cannot prove Codex activation. Loaded instructions are not native installed skills or spawned agents. The updater refreshes **only Toolkit source**, not the MCP executable or ChatGPT plugin. Respect employer security restrictions and avoid connecting corporate repositories without permission.

[Russian guide](README.ru.md) | [Comparison](../../docs/INTEGRATIONS.md)

## Smaller initial guidance responses (#276)

The Personal MCP `toolkit_prepare_task` tool reads **three** priority `SKILL.md` files by default instead of five. It retains the complete `selected_skills` and `remaining_skills_to_consult` lists. Ask for up to eight with `max_skills`, or read a particular remaining skill through `toolkit_get_skill`; `references` remain on-demand via `toolkit_get_reference`. `context_load_metrics` measures only the actually returned skill/role UTF-8 source bytes (not model tokens). The installed MCP adapter must be updated separately to acquire this behavior; a source checkout refresh alone does not change the installed adapter.

## Prompt refinement and SEO routing

With an up-to-date Toolkit source, `toolkit_prepare_task` can select the `prompt-refinement` and `seo-audit` profiles from plain-language requests. For example, "write a good prompt for Codex from these notes" selects prompt export, while "audit my site's SEO" selects evidence-based SEO guidance. An ordinary "build a site" request **must be fulfilled**, not converted into a prompt for resubmission; new design remains subject to UX/UI approval.

These are read-only **MCP routing and guidance** features: Codex must invoke the tools and perform actual project or website checks using its available permissions. A source-level or offline MCP test is not proof that the user’s Codex installation activated the new skills.

## MCP 0.1.10: bundled launcher and safe upgrade (#190)

For the v0.1.10 source MCP, **both** `mcp/adt_mcp.py` and
`mcp/adt_discovery.py` must be installed beside each other. Copying only the
old single-file launcher makes its `adt_discovery` import fail. The Windows
PowerShell and Linux/macOS shell installers stage and self-check the pair
before updating the persistent user directory. They back up previous files,
check the relocated launcher and restore the prior files on an upgrade
failure. Existing MCP registrations are not deliberately replaced.

The separate daily Toolkit updater does **not** update these two Python files.
The upgrade should use a reviewed, pinned MCP package, not the moving
`main` checkout. Do not consider the install verified until the relocated
launcher's own `--check` and a real invocation in a restarted client both
succeed. Linux has a synthetic installer test; PowerShell has source/contract
tests, not a real Windows user-profile test. macOS native installation and
real Codex model calls remain `NOT_VERIFIED`.

No third-party Skill code is installed or executed by this change.

## Existing Windows MCP: offline package update without Codex CLI (#190)

For a known existing global user launcher at
`%LOCALAPPDATA%\ADT-Personal\mcp\adt_mcp.py`, a reviewed
MCP package's `Install-ADT-Personal.ps1 -McpOnly` updates the
`adt_mcp.py` / `adt_discovery.py` pair after a self-check, with
backups and rollback. `-McpOnly` does not call client CLIs, clone
Toolkit, edit Codex/Claude config or global agent guidance, or install
skills into a project. An existing local Toolkit source checkout is
required. If the Codex registration uses a nonstandard path, stop and
inspect its path first; `-McpOnly` does not re-register MCP.

Use the verified versioned source ZIP from a [passing CI
artifact](https://github.com/MikeMoore1337/ai-development-toolkit/actions/workflows/validate.yml)
**whose commit contains the `-McpOnly` switch**
and validate the expected ZIP SHA-256 before extraction. On an
unrestricted Windows PowerShell installation, from the extracted
`adt-personal` directory run:

```powershell
powershell.exe -NoProfile -File ".\Install-ADT-Personal.ps1" -McpOnly -WhatIf
powershell.exe -NoProfile -File ".\Install-ADT-Personal.ps1" -McpOnly
py -3 "$env:LOCALAPPDATA\ADT-Personal\mcp\adt_mcp.py" --source "$env:LOCALAPPDATA\ADT-Personal\toolkit-source" --check
```

Do not bypass corporate execution policies. Restart Codex Desktop
and actually call `toolkit_info` / `toolkit_prepare_task` in a
new session. A direct self-check is not native client activation evidence.

## Pinned integration source releases (#190)

See [manual SHA-pinned publishing and rollback](../../docs/INTEGRATION_SOURCE_RELEASES.md). CI artifacts expire after 14 days; published source GitHub Release assets are separate from live Codex/ChatGPT plugin installation.
