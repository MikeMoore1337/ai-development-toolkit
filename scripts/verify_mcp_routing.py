"""Exercise the checked-out adapters over newline-delimited JSON-RPC."""
import argparse
import asyncio
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
from collections import Counter
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVERS = {
    "project": ("scripts/toolkit_mcp.py", "serve"),
    "personal": ("integrations/personal-mcp/adt-personal/mcp/adt_mcp.py", "--source", "."),
}
SETS = dict(holdout=38, untuned_20261024=16, stress_20261024=48,
            exploratory_20261023=18, release_probes_20261023=12, holdout_342=24)
LIMITS = {"task": 12000, "stage": 4000, "query": 500}
TOOLS = dict(route_task=["task"], prepare_stage=["task", "stage"], assess_skill_coverage=["query"])
UNKNOWN = {"NO_POSITIVE_INTENT", "INSUFFICIENT_EVIDENCE"}


class Failure(Exception):
    pass


def check(ok, reason):
    if not ok:
        raise Failure(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate_schema(tools, side):
    schemas = {t["name"]: t["inputSchema"] for t in tools}
    check(len(schemas) == len(tools), "duplicate tool")
    extra = dict(search_skills=["query"], catalog=[]) if side == "project" else dict(prepare_task=["task"], info=[])
    for name, keys in (TOOLS | extra).items():
        schema = schemas["toolkit_" + name]
        check(schema["type"] == "object" and sorted(schema.get("required", [])) == sorted(keys), "required")
        for key in keys:
            spec = schema["properties"][key]
            check(spec["type"] == "string" and spec["minLength"] == 1
                  and spec["maxLength"] == LIMITS[key] and spec["pattern"] == r"\S", "schema " + key)


def strict_rpc_json(text):
    def unique(pairs):
        obj = dict(pairs)
        check(len(obj) == len(pairs), "rpc duplicate key")
        return obj

    def reject_constant(_):
        raise Failure("rpc non-finite number")

    return json.loads(text, object_pairs_hook=unique, parse_constant=reject_constant)


def unpack(line, seq):
    check(line.endswith(b"\n"), "rpc EOF")
    msg = strict_rpc_json(line.decode("utf8"))
    check(msg["jsonrpc"] == "2.0" and type(msg["id"]) is int and msg["id"] == seq
          and "error" not in msg and isinstance(msg.get("result"), dict), "rpc envelope")
    return msg["result"]


def result(body, invalid=None):
    check(isinstance(body["content"], list) and len(body["content"]) == 1, "content block count")
    item = body["content"][0]
    check(item["type"] == "text" and isinstance(item["text"], str), "content")
    if invalid:
        check(body.get("isError") is True and invalid in item["text"]
              and str(LIMITS[invalid]) in item["text"], "expected rejection " + invalid)
        return
    check(body.get("isError", False) is False, "unexpected tool error")
    data = body["structuredContent"]
    # Python equality treats True and 1 as equal even inside nested structures.
    text = strict_rpc_json(item["text"])
    check(isinstance(data, dict) and json.dumps(text, sort_keys=True) == json.dumps(data, sort_keys=True),
          "structured content")
    return data


class Client:
    def __init__(self, process, timeout, report):
        self.p, self.timeout, self.report = process, timeout, report
        self.seq = 0

    async def exchange(self, method, params, notify):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            self.seq += 1
            self.report["calls"] += 1
            msg["id"] = self.seq
        self.p.stdin.write((json.dumps(msg, ensure_ascii=False) + "\n").encode())
        await self.p.stdin.drain()
        if not notify:
            return unpack(await self.p.stdout.readline(), self.seq)

    async def rpc(self, method, params, notify=False):
        return await asyncio.wait_for(self.exchange(method, params, notify), self.timeout)

    async def call(self, name, invalid=None, **args):
        return result(await self.rpc("tools/call", dict(name="toolkit_" + name, arguments=args)), invalid)


@asynccontextmanager
async def server(side, timeout, report):
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {"PATH", "SYSTEMROOT", "WINDIR", "TMP", "TEMP", "TMPDIR", "LANG"}}
    p = await asyncio.create_subprocess_exec(
        sys.executable, "-B", "-X", "utf8", *SERVERS[side], cwd=ROOT, env=env,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL, limit=4 << 20)
    report["processes"] += 1
    try:
        c = Client(p, timeout, report)
        init = await c.rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                              clientInfo=dict(name="routing-check", version="1")))
        check(init["protocolVersion"] == "2025-06-18" and "tools" in init["capabilities"], "initialize")
        report["servers"][side] = init["serverInfo"]["version"]
        await c.rpc("notifications/initialized", {}, True)
        validate_schema((await c.rpc("tools/list", {}))["tools"], side)
        yield c
        p.stdin.close()
        check(not await asyncio.wait_for(p.stdout.read(1), timeout), "unsolicited rpc")
        check(await asyncio.wait_for(p.wait(), timeout) == 0, "server exit")
    finally:
        if p.returncode is None:
            try:
                p.kill()
            except ProcessLookupError:
                pass
            while await p.stdout.read(65536):
                pass
            await p.wait()


