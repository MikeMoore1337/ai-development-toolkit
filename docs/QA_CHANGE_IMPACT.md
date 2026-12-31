# Change-aware QA regression selection (read-only)

[Русская версия](ru/QA_CHANGE_IMPACT.md)

This optional helper implements the **planning worksheet** from [Change Impact Analysis](../extensions/qa/skills/change-impact-analysis/SKILL.md), supported by [Requirements Traceability](../extensions/qa/skills/requirements-traceability/SKILL.md) and [Quality Gate Assessment](../extensions/qa/skills/quality-gate-assessment/SKILL.md). It is **not** a separate test runner, a code graph, a CI quality gate, or a substitute for the project release policy.

## Offline examples

Supply explicitly changed paths:

```bash
python scripts/qa_change_impact.py --paths frontend/views/Workout.tsx backend/api/schema.py db/migrations/101.sql
```

Or compare two **locally available exact 40-character git commit hashes** of a repository you are authorized to inspect:

```bash
python scripts/qa_change_impact.py --root /path/to/repo --repository org/repo --git-base BASE_40_SHA --git-head HEAD_40_SHA
```

On Windows, use a Windows path for `--root`. These commands do **not** fetch repositories, call models, install dependencies, execute pytest/Playwright, or modify product projects. `--output report.json` can write a new report file but never overwrite existing evidence. Never pass private file contents or customer PII as arguments.

## What the result actually means

The script matches file-path tokens to surface rules for AUTH, PRIVACY, API, DB, UI, ASYNC, CI. For example, an auth change suggests negative access, tenant isolation, and PII checks; migrations require both integrity and rollback or an explicit blocker; an API + UI diff suggests a bounded cross-layer journey. Unknown paths trigger a mandatory human impact review, **not** a green result.

Each recommendation includes `changed_paths`, `risk`, `purpose`, `status = NOT_RUN`, `evidence = PATH_HEURISTIC_ONLY` and empty execution receipts. Even with a pinned git diff, the helper cannot establish all transitive callers, changes hidden in differently named files, API contract details, available tests, acceptance criteria, or production results. For these, an engineer must inspect actual code, consumer traces, issue AC and target project's `AGENTS.md`. Additional tests may be necessary; never interpret this as permission to skip existing required CI or owner gates.

The `fixtures/qa_change_impact_cases.json` cases are **synthetic** PR examples spanning different application architectures. Passing their oracles proves deterministic lower-bound check suggestions, *not* that those applications were accessed or their tests executed.

## Catalog-backed QA guidance (Issue #278)

Each suggested check now includes a `guidance` object with a **profile hint**, **skill hint** and **candidate test scenario**. All profile/skill pairs belong to the existing `MANIFEST.json` catalog; no profile or test runner is installed or invoked. For example, AUTH links to `qa-security` / `security-testing` and a deny-by-default access scenario, API links to `qa-contract` / `contract-testing`, DB to `data-engineering` / `database-validation`, UI to `qa-ui` / `playwright-testing`, ASYNC to `reliability-testing` / `background-processing`, PRIVACY to `qa-security`, and CI to `devops-infrastructure` / `release-safety`.

The `source` marker is `STATIC_MANIFEST_CATALOG_HINT`: the suggestion is **only** a source-declared starting point. `client_skill_activation=NOT_VERIFIED`, `test_execution=NOT_RUN`, and `test_command=null` remain unchanged. Unknown file paths recommend `change-impact-analysis` to investigate the subsystem instead of inventing a concrete test or claiming a safe release. The same guidance is attached to checks added by optional bounded diff inspection, without removing any original critical test. It cannot identify unobserved call sites, affected consumers or passing tests.

## Persisted-state and dependent-consumer risk hints

With `--inspect-diff`, added or removed markers such as `mutation_id`, `expected_version`, `request_fingerprint`, `is_completed` and version assignments produce the **PERSISTED_STATE** signal. It adds `state-integrity` (version, persistence and no-op-write invariants), `async-replay` (idempotency, retries and conflicts), and `consumer-review` (manual search for direct callers). API hints also add `consumer-review`. A token match is **not** proof of known consumers, database migrations, test results or a call graph.

For example, a workout-set service change can affect an unchanged HTTP PATCH route, planned progression and frontend offline queue. Review such consumers **manually** and connect real tests and acceptance criteria through the separately approved test map. False positives are possible; application-level version assignments do not automatically require a migration or rollback. All recommended checks remain `NOT_RUN` until independently executed.

## Manual handoff

Map `changed path → affected consumer/contract → failure mode → named test → oracle → status → receipt`. Use the project's QA orchestration and traceability flow if several boundaries are involved. Actual test execution and resulting PASS/FAIL must be recorded separately, against an exact commit and environment; do not overwrite NOT_RUN with an assumption.


## Optional mapping to project-owned test and requirement IDs

For projects that already maintain a test/requirements inventory, provide an **explicit, separately reviewed** JSON mapping:

```bash
python scripts/qa_change_impact.py --paths frontend/views/workout.tsx backend/api/schema.py --test-map fixtures/qa_change_impact_test_map.json
```

The optional map uses schema version 1 and `entries` with an `id`, a **directory prefix** (`frontend/views/`), `check_ids` (from the existing QA check catalog), `test_ids` (symbolic references), and `requirement_ids` (project-owned IDs). A bounded exact directory-prefix match is required; no regular expressions, shell commands, executable hooks, remote fetches or automatically generated test IDs are accepted.

