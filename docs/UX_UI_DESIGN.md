# UX/UI Design - from requirements to developer handoff

[Русская версия](ru/UX_UI_DESIGN.md)

**UX** describes what the user needs to do and whether a journey makes sense; **UI** describes the visible interface and its states. A **wireframe** is a structural sketch, not a reviewed visual design; a beautiful static mockup is not working frontend code. An **interactive prototype** needs functioning actions and real interaction tests.

## Start without technical vocabulary

> Plan an app for household expenses. I need to add entries, see totals and edit or delete them. Describe the screens, navigation and errors first. Do not implement code yet.

An ordinary description is enough. **For text-only user journeys and screen structure**, the optional `ux-design` profile is appropriate. **For a new site, landing page or visual redesign**, start with `ui-orchestra` / `ux-ui-design-orchestra`: follow the available original tool workflows, render the task-appropriate options and request approval of a specific version before implementation. Linking Toolkit in a chat provides guidance but does not grant access to your project. Figma, terminal commands, paid APIs and a chosen frontend framework are not required just to discuss an idea.

## Design journey

1. **Source:** accept a system specification, PRD, plain idea or inspected existing app. Preserve existing R-ID/AC-ID/SR-ID/UC-ID/BR-ID and source labels. Do not invent research or unconfirmed business rules.
2. **Research:** record user task, role, context, entry, obstacles, alternatives, expected result. Hypotheses state setup, success, disproof and verification status; untested means NOT_TESTED.
3. **Flows:** actor actions from entry through choices, errors, recovery and reachable terminal outcomes. Markdown or optional Mermaid works without external rendering.
4. **Information architecture:** justify the fewest screens and map each mandatory action to a reachable role-permitted route.
5. **Wireframes:** record zones, content order, controls, navigation and empty/loading/error states. Text-only output is TEXT_SPEC, not a rendered image.
6. **Prototype:** describe each actionable component's event, initial/result/error state, transition, accessibility and acceptance criterion. Only claim INTERACTIVE_VERIFIED when actual interactions are tested.
7. **Visual design and design system:** existing brand, tokens, fonts, spacing and icons take priority. Use `design-system-consistency`; add minimal tokens only when justified, never a second independent source. Defer motion-specific questions to `motion-quality`.
8. **Component contracts:** stack-neutral inputs, events, variants, validation, disabled/loading/empty/error states, responsive and accessibility constraints. `component-architecture` owns engineering boundaries.
9. **Developer handoff and QA:** source requirements, screens/flows, actual assets if any, design decisions, component contracts, responsive/accessibility criteria, traceability and unresolved questions. For actual implementations use `screenshot-fidelity` and appropriate browser/QA testing. Matching screenshots alone do not prove behavior.

Trace example: `R1 -> UC1 -> FLOW-1 -> SCREEN-2 -> COMP-FORM -> AC1/AC2`. The [expense journal](../extensions/design/skills/ux-design-process/references/EXAMPLE_EXPENSES.json) and [role-aware work console](../extensions/design/skills/ux-design-process/references/EXAMPLE_WORKFLOWS.json) are synthetic design specifications, not implemented or visually verified applications.

## Additional review from three independent sources

Toolkit adopts **methods, not third-party installations**: clarify the product goal before visual choices, run a realistic data/error stress pass on actual UI inputs, compare genuinely different interaction patterns when a design decision is open, and keep critique separate from measured technical checks. Existing design tokens always take priority over another project's look.

Read the [original review/stress checklist](../extensions/design/skills/ux-design-process/references/REVIEW_AND_STRESS.md) for optional concrete cases (long localized text, zero/one/large values, missing records, authorization, offline, duplicate submit, dynamic viewport and keyboard). The [source assessment](../extensions/design/skills/ux-design-process/references/INSPIRATION_REVIEW.md) records the exact upstream revisions, licenses and what was intentionally excluded. No Impeccable binary, third-party skill pack or design-style database is bundled.

## Responsive and accessibility evidence