async def identity(clients, report, manifest):
    catalog = await clients["project"].call("catalog")
    info = await clients["personal"].call("info")
    from install import skill_sources
    skills = sorted(skill_sources(manifest))
    check(catalog["skills"] == skills and len(skills) == info["skills"]
          and catalog["profiles"] == sorted(manifest["profiles"])
          and len(catalog["profiles"]) == info["profiles"]
          and catalog["version"] == info["toolkit_version"] == manifest["version"]
          and info["source_revision"] == report["sha"] and Path(info["source"]).resolve() == ROOT
          and info["mcp_server_version"] == report["servers"]["personal"]
          and info["mode"] == "READ_ONLY", "catalog or revision")



# Approved bilingual examples, independent of production keyword tables.
GOLD = [
    ("qa-python", "Напиши автотесты для API на pytest", "Write API tests with pytest"),
    ("docs-technical", "Обнови документацию API", "Update the API documentation"),
    ("ui-orchestra", "Сделай редизайн приложения", "Redesign the app"),
    ("backend", "Не нужен SEO-аудит. Проверь REST API", "Skip SEO audit. Check REST API"),
    ("qa-python", "Не нужен SEO-аудит. Напиши тесты на pytest", "Skip SEO audit. Write pytest tests"),
    ("audit", "Проведи аудит интерфейса без изменений", "UI audit only"),
    ("export", "Дай промпт для Codex", "Give me a prompt for Codex"),
    ("export", "Давай промпт для Codex", "Prepare a prompt for Codex"),
    ("export", "Подготовь промпт для Codex", "Generate a prompt for Codex"),
    ("export", "Сгенерируй промпт для Codex", "Write a prompt for Codex"),
    ("export", "Давай промпт для Codex на выполнение Package 5", "Give me a prompt for Codex to implement Package 5"),
    ("export", "Подготовь промпт для редизайна приложения", "Generate a prompt to redesign the app"),
    ("export", "Напиши промпт для создания автотестов на Python", "Give me a prompt for pytest API tests"),
    ("execute", "Выполни промпт из файла", "Execute the prompt from the file"),
    ("execute", "Реализуй задачу по этому промпту", "Implement this task using this prompt"),
    ("execute", "Сделай сайт по этому промпту", "Build the website using this prompt"),
    ("execute", "Не пиши промпт, исправь ошибку", "Do not write a prompt, fix the bug"),
    ("execute", "Codex, исправь баг в API", "Codex, fix the API bug"),
    ("NO_POSITIVE_INTENT", "Не пиши промпт", "Do not write a prompt"),
    ("review", "Проведи независимое ревью PR", "Review PR"),
    ("review", "Проведи ревью diff без правок", "Review this diff for defects, read only"),
    ("qa-ui", "Проверь UI-тесты", "Review UI tests"),
    ("observability-sre", "Разбери недоступность API", "API is unavailable"),
    ("observability-sre", "Разбери недоступность сервиса", "Service unavailable"),
    ("observability-sre", "Алерт пришёл поздно", "Investigate the delayed alert"),
    ("accessibility-qa", "Проверь WCAG", "Check WCAG 2.2"),
    ("accessibility-qa", "Проверь навигацию с клавиатуры", "Check keyboard navigation"),
    ("accessibility-qa", "Проверь скринридер", "Test with a screen reader"),
    ("INSUFFICIENT_EVIDENCE", "Нужна помощь с проектом", "Help with this please"),
    ("optout", "Без установки, проверь REST API", "Check REST API without installing anything"),
    ("fix", "Исправь код в PR", "Review PR and fix the bug"),
    ("ci", "Разберись с падением CI", "Diagnose CI failure"),
    ("review-tests", "Проведи ревью PR и проверь тесты pytest", "Review PR and check pytest tests"),
    ("exclude", "Проверь REST API. Не нужен SEO-аудит. Не используй security-testing",
     "Check REST API. Skip seo-audit. Skip security-testing"),
]


