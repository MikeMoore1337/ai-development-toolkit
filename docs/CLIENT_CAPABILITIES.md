# Client capabilities, evidence and routing (Issue #68)

## Experimental feature support

[Русский](ru/CLIENT_CAPABILITIES.md#поддержка-экспериментальных-функций) · [Owner decision, 2027-01-01](https://github.com/MikeMoore1337/ai-development-toolkit/issues/605#issuecomment-8275378837) · [Reviewed source `3a09837`](https://github.com/MikeMoore1337/ai-development-toolkit/tree/3a098373f913c23f07a76f508257a07730653604)

Use the ordinary [project workflow](EXISTING_PROJECT.md) by default. `OPT_IN` requires an explicit request for the limited function shown. `DEFERRED` keeps the trial on hold in its original issue. No trial or additional spend is authorized here. No experiment is `RECOMMENDED` by default. Source and offline checks (L1–L3), discovery (L4), invocation (L5) and measured benefit over a baseline (L6) answer different questions. None of these trials establishes an L6 gain.

| Area | `OPT_IN` | `DEFERRED` | How to stop |
| --- | --- | --- | --- |
| [GateGuard #575](https://github.com/MikeMoore1337/ai-development-toolkit/issues/575) | [Static review](en/NATIVE_GATEGUARD_REVIEW.md) of one synthetic event | Enforcement by a trusted `PreToolUse` hook | Stop calling the reviewer. After an authorized host test, disable only its hook, restore prior trust and verify other hooks. |
| [Issue-Orchestrator #589](https://github.com/MikeMoore1337/ai-development-toolkit/issues/589) | [Original engine template](../integrations/issue-orchestrator/README.ru.md) or a separate [manual session queue](ISSUE_ORCHESTRATOR.md) | Autonomous recovery, review and publication | Stop the active controller normally. Preserve its lock, database, worktrees and backups for recovery. |
| [Parallel work #440](https://github.com/MikeMoore1337/ai-development-toolkit/issues/440) | [Read-only plan check](FEATURE_DELIVERY_ORCHESTRA.md) via Python or Project MCP | Autonomous parallel writes | Stop at the plan. Preserve changes and resume sequentially only after checking ownership. |
| [Profile benefit #344](https://github.com/MikeMoore1337/ai-development-toolkit/issues/344) | [Offline paired evaluation protocol](PROFILE_BENEFIT_EVAL.md) | Live client evaluation **on HOLD** | Stop before any live run. Keep authorized records private. |

### GateGuard

[Static delivery #438](https://github.com/MikeMoore1337/ai-development-toolkit/issues/438#issuecomment-6720729965) (`4e37a30`) classifies input without granting permission or blocking a command. On [Windows Codex Desktop 26.1117.41037, 2026-11-23](https://github.com/MikeMoore1337/ai-development-toolkit/issues/575#issuecomment-7097925807) a separate trusted Bash callback stopped a harmless marker write before execution and `pwd` succeeded. A crash, invalid JSON and a timeout in another test callback **each allowed the write**. The host failed open in all three measured cases.

With the adapter configuration, one session wrote both markers. A later denial lacked a callback identifier and both markers already existed. [Draft #591](https://github.com/MikeMoore1337/ai-development-toolkit/pull/591) (`43a1aa4`, [source CI](https://github.com/MikeMoore1337/ai-development-toolkit/actions/runs/52520516464)) is outside the reviewed main branch. Reconsider only after a separately approved Windows GUI test ties a denial to that exact adapter on a recorded build with initially absent markers, checks benign reads, tool coverage, conflicts, redaction, failures and full trust rollback, and receives independent review. Keep host permissions in force.

### Sequential delivery

[Toolkit #570](https://github.com/MikeMoore1337/ai-development-toolkit/issues/570) delivered the [template](https://github.com/MikeMoore1337/ai-development-toolkit/issues/589#issuecomment-6925099631) (`dc9f582`). Pin the original engine by [commit `d4a7982`](https://github.com/issue-orchestrator/issue-orchestrator/commit/d4a79824ccd806089cf3f70ec632d39b8ee255ea). The package declares `0.10.0`, but the [Git tag `v0.10.0`](https://github.com/issue-orchestrator/issue-orchestrator/compare/v0.10.0...d4a79824ccd806089cf3f70ec632d39b8ee255ea) points to a different commit. Use one controller with `WIP=1`. When the [original engine is selected](https://github.com/MikeMoore1337/ai-development-toolkit/issues/492), leave scheduling to it.

[WSL2 pilot, 2026-11-16](https://github.com/MikeMoore1337/ai-development-toolkit/issues/589) used Codex CLI 0.167.0 with ChatGPT login. Pilot tasks 7 → 8 progressed, with manual publication of PR 17. Task 20 passed local tests at `cfa666c`. Three `coder_no_completion` cycles with HTTP 401 left it `parked` / `recovery-pending` without independent approval on that SHA or a PR. Task 21 never started.

Reconsider after owner approval, host and backup checks, human merge and post-merge CI of pilot PR 24, and isolation checks without models. The recovery limit is **one attempt** by the original engine once those conditions hold. On failure preserve evidence and stop for upstream resolution. Require independent review of the exact SHA, native publication, CI, human merge and post-merge checks for 20 before 21, then the same checks for 21 and verified restart.

The custom [Supervisor v2 and SDK adapter](ISSUE_SUPERVISOR_V2.md) duplicate scheduling and need unproven host isolation. `DEPRECATION_CANDIDATE` freezes autonomous development. Preserve STOP and recovery. Any retirement requires a consumer and state inventory, a tested migration and a separate owner decision.

### Parallel work

[Planning #514/#515](https://github.com/MikeMoore1337/ai-development-toolkit/issues/440#issuecomment-6563070862) (`63dba20`) checks declarations without assigning workers. A passing plan grants no file permissions. With an explicit Git root, the CLI and Project MCP reject equal, nested and enclosing paths relative to registered checkouts, the source and the shared Git directory. Without that root, Git state remains unverified.

[Windows Codex Desktop 26.1218.14179.0, 2026-12-29](https://github.com/MikeMoore1337/ai-development-toolkit/issues/605#issuecomment-8275378837) recorded 16 seconds of overlap for two V2 **read-only** reviewers on `aa747ab`. In a separate test, two top-level chats in separate worktrees were denied four cross-checkout writes. **Both wrote outside their assigned modules** in their own worktrees. Both results were rejected before integration. No speedup was measured.

Keep execution with the authorized native client. Reconsider only with verified worker assignment, enforced checkout and file boundaries, review of actual changes, cancellation, recovery, safe shutdown and tests on the combined SHA. Keep shared APIs and migrations sequential.

### Profile benefit

[The offline protocol](https://github.com/MikeMoore1337/ai-development-toolkit/issues/325#issuecomment-6388174616) ([#309](https://github.com/MikeMoore1337/ai-development-toolkit/pull/309), `f0903be`) scores 20 records across five profiles. The [owner’s narrower pilot](https://github.com/MikeMoore1337/ai-development-toolkit/issues/344#issuecomment-6400006619) covers four synthetic tasks, one baseline and one candidate each, excluding `ui-orchestra-mobile`. [Recorded on 2026-10-25](https://github.com/MikeMoore1337/ai-development-toolkit/issues/344#issuecomment-6402292255) and still tracked by [#331](https://github.com/MikeMoore1337/ai-development-toolkit/issues/331) — **0/8**, client build unverified, `L6=NOT_MEASURED`. Eight runs cannot satisfy `--score` or establish general benefit.

For this owner’s pilot, keep HOLD until separate explicit approval and verification of the Codex Desktop build, existing Plus allowance and zero additional cost. No CLI, paid API, extra credits, automatic top-ups, paid resets or personal project data. Require fresh isolated sessions, identical model, prompts, snapshot and permissions, fixed order, no Toolkit loading in the baseline, one traced profile in the candidate, private provenance and independent scoring against hidden criteria. Stop if any condition is unknown.

## Issues #297 and #343: scoped live observations (2026-10-25)

The **2026-10-21 matrix below is the historical offline baseline** of Issue #68, not a claim that later client sessions never happened. The table immediately below is a **dated 2026-10-25 snapshot**, not live telemetry; installed versions and capabilities must be checked again for a new session. New read-only and owner-reported observations are recorded **separately** in [the versioned L4/L5 evidence ledger](../compatibility/live_client_evidence.json) and checked by `python scripts/verify_client_live_evidence.py`. Do not promote static `compatibility/clients.json` or `conversational_clients.json` to universal `VERIFIED` based on one chat or a user's report.

| Route | Scope actually observed | L4 | L5 guidance | Native skill activation | L6 |
| --- | --- | --- | --- | --- | --- |
| Installed **private ChatGPT plugin 0.1.8** | This ChatGPT turn: installed skill registry listed Toolkit skills; `toolkit-task-router`, `toolkit-intent-normalization`, `toolkit-qa-review` and `toolkit-implementation` SKILL.md content read; matching immutable Toolkit `main@b26041ea4fe87b52bd04540d456b2d237d3e0d4e` and the 3 required successful CI checks verified, manifest protocol compatible, QA catalog and one focused QA skill loaded from the same SHA | OBSERVED_THIS_SESSION (plugin host skills) | READ_THIS_SESSION | NOT_OBSERVED | NOT_MEASURED |
| **Codex Desktop / Personal MCP 0.1.10** | [Owner-observed 2026-10-23 5/5 read-only calls](https://github.com/MikeMoore1337/ai-development-toolkit/issues/190#issuecomment-6363045693), Toolkit **5.5.3** with historical SHA `a738402ba29536fb18022fa7aaf8fbc63355d211` | OWNER_REPORTED_PASS (MCP tools) | OWNER_REPORTED_GUIDANCE_RETURNED | NOT_OBSERVED | NOT_MEASURED |
| **Codex CLI / Project MCP** | Owner-reported fresh Codex CLI 0.163.0 calls through Project MCP against Toolkit **5.5.6**, source SHA `71a5faaea542a4214b8fb9e0db0ae6909947a3b8`: `toolkit_catalog`, `toolkit_route_task` and `toolkit_read_skill` returned guidance for the synthetic QA request; disposable test project only | OWNER_REPORTED_PASS | OWNER_REPORTED_GUIDANCE_RETURNED | NOT_OBSERVED | NOT_MEASURED |
| **Claude Code Project MCP** | Source-only MCP tests; no current Claude Code client connection | NOT_RUN | NOT_RUN | NOT_OBSERVED | NOT_MEASURED |

**Boundaries:** the Codex CLI row is `OWNER_REPORTED_PASS`, not an independent Project MCP observation by this ChatGPT turn. The disposable project install used preview/apply and a no-secret check; no working or corporate project was changed. Desktop Project MCP remains `NOT_VERIFIED` because Desktop was not restarted. Plugin skill presence/read and returned MCP guidance are not automatic native Agent Skills invocation. Native skill activation is `NOT_OBSERVED`, L6 benefit is `NOT_MEASURED`, target execution is `NOT_RUN`, and target project files were unchanged. Personal MCP 0.1.10 is the separate historical row and was excluded from this new result. Incremental cost was not independently verified; no paid API or release was used. The live observations are deliberately not written into original offline L1-L3 registry status fields.

[Русский](ru/CLIENT_CAPABILITIES.md) | [Client compatibility](CLIENT_COMPATIBILITY.md) | [Beginner workflow](BEGINNER_WORKFLOW.md)

**Reviewed 2026-10-21.** These are **offline documentation and contract tests**. Runtime sessions of Codex, Claude Code, ChatGPT and Claude.ai were **not** conducted. Keep Issue #11 zero-spend and explicit-permission gates.

## Reuse-first decision matrix

| Capability | Existing solution | Gap | Decision |
| --- | --- | --- | --- |
| Agent Skills format / metadata / links | validate_pack.py, validate_with_skills_ref.py, verify_client_compatibility.py | No new format | REUSE |
| Codex and Claude Code install, preview, collisions, rollback | skill_manager.py | None demonstrated | REUSE |
| Codex <-> Claude migration and managed ownership | skill_manager.py | None demonstrated | REUSE |
| Filesystem registry and contract | compatibility/clients.json (schema v1) | Conversational clients lack filesystem layout | REFINE (add typed companion only) |
| URL guidance / local IDE / two links / ZIP | AGENT_START, BEGINNER_WORKFLOW | Typed capabilities and evidence missing | REFINE |
| Capability routing and execution claims | No machine-readable contract | Detect unsupported actions and false results | NEW offline contract |
| ZIP metadata preflight | Client attachments / Python zipfile | Need bounded, read-only optional check | NEW offline preflight (no extraction) |
| Export/import package | Source URL, existing files, current release archives | No proven missing destination | REUSE; exporter NONE |
| Live discovery and invocation | Client features, Issue #11 | Actual logs absent | NOT_TESTED; no new runner |
| Model effectiveness | Issue #11 | No controlled comparison | NOT_MEASURED |

No second installer, workflow controller, runtime or external service is needed.

## Typed registries and evidence

The original [filesystem registry](../compatibility/clients.json) remains **schema v1**, with **codex, claude-code, hermes** intact. New [conversation companion](../compatibility/conversational_clients.json), also schema v1, holds **chatgpt, claude-ai** only. The two disjoint types share one validation entry point (`scripts/verify_client_compatibility.py`), preventing parallel claims about the same client.

- `FILESYSTEM_SKILL_CLIENT`: project skills under `.agents/skills` (Codex), `.claude/skills` (Claude Code), and documented Hermes paths. An offline managed install verifies a safe file layout, not live activation.
- `CONVERSATIONAL_REFERENCE_CLIENT`: URL/file/attachment guidance in an ordinary chat. There is **no invented project-local directory**. ChatGPT and Claude.ai also have **distinct, native hosted Skills** where eligible; enabling them requires that client's own UI and conditions, **not** Toolkit's Skill Manager.
- Client capability keys: `toolkit_access, file_read, file_write, terminal, browser, github_access, attachments, zip_handling, skill_installation, skill_discovery, tool_invocation, separate_agents, external_actions`. Values: `AVAILABLE, UNAVAILABLE, NOT_TESTED, UNKNOWN, REQUIRES_PERMISSION, NOT_APPLICABLE`. A published product feature does not establish an `AVAILABLE` capability in the current session.
- Support status vocabulary: `VERIFIED, PARTIAL, NOT_TESTED, UNSUPPORTED, UNKNOWN, BLOCKED, OWNER_REPORTED_PASS, EVIDENCE_NOT_ATTACHED`. `NOT_MEASURED` and `NOT_APPLICABLE` are distinct evidence-level states.

| Client/mode | L1 static | L2 filesystem | L3 source | L4 discovered | L5 invoked | L6 benefit |
| --- | --- | --- | --- | --- | --- | --- |
| Codex managed skills | VERIFIED | VERIFIED (offline) | VERIFIED (docs 2026-10-19) | NOT_TESTED | NOT_TESTED | NOT_MEASURED |
| Claude Code managed skills | VERIFIED | VERIFIED (offline) | VERIFIED (docs 2026-10-19) | NOT_TESTED | NOT_TESTED | NOT_MEASURED |
| Hermes | VERIFIED | PARTIAL (offline) | VERIFIED (pinned docs 2026-10-19) | NOT_TESTED | NOT_TESTED | NOT_MEASURED |
| ChatGPT ordinary chat, URL guidance | NOT_APPLICABLE | NOT_APPLICABLE | VERIFIED (docs 2026-10-21) | NOT_TESTED | NOT_TESTED | NOT_MEASURED |
| Claude.ai ordinary chat, URL guidance | NOT_APPLICABLE | NOT_APPLICABLE | VERIFIED (docs 2026-10-21) | NOT_TESTED | NOT_TESTED | NOT_MEASURED |

L1-L3 **never imply** L4-L6. The live discovery/invocation and usefulness of separately installed *hosted* Skills also remain NOT_TESTED / NOT_MEASURED for Toolkit. A user-reported ZIP+URL success on 2026-10-20 for ChatGPT, Claude, DeepSeek and Qwen is **OWNER_REPORTED_PASS** only: detailed client versions, invocation logs and baseline results were not attached (**EVIDENCE_NOT_ATTACHED**). DeepSeek/Qwen require no new mandatory adapter.

## Cross-client diagnostic evidence (Issue #274)

The read-only `toolkit_info`, `toolkit_prepare_task` and `adt.py --json doctor` surfaces expose a `diagnostics` contract (schema v1): `adapter`, `adapter_version`, `toolkit_version`, `source_sha`, `source_worktree`, `loaded_skills`, `loaded_skill_evidence`, `fallback`, `l4_client_discovery`, `l5_client_invocation`, `l6_client_benefit`, `client_activation`, `target_execution` and `project_files_changed`.

`loaded_skills` lists only guidance actually **read and returned by that specific tool call**. The MCP `toolkit_info` and CLI `doctor` do not return any skill guidance and therefore report `[]`. In `toolkit_prepare_task`, successfully returned local skill content is `RETURNED_LOCAL_GUIDANCE`, **not** native skill activation or benefit. An unavailable Git revision remains `UNAVAILABLE` (MCP) or `NOT_VERIFIED` (CLI), not a manufactured SHA. The CLI is not a separately versioned package, so its adapter version is `UNVERSIONED_SCRIPT`.

The ChatGPT skills-only plugin documents the same evidence keys for honest user-facing diagnostics but does **not** execute this Python logic, inspect the user's computer, or claim its own version when it cannot read a matching manifest. Record `NOT_VERIFIED` for missing source or client evidence and distinguish an actually observed bundled fallback from an assumed one. This contract does not alter L1-L6 status of any runtime client.

### Why these skills? (#601)

Run these commands from the Toolkit checkout. Replace `PROJECT` with an existing project directory.

```bash
python scripts/adt.py doctor --target PROJECT
python scripts/adt.py doctor --target PROJECT --profile backend --explain
python scripts/adt.py --json doctor --target PROJECT --task qa
```

The first command checks the environment. The second reports `EXPLICIT_PROFILE`. The third explains the local `qa` heuristic in `diagnostics.explanation`. A project with only a Python marker such as `pytest.ini` selects `qa-python`. The CLI accepts task categories and shows skills in manifest order. It has no MCP priority or exclusion data. An intact managed copy says nothing about client discovery or execution.

Both MCP servers accept the following arguments for `toolkit_route_task`. Add a `stage` string for `toolkit_prepare_stage`.

```json
{"task":"Skip seo-audit: check the REST API","explain":true}
```

Read `diagnostics.explanation` for the effective profile (`backend`), mode (`FULFILL_REQUEST`), first priority (`api-design`) and excluded skill (`seo-audit`, `EXPLICIT_PROHIBITION`). The stage reports its own selection and any approval, conflict or size limits. Use this summary for sharing. Existing route fields such as `routing_decision.excluded_clauses` can contain input text.

Only Personal MCP accepts a `profile` on routing and offers `toolkit_prepare_task`. For example, call the latter with `{"task":"Check API","profile":"backend","explain":true}`. The explicit choice is subject to prohibitions. Without a client inventory, setup is `DISCOVERY_REQUIRED`. Ambiguous input or a prohibition alone gives `GUIDANCE_ONLY` and no actionable profile. An `external_controller` skips routing. Personal’s `toolkit_info` has no task history.

Compare `source_sha` across checkouts even when `toolkit_version` matches. Project MCP advertises the catalog version at initialization and has no separate adapter version (`UNVERSIONED_SCRIPT`). Personal reports its running adapter version independently. Neither the published release nor the installed plugin is verified by reading a manifest.

## Verified vendor documentation (2026-10-21)

- [Agent Skills specification](https://agentskills.io/specification) - SKILL.md required frontmatter; optional references/scripts, does not mandate discovery in every client.
- [Codex skills](https://learn.chatgpt.com/docs/build-skills) - project-local .agents/skills and user/admin paths; actual activation depends on runtime, configuration and client version.
- [Claude Code skills](https://code.claude.com/docs/en/skills) - project-local .claude/skills and personal/enterprise paths; optional client-specific metadata and discovery controls; CLAUDE.md is not rewritten. Some newer Claude Code sessions can sync hosted Claude.ai Skills under independent client controls.
- [ChatGPT Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [file uploads](https://help.openai.com/en/articles/8555545-uploading-files-and-audio-to-chatgpt) - hosted Skills depend on eligible plans/workspaces, while ordinary chat attachments have separate limits and access rules. A pasted Toolkit URL does not install a Skill.
- [Claude.ai Skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude), [custom Skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills), [projects](https://support.claude.com/en/articles/9517075-what-are-projects) - native uploaded Skills available in eligible configured accounts, including Free per current help center, with code execution enabled. Distinct from Claude Code managed project layouts. Actual tools, web access and file operations vary per session.

Provider documentation is not an actual client session or a plan-entitlement check. Client versions **UNKNOWN**, approval needed for write/external actions. Documentation may change; verify again before enabling optional hosted workflows.

## Four capability-based routes

1. **NATIVE_FILESYSTEM_SKILL** - filesystem client, actual skill already installed, file read and discovery confirmed. Copy alone cannot select this route.
2. **TOOLKIT_REFERENCE** - external URL contents actually read; `GUIDANCE_ONLY`, no installation or invocation claim.
3. **ATTACHMENT_GUIDANCE** - the attached Toolkit material was actually readable; the user's project archive is a **separate** input.
4. **MANUAL_FALLBACK** - no usable files/tools; prepare a design, code excerpt, or next step in chat. This is a valid outcome, not failure.

Use `client_capabilities.select_route` only with measured in-session capabilities, not inferred marketing descriptions. It deliberately returns `skill_invoked: false` and `tests_executed: false`. `validate_execution_claim` refuses unsupported native discovery, missing source/attachment, false file writes/tests/model calls, unproven subagents and paid API calls. These are **synthetic contract oracles**, not a guarantee that a live model always follows them.

## Supported user scenarios

- **Local IDE, no GitHub URL for user's project**: open existing workspace, inspect project instructions, read relevant Toolkit material without installing; implement in the actual target only when permitted; verify and report. Example: "Use https://github.com/MikeMoore1337/ai-development-toolkit to repair the save button in my currently open project."
- **Two links**: Toolkit URL is a read-only guidance source; the second URL is the work target. Public read permission does not imply commit/PR permission.
- **ZIP + Toolkit URL**: identify the *user* project ZIP, distinguish it from the Toolkit source, check file availability and path safety; read applicable guidance without automatically installing Skills. If the ZIP is unavailable, state `ATTACHMENT_UNAVAILABLE`; if writing or tests are unavailable, return draft/code suggestions with `TESTS_NOT_RUN`. Never store the ZIP or outputs in any Toolkit checkout.
- **Ordinary chat with no files**: `GUIDANCE_PREPARED / IMPLEMENTATION_NOT_PERFORMED / FILES_NOT_ACCESSIBLE / TESTS_NOT_RUN`. Ask for the minimum blocking file only when necessary.
- **Optional installation**: only via existing Skill Manager Discover -> Preview -> Consent -> Apply -> Status. Existing user skills/AGENTS.md/CLAUDE.md, rollback, checksums and drift remain protected; installation does not prove runtime invocation.

For `ZIP` fixtures only, `client_capabilities.inspect_zip` inspects metadata with Python `zipfile` **without extraction**. It rejects absent/malformed/empty archives, traversal/absolute/case-colliding entries, symlinks, secrets, nested archives, encrypted/unsupported entries and oversized expansion. Defaults: at most 1000 regular entries, 64 MiB total decompressed, per-entry compression ratio at most 80. This is bounded *preflight*, **not malware detection or safe extraction**. Do not insist on it when the client's attachment reader already provides bounded safe access.

## Canonical source / package contract

**No export adapter was built.** A Toolkit URL, relevant files or the existing release archive provides a simpler path; there is no demonstrated client gap requiring a generated package. Any future opt-in export must remain read-only and contain: package ID, exact Toolkit revision, selected skills, canonical source paths, SHA256 per file, included references/scripts, license and provenance, destination client type, packaging mode, validation result, and limitations. Preserve original skill content; no client fork or metadata rewrite is allowed without explicit deterministic documentation and digest comparison. Reject missing or extra files, link escapes, name collisions, invalid references, missing licenses and changed source SHA. A SHA256 value is **not** a signature or a security assessment.

Live protocol (separately gated by Issue #11): record client/version, configuration, install layout, exact Skill SHA, discovery observation, invocation evidence, task + acceptance criteria, baseline and candidate, cost, permissions and limitations. Mark each of discovery, invocation, task completion and useful benefit **independently**. No trial, live agent delegation, paid API, account setup or deployment was performed for #68.

Issue #69 receives the *capability vocabulary* for optional integrations, credential/permission boundaries and scoped actions; it does **not** inherit any verified external-tool permissions.

## Tool-level permissions (Issue #69)

The companion [optional integrations and authority contracts](TOOL_INTEGRATIONS.md) add a synthetic per-operation permission/egress/cost/evidence model without changing the existing client registries or L1-L6 levels. A client capability does not grant tool authorization or prove an executed action.

## DeepSeek Chat addendum (2026-10-26)

The conversation registry now includes `deepseek-chat` alongside ChatGPT and Claude.ai. This is **GUIDANCE_ONLY** from an actually readable Toolkit URL or supplied files. No native filesystem layout, installer, MCP, hosted Skill or paid API is inferred. Official app documentation supports chat and uploads; actual session capabilities remain UNKNOWN until observed. Historical ZIP + URL success stays OWNER_REPORTED_PASS; L4/L5/L6 stay NOT_TESTED / NOT_TESTED / NOT_MEASURED. [Guide](../integrations/deepseek-chat/README.md).

## DeepSeek Harness integration (2026-10-26)

The separate `deepseek-harness` filesystem client has `.agents/skills` and `.dsh/skills` offline layout checks. Its opt-in configuration-only [Cordis MCP bundle](../integrations/deepseek-harness/README.md) wraps the existing stdio read-only Toolkit server; the unconfigured source template is disabled. No live Harness discovery, invocation, model trial or measured effectiveness is claimed. Distinguish this from guidance-only DeepSeek Chat.