For each important screen propose representative mobile/desktop viewports (tablet when relevant), focus and keyboard access, zoom, long localized text, virtual keyboard, safe-area, overflow, errors and empty states. Proposed layout does not prove responsiveness. Apply relevant [WCAG 2.2](https://www.w3.org/TR/WCAG22/) criteria with their exceptions: focus, keyboard, labels, feedback, contrast, target size and reduced motion. Distinguish automatic checks, manual checks and assistive-technology trials. Never claim compliance from a checklist.

| Artifact | Honest readiness |
| --- | --- |
| Written screen/flow | TEXT_SPEC / PREPARED |
| Real static image | STATIC_RENDER / RENDERED with saved evidence |
| Working clickable prototype | INTERACTIVE_VERIFIED only with real observed actions |
| Production code | IMPLEMENTED; RUNTIME_VERIFIED requires runtime evidence |
| Owner-approved direction | OWNER_ACCEPTED only after explicit decision |

For professional teams see the [UX/UI contract](../extensions/design/skills/ux-design-process/references/UX_UI_CONTRACT.json), [manual acceptance](../extensions/design/skills/ux-design-process/references/MANUAL_ACCEPTANCE.md), and [read-only validator](../scripts/validate_ux_ui_spec.py). Structural PASS is not a browser or aesthetic test.

## Optional installation for text-only flow planning

The commands below install **`ux-design` for nonvisual planning only**. Run Python 3.12+ from the Toolkit root and replace `/path/to/project` with an existing project directory.

```bash
python scripts/skill_manager.py catalog --profile ux-design
python scripts/skill_manager.py install --target /path/to/project --profile ux-design
```

Check the proposed file list first. Only if it is correct, run installation and the illustrative validation separately:

```bash
python scripts/skill_manager.py install --target /path/to/project --profile ux-design --apply
python scripts/validate_ux_ui_spec.py extensions/design/skills/ux-design-process/references/EXAMPLE_EXPENSES.json
```

For visual design, start with `ui-orchestra` and follow the [new-design workflow](../.agents/skills/ux-ui-design-orchestra/references/CREATE_DESIGN.md). Copying files does not demonstrate live skill activation.

Preview writes nothing and install requires explicit `--apply`. Toolkit copies referenced for another person's task stay **read-only**; return their designs and reports in chat unless another destination is explicitly authorized. Actual AI-client skill activation, render, owner review and usability trials remain NOT_MEASURED / NOT_TESTED until performed.


## UX/UI Design Orchestra - native methods and preferred visuals

**Tool-native creative freedom:** the coordinator does not ban any styles, patterns or media by default. Use the original design skills as their authors intended; the product, user's stated taste and real project rules determine layout, typography, photography, gradients, cards, hero sections, SaaS/e-commerce patterns and animation. One direction, several quick drafts or a deeper comparison are all valid. A familiar pattern is not a defect merely because it is popular.

For new visual design, inspect relevant references, use the available original tool workflow and create real viewable previews before requesting owner approval. When alternatives are offered, compare the actual rendered images; never fabricate extra options or claim a tool ran because its documentation was consulted. A mobile-only screen can be reviewed on mobile; a responsive storefront may benefit from mobile and desktop captures.

When the owner prefers or has approved an earlier result, **retain a versioned visual baseline** (image refs and strengths) in the user's project/chat. A candidate replacement should be reviewed next to it at comparable viewport/state: composition, typography, imagery, visual expression and ease of completing the task. Keep/refine the earlier result if a revision offers no established benefit. Technical browser QA is separate from aesthetic review: CI and zero-overflow do not prove beauty.

No application edits before explicit approval of the particular design version. No original skill, rendering engine or specialist can be claimed active without actual invocation evidence. For explicit `ALL_THREE` policy see #449.

## Emil Kowalski originals - selective design specialists

The existing [UX/UI Design Orchestra](../.agents/skills/ux-ui-design-orchestra/SKILL.md) now has a [pinned routing index for all 18 upstream skills](../.agents/skills/ux-ui-design-orchestra/references/EMIL_ORIGINAL_SKILLS.md) from [emilkowalski/skills](https://github.com/emilkowalski/skills) (MIT, source `715c1807e08c497cfd1dc4feb450a2a3300ef2a9`). It selects only a relevant native skill for the actual task: `emil-design-eng` (polish), `apple-design` (Apple-style UX), `mobile-native` (PWA/touch), `break-ui` (edge-case layouts), or focused animation methods. Explicit-only upstream skills, including `review-animations`, `prototype` and `pick-ui-library`, are not auto-invoked.

This is a **source/routing integration**, not installation or a claimed live execution. Hosts must inspect and load the pinned original source, review any installer or requested change, respect no-write design modes and report actual invocation evidence. The existing Impeccable/Taste/UI UX Pro Max `ALL_THREE` gate is unchanged; Emil is an optional specialist, not a fourth required original. No application code changes before accepting a specific visual design.

## Original design skills - explicit ALL_THREE mode (#449)

Personal MCP 0.1.20 suggests `create-design` for new app interfaces, `audit-proposal` for redesign and `audit-only` for explicit diagnosis without changes. This is a bounded language heuristic. Verify against the actual project and read the Orchestra even when its name was already in the client inventory. The client resolves preferences. MCP does not read personal files or grant approval. A diagnosis-only request remains read-only even with a reported approval flag.

Approval of spacing on an existing page covers that correction only. Creating a page with the same spacing still requires visual approval. An explicit instruction to make no changes keeps a UI audit read-only even in a separate clause. Reviewing the design of an API stays with engineering.

Creating an interface, a screen or a mobile or web app design starts the visual phase. If the task also asks for a backend, the client defers engineering skills such as `api-design` until visual approval. Reviewing a REST or GraphQL API design, planning a database and testing an interface alone do not request new visuals. The client still resolves `STANDARD` or `ALL_THREE` from the existing preferences.

Reviewing UI tests routes to QA. A separate request to design a screen or interactive mockups in the same task still needs approval, regardless of the order of the actions. A TypeScript interface declaration alone has no visual phase. An explicit instruction to leave the interface unchanged keeps a visual audit read-only even when the client reports approval.

When a UI audit also requests a new page or mockup, use `create-design` and retain the original stages for the selected policy. An explicit restriction such as “no code changes” or “without changing anything” takes priority and keeps the audit in `audit-only`.

For `create-design` under `ALL_THREE`, collect evidence for Impeccable `concept-seed`, a completed Taste `draw.mjs --app` or `draw.mjs --sector`, and UI UX Pro Max `search.py --design-system`. Context loading and detection alone do not satisfy the Impeccable stage. If a required stage is missing, report the blocker before requesting visual approval.

Keep the original action and object when passing a request to MCP. A shortened request for interactive HTML mockups also signals creation. Check the client’s actual arguments if its route differs from the original text. For Taste receipts, the stage must match the script and its arguments. A flag inside a path or quoted brief does not count, including a value quoted after an equals sign.

Record each native execution as a single command with its own exit code and result. Use the actual executable or the interpreter followed by the script. For example, `node inspect.mjs draw.mjs --app` runs the inspector. It cannot establish a completed draw. The structural check accepts direct invocations and common Node and Python launch forms. Verify the referenced host output separately.

Keep help output and Taste previews (`--options`, `--list`, `--show`) separate from completed draws. Page queries with `--photos`, `--site` or `--alternatives` can also exit successfully without creating a direction. Compare the installed distribution with its own immutable source. A generated Codex instruction file can differ from the repository's Claude file. On `SOURCE_DRIFT`, preserve both the installation and its inventory. Verify a separate exact copy and record which entrypoint ran.

A standing user choice or an observed private-plugin preference is an existing opt-in: ordinary design requests do not need to repeat tool names. The ChatGPT adapter reads `skills/toolkit-task-router/references/USER_PREFERENCES.json` using the existing preference schema; the public file is empty, while an owner-edited private package may persist `skills.design_originals=ALL_THREE`. Missing local settings do not reset a known personal choice. Explicit project/task overrides and native-controller precedence remain; this preference grants no execution rights.

Before rendering, load each selected original and check its native scope. An explicit exclusion uses `NOT_APPLICABLE_NATIVE_SCOPE` with loaded source, revision, reason and source reference. It does not satisfy the three-invocation approval gate. Image-only tasks use applicable original planning/research stages; engine, full workflow and browser completion remain separately evidenced.

The existing `ui-orchestra` can use three **original, unmodified upstream skills** together when the user opts in to `original_design_skills.mode=ALL_THREE`. Toolkit does not bundle these external originals. The host checks active project/ancestor/user skill directories, installs missing required originals and tools after source/license/pin/file review within granted permissions, then verifies setup and invokes them. Prefer user scope and preserve existing files. Honor explicit no-install requests; if required setup is blocked, report the concrete reason rather than substituting reference methods. Do not infer invocation from a GitHub reference, local files, or a structurally passing report. See [task setup](INSTALLATION.md#automatic-setup-for-the-current-task).

Original upstream installation examples, **requiring source, license, version/file and hooks review before host execution** (choose the actual client's user scope where supported):

- [Impeccable](https://github.com/pbakaus/impeccable) - Apache-2.0 (preserve LICENSE/NOTICE): `npx impeccable install --providers=codex --scope=project`. Its launcher may download the engine on first use; native hooks can require a separate trust decision.
- [Taste Skill](https://github.com/leonxlnx/taste-skill) - MIT: `npx skills add https://github.com/Leonxlnx/taste-skill --skill design-taste-frontend`. Needs Node 22+ and Chrome, Edge or Chromium, and can use the network for image research.
- [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) - MIT: `npm install -g ui-ux-pro-max-cli` then `uipro init --ai codex`. Needs Python 3.x for local design search.

These are upstream commands, **not actions automatically executed by Toolkit**. They do not invoke Codex CLI or Claude CLI, but still require installation/network review. Reproducible package identity requires an independently verified version pin and source file digests; latest npm/npx alone does not prove an immutable upstream source.

After installation, inspect local Codex-shaped skill folders without executing third-party scripts:

```text
python scripts/validate_ux_ui_orchestra.py --inspect-originals /path/to/project
```

Expected directories: `.agents/skills/impeccable`, `.agents/skills/design-taste-frontend`, `.agents/skills/ui-ux-pro-max`. `FILES_PRESENT_UNATTESTED` includes a local tree checksum but proves neither upstream provenance nor actual discovery and invocation by Codex Desktop. On an ALL_THREE design request, the coordinator requires three actual, evidence-backed invocations. If one is unavailable, it cannot claim the whole design package is ready for approval. Honest task-appropriate visual evidence and explicit owner approval remain required.