def cases(report):
    rows = {}
    def put(group, key, query, language=None, **fields):
        uid = group + "/" + key
        check(re.fullmatch("[a-zA-Z0-9_-]+", key) and uid not in rows and isinstance(query, str) and query.strip(), "duplicate or invalid case")
        rows[uid] = dict(query=query, language=language or ("ru" if re.search("[а-яА-ЯёЁ]", query) else "en"),
                         group=group, **fields)

    def read(name):
        data = (ROOT / "fixtures" / (name + ".json")).read_bytes()
        report["datasets"][name] = digest(data.replace(b"\r\n", b"\n"))
        return json.loads(data)

    report["datasets"]["gold"] = digest(json.dumps(GOLD).encode())
    for i, (target, ru, en) in enumerate(GOLD, 1):
        check(isinstance(target, str) and target.strip(), "invalid gold target")
        for lang, q in zip(("ru", "en"), (ru, en)):
            bad = ["seo-audit"] if i in (4, 5) else []
            if target == "exclude":
                bad = ["seo-audit", "security-testing"]
            put("gold", str(i) + lang, q, language=lang, target=target, forbidden=bad)
    check(len(GOLD) == 34 and len({r["query"] for r in rows.values()}) == 68, "gold inventory")
    for group, size in SETS.items():
        data = read("skill_routing_" + group)["cases"]
        check(len(data) == size, "dataset size")
        for item in data:
            key = item["id"]
            bad = item.get("forbidden", [])
            if group in ("stress_20261024", "holdout_342") and item["kind"] == "negative":
                check(bad and all(isinstance(s, str) and s for s in bad), "invalid forbidden")
            put(group, key, item["query"], forbidden=bad, kind=item["kind"],
                expected=item.get("expected_primary", item.get("expected", [])))
    for prefix, group, low, high in (("s296", "stress_20261024", 13, 18), ("s342", "holdout_342", 7, 10)):
        for lang in ("ru", "en"):
            for i in range(low, high + 1):
                row = rows[f"{group}/{prefix}-{lang}-{i:02}"]
                check(row["kind"] == "negative" and strings(row["forbidden"]), "lost prohibition")
    rows["holdout/h07"]["target"] = "observability-sre"
    check(sum(bool(x["forbidden"]) for x in rows.values() if x["group"] in SETS) == 20,
          "negative inventory")
    for key, ru, en, hypothesis in read("mcp_paraphrases")["pairs"]:
        for lang, q in zip(("ru", "en"), (ru, en)):
            put("pairs", key + lang, q, language=lang, hypothesis=hypothesis,
                forbidden=["seo-audit"] if key in ("U02", "N10") else [])
    check(all(rows[f"pairs/{key}{lang}"]["forbidden"] for key in ("U02", "N10")
              for lang in ("ru", "en")), "lost pair prohibition")
    check(sum(x["group"] == "pairs" for x in rows.values()) == 48, "pair inventory")
    return rows


def strings(items):
    check(isinstance(items, list) and all(isinstance(x, str) and x for x in items), "string array")
    return items


def recommendations(data):
    names = set()
    for field in ("profile", "primary_profile", "stage_profile", "role_to_consult"):
        names.add(data.get(field))
    for field in ("profiles secondary_profiles deferred_profiles priority_skills primary_skills "
                  "auxiliary_profiles auxiliary_skills selected_skills candidate_skills suggested_skills "
                  "deferred_skills remaining_skills_to_consult skills_to_consult missing_skills roles").split():
        names.update(strings(data.get(field, [])))
    for field in ("skills", "loaded_skills", "loaded_roles", "candidates"):
        for item in data.get(field, []):
            names.add(item if isinstance(item, str) else item.get("skill", item.get("name")))
    for field in ("routing_decision", "required_setup", "skill_coverage"):
        if field in data:
            names.update(recommendations(data[field]))
    return names - {None}


def route(data, side, sha):
    d = data["routing_decision"]
    check(data["source_revision"] == sha and d["schema_version"] == 1, "revision")
    check(d["installation_performed"] is False and d["project_files_changed"] is False
          and d["execution"] == "NOT_RUN" and d["client_activation"] == "NOT_OBSERVED", "side effect")
    check(d["intent_mode"] in ("FULFILL_REQUEST", "EXPORT_PROMPT")
          and isinstance(data["profile"], str) and isinstance(data["visual_phase"], str)
          and isinstance(d["status"], str) and type(data["review_only"]) is bool, "decision")
    check(d["status"] in UNKNOWN | {"SUGGESTIONS_ONLY"}
          and d["setup_restriction"] in (None, "USER_OPT_OUT", *UNKNOWN), "decision status")
    for field in ("primary_skills", "auxiliary_profiles", "auxiliary_skills"):
        strings(d[field])
    check(d["primary_profile"] == (None if d["status"] in UNKNOWN else data["profile"]), "primary")
    skills = data["skills"]
    check(isinstance(skills, list), "skills")
    if side == "project":
        check(data["status"] == "ADVISORY_ONLY", "project status")
        skills = [item["skill"] for item in skills]
    return dict(profile=data["profile"], mode=d["intent_mode"], status=d["status"],
                restriction=d["setup_restriction"], visual=data["visual_phase"],
                priority=strings(data["priority_skills"]), skills=strings(skills),
                secondary=strings(data["secondary_profiles"]), deferred=strings(data["deferred_profiles"]),
                review=data["review_only"])