The additional `declared_test_candidates` contain the mapping ID, test ID, requirement IDs, matched changed paths, and explicit `NOT_RUN` / `OWNER_DECLARED_NOT_VERIFIED`. The `unmapped_check_ids` list identifies recommended checks with **no declared mapping**. Neither mapping entry existence nor syntactic validation proves a test exists, is relevant, or has passed. All critical checks from the original risk plan remain mandatory; the map can never suppress them.

The supplied `fixtures/qa_change_impact_test_map.json` is **synthetic only**: its test IDs and acceptance IDs are not claims about any real application. A real project's owner must approve a local mapping and inspect actual test files, changed behavior and AC before assigning work. Never treat declared tests as execution evidence or bypass protected project release rules.


## Compare a saved pytest collection

Use `--pytest-collection` to add a `pytest_collection` section after path and optional diff analysis. Without it the existing report stays unchanged. The analyzer reads JSON. It never imports the project or runs pytest. Collection itself can load plugins and project code. Only collect separately in a trusted, authorized checkout, for example with `python -m pytest --collect-only -q`. Keep just the nodeids, exclude summaries and remove sensitive parameter values before sharing a report.

Save this synthetic example as `collection.json` and run the command from the Toolkit root.

```json
{
  "schema_version": 1,
  "source": "pytest-collect-only",
  "revision": null,
  "nodeids": [
    "tests/security/test_tenant.py::test_denied_other_tenant",
    "tests/security/test_tenant.py::TestRole::test_denied_other_tenant[reader]"
  ]
}
```

```bash
python scripts/qa_change_impact.py --paths backend/auth/session.py --test-map fixtures/qa_change_impact_test_map.json --pytest-collection collection.json
```

The map connects `backend/auth/session.py` to `auth-boundary` and `privacy-boundary` (both `CRITICAL`), requirement `FIXTURE-TENANT-ISOLATION` and the first nodeid. Inspect `matches` by declared test ID. Each entry gives the result, reason, exact `nodeid` or `null` and `links` to the mapping, checks, risks, changed paths and requirements. A path must match both the directory prefix and the check. The class method is a different test.

Here the name is `FOUND` but the revision is `UNVERIFIED`. To check a revision, record the full commit of the clean checkout used for collection and replace `null` with that SHA. Replace `--paths backend/auth/session.py` with `--root /path/to/repo --git-base BASE_40_SHA --git-head HEAD_40_SHA` using real local commits. Add `--inspect-diff` for content hints. Only an equal collection revision and locally compared head produce `revision_status=MATCH`. This compares labels against the diff. It cannot authenticate the file or prove collection completeness. A missing revision, path-only input or SHA mismatch leaves every affected check and path in `risks_without_tests`.

| Result | Rule |
| --- | --- |
| `FOUND` | One exact case-sensitive match, including path, classes and any parameter suffix. |
| `MISSING_OR_RENAMED` | The full ID is absent. A filtered or empty collection can look like a rename or removal. |
| `AMBIGUOUS` | Duplicate nodeid, multiple short-name candidates or several parameter variants without an exact match. |
| `UNKNOWN` | Symbolic or incomplete ID, including a unique short name or a single variant missing its parameter in the map. |

Use slash-separated relative `.py` paths and `::` between Python identifiers. Parameters are opaque. Declare each case explicitly, e.g. `tests/test_role.py::TestRole::test_read[guest]`. Map v1 accepts a simple parameter suffix containing ASCII letters, digits, `_`, `.`, `:` and `-`, within the 160-character ID limit. Use `requirement_ids: []` when no requirement applies.

The UTF-8 JSON object accepts only the fields above. `source` is a label starting with an ASCII letter followed by up to 79 letters, digits, `_`, `.` or `-`. `revision` is optional, null or 40 lowercase hex digits. Use at most 1 MiB, 10,000 nodeids of up to 512 printable characters each, and 2,097,152 total path characters across expanded map candidates. Malformed or oversized input exits with code 2 before writing a report.

`unmapped_check_ids` tracks missing declarations. `risks_without_tests` also covers missing, ambiguous or unverified links, including partial path coverage. With no map all risks remain. A collection never clears required checks. They remain `NOT_RUN` with `executed_tests=0` and `gate=INSUFFICIENT_EVIDENCE`. Omit the option to return to the original plan.

## Optional bounded inspection of changed source lines

For a *local repository with both full commit SHAs*, opt in to the bounded text-diff heuristic:

```bash
python scripts/qa_change_impact.py --root /path/to/repo --git-base BASE_40_SHA --git-head HEAD_40_SHA --inspect-diff
```

The script uses Git's built-in diff with external diffs, textconv, color and rename detection disabled, up to **256 KiB** of UTF-8 patch data. It recognizes narrow tokens in added/removed lines (API endpoints, authorization, SQL migration, UI state, background jobs, privacy and deploy controls). Only per-file counts and *surface categories* are returned - **never changed source text, matched values or credentials**. Unknown or binary files require manual investigation. Oversized or malformed patches fail closed.

The optional `diff_content` section reports `LOCAL_PATCH_TOKEN_HINTS_ONLY`. These content hints may **add** recommended checks, but cannot suppress checks inferred from paths or satisfy required CI. The resulting checks still show `NOT_RUN`, and `gate` remains `INSUFFICIENT_EVIDENCE`. Explicit test maps remain `OWNER_DECLARED_NOT_VERIFIED`. Even a recognized SQL token is not evidence that an actual database migration is required, its consumers are known or the patch is safe.

Do not use `--inspect-diff` with `--paths`: a filename list has no verified patch content. This feature is a local, read-only analysis helper - not a complete diff parser, call graph, runtime execution, security audit or deployment gate. Run it only on source you are authorized to access.