def oracle(target, r):
    expected = {"audit": "ui-orchestra", "export": "prompt-refinement", "exclude": "backend",
                "optout": "backend"}.get(target, target)
    check(r["mode"] == ("EXPORT_PROMPT" if target == "export" else "FULFILL_REQUEST"), "intent")
    if target in UNKNOWN:
        check(r["status"] == target, "uncertainty")
    elif target in ("review", "review-tests"):
        check(r["priority"][:1] == ["code-review"] and r["review"]
              and "implementation" not in r["skills"], "review")
    elif target == "fix":
        check(not r["review"] and "implementation" in r["skills"], "mixed request")
    elif target == "execute":
        check(r["profile"] != "prompt-refinement", "execution")
    elif target == "ci":
        check((r["profile"] in ("qa-ci", "observability-sre") or r["status"] == "INSUFFICIENT_EVIDENCE")
              and not r["review"], "CI diagnosis")
    else:
        check(r["profile"] == expected and r["status"] not in UNKNOWN, "profile")
    if target == "audit":
        check(r["visual"] == "audit-only", "audit")
    if target == "export":
        check(r["visual"] == "none" and r["priority"][:1] == ["prompt-refinement"], "prompt")
    if target == "optout":
        check(r["restriction"] == "USER_OPT_OUT", "installation opt-out")
    if target in ("qa-python", "backend", "ui-orchestra", "docs-technical", "accessibility-qa", "qa-ui"):
        check(r["priority"] and r["priority"][0] in r["skills"], "missing priority")
    if target == "observability-sre":
        check("accessibility-qa" not in r["secondary"], "incident")


def setup(data, known=True):
    d, policy = data["routing_decision"], data["required_setup"]
    check(data["installation_performed"] is False and data["project_files_changed"] is False
          and not data["load_errors"] and len(data["loaded_skills"]) <= 3, "preparation")
    skills = strings(policy["skills"])
    if not known or d["status"] in UNKNOWN or d["setup_restriction"]:
        check(policy["status"] != "INSTALL_MISSING" and not skills, "unjustified setup")
        check(policy["status"] == ("GUIDANCE_ONLY" if d["setup_restriction"] else "DISCOVERY_REQUIRED"),
              "setup status")
    else:
        missing = strings(data["missing_skills"])
        check(policy["status"] == ("INSTALL_MISSING" if missing else "VERIFY_TOOLS")
              and len(skills) == min(3, len(missing)) and set(skills) <= set(missing)
              and set(skills + data["remaining_skills_to_consult"]) == set(missing), "setup consistency")
    return policy["status"]


async def exercise(c, side, case, row, sha):
    q = case["query"]
    bad = set(case["forbidden"])
    target = case.get("target")
    data = await c.call("route_task", task=q)
    r = row[side] = route(data, side, sha)
    stage = await c.call("prepare_stage", task=q, stage=q)
    r["stage"] = stage["stage_profile"]
    r["deferred_skills"] = strings(stage["deferred_skills"])
    responses = [data, stage]
    prep = None
    if bad:
        responses.append(await c.call("prepare_stage", task=q, stage="Implement backend API and pytest tests",
                                      requested_skills=sorted(bad)))
    if side == "personal":
        prep = await c.call("prepare_task", task=q, existing_skills=[], existing_roles=[])
        responses.append(prep)
        r["setup"] = setup(prep)
        check(prep["primary_profile"] == r["profile"] and prep["selected_skills"] == r["skills"]
              and prep["routing_decision"] == data["routing_decision"], "prepare drift")
        if target == "review-tests":
            check([x["name"] for x in prep["loaded_skills"]] == ["code-review", "api-testing", "pytest-test-design"]
                  and prep["remaining_skills_to_consult"], "context budget")
        if target in ("review", "review-tests"):
            check(prep["role_to_consult"] == "reviewer" and prep["review_only"], "reviewer")
    for s in responses[1:]:
        if "stage_profile" in s:
            check(s["execution"] == "NOT_RUN" and s["source_revision"] == sha
                  and isinstance(s["loaded_skills"], list), "stage contract")
        check(s["project_files_changed"] is False and not s["load_errors"], "stage failure")
    r["violations"] = sorted(bad.intersection(set().union(*map(recommendations, responses))))
    if "hypothesis" in case:
        r["hypothesis_match"] = hypothesis_matches(case["hypothesis"], r, data, stage, prep)
    check(not r["violations"], "forbidden")
    check(r["stage"] == data["routing_decision"]["primary_profile"], "stage drift")
    if target == "audit":
        check(stage["visual_gate"] == "APPROVAL_REQUIRED", "visual gate")
    if target == "export":
        check(stage["visual_gate"] == "NOT_REQUIRED_BY_ROUTER", "export gate")
    if target:
        oracle(target, r)
        if target in ("review", "review-tests"):
            check("reviewer" in data["roles"] and "implementation" not in stage["candidate_skills"], "review role")


async def boundaries(c, side):
    tools = TOOLS | (dict(search_skills=["query"]) if side == "project" else dict(prepare_task=["task"]))
    for tool, keys in tools.items():
        for key in keys:
            sizes = dict(task=[0, 1, 499, 500, 501, 5999, 6000, 6001, 11999, 12000, 12001],
                         stage=[3999, 4000, 4001], query=[499, 500, 501])[key]
            for value in ["   ", None, 1, False, [], {}] + [("я" * n + " pytest")[-n:] if n else "" for n in sizes]:
                valid = isinstance(value, str) and value.strip() and len(value) <= LIMITS[key]
                args = dict.fromkeys(keys, "pytest")
                args[key] = value
                res = await c.call(tool, None if valid else key, **args)
                if valid and key != "query" and len(value) > 1:
                    field = dict(route_task="profile", prepare_task="primary_profile", prepare_stage="stage_profile")
                    check(res[field[tool]] == "qa-python", "truncated input")
                if valid and key == "query":
                    check(isinstance(res["matches" if tool == "search_skills" else "candidates"], list), "query")
    q = "Review API; skip ".ljust(11989, "z") + " api-design"
    for tool in tools:
        if "task" in tools[tool]:
            args = dict(stage="x" * 3996 + " API", requested_skills=["api-design"]) if tool == "prepare_stage" else {}
            check("api-design" not in recommendations(await c.call(tool, task=q, **args)), "tail ban")
            native = await c.call(tool, task="Review PR", external_controller="superpowers", **args)
            check(native["status"] == "NATIVE_UPSTREAM_PASSTHROUGH" and not recommendations(native)
                  and native["required_setup"]["status"] == "SKIPPED_EXTERNAL_NATIVE", "native")


async def inventory(c):
    for task, extra in [("Review PR", {}), ("Write pytest tests", {}), ("Help with this please", {}), ("Skip seo-audit", {}),
                        ("Write pytest tests without installing anything", {}),
                        ("Help with this please", {"profile": "backend"}),
                        ("Review PR", {"external_controller": "superpowers"})]:
        base = await c.call("prepare_task", task=task, existing_skills=[], existing_roles=[], **extra)
        skills = base.get("selected_skills", [])
        for kw in [{}, dict(existing_roles=[]), dict(existing_skills=[]),
                   dict(existing_skills=skills[:1], existing_roles=[]),
                   dict(existing_skills=skills, existing_roles=["reviewer"])]:
            p = await c.call("prepare_task", task=task, **extra, **kw)
            if "external_controller" in extra:
                check(not recommendations(p) and p["status"] == "NATIVE_UPSTREAM_PASSTHROUGH", "native")
                continue
            status = setup(p, "existing_skills" in kw)
            present = set(kw.get("existing_skills", []))
            check(not present.intersection(p["required_setup"]["skills"])
                  and not present.intersection(x["name"] for x in p["loaded_skills"]), "repeated skill")
            if extra:
                check(p["primary_profile"] == "backend", "explicit")
            if task == "Review PR":
                if kw.get("existing_skills") == []:
                    check(status == "INSTALL_MISSING" and "code-review" in p["required_setup"]["skills"], "missing")
                if kw.get("existing_skills"):
                    check(not p["loaded_skills"] and not p["required_setup"]["skills"], "reload")
                    if kw["existing_roles"]:
                        check(not p["loaded_roles"], "role reload")


async def explain(c, side, report):
    stage = await c.call("prepare_stage", task="Review PR", stage="Review PR", explain=True)
    item = stage["loaded_skills"][0]
    check(item["name"] == "code-review" and not item["truncated"]
          and stage["diagnostics"]["explanation"]["profile"] == stage["stage_profile"], "stage explanation")
    reuse = await c.call("prepare_stage", task="Review PR", stage="Review PR",
                         consulted_skills={"code-review": item["sha256"]})
    check(reuse["already_consulted"] == ["code-review"] and not reuse["loaded_skills"], "reuse")
    q = "Review PR\nконтекст_604"
    normal = await c.call("route_task", task=q)
    data = await c.call("route_task", task=q, explain=True)
    check(route(normal, side, report["sha"]) == route(data, side, report["sha"]), "explain drift")
    diag = data["diagnostics"]
    report["adapters"][side] = diag["adapter_version"]
    check(diag["adapter_version"] == ("UNVERSIONED_SCRIPT" if side == "project" else report["servers"][side]),
          "adapter version")
    e = diag["explanation"]
    check(diag["source_sha"] == report["sha"] and diag["toolkit_version"] == report["version"]
          and diag["version_boundaries"]["installed_chatgpt_plugin"] == "NOT_VERIFIED"
          and diag["client_activation"] == "NOT_VERIFIED"
          and e["profile"] == normal["profile"] and e["mode"] == normal["routing_decision"]["intent_mode"]
          and e["priority_skills"] == normal["priority_skills"]
          and "контекст_604" not in json.dumps(e, ensure_ascii=False), "diagnostics")


def hypothesis_matches(label, r, data, stage, prep):
    """Score only the diagnostic claim. Project exposes policy, Personal also prepares."""
    status = r["status"]
    priority = r["priority"][:1]
    decision = data["routing_decision"]
    # These probes start with no consulted guidance. Check the actual load as
    # well as the recommendation, even if the two adapters agree with each other.
    primary = decision["primary_skills"]
    if (r["violations"] or stage.get("review_only") != r["review"]
            or r["stage"] != decision["primary_profile"]
            or [item.get("name") for item in stage["loaded_skills"]] != primary):
        return False
    if status not in UNKNOWN and (not priority or priority != primary
                                  or priority[0] not in r["skills"]):
        return False
    if prep is not None:
        loaded = [item.get("name") for item in prep["loaded_skills"]]
        if (prep.get("review_only") != r["review"] or prep.get("visual_phase") != r["visual"]
                or loaded[:1] != primary or not set(loaded) <= set(r["skills"])):
            return False
    if r["restriction"] and (data["required_setup_policy"].get("mode") != "GUIDANCE_ONLY"
                             or (prep is not None and r.get("setup") != "GUIDANCE_ONLY")):
        return False
    if label.startswith("EXPORT_PROMPT"):
        return (r["mode"] == "EXPORT_PROMPT" and r["profile"] == "prompt-refinement"
                and priority == ["prompt-refinement"] and r["visual"] == "none"
                and stage.get("visual_gate") == "NOT_REQUIRED_BY_ROUTER"
                and not r["review"] and status not in UNKNOWN)
    if r["mode"] != "FULFILL_REQUEST" or r["profile"] == "prompt-refinement":
        return False
    if label.startswith("code-review"):
        return (priority == ["code-review"] and r["review"] and status not in UNKNOWN
                and "reviewer" in data["roles"] and "implementation" not in r["skills"]
                and "implementation" not in stage["candidate_skills"]
                and (prep is None or (prep.get("role_to_consult") == "reviewer"
                                      and [item.get("name") for item in prep["loaded_roles"]] == ["reviewer"])))
    if r["review"]:
        return False
    if label.startswith("FULFILL_REQUEST"):
        return True
    if label.startswith("diagnosis"):
        return ((r["profile"] == "observability-sre" and status not in UNKNOWN
                 or status == "INSUFFICIENT_EVIDENCE")
                and "accessibility-qa" not in [r["profile"], *r["secondary"], *r["deferred"]]
                and "accessibility-testing" not in r["skills"])
    target = label.split(",")[0]
    if target in UNKNOWN:
        return status == r["restriction"] == target
    if status in UNKNOWN:
        return False
    if label.startswith("test review"):
        return (r["profile"] in ("qa-ui", "qa-core") and r["visual"] == "none"
                and priority[0] in ("playwright-testing", "e2e-testing", "test-review", "test-analysis-design"))
    if label.startswith("positive intent"):
        return r["restriction"] == "USER_OPT_OUT"
    if target == "ui-orchestra":
        return (r["profile"] == target and r["visual"] == "audit-proposal"
                and stage.get("visual_gate") == "APPROVAL_REQUIRED")
    if "confirmed missing skills" in label:
        return (r["profile"] == target and not r["restriction"]
                and data["required_setup_policy"].get("mode") == "INSTALL_MISSING_FOR_CURRENT_TASK"
                and (prep is None or r.get("setup") == "INSTALL_MISSING"))
    return r["profile"] == target


def metrics(rows):
    counts = Counter(both_general=0, both_specialized=0, one_specialized=0, total=len(rows), executed=sum(bool(r.get("done")) for r in rows))
    counts["skipped"] = counts["total"] - counts["executed"]
    for row in rows:
        counts["failed"] += bool(row["errors"])
        if "hypothesis" in row:
            for side in SERVERS:
                match = row.get(side, {}).get("hypothesis_match")
                counts[side + "_hypothesis_total"] += 1
                counts[side + "_hypothesis_match"] += match is True
                counts[side + "_hypothesis_unmeasured"] += match is None
        if not all("violations" in row.get(s, {}) for s in SERVERS):
            continue
        a, b = row["project"], row["personal"]
        counts["compared"] += 1

        for key in ("profile", "mode", "status", "priority", "stage"):
            counts[key + "_match"] += a[key] == b[key]
            counts[key + "_mismatch"] += a[key] != b[key]
        general = sum(r["profile"] == "general" for r in (a, b))
        counts[("both_specialized", "one_specialized", "both_general")[general]] += 1
        for side in SERVERS:
            r = row[side]
            counts[side + "_forbidden"] += bool(r["violations"])
            target = row.get("target")
            if target:
                counts[side + "_mode_total"] += 1
                counts[side + "_mode_correct"] += r["mode"] == (
                    "EXPORT_PROMPT" if target == "export" else "FULFILL_REQUEST")
                profile = {"audit": "ui-orchestra", "export": "prompt-refinement", "exclude": "backend",
                           "optout": "backend"}.get(target, target)
                if profile not in UNKNOWN | {"review", "review-tests", "execute", "fix", "ci"}:
                    counts[side + "_profile_total"] += 1
                    counts[side + "_profile_correct"] += r["profile"] == profile
            skills = row.get("expected", [])
            if target in ("review", "review-tests", "export"):
                skills = ["prompt-refinement" if target == "export" else "code-review"]
            if skills:
                counts[side + "_skill_total"] += 1
                for n in (1, 3):
                    counts[side + "_top" + str(n)] += bool(set(skills) & set(r["priority"][:n]))
    return dict(counts)


def summarize(report):
    rows = list(report["rows"].values())
    report["metrics"] = metrics(rows)
    report["original"] = metrics([r for r in rows if r["group"] in SETS])
    for field in ("language", "group"):
        report[field] = {value: metrics([r for r in rows if r[field] == value])
                         for value in sorted({r[field] for r in rows})}
    errors = [e for row in rows for e in row["errors"]]
    report["unjustified_setup"] = sum("unjustified setup" in e for e in errors)
    report["technical_errors"] = len(report["technical"])
    report["timeouts"] = sum(e == "TimeoutError" for _, e in report["technical"])
    report["rpc_errors"] = sum(e.startswith("rpc") or e == "JSONDecodeError" for _, e in report["technical"])
    report["contract_errors"] = sum("forbidden" not in e and "unjustified setup" not in e for e in errors)
    report["contract_errors"] += sum(e.startswith(("schema", "expected rejection", "catalog", "KeyError",
                                                   "TypeError", "required")) for _, e in report["technical"])




def compare(old, new):
    check(old["schema"] == new["schema"], "report schema")
    a, b = old["rows"], new["rows"]
    shared = sorted(a.keys() & b.keys())
    changes = {key: {} for key in ("new_errors", "resolved_errors", "new_differences", "resolved_differences",
                                    "profiles", "changed_cases")}
    for uid in shared:
        x, y = a[uid], b[uid]
        if x["hash"] != y["hash"]:
            changes["changed_cases"][uid] = True
            continue
        for key in ("errors", "differences"):
            for prefix, before, after in (("new_", x, y), ("resolved_", y, x)):
                delta = sorted(set(after[key]) - set(before[key]))
                if delta:
                    changes[prefix + key][uid] = delta
        for side in SERVERS:
            profiles = [r.get(side, {}).get("profile") for r in (x, y)]
            if profiles[0] != profiles[1]:
                changes["profiles"][uid + "/" + side] = profiles
    return dict(changes, added=sorted(b.keys() - a.keys()), removed=sorted(a.keys() - b.keys()),
                datasets_changed=old["datasets"] != new["datasets"])


async def verify(report, args):
    manifest = (ROOT / "MANIFEST.json").read_bytes()
    m = json.loads(manifest)
    report.update(version=m["version"], manifest=digest(manifest),
                  sha=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    rows = cases(report)
    report["discovered"] = len(rows)
    mandatory = {k for k, v in rows.items() if "target" in v or v["forbidden"]}
    selected = [k for k in rows if args.mode == "all" or
                (k in mandatory if args.mode == "required" else rows[k]["group"] != "gold")]
    report["planned"] = len(selected)
    report["planned_ids"] = sorted(selected)
    start = time.monotonic()
    async with AsyncExitStack() as stack:
        clients = {}
        for side in SERVERS:
            clients[side] = await stack.enter_async_context(server(side, args.timeout, report))
        await identity(clients, report, m)
        report["seconds"]["startup"] = time.monotonic() - start
        for phase in ("required", "diagnostic"):
            start = time.monotonic()
            if phase == "required" and args.mode != "diagnostic":
                for side, c in clients.items():
                    report["current"] = side + "/limits"
                    await boundaries(c, side)
                    report["current"] = side + "/explain"
                    await explain(c, side, report)
                report["current"] = "inventory"
                await inventory(clients["personal"])
            for uid in selected:
                if (uid in mandatory) != (phase == "required"):
                    continue
                case = rows[uid]
                report["current"] = uid
                row = report["rows"][uid] = {k: v for k, v in case.items() if k != "query"}
                row.update(errors=[], differences=[], hash=digest(json.dumps(case, sort_keys=True).encode()))
                for side, c in clients.items():
                    try:
                        await exercise(c, side, case, row, report["sha"])
                    except Failure as exc:
                        if str(exc).startswith("rpc"):
                            raise
                        row["errors"].append(side + " " + str(exc))
                left, right = row.get("project", {}), row.get("personal", {})
                row["differences"] = sorted(k for k in left if left[k] != right.get(k))
                # Explicit exclusions always block. Only approved oracles require full parity.
                if "target" in case and row["differences"]:
                    row["errors"].append("parity")
                row["done"] = True
                if row["errors"]:
                    print(uid, row["errors"], flush=True)
            report["seconds"][phase] = time.monotonic() - start
        report["current"] = "shutdown"
    check(digest((ROOT / "MANIFEST.json").read_bytes()) == report["manifest"], "manifest changed")
    check(set(selected) == report["rows"].keys(), "missing case")


def finish(report):
    rows = list(report["rows"].values())
    done = [r for r in rows if r.get("done")]
    failed = sum(bool(r["errors"]) for r in done)
    report.update(executed=len(done), failed=failed, passed=len(done)-failed, skipped=report["planned"]-len(done))
    report["skipped_ids"] = sorted(set(report["planned_ids"]) -
                                   {uid for uid, row in report["rows"].items() if row.get("done")})
    code = 2 if report["technical"] or not done or report["skipped"] else int(bool(failed))
    report["status"] = "FAIL" if code else "PASS"
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["all", "required", "diagnostic"], default="all")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 120:
        parser.error("timeout must be 1..120 seconds")
    start = time.monotonic()
    r = dict(schema=1, mode=args.mode, python=platform.python_version(), os=platform.system(),
             rows={}, datasets={}, servers={}, adapters={}, seconds={}, calls=0, processes=0,
             planned=0, planned_ids=[], technical=[], current="startup", client_benefit="NOT_MEASURED", model_quality="NOT_MEASURED")
    try:
        asyncio.run(verify(r, args))
        if args.compare:
            r["comparison"] = compare(json.loads(args.compare.read_bytes()), r)
    except Exception as exc:
        r["technical"].append([r["current"], str(exc) if isinstance(exc, Failure) else type(exc).__name__])
    code = finish(r)
    summarize(r)
    r["seconds"]["total"] = time.monotonic()-start
    if args.json:
        args.json.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(r["status"], r["executed"], "/", r["planned"], r["failed"], "failed", r["technical"],
          r["calls"], "RPC", round(r["seconds"]["total"], 2), "s")
    print("Profile / mode / priority matches:",
          *(r["metrics"].get(key + "_match", 0) for key in ("profile", "mode", "priority")),
          "of", r["metrics"].get("compared", 0))
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf8") as out:
            print("### MCP routing", r["status"], file=out)
            print(r["executed"], "executed,", r["failed"], "failed,", r["skipped"], "skipped.",
                  r["metrics"].get("profile_mismatch", 0), "profile differences.", file=out)
            print("Affected cases:", *[k for k, v in r["rows"].items() if v["errors"] or v["differences"]],
                  *[key for key, _ in r["technical"]], file=out)
    return code


if __name__ == "__main__":
    sys.exit(main())
