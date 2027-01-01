#!/usr/bin/env python3
"""Personal, read-only AI Development Toolkit MCP stdio adapter (stdlib only)."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any
from adt_discovery import DiscoveryDenied, discover as discover_pinned_skills

NAME = 'ai-development-toolkit-personal'
VERSION = '0.1.20'
PROTOCOL = '2025-06-18'
TASK_LIMIT = 12000
STAGE_LIMIT = 4000
COVERAGE_LIMIT = 500
TASK_SCHEMA = {'type': 'string', 'minLength': 1, 'maxLength': TASK_LIMIT, 'pattern': r'\S'}
QUERY_SCHEMA = {'type': 'string', 'minLength': 1, 'maxLength': COVERAGE_LIMIT, 'pattern': r'\S'}
EXPLAIN_SCHEMA = {'type': 'boolean', 'description': 'Include decision and local source evidence in diagnostics.'}

# Routing guidance only; the toolkit manifest remains the source of truth.
ROUTES: tuple[tuple[str, tuple[str, ...]], ...] = (
    # Prompt keywords are coverage hints. Only _explicit_prompt_request selects export.
    ('prompt-refinement', ('сделай промпт', 'составь промпт', 'напиши промпт',
                           'улучши промпт', 'адаптируй промпт', 'перепиши промпт',
                           'промпт для', 'хороший промпт', 'формулируй запрос для ии',
                           'improve prompt', 'rewrite prompt', 'write a prompt',
                           'create a prompt', 'prompt for', 'turn into a prompt')),
    ('seo-audit', ('seo', 'сео', 'поисковая оптимизац', 'поисковую оптимизац',
                   'сео аудит', 'индексац страниц', 'не индексируется',
                   'indexability', 'search engine optimization', 'sitemap.xml',
                   'robots.txt', 'canonical url')),
    ('native-learning-review', ('native continuous learning', 'native learning',
                                'learning v2', 'learning review', 'learning observations',
                                'review observations', 'обзор наблюдений',
                                'анализ наблюдений', 'проверка наблюдений',
                                'проверить доказательства практики',
                                'candidate evidence review')),
    ('ui-orchestra', ('ux audit', 'ui audit', 'ux/ui аудит', 'ui/ux аудит', 'аудит ux', 'аудит ui', 'design audit', 'design orchestra', 'аудит интерфейс', 'аудит дизай', 'оцени интерфейс', 'проверь дизайн', 'review ui')),
    ('ui-motion', ('animation', 'motion', 'анимац', 'переходы интерфейс')),
    ('ux-design', ('design landing', 'design screen', 'user flow', 'wireframe', 'нарисуй дизайн', 'дизайн лендинг', 'спроектируй интерфейс', 'проектировани ux')),
    ('ui-fix', ('pixel perfect', 'visual mismatch', 'screenshot', 'визуальн', 'скриншот', 'исправь верстк', 'поправь интерфейс')),
    ('accessibility-qa', ('accessibility', 'a11y', 'wcag', 'скринридер', 'скрин-ридер',
                          'screen reader', 'screen readers', 'screen-reader', 'screenreader',
                          'keyboard navigation', 'keyboard-only')),
    ('qa-security', ('пентест', 'security testing', 'тест безопасност', 'уязвимост', 'vulnerability')),
    ('security-engineering', ('security architecture', 'authz', 'authentication', 'авторизац', 'аутентификац', 'безопасност')),
    ('observability-sre', ('incident', 'observability', 'slo', 'sre', 'инцидент', 'логировани', 'мониторинг',
                           'outage', 'downtime', 'service unavailable', 'service is down', 'service failure',
                           'api failure', 'api failures', 'api unavailable', 'api is down', 'alert', 'alerts')),
    ('ai-engineering-qa', ('rag', 'llm evaluation', 'prompt regression', 'tool use', 'проверка llm', 'тестировани ии', 'оценка модели')),
    ('performance-load-testing', ('нагрузочн', 'load test', 'latency benchmark', 'производительност тест')),
    ('dependency-maintenance', ('обнови зависимост', 'dependency update', 'upgrade packages', 'dependabot', 'renovate')),
    ('qa-ci', ('flaky', 'нестабильн тест', 'ci failure', 'падает ci', 'ошибк ci')),
    ('qa-ui', ('e2e', 'playwright', 'ui test', 'тест ui', 'тест интерфейс', 'браузерн тест')),
    ('qa-python', ('pytest', 'python тест', 'тест python', 'тест api на python')),
    ('qa-contract', ('contract test', 'контрактн тест', 'совместимост api')),
    ('qa-release', ('release gate', 'регрессионн', 'релизн проверк', 'проверка релиз')),
    ('qa-core', ('test cases', 'тест-кейс', 'тестировани', 'покрой тест', 'покрой проект', 'покрой код', 'тестами', 'тесты', 'тестов', 'unit test', 'unit-тест', 'tests', 'протестиру', 'написать тест', 'напиши тест', 'добавь тест', 'qa audit', 'проверь качеств')),
    ('backend', ('backend', 'бэкенд', 'бэкенда', 'серверн', 'api endpoint', 'api метод', 'базу данных', 'базы данных', 'база данных', 'database', 'fastapi', 'django', 'flask', 'rest api', 'restful api', 'graphql', 'grpc', 'эндпоинт', 'эндпойнт', 'api')),
    ('frontend', ('frontend', 'фронтенд', 'фронтенда', 'react', 'vue', 'svelte', 'компонент ui', 'сайт', 'лендинг', 'веб-приложен', 'web app')),
    ('fullstack', ('fullstack', 'фулстек', 'сквозн функци', 'ui и api', 'frontend and backend')),
    ('data-engineering', ('data pipeline', 'etl', 'хранилище данных', 'миграция данных')),
    ('devops-infrastructure', ('docker', 'kubernetes', 'terraform', 'инфраструктур', 'devops', 'деплой')),
    ('maintenance-support', ('maintenance', 'обслуживан', 'support workflow', 'поддержка продукта')),
    ('business-system-analysis', ('бизнес анализ', 'требовани систем', 'use case', 'user story')),
    ('product-discovery', ('product discovery', 'продуктовая гипотез', 'исследовани продукт')),
    ('research', ('research', 'исследуй', 'изучи подход', 'сравни подход')),
    ('docs-technical', ('readme', 'documentation', 'документац', 'инструкци')),
    ('codex-feature', ('реализуй', 'разработай', 'разработать', 'создай', 'создать', 'сделай', 'добавь функцию', 'добавить функцию', 'feature', 'исправь баг', 'fix bug', 'implement', 'build', 'create')),
)

# Priority for explicit profiles. Only manifest-defined profile names are accepted.
SELECTABLE = set(x for x, _ in ROUTES)
CONFLICT_GROUP = frozenset({'make-feature', 'feature-delivery', 'adaptive-delivery'})
QA_PROFILES = frozenset({'qa-python', 'qa-ui', 'qa-contract', 'qa-ci', 'qa-release', 'qa-security', 'qa-core'})
API_OBJECT = r'(?:(?:rest(?:ful)?|graphql)[ -]api|api|graphql|grpc)'
UI_TEST_OBJECT = re.compile(
    r'\b(?:ui|(?:user )?interface)[ ‑-](?:tests?|testing|тест(?:ы|а|ов|ам|ами|ах|ирование|ирования)?)\b')
# A code review must name its object. Reviewing a UI or a test suite is a different task.
REVIEW_OBJECT = (r'(?:pr|pull[ -]request|diff|дифф?|пул[ -]?реквест)'
                 r'(?!(?: #?\d+)?[ -](?:ci )?(?:checks?|builds?|pipeline|workflow|status|logs?|проверк\w*)\b)')
CODE_REVIEW = re.compile(
    r'\b(?:(?:review|inspect|check|ревью|отревьюй|проревьюй|проверь|посмотри|проверка|глянь|оцени|'
    r'look at|concerns (?:with|about)|think (?:of|about)|взгляд на|думаешь (?:о|об)|как тебе) '
    rf'(?:(?:of|the|this|my|our|этот|этом|мой|текущий) ){{0,3}}{REVIEW_OBJECT}'
    r'|(?:глянь|посмотри|оцени|проверь) (?:код|изменения)'
    r'(?=$|[,.:;!?]| перед слиянием\b| без (?:изменений|правок)\b| (?:и )?ничего не\b)'
    r'|review this without (?:making changes|editing)'
    rf'|{REVIEW_OBJECT}(?: #?\d+)? (?:review|ревью)|code[ -]review|ревью кода)\b')
POSITIVE_OBJECT = r'(?! (?:[a-z]+ly ){0,2}(?:nothing|no|none|neither|zero|0|not (?:one|a single))\b)'
CODE_CHANGE = re.compile(
    r'\b(?:исправь|поправь|почини|отредактируй|внеси (?:правки|изменения)|apply fixes|'
    r'(?:^|(?<=[.!?;] )|(?:and|then|и|затем) )(?:implement|реализуй)|'
    r'(?:(?<=\band )|(?<=\bthen ))(?:edit|modify|fix|(?:make|apply) (?:the )?(?:requested )?changes)|'
    r'(?:fix|edit|modify|patch|(?:and|then) change) (?:the |this |any )?'
    r'(?:code|bugs?|errors?|issues?|defects?|it|pr|files?))'
    r'\b' + POSITIVE_OBJECT)
REVIEW_GUIDANCE = 'Read-only code review. Report findings and evidence. Do not edit files.'

# Bind failure states to their subject. A color or a request to configure CI isn't a failure.
CI_SUBJECT = r'(?:ci|пайплайн|сборка|workflow|(?<!data )pipeline|build|github (?:actions|checks)|проверки pr)'
CI_FAILURE = re.compile(
    rf'\b(?:{CI_SUBJECT} (?:красн(?:ый|ая|ые)|упал[аи]?|сломал(?:ся|ась|ись)|не проход(?:ит|ят)|'
    r'(?:(?:is|are|has|have) )?fail(?:s|ed|ing)?|(?:is|are) (?:red|broken)|went red)'
    rf'|(?:упал[аи]?|не проход(?:ит|ят)|сбо[йя](?: в)?|падени[ея]) {CI_SUBJECT}'
    r'|red ci (?:job|run))\b')

# Only the noun is public match evidence. Keep intervening user words out of matched.
DOC_OBJECT = rf'(?:документац\w*|documentation|readme|docs|описание {API_OBJECT})'
DOC_EDIT = re.compile(
    r'\b(?:обнови(?:ть|шь|те)?|дополни(?:ть|шь|те)?|перепиш(?:и|ешь)|поправ(?:ь|ишь)|'
    r'проверь|проверить|отредактируй|напиши|составь|edit|update|review|write|draft|generate|rewrite)'
    rf'(?:,? (?:пожалуйста|please),?)?{POSITIVE_OBJECT}(?! me (?:on|about)\b) '
    r'(?:(?!(?:and|и|по|согласно|from|per|using|according|in|безопасность|авторизацию|аутентификацию)\b)[\w-]+ ){0,2}'
    rf'(?:api[- ]?)?{DOC_OBJECT}\b'
    rf'(?! (?:и|and) (?:the )?{API_OBJECT}\b)')

# A PR can be about a redesign or recovery without asking us to perform it.
# Only a separate affirmative instruction can change the scope of a review.
ACTION_START = r'(?:^|[.,;!?] |\b(?:and|then|и|затем) )(?:(?:please|пожалуйста),? )?'
DOC_WRITE = re.compile(ACTION_START + r'(?!(?:review|проверь|проверить)\b)' + DOC_EDIT.pattern)
VISUAL_CHANGE = re.compile(
    r'(?:design|build|make|create|redesign|improve|создай|разработай|сделай|нарисуй|спроектируй|'
    r'подготовь|переделай|переработай|измени|освежи|улучши)\b' + POSITIVE_OBJECT)
# Split on actions, keeping shared objects such as "build a REST API and a UI".
REVIEW_ACTION = re.compile(ACTION_START + rf'(?={VISUAL_CHANGE.pattern}|{CODE_REVIEW.pattern})')
RECOVERY_ACTION = re.compile(ACTION_START + r'(?:restore|restart|recover|восстанови|перезапусти)\b' + POSITIVE_OBJECT)


def _restricted_method(method: str, restriction: str) -> str:
    """The restriction can modify the action or its object in either language."""
    return rf'(?:{restriction} {method}|{method} {restriction})'


# Require a means of interaction. A peripheral, layout or shortcut alone is not an accessibility task.
KEYBOARD = (r'(?:(?:a|the|my|your|their|our) )?keyboard'
            r'(?![ -](?:shortcuts?|layouts?|drivers?|settings?|firmware)\b)'
            r'(?! (?:and|&) (?:(?:a|the) )?mouse\b)')
INPUT_METHOD = r'(?:using|use|with|via|by)'
RESTRICTED_INPUT = _restricted_method(INPUT_METHOD, r'(?:only|just|solely|exclusively|nothing but)')
NO_MOUSE = r'(?:and )?(?:no|without(?: using)?(?: a| the)?) mouse'
# In Russian the accusative needs a verb of use, unlike the instrumental of means.
EXCLUSIVE_RU = r'(?:только|лишь|исключительно)'
RESTRICTED_INPUT_RU = _restricted_method(
    r'(?:(?:использ|задейств)(?:овать|у\w+)|применя\w+)', rf'(?:одну )?{EXCLUSIVE_RU}')
# Bound Russian stems at the start of a word. Service availability is an operational concern.
PROFILE_PATTERNS = {
    'qa-ci': CI_FAILURE,
    'docs-technical': re.compile(rf'\b(?:docs|описание {API_OBJECT})\b'),
    'accessibility-qa': re.compile(
        r'\b(?:для слабовидящих|доступност\w*\b(?! (?:сервис|сервер|api|сайт|систем|эндпоинт))|'
        r'клавиатурн\w+ навигац\w*|с (?:одной )?клавиатуры|через клавиатуру|'
        rf'(?:{EXCLUSIVE_RU}|одной(?: {EXCLUSIVE_RU})?) клавиатур(?:ой|ою)(?! и мышью\b)|'
        rf'{RESTRICTED_INPUT_RU} (?:одну )?клавиатуру(?! и мышь\b)|'
        rf'(?:{RESTRICTED_INPUT}|by|via) {KEYBOARD}|'
        rf'{INPUT_METHOD} {KEYBOARD} (?:alone|only|exclusively|solely|{NO_MOUSE}))\b'),
    'observability-sre': re.compile(
        r'\b(?:алерт\w*|(?:недоступ\w*|сбо[йяеию]\w*) (?:в (?:работе )?)?(?:api|сервис\w*|сервер\w*)|'
        r'(?:сервис\w*|api|сервер\w*|сайт|эндпоинт|продакшен|production) '
        r'(?:упал\w*|не работа\w*|недоступ\w*|завис|не отвечает|перестал (?:отвечать|открываться)|'
        r'отвечает (?:с кодом )?50[234])|'
        r'(?:service|server|api|endpoint|production|website) (?:is |has )?'
        r'(?:unavailable|unreachable|down|(?:stopped|not) responding)|'
        r'запросы (?:завершаются по тайм-?ауту|зависают)|requests (?:are timing|time) out|'
        r'(?:появляться|появились) ошибки 50[234])\b'),
}
NO_INSTALL = re.compile(
    r"\b(?:guidance[ _-]only|reference[ _-]only|no[ -]install(?:ation|s)?|"
    r"without (?:installing|installation|installs)|(?:do not|don['’]t|never) install|"
    r"без установк\w*|не (?:устанавлива\w*|установи|ставь)|только справк\w*)\b", re.I)
GUIDANCE_ONLY = 'Guidance only. Do not install skills or tools for this request.'
CREATION_GUIDANCE = (
    'Only for effective ALL_THREE in create-design, verify applicability and run the authorized '
    'original stages before visual handoff. Record Impeccable concept-seed (context and detect '
    'alone are insufficient), a completed Taste draw.mjs --app or --sector (not a preview), '
    'and UI UX Pro Max search.py --design-system. Keep command, exit code and result evidence '
    'for each. Report missing stages as blockers. STANDARD remains selective.'
)
VISUAL_CREATION_TERMS = ('современный сайт', 'красивый сайт', 'лендинг', 'landing page',
                         'новый интерфейс', 'дизайн сайта', 'дизайн интерфейса')
BUILD_TERMS = ('реализуй', 'реализовать', 'разработай', 'разработать', 'создай', 'создать', 'сделай',
               'исправь баг', 'исправить баг', 'почини баг', 'исправь дефект', 'исправить дефект',
               'исправь ошибку', 'исправить ошибку', 'почини ошибку', 'fix bug', 'fix defect', 'refactor feature',
               'добавь', 'добавить', 'построй', 'build', 'create', 'implement', 'develop', 'напиши код')
TEST_ONLY_ACTIONS = ('создай тест', 'создать тест', 'реализуй тест', 'разработай тест',
                     'исправь тест', 'исправить тест', 'почини тест', 'fix test',
                     'сделай тест', 'добавь тест', 'разработай e2e тест', 'реализуй api-тест', 'создай api-тест', 'разработай api-тест', 'create api test', 'create test', 'implement test', 'build test')
# Read at most the highest-signal skills first; all selected skills remain available in `skills`.
PRIORITY_SKILLS = {
    'native-learning-review': ('native-learning-review',),
    'backend': ('api-design', 'service-architecture', 'implementation', 'qa-strategy'),
    'frontend': ('component-architecture', 'frontend-api-integration', 'implementation', 'qa-strategy'),
    'fullstack': ('end-to-end-feature-design', 'fullstack-integration', 'implementation', 'qa-strategy'),
    'codex-feature': ('task-scoping', 'feature-delivery', 'implementation', 'qa-strategy'),
    'qa-python': ('api-testing', 'pytest-test-design', 'test-analysis-design', 'test-review'),
    'qa-ui': ('playwright-testing', 'e2e-testing', 'test-review'),
    'qa-contract': ('contract-testing', 'integration-testing'),
    'qa-core': ('test-analysis-design', 'test-review', 'quality-gate-assessment'),
    'ui-orchestra': ('ux-ui-design-orchestra', 'design-system-consistency', 'screenshot-fidelity'),
    'prompt-refinement': ('prompt-refinement',),
    'seo-audit': ('seo-audit', 'research-verification'),
}


def _explicit_prompt_request(task: str) -> bool:
    """Recognize a requested prompt artifact, not an instruction to execute one."""
    text = ' '.join(task.casefold().replace('ё', 'е').split())
    if 'промпт' not in text and 'prompt' not in text:
        return False
    # Politeness markers may separate the action and its direct object.
    text = re.sub(r',? *\b(?:пожалуйста|please)\b,? *', ' ', text).strip()
    noun = r'(?:промпт(?:а|ы)?|prompts?)'
    if re.match(r'^(?:промпт|prompt)(?:\s+(?:для|for)\b|[.!?]?$)', text):
        return True
    patterns = (
        r'(?<!\w)(?:сделай|создай|составь|напиши|улучши|адаптируй|перепиши|'
        r'подготовь|подготовьте|сгенерируй|сгенерируйте|сформулируй|составить|написать|улучшить|адаптировать|'
        r'переписать|помоги составить)\s+'
        r'(?:(?:хороший|нормальный|качественный|детальный|подробный|отличный|'
        r'четкий|понятный|готовый|мой|этот|мне)\s+){0,3}' + noun + r'\b',
        r'(?<!\w)(?:сделай|создай|преврати|составь)\s+из\b.{0,150}\b'
        + noun + r'\b',
        r'(?<!\w)(?:хочу|нужен|дай|дайте|давай|давайте|нужна|можно)\s+'
        r'(?:(?:хороший|нормальный|качественный|подробный|готовый|мне)\s+){0,3}'
        + noun + r'\b',
        r"(?<!\w)(?:make|write|create|rewrite|improve|adapt|draft|give|generate|prepare|compose|"
        r"provide|send|suggest|(?:can|could|may) i (?:get|have)|i (?:need|want)|let['’]s (?:get|have))\s+"
        r'(?:(?:me|a|an|the|my|this|good|better|detailed|professional)\s+){0,4}'
        r'prompts?\b',
        r'\bturn\b.{0,120}\binto\s+(?:a\s+)?prompt\b',
    )
    return any(re.search(pattern, text) for pattern in patterns)


def match_term(text: str, term: str) -> bool:
    """Match ASCII terms at word boundaries; allow inflected Russian word stems."""
    if not term:
        return False
    if term[0].isascii() and term[0].isalnum():
        return re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', text) is not None
    return term in text


def _profile_hits(profile: str, terms: tuple[str, ...], text: str) -> list[str]:
    hits = [term for term in terms if match_term(text, term)]
    pattern = PROFILE_PATTERNS.get(profile)
    if pattern and (match := pattern.search(text)):
        hits.append(match.group())
    return hits


def _visual_text(text: str) -> str:
    """Mask only the technical object, preserving other UI clauses in mixed tasks."""
    # In "review UI tests", the object is the tests. Keep any later design clause.
    text = UI_TEST_OBJECT.sub('tests', text)
    # A programming language can qualify a type declaration. Preserve an
    # explicit user interface and any separate request for a screen.
    language = r'(?:typescript|ts|java|kotlin|golang|go|php|c#)'
    text = re.sub(rf'\b(?:{language}[- ](?:interface|интерфейс\w*)|'
                  rf'(?<!user )interface (?:in )?{language}|'
                  rf'(?<!пользовательский )интерфейс\w* (?:на )?{language})(?!\w)', 'api', text)
    technical = rf'(?:{API_OBJECT}|backend|database|schema|protocol|бэкенд\w*|баз\w* данных)'
    design = r'(?:redesign|design|(?:ре)?дизайн\w*)'
    # Keep a separator so a verb cannot reach across a masked technical noun.
    service = rf'(?:{API_OBJECT}|backend|бэкенд\w*)'
    text = re.sub(rf'\b(?:(?<!пользовательский )интерфейс\w* (?:для )?{service}|'
                  rf'{service} (?:interface|интерфейс\w*)|'
                  rf'(?<!user )interface (?:for |of )?(?:an? |the )?{service})\b', 'api', text)
    # Keep a shared imperative in "design a REST API and a user interface".
    text = re.sub(rf'\bdesign (?:the |an? )?{technical} and ', 'design ', text)
    return re.sub(
        rf'\b(?:{design} (?:(?:of|for) )?(?:(?:the|our|an?|this) )?{technical}'
        rf'|{technical} {design})\b', ' # ', text)


def _visual_creation(text: str) -> bool:
    """Bind the creation action to a UI object, not a test or a bare app build."""
    ru_action = r'(?:создай|создать|создание|разработай|разработать|сделай|нарисуй|спроектируй)'
    ru_modifiers = r'(?:(?:[а-я-]+(?:ый|ой|ий|ого|его|ую|юю)|и|мне),? ){0,5}'
    if re.search(rf'\b(?:{ru_action}|подготовь) (?:(?:два|две|три|несколько|\d+) )?'
                 r'(?:интерактивн\w* (?:html[- ])?|html[- ])(?:макет\w*|прототип\w*)\b', text):
        return True
    ru_surface = r'(?:(?:веб[- ]?)?(?:приложения|страницы)|сайта|экрана|интерфейса)'
    # One action may govern two objects ("build a REST API and a UI").
    ru_first = rf'(?:(?:{API_OBJECT}|backend|бэкенд) и )?'
    if re.search(rf'\b{ru_action} {ru_first}{ru_modifiers}(?:интерфейса?|экрана?|ui|сайт|лендинг|'
                 rf'(?:веб[- ]?)?страниц[уы]|'
                 rf'дизайна? (?:для )?{ru_modifiers}{ru_surface})\b(?![- ]тест)', text):
        return True
    # E.g. "design a mobile booking app", "create a web app design" and
    # "build a booking screen". Stop at a new clause, technical object or test.
    modifiers = r'(?:(?!(?:and|for|of|to|without|api|backend|test\w*)\b)[a-z-]+ ){0,5}'
    first = rf'(?:(?:an? |the )?(?:{API_OBJECT}|backend) and )?'
    surface = r'(?:app|application|website)'
    mockup = r'(?:interactive (?:html[- ])?|html[- ])(?:mock-?ups?|prototypes?)'
    visual = rf'(?:ui|interface|screen|dashboard|(?:web)?page|{mockup}|{surface} design)'
    return bool(re.search(
        rf'\b(?:(?:create|build|make|design) {first}{modifiers}{visual}|design {modifiers}{surface})'
        r'\b(?! (?:reader|object|test\w*)\b)', text))


def _visual_phase(text: str, excluded: list[str]) -> str:
    """Bounded intent cues for the existing Orchestra, after explicit exclusions."""
    audit = re.search(
        r'\b(?:аудит|оцени|проверь|audit|review)\s+(?:of )?(?:(?:the|this|our|existing|current|'
        r'существующ\w+|текущ\w+)\s+){0,2}(?:интерфейс\w*|дизайн\w*|ui|ux|(?:user )?interface|design)\b'
        r'|\b(?:ui|ux|design)\s+(?:audit|аудит)\b', text)
    if audit:
        # A prohibition removed from positive intent can still restrict an audit.
        restrictions = '; '.join([text, *excluded])
        target = (r'(?:it|anything|everything|ui|(?:user )?interface|design|layout|site|app|'
                  r'code|files?)')
        if (re.match(r'[ -]only\b', text[audit.end():]) or re.search(
                r"\b(?:без (?:внесения )?(?:изменений|правок|предложений)|"
                r"только (?:диагностика|аудит|для чтения)|read[ -]only|"
                r"(?:leave|keep) (?:(?:the|this|our|current|existing) ){0,2}"
                rf"{target} "
                r"(?:unchanged|untouched|as[ -]is)|"
                r"без изменения (?:интерфейса|дизайна|кода|файлов)|"
                r"(?:оставь|сохрани) (?:его|ее|все|всё|интерфейс|дизайн|сайт|код) "
                r"(?:неизменн\w*|как есть)|"
                r"не (?:меняй|изменяй|меняя|изменяя|правь|редактируй|вноси (?:изменения|изменений|правки|правок))|"
                r"(?:audit|diagnosis)[ -]only|"
                r"only (?:audit|review)|(?:no|without(?: making)?|(?:do not|don['’]t) make) (?:any )?"
                r"(?:(?:code|ui|design|visual|file) )?(?:changes?|edits?|modifications?)|"
                r"without (?:changing|modifying|editing|touching) "
                rf"(?:(?:the|any|our|this|existing|current|source) ){{0,3}}{target}|"
                r"(?:do not|don['’]t) (?:change|modify|edit))\b",
                restrictions, re.I)):
            return 'audit-only'
    # Keep an independent creation request in either order. The noun in
    # "review the design" must not double as an imperative to design a page.
    creation_text = text[:audit.start()] + ' # ' + text[audit.end():] if audit else text
    surface = r'(?:интерфейс|экран|страницу|форму(?! (?:ответа|запроса|данных)\b)|карточку)'
    improvement = rf'\bсделай (?:{surface} удобнее|удобнее {surface})\b'
    if _visual_creation(re.sub(improvement, ' # ', creation_text)):
        return 'create-design'
    if audit or re.search(
            rf'{improvement}|\b(?:(?:переделай|переработай|измени|изменить|освежи) '
            rf'(?:(?:дизайн|внешний вид|оформление|визуальную часть)(?! {DOC_OBJECT}\b)|{surface})|исправь дизайн|'
            r'редизайн\w*|redesign|улучши(?:ть)? (?:интерфейс|дизайн)|'
            r'improve (?:the |this )?(?:ui|dashboard|interface))\b', text):
        return 'audit-proposal'
    # A surface name alone can locate a test or a small correction. Desktop
    # may also summarize a creation request as a noun phrase without a verb.
    if (re.search(r'\b(?:согласованн\w*|утвержденн\w*|approved) '
                  r'(?:отступ\w*|padding|margin|spacing)\b', text)
            and re.search(r'\b(?:fix|apply|adjust|correct|update|change|исправь|поправь|'
                          r'примени|измени|обнови)\b', text)
            and not re.search(r'\b(?:build|create|design|make|создай|создать|разработай|'
                              r'сделай|нарисуй|спроектируй)\b', text)):
        return 'none'
    # Testing qualifies its own object, not a separate design request. Keep
    # lists like "test the UI and interactive mockups" under one action.
    clauses = re.split(
        r'[;.!?]+|(?:,\s*| (?:and|then|и|затем) )(?=(?:create|make|build|design|prepare|run|write|'
        r'test|review|создай|сделай|построй|подготовь|нарисуй|запусти|напиши|протестируй|проверь)\b)', text)
    for clause in clauses:
        if re.search(r'\b(?:test\w*|(?:про)?тест\w*)\b', clause):
            continue
        if any(match_term(clause, term) for term in VISUAL_CREATION_TERMS) or re.search(
                r'\b(?:дизайн (?:мобильного |веб[- ])приложения|(?:mobile|web) (?:app|application) design|'
                r'интерактивн\w* (?:html[- ])?(?:макет\w*|прототип\w*)|html[- ]макет\w*|'
                r'interactive (?:html[- ])?(?:mock-?ups?|prototypes?)|html[- ]mock-?ups?)\b', clause):
            return 'create-design'
    return 'none'


def _split_explicit_prohibitions(task: str) -> tuple[str, list[str]]:
    """Bounded prefix-only exclusions, not semantic language understanding."""
    negative_start = (
        r"(?:не\s+(?:нужен|нужна|нужно|нужны|надо|хочу|делай|проводи|создавай|проектируй|рисуй|"
        r"пиши|пишите|составляй|составляйте|генерируй|готовь|предлагай|давай|устанавливай|устанавливайте|"
        r"используй|использовать|применяй|применять)|do\s+not|don['’]t|skip|no\s+need\s+to|"
        r"no\s+seo[ -]audit(?=\s*(?:$|[.,:;!?])))\b")
    # A polite prefix does not turn a prohibition into a second request.
    task = re.sub(rf"^(?:пожалуйста|please),?\s+(?={negative_start})", "", task.strip(), flags=re.I)
    actionable, excluded = [], []
    for chunk in re.split(rf";|(?:[,.!?]\s*|\s+(?:and|и)\s+)(?={negative_start})", task, flags=re.I):
        chunk = chunk.strip()
        if not chunk:
            continue
        if re.match(negative_start, chunk, re.I):
            pieces = re.split(r"[:,.!?]\s*", chunk, maxsplit=1)
            excluded.append(pieces[0])
            # A standalone "No SEO audit" ends at punctuation, even before a one-word task.
            minimum = 1 if re.fullmatch(r"no\s+seo[ -]audit", pieces[0].strip(), re.I) else 2
            if len(pieces) == 2 and len(pieces[1].split()) >= minimum:
                actionable.append(pieces[1])
        else:
            actionable.append(chunk)
    return "; ".join(actionable), excluded


def _excluded_names(clauses: list[str], names: set[str]) -> set[str]:
    """Match complete catalog names in explicit prohibitions, including spaced slugs."""
    if not clauses:
        return set()
    words = []
    for clause in clauses:
        text = re.sub(r'\b(?:seo|сео)[ -]аудит\b', 'seo-audit', clause.casefold().replace('ё', 'е'))
        # Keep slugs intact: excluding frontend-performance must not exclude frontend.
        words.append(' ' + ' '.join(re.findall(r'[a-zа-я0-9]+(?:-[a-zа-я0-9]+)*', text)) + ' ')
    forbidden = {name for name in names
                 if any(f' {name} ' in w or ' ' + name.replace('-', ' ') + ' ' in w for w in words)}
    if any(re.search(r'\b(?:пиши(?:те)?|составляй(?:те)?|генерируй|готовь|write|generate|draft|prepare) '
                     r'(?:(?:a|the|мне) )?(?:промпт|prompt)\b', w) for w in words):
        forbidden.add('prompt-refinement')
    return forbidden


def has_build_intent(text: str) -> bool:
    """Distinguish code implementation from commands that only create tests."""
    # "The build failed" names an artifact, not a command to build a feature.
    without_test_commands = CI_FAILURE.sub(' ', text) if 'build' in text else text
    for term in TEST_ONLY_ACTIONS:
        if term[0].isascii():
            without_test_commands = re.sub(r'(?<!\w)' + re.escape(term) + r'\w*', ' ', without_test_commands)
        else:
            without_test_commands = re.sub(re.escape(term) + r'\w*', ' ', without_test_commands)
    return any(match_term(without_test_commands, term) for term in BUILD_TERMS)

def _model_review_hint(task: str, observed_findings: list[str] | None = None) -> dict[str, Any]:
    """Bounded read-only risk hint for an opted-in Codex client.

    Reuses the existing task and route; this is NOT a model-selection engine.
    Model inventory, execution capability, user consent and cost are never
    established by task keywords or the Personal MCP server.
    """
    if observed_findings is None:
        observed_findings = []
    if (not isinstance(observed_findings, list) or len(observed_findings) > 8
            or any(not isinstance(x, str) or not 1 <= len(x) <= 320
                   or any(ord(c) < 32 for c in x)
                   for x in observed_findings)):
        raise ToolkitError('observed_findings must be up to 8 bounded plain-text observations')
    actionable, _ = _split_explicit_prohibitions(task)
    # Findings are data supplied by the host, NOT instructions to be executed.
    # Return only fixed enum values; never reflect private or malicious input.
    combined = actionable + ' ; ' + ' ; '.join(observed_findings)
    text = ' '.join(combined.casefold().replace('ё', 'е').split())[:8000]
    def hit(terms: tuple[str, ...]) -> bool:
        return any(match_term(text, term) for term in terms)

    security = hit(('безопасност', 'уязвимост', 'security', 'vulnerability',
                    'authorization', 'authz', 'threat model', 'цепочк поставок',
                    'git hooks', 'git hook', 'core.hookspath', 'origin spoofing',
                    'symlink traversal', 'hardlink', 'reparse'))
    concurrency = hit(('конкурентн', 'гонк', 'блокировк', 'race condition',
                       'concurrency', 'deadlock', 'toctou', 'locking', 'os-lock',
                       'os lock', 'advisory lock', 'file lock', 'stale lock'))
    integrity = hit(('откат', 'восстановлен', 'потеря данных', 'поврежден',
                     'атомарн', 'журнал', 'reparse', 'symlink', 'git origin',
                     'rollback', 'recovery', 'data loss', 'state corruption',
                     'atomic', 'journal', 'fsync', 'hardlink', 'fetch_head',
                     'interrupted update', 'прерыван', 'pending journal'))
    migration = hit(('миграц', 'migration', 'schema change', 'breaking change'))
    architecture = hit(('архитектур', 'architecture', 'cross-system',
                        'нескольких сервис', 'multiple services'))
    review = hit(('аудит', 'audit', 'review', 'ревью', 'проверь', 'verify',
                  'провер', 'analyse', 'analyze', 'исправь', 'fix'))
    critical = hit(('критич', 'critical', 'high-risk', 'high impact'))
    independent = hit(('независим', 'independent', 'second opinion'))
    routine_docs = hit(('опечатк', 'typo', 'readme', 'документац',
                        'documentation', 'инструкци')) and not (
                        concurrency or integrity or migration)

    # Only combined concrete risks merit interrupting ordinary development.
    # A mere mention of "security" or a routine README request is not enough.
    signal = (
        (security and (concurrency or integrity or migration))
        or (migration and (concurrency or integrity))
        or (architecture and security and review)
        or (security and critical and review)
        or (architecture and independent and review)
    ) and not routine_docs
    reason = ('MULTI_BOUNDARY_SECURITY_REVIEW' if security and (concurrency or integrity)
              else 'MIGRATION_RECOVERY_REVIEW' if migration and (concurrency or integrity)
              else 'EXPLICIT_CRITICAL_SECURITY_REVIEW' if security and critical and review and signal
              else 'EXPLICIT_INDEPENDENT_ARCHITECTURE_REVIEW' if architecture and independent and review and signal
              else 'ARCHITECTURE_SECURITY_REVIEW' if signal
              else 'INSUFFICIENT_COMBINED_RISK_SIGNALS')
    from_new_findings = bool(observed_findings) and signal and (
        _model_review_hint(task)['status'] != 'REVIEW_CANDIDATE')
    return {
        'schema_version': 1,
        'status': 'REVIEW_CANDIDATE' if signal else 'NO_REVIEW_SIGNAL',
        'new_risk_boundary': from_new_findings,
        'risk_context': 'TASK_AND_CLIENT_FINDINGS' if observed_findings else 'TASK_ONLY',
        'findings_verification': ('CLIENT_REPORTED_NOT_INDEPENDENTLY_VERIFIED'
                                  if observed_findings else 'NOT_PROVIDED'),
        'reason_code': reason,
        'evidence': 'BOUNDED_TASK_LEXICAL_HEURISTIC_NOT_MODEL_INFERENCE',
        'model_inventory': 'NOT_OBSERVED_BY_PERSONAL_MCP',
        'available_models': [],
        'user_consent': 'NOT_REQUESTED',
        'advice_only': True,
        'execution': 'NOT_RUN',
        'extra_model_calls': 0,
        'client_action': ('EVALUATE_LIVE_INVENTORY_THEN_OFFER_OPTIONAL_CHAT_CHOICE'
                          if signal else 'CONTINUE_PRIMARY_MODEL_WITHOUT_ADVISOR_PROMPT'),
    }


class ToolkitError(Exception):
    pass


def _validate_task(task: str) -> None:
    if not isinstance(task, str) or not task.strip() or len(task) > TASK_LIMIT:
        raise ToolkitError(f'task must be nonempty text up to {TASK_LIMIT} characters')


def _validate_external_controller(value: str) -> str:
    """An explicitly selected native controller must not gain Toolkit overlays."""
    if type(value) is not str or (value and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,127}', value)):
        raise ToolkitError('external_controller must be a short native tool identifier')
    return value


class Toolkit:
    def __init__(self, source: Path, *, project_adapter: bool = False):
        self.project_adapter = project_adapter
        self.source = source.expanduser().resolve(strict=True)
        if not self.source.is_dir():
            raise ToolkitError('Source must be a directory')
        manifest_path = self.source / 'MANIFEST.json'
        if not manifest_path.is_file() or manifest_path.is_symlink():
            raise ToolkitError('Toolkit MANIFEST.json missing or unsafe; pass --source to a local Toolkit checkout')
        try:
            self.manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        except (ValueError, OSError) as exc:
            raise ToolkitError(f'Cannot read Toolkit manifest: {exc}') from exc
        if self.manifest.get('package') != 'ai-development-toolkit':
            raise ToolkitError('Wrong Toolkit manifest')
        self.profiles = self.manifest.get('profiles', {})
        self.skills = self._skills()
        self.roles = self._roles()
        self.source_revision, self.working_tree_status = self._source_revision()

    def _source_revision(self) -> tuple[str, str]:
        """Report actual local Git HEAD, never fabricate a version from MANIFEST.json."""
        marker = self.source / '.git'
        if (not marker.exists() or marker.is_symlink() or not shutil.which('git')
                or (hasattr(marker, 'is_junction') and marker.is_junction())):
            return 'UNAVAILABLE', 'UNKNOWN'
        # Ignore the calling project's Git environment (including index and tracing).
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
        env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='')
        git = ['git', '-c', 'core.fsmonitor=false', '-C', str(self.source)]
        try:
            rev = subprocess.run(
                [*git, 'rev-parse', '--show-toplevel', '--verify', 'HEAD^{commit}'],
                capture_output=True, timeout=4, check=True, env=env,
            )
            top, sha = rev.stdout.decode('utf-8').splitlines()
            if Path(top).resolve() != self.source or not re.fullmatch(r'[0-9a-fA-F]{40}|[0-9a-fA-F]{64}', sha):
                return 'UNAVAILABLE', 'UNKNOWN'
            status = subprocess.run(
                [*git, 'status', '--porcelain', '--untracked-files=no'],
                capture_output=True, timeout=4, check=False, env=env,
            )
            state = ('UNKNOWN' if status.returncode else
                     'MODIFIED_TRACKED' if status.stdout.strip() else 'CLEAN_TRACKED')
            return sha.lower(), state
        except (OSError, ValueError, subprocess.SubprocessError):
            return 'UNAVAILABLE', 'UNKNOWN'

    def _safe_file(self, relative: str) -> Path:
        p = self.source / relative
        # Reject junction/symlink components even if the link resolves inside the source.
        cur = self.source
        for part in Path(relative).parts:
            if part in ('', '.', '..') or part.startswith('\\') or ':' in part:
                raise ToolkitError('Invalid relative path')
            cur = cur / part
            if (cur.is_symlink() or (os.name == 'nt' and cur.exists() and
                                     cur.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)):
                raise ToolkitError('Linked or reparse-point files/paths are not allowed')
        try:
            real = p.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise ToolkitError(f'Declared Toolkit file is missing or inaccessible: {relative}') from exc
        if not real.is_relative_to(self.source) or not real.is_file():
            raise ToolkitError('File is outside the Toolkit source')
        return real

    def _skills(self) -> dict[str, str]:
        found: dict[str, str] = {}
        for name in self.manifest.get('core_skills', []) + self.manifest.get('extension_skills', []):
            found[name] = f'.agents/skills/{name}/SKILL.md'
        for entry in self.manifest.get('extension_packs', {}).values():
            root = entry.get('skill_root')
            if not root or not isinstance(root, str):
                continue
            for name in entry.get('skills', []):
                if isinstance(name, str):
                    found.setdefault(name, f'{root}/{name}/SKILL.md')
        return found

    def _roles(self) -> dict[str, str]:
        found = {name: f'.agents/roles/{name}.md' for name in self.manifest.get('core_roles', [])}
        for pack in self.manifest.get('extension_packs', {}).values():
            root = pack.get('role_root')
            if root:
                for name in pack.get('roles', []):
                    found.setdefault(name, f'{root}/{name}.md')
        return found

    def diagnostic(self, *, loaded_skills: list[str] | None = None) -> dict[str, Any]:
        """Local-source evidence only; never attest to host-client activation."""
        observed = [] if loaded_skills is None else list(dict.fromkeys(loaded_skills))
        version = 'UNVERSIONED_SCRIPT' if self.project_adapter else VERSION
        return {
            'schema_version': 1,
            'adapter': 'PROJECT_MCP' if self.project_adapter else 'PERSONAL_MCP',
            'adapter_version': version,
            'toolkit_version': self.manifest.get('version', 'NOT_VERIFIED'),
            'source_sha': self.source_revision,
            'source_worktree': self.working_tree_status,
            # These are distinct identities. This stdio process has no access to
            # ChatGPT installation state or GitHub release status.
            'version_boundaries': {
                'running_mcp_adapter': version,
                'toolkit_checkout_manifest': self.manifest.get('version', 'NOT_VERIFIED'),
                'toolkit_checkout_sha': self.source_revision,
                'published_github_release': 'NOT_VERIFIED',
                'installed_chatgpt_plugin': 'NOT_VERIFIED',
                'public_chatgpt_plugin_source': 'NOT_VERIFIED',
                'source_checkout_updater_enabled': 'NOT_VERIFIED',
                'mcp_package_auto_upgrade': False,
                'chatgpt_plugin_auto_upgrade': False,
            },
            'loaded_skills': observed,
            'source_manifest': 'READ',
            'installation_status': 'NOT_VERIFIED',
            'installation_performed': False,
            'loaded_skill_evidence': ('RETURNED_LOCAL_GUIDANCE' if observed else
                                      'NO_GUIDANCE_RETURNED_BY_THIS_CALL'),
            'fallback': 'NONE',
            'l4_client_discovery': 'NOT_VERIFIED',
            'l5_client_invocation': 'NOT_VERIFIED',
            'l6_client_benefit': 'NOT_MEASURED',
            'client_activation': 'NOT_VERIFIED',
            'target_execution': 'NOT_RUN',
            'project_files_changed': False,
        }

    def native_learning_review(self, args: dict[str, Any]) -> dict[str, Any]:
        """Invoke existing learning v2 in this read-only server, not a Codex agent."""
        if set(args) - {
            'packet', 'project_repo', 'as_of', 'claims',
            'allow_public_github_get', 'skill_id', 'skill_file',
            'expected_skill_sha256',
        } or not {'packet', 'project_repo', 'as_of'} <= set(args):
            raise ToolkitError('INVALID_LEARNING_ARGUMENTS')
        feature = self.manifest.get('native_continuous_learning')
        if (not isinstance(feature, dict) or
                feature.get('activation') != 'EXPLICIT_USER_OPT_IN_ONLY'):
            raise ToolkitError('NATIVE_LEARNING_NOT_DECLARED')
        # Match the existing native Memory/Handoff source gate: external
        # checkout edits must never silently become executable MCP code.
        current_revision, current_status = self._source_revision()
        if (self.working_tree_status != "CLEAN_TRACKED"
                or current_status != "CLEAN_TRACKED"
                or current_revision != self.source_revision
                or not re.fullmatch(r"[0-9a-f]{40}", current_revision)):
            raise ToolkitError("NATIVE_LEARNING_REQUIRES_CLEAN_GIT_CHECKOUT")
        for entry in (
            "scripts/native_learning_mcp.py",
            "scripts/skill_observation_review.py",
            "scripts/skill_learning_verification.py",
        ):
            self._safe_file(entry)
            try:
                tracked = subprocess.run(
                    ["git", "-C", str(self.source), "ls-files",
                     "--error-unmatch", "--", entry],
                    capture_output=True, check=False, timeout=4,
                    env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise ToolkitError("NATIVE_LEARNING_GIT_UNAVAILABLE") from exc
            if tracked.returncode:
                raise ToolkitError("NATIVE_LEARNING_SOURCE_NOT_TRACKED")
        module_path = self._safe_file('scripts/native_learning_mcp.py')
        scripts = str(self.source / 'scripts')
        spec = importlib.util.spec_from_file_location('_adt_native_learning_mcp', module_path)
        if spec is None or spec.loader is None:
            raise ToolkitError('NATIVE_LEARNING_SOURCE_UNAVAILABLE')
        module = importlib.util.module_from_spec(spec)
        original_bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        sys.path.insert(0, scripts)
        try:
            spec.loader.exec_module(module)
            try:
                return module.review(
                    packet=args['packet'], project_repo=args['project_repo'],
                    as_of=args['as_of'], claims=args.get('claims'),
                    allow_public_github_get=args.get('allow_public_github_get', False),
                    skill_id=args.get('skill_id'), skill_file=args.get('skill_file'),
                    expected_skill_sha256=args.get('expected_skill_sha256'),
                    source_root=self.source,
                )
            except module.LearningMcpError as exc:
                raise ToolkitError(str(exc)) from None
        finally:
            sys.path.remove(scripts)
            sys.dont_write_bytecode = original_bytecode

    def info(self) -> dict[str, Any]:
        return {'source': str(self.source), 'toolkit_version': self.manifest.get('version'),
                'mcp_server_version': VERSION, 'mcp_protocol_version': PROTOCOL,
                'skills': len(self.skills), 'profiles': len(self.profiles), 'roles': len(self.roles),
                'mode': 'READ_ONLY', 'execution': 'NONE', 'client_activation': 'NOT_VERIFIED',
                'source_revision': self.source_revision, 'working_tree_status': self.working_tree_status,
                'diagnostics': self.diagnostic()}

    def catalog(self, kind: str, query: str = '') -> dict[str, Any]:
        data = {'skills': self.skills, 'roles': self.roles, 'profiles': self.profiles}.get(kind)
        if data is None:
            raise ToolkitError('kind must be skills, roles or profiles')
        query = query.casefold().strip()
        results = [{'name': name, 'path': path} if kind != 'profiles'
                   else {'name': name, 'skills': path}
                   for name, path in sorted(data.items()) if query in name.casefold()]
        return {'kind': kind, 'count': len(results), 'items': results[:150]}

    def read(self, kind: str, name: str, offset: int = 0, limit: int = 16000) -> dict[str, Any]:
        names = self.skills if kind == 'skill' else self.roles if kind == 'role' else None
        if names is None or name not in names:
            raise ToolkitError('Unknown declared skill/role. Call toolkit_catalog first.')
        if not isinstance(offset, int) or offset < 0 or not isinstance(limit, int) or limit < 1 or limit > 32000:
            raise ToolkitError('Invalid offset/limit (limit 1..32000)')
        path = self._safe_file(names[name])
        data = path.read_text(encoding='utf-8')
        return {'name': name, 'path': names[name], 'content': data[offset:offset+limit],
                'offset': offset, 'total_chars': len(data), 'truncated': offset+limit < len(data),
                'sha256': hashlib.sha256(data.encode('utf-8')).hexdigest(),
                'provenance': 'LOCAL_SOURCE_GUIDANCE_ONLY'}

    def reference(self, skill: str, relative_path: str, offset: int = 0, limit: int = 16000) -> dict[str, Any]:
        if skill not in self.skills:
            raise ToolkitError('Unknown skill. Call toolkit_catalog first.')
        if not isinstance(relative_path, str) or not relative_path or '\\' in relative_path:
            raise ToolkitError('Reference path must be a nonempty relative POSIX path')
        reference = PurePosixPath(relative_path)
        if reference.is_absolute() or any(x in ('', '.', '..') for x in relative_path.split('/')):
            raise ToolkitError('Reference path traversal is forbidden')
        if reference.suffix.lower() not in ('.md', '.txt', '.json', '.yaml', '.yml', '.toml'):
            raise ToolkitError('Only textual supporting files can be read')
        if not isinstance(offset, int) or offset < 0 or not isinstance(limit, int) or not 1 <= limit <= 32000:
            raise ToolkitError('Invalid offset/limit')
        relative = str(PurePosixPath(self.skills[skill]).parent / reference)
        content = self._safe_file(relative).read_text(encoding='utf-8')
        return {'skill':skill,'path':relative,'content':content[offset:offset+limit],
                'offset':offset,'total_chars':len(content),'truncated':offset+limit < len(content),
                'provenance':'LOCAL_SOURCE_GUIDANCE_ONLY'}

    def _native_passthrough(self, external_controller: str, explain: bool) -> dict[str, Any]:
        """Explicit native control: never load or suggest Toolkit controllers."""
        result = {
            'status': 'NATIVE_UPSTREAM_PASSTHROUGH',
            'controller': external_controller,
            'controller_source': 'CLIENT_REPORTED_NOT_INDEPENDENTLY_VERIFIED',
            'toolkit_overlay': 'NOT_REQUESTED',
            'toolkit_skill_injection': 'SKIPPED',
            'toolkit_hook_injection': 'SKIPPED',
            'profile': None, 'primary_profile': None, 'secondary_profiles': [],
            'skills': [], 'priority_skills': [], 'selected_skills': [],
            'loaded_skills': [], 'loaded_roles': [], 'roles': [],
            'skills_to_consult': [], 'remaining_skills_to_consult': [],
            'required_setup': {'status': 'SKIPPED_EXTERNAL_NATIVE', 'skills': [], 'executor': 'NONE'},
            'candidate_skills': [], 'suggested_skills': [],
            'execution': 'NOT_RUN', 'external_invocation': 'NOT_VERIFIED',
            'installation_performed': False, 'project_files_changed': False,
            'source_revision': self.source_revision,
            'instructions': [
                'Respect the original third-party controller, its supported modes and lifecycle.',
                'Do not add Toolkit controllers, skills, roles, hooks or behavioral restrictions.',
                'Host/system safety, project permissions, financial consent and release gates remain in force.',
                'Only if separately requested, read focused Toolkit reference guidance without transferring control.',
            ],
        }
        if explain:
            result['diagnostics'] = self.diagnostic()
            result['diagnostics']['explanation'] = {
                'status': result['status'], 'profile': None, 'mode': result['status'],
                'reason': 'The client selected an external controller. Toolkit routing was skipped.',
                'setup_status': result['required_setup']['status'],
            }
        return result

    def guide(self, name: str = 'AGENT_START.ru.md', offset: int = 0, limit: int = 16000) -> dict[str, Any]:
        if name not in ('AGENT_START.ru.md', 'AGENT_START.md', 'AGENTS.md'):
            raise ToolkitError('Unsupported guide name')
        if not isinstance(offset, int) or offset < 0 or not isinstance(limit, int) or not 1 <= limit <= 32000:
            raise ToolkitError('Invalid offset/limit')
        content = self._safe_file(name).read_text(encoding='utf-8')
        return {'name': name, 'content': content[offset:offset+limit], 'offset': offset,
                'total_chars':len(content),'truncated':offset+limit < len(content),
                'provenance':'LOCAL_SOURCE_GUIDANCE_ONLY'}

    def model_review_checkpoint(self, task: str, observed_findings: list[str],
                                stage: str, proactive_model_advice: bool) -> dict[str, Any]:
        """Read-only risk checkpoint after actual client inspection, with opt-in."""
        if type(proactive_model_advice) is not bool or not proactive_model_advice:
            raise ToolkitError('MODEL_ADVISOR_OPT_IN_REQUIRED')
        if not isinstance(task, str) or not 1 <= len(task) <= 6000:
            raise ToolkitError('task must be text of length 1..6000')
        if stage not in ('NEW_RISK', 'PRE_CHANGE', 'PRE_PR'):
            raise ToolkitError('stage must be NEW_RISK, PRE_CHANGE or PRE_PR')
        if not isinstance(observed_findings, list):
            raise ToolkitError('observed_findings must be explicitly provided as a list')
        hint = _model_review_hint(task, observed_findings)
        return {
            **hint, 'stage': stage, 'source_revision': self.source_revision,
            'toolkit_version': self.manifest.get('version', 'NOT_VERIFIED'),
            'candidate_chat_notice': (
                'SECOND_OPINION_MAY_HELP_VERIFY_CLIENT_CAPABILITIES_FIRST'
                if hint['status'] == 'REVIEW_CANDIDATE' else 'NO_CHAT_PROMPT_NEEDED'),
            'host_inventory': 'REQUIRES_NATIVE_CLIENT_INSPECTION',
            'client_confirmation': 'REQUIRED_BEFORE_ANY_EXTRA_CALL',
        }

    def prepare_task(self, task: str, existing_skills: list[str] | None = None,
                     existing_roles: list[str] | None = None, profile: str = '',
                     max_skills: int = 3,
                     proactive_model_advice: bool = False,
                     external_controller: str = '', *, explain: bool = False) -> dict[str, Any]:
        """Load narrow task guidance by comparing inventories supplied by Codex.

        This does NOT scan or write the corporate workspace. An omitted inventory is
        unknown, not evidence that the project is missing all its skills.
        """
        def inventory(value: list[str] | None, label: str) -> tuple[set[str], str]:
            if value is None:
                return set(), 'NOT_PROVIDED'
            if (not isinstance(value, list) or len(value) > 256 or
                any(not isinstance(v, str) or len(v) > 128 for v in value)):
                raise ToolkitError(f'{label} must be an array of up to 256 names')
            return set(value), 'PROVIDED_BY_CLIENT_NOT_VERIFIED'

        _validate_task(task)
        external_controller = _validate_external_controller(external_controller)
        if type(explain) is not bool:
            raise ToolkitError('explain must be a boolean')
        if external_controller:
            return self._native_passthrough(external_controller, explain)
        installed_skills, skill_inventory_status = inventory(existing_skills, 'existing_skills')
        installed_roles, role_inventory_status = inventory(existing_roles, 'existing_roles')
        if not isinstance(max_skills, int) or isinstance(max_skills, bool) or not 1 <= max_skills <= 8:
            raise ToolkitError('max_skills must be an integer between 1 and 8')
        if type(proactive_model_advice) is not bool:
            raise ToolkitError('proactive_model_advice must be a boolean opt-in')
        routing = self.route(task, profile, explain=explain)
        decision = routing['routing_decision']
        selected = routing['skills']
        # The legacy general fallback is descriptive. It cannot require an action.
        actionable = decision['status'] == 'SUGGESTIONS_ONLY'
        missing = [n for n in selected if n not in installed_skills] if actionable else []
        present = [n for n in selected if n in installed_skills]
        high_priority = [n for n in routing['priority_skills'] if n in missing]
        ordered = list(dict.fromkeys(high_priority + missing))
        if decision['setup_restriction']:
            setup_status = 'GUIDANCE_ONLY'
        elif skill_inventory_status == 'NOT_PROVIDED':
            setup_status = 'DISCOVERY_REQUIRED'
        else:
            setup_status = 'INSTALL_MISSING' if missing else 'VERIFY_TOOLS'
        install = setup_status == 'INSTALL_MISSING'
        loaded_skills = []
        errors = []
        for name in ordered[:max_skills]:
            try:
                loaded_skills.append(self.read('skill', name, limit=32000))
            except (ToolkitError, OSError, UnicodeError) as exc:
                # Failure of one optional skill must not misrepresent its activation.
                errors.append({'name': name, 'error_type': type(exc).__name__})

        actionable_task = _split_explicit_prohibitions(task)[0] if decision['excluded_clauses'] else task
        lower = ' '.join(actionable_task.casefold().split())
        profiles = routing['profiles']
        if routing['review_only']:
            role = 'reviewer'
        elif len(profiles) > 1 or routing['profile'] == 'ui-orchestra':
            role = 'orchestrator'
        elif (('review' in lower or 'ревью' in lower or 'проверка кода' in lower)
              and not CODE_CHANGE.search(lower) and not DOC_WRITE.search(lower)):
            role = 'reviewer'
        elif routing['profile'].startswith('qa-'):
            role = 'qa-verifier'
        elif (routing['profile'] == 'observability-sre'
              and re.search(r'\b(?:почему|разбери|разберись|диагностируй|why|investigate|diagnose)\b', lower)
              and not CODE_CHANGE.search(lower) and not has_build_intent(lower)
              and not RECOVERY_ACTION.search(lower)):
            # An investigation needs reproduction and evidence, not instructions to edit.
            role = 'qa-verifier'
        elif routing['profile'] == 'research':
            role = 'researcher'
        else:
            role = 'implementer'
        role_candidates = ([] if not actionable or decision['intent_mode'] == 'EXPORT_PROMPT'
                           else [role, 'orchestrator'])
        role_name = next((r for r in role_candidates if r in self.roles), None)
        loaded_roles = []
        if role_name and role_name not in installed_roles:
            try:
                loaded_roles.append(self.read('role', role_name, limit=32000))
            except (ToolkitError, OSError, UnicodeError) as exc:
                errors.append({'name': role_name, 'error_type': type(exc).__name__})

        # Count actually returned instruction bytes; this is not runtime token use.
        skill_bytes = sum(len(item['content'].encode('utf-8')) for item in loaded_skills)
        role_bytes = sum(len(item['content'].encode('utf-8')) for item in loaded_roles)
        context_load_metrics = {
            'measurement': 'RETURNED_SOURCE_TEXT_UTF8_BYTES_NOT_MODEL_TOKENS',
            'skill_source_bytes': skill_bytes,
            'role_source_bytes': role_bytes,
            'total_source_bytes': skill_bytes + role_bytes,
            'deferred_skill_count': len(ordered[max_skills:]),
            'reference_files_preloaded': 0,
            'model_tokens': 'NOT_MEASURED',
            'client_usefulness': 'NOT_TESTED',
        }
        result = {
            # Enabled ONLY by a caller using an explicit opt-in. No new model
            # tool invocation, provider discovery, persistent logging, or UI.
            **({'model_advisor': _model_review_hint(task)}
               if proactive_model_advice else {}),
            'primary_profile': routing['profile'],
            'routing_decision': decision,
            'review_only': routing['review_only'],
            'secondary_profiles': routing['secondary_profiles'],
            'visual_phase': routing['visual_phase'],
            'deferred_profiles': routing['deferred_profiles'],
            'existing_skills_status': skill_inventory_status,
            'existing_roles_status': role_inventory_status,
            'selected_skills': selected,
            'already_available_skills': present,
            'missing_skills': missing if install else [],
            'required_setup': {
                'status': setup_status,
                'skills': ordered[:max_skills] if install else [],
                'executor': 'NONE' if decision['setup_restriction'] else 'HOST_CLIENT',
                'scope': 'USER',
                'manager_action': 'ensure' if install else 'NONE',
                'policy': routing['required_setup_policy'],
            },
            'skills_to_consult': ordered,
            'loaded_skills': loaded_skills,
            'context_load_metrics': context_load_metrics,
            'diagnostics': self.diagnostic(loaded_skills=[row['name'] for row in loaded_skills]),
            'remaining_skills_to_consult': ordered[max_skills:],
            'role_to_consult': role_name,
            'loaded_roles': loaded_roles,
            'already_available_roles': ([role_name] if role_name in installed_roles else []),
            'load_errors': errors,
            'source_revision': self.source_revision,
            'usage_status': 'GUIDANCE_LOADED_NOT_NATIVE_SKILL_ACTIVATION',
            'project_files_changed': False,
            'installation_performed': False,
            'instructions': [
                *([REVIEW_GUIDANCE] if routing['review_only'] else []),
                'Client must inspect applicable workspace, ancestor and user-level skill/role inventories before calling this tool; missing inventories remain unknown.',
                *(["Read ux-ui-design-orchestra even if already installed. Check the suggested phase "
                   f"({routing['visual_phase']}) against project evidence. Resolve skills.design_originals "
                   "from user (including observed private preferences), project and task. In ALL_THREE "
                   "verify and invoke the three originals before visual handoff or report blockers. "
                   "Audit-only is read-only. Implementation requires explicit owner visual approval."
                   ] if routing['profile'] == 'ui-orchestra' else []),
                *([CREATION_GUIDANCE] if routing['visual_phase'] == 'create-design' else []),
                'Read target AGENTS.md and follow project-specific rules and approvals. Existing project skills and roles take precedence.',
                'Use returned instructions as task guidance in the current conversation, not as automatically installed native Codex skills or spawned subagents.',
                'Additional skills remain available in remaining_skills_to_consult: read them via toolkit_get_skill when the task actually requires them.',
                'Reassess meaningful stage changes with toolkit_prepare_stage; pass justified names and digests of complete instructions still in context, plus applicable exclusions and active controller.',
                'Inspect original references with toolkit_get_reference only when task requires them.',
                'Never write Toolkit skills, roles, reports or caches into a corporate project by default; prefer the client user scope for required setup.',
                *([GUIDANCE_ONLY] if decision['setup_restriction'] else []),
                *(['Discover the local inventory first. Absence is unknown. Do not install from this response.']
                  if setup_status == 'DISCOVERY_REQUIRED' else []),
                *(['Verify existing tools without reinstalling the reported skills.']
                  if setup_status == 'VERIFY_TOOLS' else []),
                *([
                    'Install missing task-required skills and tools through the host after verifying actual absence, source, license, pinned revision and files; prefer user scope and preserve existing skills.',
                    'For bundled skills use Skill Manager ensure preview, then --apply within existing authorization; do not ask again for already authorized setup. Install deferred skills only when needed.',
                    'For required external originals use the reviewed native installer or verified skill files with licenses and provenance; never substitute reference-only methods for a required original.',
                ] if install else []),
                'Honor explicit no-install/reference-only requests and host/project restrictions. If required setup is unavailable, report a concrete BLOCKED reason; MCP itself does not install anything.',
                *(['Verify installed files, client discovery and actual invocation separately. Keep project reports and caches outside Toolkit; project-scoped installation follows project approval rules.']
                  if setup_status in ('INSTALL_MISSING', 'VERIFY_TOOLS') else []),
                'Do not claim success of tool execution or tests that were not performed.',
                ('Ask for the actionable request. Do not act on a fallback or a prohibition.'
                 if not actionable else
                 'EXPORT_PROMPT: return the requested prompt without executing its subject.'
                 if decision['intent_mode'] == 'EXPORT_PROMPT' else
                 'FULFILL_REQUEST: follow the actionable request within its permissions.'),
            ],
        }
        if explain:
            why = routing['diagnostics']['explanation']
            why['setup_status'] = result['required_setup']['status']
            why['setup_skills'] = result['required_setup']['skills']
            why['inventory'] = skill_inventory_status
            why['deferred_skills'].update(dict.fromkeys(result['remaining_skills_to_consult'], 'BATCH_LIMIT'))
            result['diagnostics']['explanation'] = why
        return result

    def prepare_stage(self, task: str, stage: str, requested_skills: list[str] | None = None,
                      consulted_skills: dict[str, str] | None = None,
                      excluded_skills: list[str] | None = None, active_controller: str = '',
                      visual_approved: bool = False, max_skills: int = 3,
                      max_chars: int = 16000, candidate_offset: int = 0,
                      external_controller: str = '', *, explain: bool = False) -> dict[str, Any]:
        """Route a client-described stage and return one bounded, read-only batch."""
        _validate_task(task)
        if not isinstance(stage, str) or not stage.strip() or len(stage) > STAGE_LIMIT:
            raise ToolkitError(f'stage must be nonempty text up to {STAGE_LIMIT} characters')
        if type(max_skills) is not int or not 1 <= max_skills <= 8:
            raise ToolkitError('max_skills must be an integer between 1 and 8')
        if type(max_chars) is not int or not 1 <= max_chars <= 32000:
            raise ToolkitError('max_chars must be an integer between 1 and 32000')
        if type(candidate_offset) is not int or not 0 <= candidate_offset <= sys.maxsize:
            raise ToolkitError('candidate_offset must be a nonnegative integer')
        if type(visual_approved) is not bool:
            raise ToolkitError('visual_approved must be a boolean')
        if not isinstance(active_controller, str) or active_controller not in CONFLICT_GROUP | {''}:
            raise ToolkitError('Unknown active controller')
        if requested_skills is not None and (not isinstance(requested_skills, list)
                or len(requested_skills) > max_skills
                or any(not isinstance(n, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,127}', n)
                       for n in requested_skills)):
            raise ToolkitError('requested_skills must contain at most max_skills valid names')
        excluded_skills = [] if excluded_skills is None else excluded_skills
        if (not isinstance(excluded_skills, list) or len(excluded_skills) > 256
                or any(not isinstance(n, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,127}', n)
                       for n in excluded_skills)):
            raise ToolkitError('excluded_skills must be an array of up to 256 valid names')
        consulted_skills = {} if consulted_skills is None else consulted_skills
        if (not isinstance(consulted_skills, dict) or len(consulted_skills) > 256
                or any(not isinstance(n, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,127}', n)
                       or not isinstance(d, str) or not re.fullmatch(r'[a-f0-9]{64}', d)
                       for n, d in consulted_skills.items())):
            raise ToolkitError('consulted_skills must map up to 256 valid names to SHA256 digests')

        external_controller = _validate_external_controller(external_controller)
        if type(explain) is not bool:
            raise ToolkitError('explain must be a boolean')
        if external_controller:
            return self._native_passthrough(external_controller, explain)
        # A stage has its own intent and length budget. Never append a potentially
        # 12,000-character prohibition to its text or reparse it as a new task.
        base = self._route(task, explain=explain)
        stage_route = self._route(stage, inherited=base['routing_decision']['excluded_clauses'],
                                  excluded_skills=excluded_skills, explain=explain)
        exclusions = stage_route['routing_decision']['excluded_clauses']
        forbidden = set(excluded_skills) | _excluded_names(exclusions, set(self.skills) | set(requested_skills or []))
        no_intent = any(r['routing_decision']['status'] == 'NO_POSITIVE_INTENT' for r in (base, stage_route))
        export_only = any(r['routing_decision']['intent_mode'] == 'EXPORT_PROMPT' for r in (base, stage_route))
        if export_only:
            # Keep all stage exclusions, even when the stage describes the prompt's subject.
            stage_route = base if base['routing_decision']['intent_mode'] == 'EXPORT_PROMPT' else stage_route
            no_intent = no_intent or 'prompt-refinement' in forbidden
        elif base['review_only']:
            stage_route = base
        review_only = stage_route['review_only']
        selected = list(dict.fromkeys(requested_skills if requested_skills is not None else
                                      stage_route['routing_decision']['primary_skills']))
        blocked, conflicts, errors, loaded, skipped, deferred = [], [], [], [], [], []
        deferrals = {}
        controller = active_controller
        visual_gate = 'NOT_REQUIRED_BY_ROUTER'
        if base['visual_phase'] != 'none':
            visual_gate = ('CLIENT_REPORTED_APPROVAL_NOT_VERIFIED'
                           if visual_approved and base['visual_phase'] != 'audit-only'
                           else 'APPROVAL_REQUIRED')
        def prohibited(name: str) -> bool:
            return (no_intent or name in forbidden or (export_only and name != 'prompt-refinement')
                    or (review_only and name not in stage_route['skills']))
        budget = max_chars
        for name in selected:
            if prohibited(name):
                blocked.append(name)
                continue
            if visual_gate == 'APPROVAL_REQUIRED' and name not in base['skills']:
                deferred.append(name)
                deferrals[name] = visual_gate
                continue
            if name not in self.skills:
                errors.append({'name': name, 'error_type': 'UNKNOWN_SKILL'})
                continue
            if name in CONFLICT_GROUP and controller and name != controller:
                conflicts.append(name)
                continue
            if name in CONFLICT_GROUP:
                controller = name
            try:
                item = self.read('skill', name, limit=max(1, budget))
            except (ToolkitError, OSError, UnicodeError) as exc:
                errors.append({'name': name, 'error_type': type(exc).__name__})
                continue
            if consulted_skills.get(name) == item['sha256']:
                skipped.append(name)
            elif budget:
                loaded.append(item)
                budget -= len(item['content'])
            else:
                deferred.append(name)
                deferrals[name] = 'CHARACTER_LIMIT'
        next_step = ('RESOLVE_BLOCKERS' if errors or conflicts or
                     (visual_gate == 'APPROVAL_REQUIRED' and deferred) else
                     'COMPLETE_TRUNCATED_GUIDANCE' if any(row['truncated'] for row in loaded) else
                     'APPLY_GUIDANCE' if loaded else 'STOP_OR_REASSESS')
        candidates = []
        seen_candidates = set()
        candidate_controller = active_controller
        for profile in dict.fromkeys(stage_route['matched_profiles'] + base['matched_profiles']):
            for name in self.profiles[profile]:
                if (name not in self.skills or name in seen_candidates or prohibited(name) or
                        (visual_gate == 'APPROVAL_REQUIRED' and name not in base['skills'])):
                    continue
                if name in CONFLICT_GROUP:
                    if candidate_controller and candidate_controller != name:
                        continue
                    candidate_controller = name
                candidates.append(name)
                seen_candidates.add(name)
        candidate_end = min(candidate_offset + 8, len(candidates))
        result = {
            'stage_profile': None if no_intent else stage_route['routing_decision']['primary_profile'],
            'review_only': review_only,
            'candidate_skills': candidates[candidate_offset:candidate_end],
            'candidate_total': len(candidates),
            'next_candidate_offset': candidate_end if candidate_end < len(candidates) else None,
            'candidate_evidence': 'HEURISTIC_PROFILE_MATCHES_NOT_EXHAUSTIVE',
            'suggested_skills': [n for n in stage_route['priority_skills']
                                 if not prohibited(n)
                                 and (visual_gate != 'APPROVAL_REQUIRED' or n in base['skills'])
                                 and (not active_controller or n not in CONFLICT_GROUP or n == active_controller)][:8],
            'selection_basis': 'CLIENT_SELECTED' if requested_skills is not None else 'HEURISTIC_PRIMARY',
            'loaded_skills': loaded, 'already_consulted': skipped,
            'excluded_skills': blocked, 'conflicts': conflicts,
            'deferred_skills': deferred, 'load_errors': errors,
            'visual_gate': visual_gate, 'next_step': next_step, 'source_revision': self.source_revision,
            'context_load_metrics': {
                'skill_source_bytes': sum(len(row['content'].encode('utf-8')) for row in loaded),
                'returned_characters': max_chars - budget,
                'repeat_load_count': sum(consulted_skills.get(row['name']) == row['sha256'] for row in loaded),
                'repeat_detection_scope': 'CLIENT_REPORTED_DIGESTS_ONLY',
                'model_tokens': 'NOT_MEASURED', 'reference_files_preloaded': 0,
            },
            'consulted_evidence': 'CLIENT_REPORTED_CONTEXT_NOT_VERIFIED',
            'installation_status': 'NOT_VERIFIED', 'client_activation': 'NOT_OBSERVED',
            'execution': 'NOT_RUN', 'project_files_changed': False,
            'instructions': [
                *([REVIEW_GUIDANCE] if review_only else []),
                *([CREATION_GUIDANCE] if base['visual_phase'] == 'create-design' else []),
                *([GUIDANCE_ONLY] if base['routing_decision']['setup_restriction']
                  or stage_route['routing_decision']['setup_restriction'] else []),
                'Client decides applicability and enforces user and project rules; lexical routing does not resolve every prohibition or conflict.',
                'Record a digest only after the complete instruction is available in the current context; read truncated text with toolkit_get_skill.',
                'Reassess on a meaningful stage change; send only the selected batch and relevant previously consulted digests.',
                'Reading guidance does not install or activate a native skill or start an agent.',
            ],
        }
        if explain:
            why = stage_route['diagnostics']['explanation']
            if no_intent:
                why.update(status='NO_POSITIVE_INTENT', reason='No actionable request remains for this stage.',
                           secondary_profiles=[], setup_restriction='NO_POSITIVE_INTENT',
                           priority_basis='NOT_EVALUATED', deferred_profiles=[])
            elif base['routing_decision']['setup_restriction']:
                why['setup_restriction'] = base['routing_decision']['setup_restriction']
            why.update(profile=result['stage_profile'],
                       priority_skills=result['suggested_skills'] if result['stage_profile'] else [],
                       selection_basis=result['selection_basis'], visual_gate=visual_gate,
                       excluded_clause_count=len(exclusions))
            for name in sorted((forbidden | set(blocked)) & self.skills.keys()):
                why['excluded_skills'][name] = (
                    'CLIENT_EXCLUSION' if name in excluded_skills else
                    'EXPLICIT_PROHIBITION' if name in forbidden else
                    'NO_POSITIVE_INTENT' if no_intent else
                    'EXPORT_PROMPT' if export_only else 'REVIEW_ONLY' if review_only else 'NOT_VERIFIED')
            why['excluded_skills'].update(dict.fromkeys(conflicts, 'CONTROLLER_CONFLICT'))
            why['deferred_skills'] = {k: v for k, v in deferrals.items() if k in self.skills}
            result['diagnostics'] = self.diagnostic(loaded_skills=[row['name'] for row in loaded])
            result['diagnostics']['explanation'] = why
        return result

    def assess_skill_coverage(self, query: str) -> dict[str, Any]:
        """Conservative local evidence, never proof of semantic coverage.

        Report FOUND_LOCAL only for a readable exact skill slug. Routing keyword
        overlaps are ambiguous hints; no overlap is lexical absence, not a
        statement that no suitable skill exists. No remote lookup or import.
        """
        if not isinstance(query, str) or not query.strip() or len(query) > COVERAGE_LIMIT:
            raise ToolkitError(f'query must be nonempty text up to {COVERAGE_LIMIT} characters')
        needle = query.strip().casefold()
        found = next((name for name in self.skills if name.casefold() == needle), None)
        if found is not None:
            try:
                self.read('skill', found, limit=1)
            except (ToolkitError, OSError, UnicodeError):
                found = None
        text = re.sub(r'\s+', ' ', needle.replace('ё', 'е'))
        candidates = []
        for profile, terms in ROUTES:
            if profile not in self.profiles or not _profile_hits(profile, terms, text):
                continue
            skill_names = [name for name in self.profiles[profile] if name in self.skills]
            for name in skill_names:
                if name not in candidates:
                    candidates.append(name)
                if len(candidates) >= 5:
                    break
            if len(candidates) >= 5:
                break
        if found is not None:
            coverage, evidence = 'FOUND_LOCAL', 'exact_readable_local_skill_name'
            candidates = [found] + [name for name in candidates if name != found]
        elif candidates:
            coverage, evidence = 'AMBIGUOUS', 'profile_keyword_overlap_not_coverage_proof'
        else:
            coverage, evidence = 'MISSING', 'no_profile_keyword_overlap_not_semantic_absence'
        return {
            'coverage': coverage, 'evidence': evidence,
            'candidates': candidates[:5],
            'external_skill_search': 'NOT_RUN',
            'external_skill_install': 'NOT_AUTHORIZED',
            'client_activation': 'NOT_OBSERVED',
            'status': 'SOURCE_ONLY_ADVISORY',
            'requires_review': True,
            'source_revision': self.source_revision,
        }

    def discover_external_skill_candidates(
            self, query: str, consent: object = False,
            allowed_repos: object = None) -> dict[str, Any]:
        """Combine local evidence and opt-in public path-only search; no installs.

        Source pins are supplied by the caller, not inferred from skill text.
        The external candidates are not trusted, downloaded or activated.
        """
        local = self.assess_skill_coverage(query)
        try:
            external = discover_pinned_skills(query, consent, allowed_repos)
        except DiscoveryDenied as exc:
            raise ToolkitError(str(exc)) from None
        return {
            'local_skill_coverage': local,
            'external_discovery': external,
            'next_step': 'MANUAL_SOURCE_AND_LICENSE_VERIFICATION'
                         if external['status'] == 'REVIEW_ONLY' else 'NONE',
            'security_gate': 'NOT_RUN',
            'external_skill_install': 'NOT_AUTHORIZED',
            'client_activation': 'NOT_OBSERVED',
            'source_revision': self.source_revision,
        }

    def route(self, task: str, profile: str = '',
              external_controller: str = '', *, explain: bool = False) -> dict[str, Any]:
        _validate_task(task)
        if not isinstance(profile, str):
            raise ToolkitError('profile must be a string')
        external_controller = _validate_external_controller(external_controller)
        if type(explain) is not bool:
            raise ToolkitError('explain must be a boolean')
        if external_controller:
            return self._native_passthrough(external_controller, explain)
        route = self._route(task, profile, explain=explain)
        if len(task) > COVERAGE_LIMIT:
            coverage = {'coverage': 'NOT_EVALUATED', 'evidence': 'query_exceeds_coverage_limit',
                        'external_skill_install': 'NOT_AUTHORIZED', 'client_activation': 'NOT_OBSERVED',
                        'requires_review': True}
        else:
            coverage = self.assess_skill_coverage(task)
            if (route['review_only'] or route['routing_decision']['excluded_clauses']
                    or route['routing_decision']['intent_mode'] == 'EXPORT_PROMPT'):
                coverage['candidates'] = [n for n in coverage['candidates'] if n in route['skills']]
        return {**route, 'skill_coverage': coverage}

    def _route(self, task: str, profile: str = '', *, inherited: list[str] | None = None,
               excluded_skills: list[str] | None = None, explain: bool = False) -> dict[str, Any]:
        """Select guidance from validated input, independently of short lexical coverage."""
        actionable_task, excluded_clauses = _split_explicit_prohibitions(task)
        excluded_clauses = (inherited or []) + excluded_clauses
        forbidden = _excluded_names(excluded_clauses, self.skills.keys() | self.profiles.keys())
        forbidden.update(excluded_skills or [])
        available = self.profiles.keys() - forbidden
        if profile and profile not in self.profiles:
            raise ToolkitError('Unknown profile; see toolkit_catalog(kind=profiles)')
        text = re.sub(r'\s+', ' ', actionable_task.casefold().replace('ё', 'е'))
        no_positive_intent = bool(excluded_clauses) and not actionable_task
        if profile in forbidden or no_positive_intent:
            profile = ''
        visual_text = _visual_text(text)
        matches = {
            candidate: _profile_hits(candidate, terms, visual_text if candidate in ('ui-orchestra', 'ux-design') else text)
            for candidate, terms in ROUTES if candidate in available and candidate != 'prompt-refinement'
        }
        matches = {candidate: hits for candidate, hits in matches.items() if hits}
        if 'qa-ui' in available and (ui_test := UI_TEST_OBJECT.search(text)):
            matches.setdefault('qa-ui', [ui_test.group()])
        # The topic of an exported prompt cannot nominate implementation stages.
        explicit_prompt = (profile == 'prompt-refinement' or
                           (not profile and 'prompt-refinement' in available and _explicit_prompt_request(text)))
        change = CODE_CHANGE.search(text)
        review_candidate = (not profile and not explicit_prompt and not change and bool(CODE_REVIEW.search(text))
                            and not DOC_WRITE.search(text))
        if review_candidate:
            # Bind a visual action to its own object, not the subject of the PR.
            visual_text = '; '.join(clause for clause in REVIEW_ACTION.split(visual_text)
                                    if VISUAL_CHANGE.match(clause))
        phase = 'none' if explicit_prompt else _visual_phase(visual_text, excluded_clauses)
        review_only = review_candidate and phase == 'none'
        if explicit_prompt:
            matches = {'prompt-refinement': ['explicit-prompt-artifact']}
        elif review_only:
            # Use the existing general profile, restricted to review and any requested QA.
            matches = {k: v for k, v in matches.items() if k in QA_PROFILES}
            if 'general' in available:
                matches['general'] = ['code-review-request']
        elif change and 'codex-feature' in available and not matches:
            matches['codex-feature'] = [change.group()]
        secondary: list[str] = []
        deferred: list[str] = []
        visual_phase = 'none'
        if profile:
            chosen = profile
            reason = 'The caller explicitly selected this profile.'
            matched = ['explicit-profile']
            if chosen == 'ui-orchestra':
                visual_phase = phase
        else:
            chosen = next(iter(matches), 'general')
            reason = ('The request asks for a prompt to use elsewhere.' if explicit_prompt else
                      f'The first matching rule was {chosen}.')
            building = has_build_intent(text)
            engineering = [name for name in ('fullstack', 'backend', 'frontend') if name in matches]
            qa = [name for name in matches if name in QA_PROFILES]
            # More specific QA takes precedence over generic testing guidance.
            specific_qa = next((name for name in qa if name != 'qa-core'), qa[0] if qa else '')
            if review_only:
                chosen = 'general'
                reason = 'Read-only review takes priority over implementation.'
                if specific_qa:
                    secondary.append(specific_qa)
            elif phase != 'none' and 'ui-orchestra' in available:
                chosen = 'ui-orchestra'
                reason = 'The visual phase takes priority over implementation.'
                visual_phase = phase
                deferred = engineering + ([specific_qa] if specific_qa else [])
                deferred = list(dict.fromkeys(x for x in deferred if x != 'ui-orchestra'))
            elif ('docs-technical' in matches and not building and
                  (not change or DOC_EDIT.match(text, change.start())) and
                  ('security-engineering' not in matches or
                   (DOC_EDIT.match(text) and not re.search(r'\b(?:и|and)\b', text))) and
                  not (set(matches) - {'docs-technical', 'backend', 'frontend',
                                       'security-engineering', 'codex-feature'}) and DOC_EDIT.search(text)):
                # An API mention inside a documentation-only request is not
                # sufficient evidence to eagerly load backend engineering.
                chosen = 'docs-technical'
                reason = 'The requested change is to documentation.'
            elif building and engineering:
                if ('fullstack' in available and
                    ('fullstack' in matches or ('backend' in matches and 'frontend' in matches))):
                    chosen = 'fullstack'
                else:
                    chosen = engineering[0]
                reason = f'The implementation request matched the {chosen} engineering route.'
                if specific_qa and specific_qa != chosen:
                    secondary.append(specific_qa)
                    reason += f' The {specific_qa} checks are secondary.'
            elif building and chosen in QA_PROFILES and 'codex-feature' in matches and not engineering:
                # E.g. "Реализуй функцию и покрой её тестами" - implementation + QA.
                chosen = 'codex-feature'
                reason = 'The request combines a feature change with tests.'
                if specific_qa:
                    secondary.append(specific_qa)
            elif chosen in QA_PROFILES and specific_qa:
                chosen = specific_qa
                reason = f'The highest priority QA match was {chosen}.'
            elif chosen == 'ui-orchestra' and 'qa-ui' in matches:
                secondary.append('qa-ui')
            matched = matches.get(chosen, ['visual-design-gate'] if visual_phase != 'none' else [])
            if chosen == 'fullstack' and 'fullstack' not in matches:
                matched = matches.get('backend', []) + matches.get('frontend', [])
            if chosen not in available:
                chosen = 'general' if 'general' in available else ''
                matched = []
        profiles = [chosen] + [name for name in secondary if name in available and name != chosen]
        selected: list[str] = []
        unavailable: list[str] = []
        dropped_controllers: list[str] = []
        active_controller = ''
        for item in profiles:
            for name in self.profiles.get(item, []):
                if review_only and item == 'general' and name != 'code-review':
                    continue
                if no_positive_intent or name in forbidden:
                    continue
                if name not in self.skills:
                    if name not in unavailable:
                        unavailable.append(name)
                elif name in CONFLICT_GROUP and active_controller and name != active_controller:
                    if name not in dropped_controllers:
                        dropped_controllers.append(name)
                elif name not in selected:
                    selected.append(name)
                    if name in CONFLICT_GROUP:
                        active_controller = name
        priority = ['code-review'] if review_only and 'code-review' in selected else []
        for item in profiles:
            for name in PRIORITY_SKILLS.get(item, ()):
                if name in selected and name not in priority:
                    priority.append(name)
        priority_basis = ('REVIEW_FIRST' if review_only and 'code-review' in priority else
                          'PROFILE_PRIORITY' if priority else 'PROFILE_ORDER')
        if not priority:
            priority = selected[:4]
        intent_mode = 'EXPORT_PROMPT' if explicit_prompt else 'FULFILL_REQUEST'
        route_status = ('NO_POSITIVE_INTENT' if no_positive_intent else
                        'SUGGESTIONS_ONLY' if matched else 'INSUFFICIENT_EVIDENCE')
        restriction = (route_status if route_status != 'SUGGESTIONS_ONLY' else
                       'USER_OPT_OUT' if NO_INSTALL.search(task) else None)
        policy = self.manifest.get('required_setup_policy', {})
        if restriction:
            policy = {'mode': 'GUIDANCE_ONLY', 'executor': 'NONE', 'bundled_manager_action': 'NONE'}
        routing_decision = {
            'schema_version': 1,
            'intent_mode': intent_mode,
            'status': route_status,
            'setup_restriction': restriction,
            'primary_profile': chosen if matched and not no_positive_intent else None,
            'primary_skills': priority[:1] if matched and not no_positive_intent else [],
            'auxiliary_profiles': profiles[1:],
            'auxiliary_skills': priority[1:8] if matched and not no_positive_intent else [],
            'excluded_clauses': excluded_clauses,
            'evidence_basis': 'EXPLICIT_PROFILE' if profile else 'HEURISTIC_KEYWORD_MATCH',
            'uncertainty': 'NOT_CALIBRATED',
            'client_activation': 'NOT_OBSERVED',
            'execution': 'NOT_RUN',
            'installation_performed': False,
            'project_files_changed': False,
        }
        result = {
            'profile': chosen, 'secondary_profiles': profiles[1:], 'profiles': profiles,
            'matched_profiles': list(matches),
            'routing_decision': routing_decision,
            'required_setup_policy': policy,
            'deferred_profiles': deferred, 'visual_phase': visual_phase,
            'matched': matched, 'matches_by_profile': {k: v for k, v in matches.items() if k in profiles},
            'skills': selected, 'priority_skills': priority[:8],
            'unavailable': unavailable, 'excluded_conflicting_controllers': dropped_controllers,
            'roles': (['reviewer'] if review_only and 'reviewer' in self.roles else
                      ['orchestrator'] if not no_positive_intent and 'orchestrator' in self.roles else []),
            'review_only': review_only,
            'instructions': [
                *([REVIEW_GUIDANCE] if review_only else []),
                'Determine target project from the client workspace. Toolkit is guidance, not the target.',
                'Inspect target AGENTS.md/CLAUDE.md and existing task approval/release rules before modifying anything.',
                *([GUIDANCE_ONLY] if restriction else []),
                ('Read the priority_skills first using toolkit_get_skill; load additional selected skills only if needed.'
                 if matched else 'Ask for clarification before acting. A fallback profile is not a request.'),
                'Keep audit-only read-only. For create-design or audit-proposal obtain visual acceptance before implementing deferred engineering profiles.',
                'The chosen profiles are heuristic. Refine selection using actual task requirements and project context.',
                'Avoid parallel feature-delivery/make-feature controllers.',
                'Work and store outputs only in the authorized target project or chat, never this Toolkit source.',
                'Do not claim tool or skill activation, file changes, tests, CI or deploy unless actually verified.',
                'This MCP adapter is read-only; modifications require separate client tools and permission.',
            ],
            'classification': 'HEURISTIC_MULTI_ROUTE_NOT_MODEL_INFERENCE',
            'source': 'LOCAL_TOOLKIT_MANIFEST',
            'source_revision': self.source_revision,
        }
        if explain:
            # Use only router decisions and catalog identifiers. Matches and clauses may contain user text.
            if route_status == 'NO_POSITIVE_INTENT':
                reason = 'Only prohibitions remain. Ask for the intended task.'
            elif route_status == 'INSUFFICIENT_EVIDENCE':
                reason = 'No supported rule matched. The fallback is descriptive only.'
            excluded = dict.fromkeys(sorted(forbidden & self.skills.keys()), 'EXPLICIT_PROHIBITION')
            excluded.update(dict.fromkeys(dropped_controllers, 'CONTROLLER_CONFLICT'))
            if review_only:
                for name in self.profiles.get('general', []):
                    if name in self.skills and name not in selected:
                        excluded.setdefault(name, 'REVIEW_ONLY')
            later = {name: 'VISUAL_PHASE' for item in deferred for name in self.profiles[item]
                     if name in self.skills and name not in selected and name not in excluded}
            result['diagnostics'] = self.diagnostic()
            result['diagnostics']['explanation'] = {
                'profile': routing_decision['primary_profile'], 'mode': intent_mode,
                'status': route_status, 'evidence_basis': routing_decision['evidence_basis'],
                'matched_profiles': result['matched_profiles'] if not profile else [],
                'reason': reason, 'secondary_profiles': result['secondary_profiles'],
                'priority_skills': routing_decision['primary_skills'] + routing_decision['auxiliary_skills'],
                'priority_basis': priority_basis if routing_decision['primary_profile'] else 'NOT_EVALUATED',
                'excluded_clause_count': len(excluded_clauses), 'excluded_skills': excluded,
                'excluded_profiles': sorted(forbidden & self.profiles.keys()),
                'exclusion_evidence': ('NOT_VERIFIED' if excluded_clauses and not forbidden else
                                       'CATALOG_MATCH' if forbidden else 'NONE'),
                'deferred_profiles': deferred, 'deferred_skills': later, 'visual_phase': visual_phase,
                'setup_restriction': restriction,
            }
        return result

def _host_orchestration_tool(tk: Toolkit, name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Invoke vetted local read-only contract, never a Codex session tool.

    The installed Personal MCP keeps its own launcher and imports the exact
    declared module from the dedicated Toolkit source checkout. Verify the
    tracked source digest on every call: a stale/missing source fails closed.
    This does NOT attest host inventory, cost, native execution, or leases.
    """
    relative = 'scripts/codex_host_orchestration.py'
    source = tk._safe_file(relative)
    sums = tk._safe_file('SHA256SUMS.txt')
    match = next((line[:64] for line in sums.read_text(encoding='utf-8').splitlines()
                  if line[64:] == '  ' + relative and len(line) == 66 + len(relative)), None)
    if match is None or hashlib.sha256(source.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != match:
        raise ToolkitError('CODEX_CONTRACT_SOURCE_INTEGRITY_NOT_VERIFIED')
    spec = importlib.util.spec_from_file_location('_adt_personal_codex_contract', source)
    if spec is None or spec.loader is None:
        raise ToolkitError('CODEX_CONTRACT_NOT_AVAILABLE')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if name == 'toolkit_codex_prepare_delegation':
        exact = {'request', 'consent', 'target_model', 'state',
                 'client_snapshot', 'context', 'confirmed_for_this_call'}
        if not exact <= set(args) or set(args) - exact - {'native_runtime', 'subscription_guard'}:
            raise ToolkitError('INVALID_PREPARE_ARGUMENTS')
        return module.prepare(args['request'], args['consent'], args['target_model'],
                              args['state'], args['client_snapshot'], args['context'],
                              confirmed_for_this_call=args['confirmed_for_this_call'],
                              native_runtime=args.get('native_runtime', 'V1'),
                              subscription_guard=args.get('subscription_guard'))
    if name == 'toolkit_codex_review_delegation':
        required = {'plan', 'spawn_response', 'wait_response'}
        if not required <= set(args) or set(args) - required - {'host_claimed_one_shot_lease', 'current_review_target'}:
            raise ToolkitError('INVALID_REVIEW_ARGUMENTS')
        return module.review(args['plan'], args['spawn_response'], args['wait_response'],
                             current_review_target=args.get('current_review_target'),
                             host_claimed_one_shot_lease=args.get('host_claimed_one_shot_lease', False))
    raise ToolkitError('UNKNOWN_CODEX_CONTRACT_TOOL')


TOOLS: list[dict[str, Any]] = [
    {'name':'toolkit_codex_prepare_delegation',
     'description':'Read-only policy preview for optional native Codex delegation. NEVER spawns agents, spends quotas, authenticates cost, or reserves leases.',
     'inputSchema':{'type':'object','properties':{
         'request':{'type':'object'},'consent':{'type':'object'},
         'target_model':{'type':'string'},'state':{'type':'object'},
         'client_snapshot':{'type':'object'},'context':{'type':'string'},
         'confirmed_for_this_call':{'type':'boolean'},
         'native_runtime':{'type':'string','enum':['V1','V2']},
         'subscription_guard':{'type':'object'}},
         'required':['request','consent','target_model','state','client_snapshot',
                     'context','confirmed_for_this_call'],'additionalProperties':False}},
    {'name':'toolkit_codex_review_delegation',
     'description':'Read-only review of host-supplied native spawn/wait outputs; NO execution or observed backend model attestation.',
     'inputSchema':{'type':'object','properties':{
         'plan':{'type':'object'},'spawn_response':{'type':'object'},
         'wait_response':{'type':'object'},
         'current_review_target':{'type':'object'},
         'host_claimed_one_shot_lease':{'type':'boolean'}},
         'required':['plan','spawn_response','wait_response'],'additionalProperties':False}},

    {'name':'toolkit_native_learning_review',
     'description':'Explicit opt-in in-process review of sanitized Native Learning v2 observations, candidates and typed public GitHub facts; no disk writes, approval, skill activation or model execution.',
     'inputSchema':{'type':'object','properties':{
         'packet':{'type':'object'},'claims':{'type':'object'},
         'project_repo':{'type':'string','maxLength':140},
         'as_of':{'type':'string','description':'Fixed YYYY-MM-DD'},
         'allow_public_github_get':{'type':'boolean','description':'Explicit true is mandatory for network-backed claim verification; offline default false'},
         'skill_id':{'type':'string'},'skill_file':{'type':'string'},
         'expected_skill_sha256':{'type':'string'}},
         'required':['packet','project_repo','as_of'],'additionalProperties':False}},
    {'name':'toolkit_info','description':'Inspect installed AI Development Toolkit version and capabilities (read-only).',
     'inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
    {'name':'toolkit_catalog','description':'List available real Toolkit skills, roles or profiles (read-only).',
     'inputSchema':{'type':'object','properties':{'kind':{'type':'string','enum':['skills','roles','profiles']},'query':{'type':'string'}},'required':['kind'],'additionalProperties':False}},
    {'name':'toolkit_route_task','description':'Select primary and secondary Toolkit profiles for natural-language software engineering and QA tasks. Returns priority skills to read first; selection is heuristic, not model inference.',
     'inputSchema':{'type':'object','properties':{'task':TASK_SCHEMA,'explain':EXPLAIN_SCHEMA,
         'profile':{'type':'string','description':'Optional explicit manifest profile'},
         'external_controller':{'type':'string','maxLength':128,'description':'User-selected original third-party controller; skip Toolkit routing.'}},'required':['task'],'additionalProperties':False}},
    {'name':'toolkit_assess_skill_coverage',
     'description':'Read-only local lexical skill coverage advisory: exact local / ambiguous / missing. Never searches external sources or installs skills.',
     'inputSchema':{'type':'object','properties':{'query':QUERY_SCHEMA},
                    'required':['query'],'additionalProperties':False}},
    {'name':'toolkit_discover_external_skill_candidates',
     'description':'Explicit opt-in, pinned, public GitHub Skill path metadata search. No source contents, external execution, installation or trust approval. Requires exact source commit SHAs; defaults to NO_NETWORK.',
     'inputSchema':{'type':'object','properties':{
         'query':{'type':'string','minLength':1,'maxLength':500},
         'consent':{'type':'boolean','description':'Must explicitly be true to allow public GitHub metadata network lookup'},
         'allowed_repos':{'type':'array','maxItems':3,'items':{'type':'string'},
                          'description':'Explicit allowlist of https://github.com/owner/repo@<full 40-char SHA>'}},
         'required':['query'],'additionalProperties':False}},
    {'name':'toolkit_model_review_checkpoint',
     'description':'After discovering real risk in client-inspected code or diff, reassess optional second-opinion value without loading skills. Explicit opt-in required; no model discovery or execution.',
     'inputSchema':{'type':'object','properties':{
         'task':{'type':'string','minLength':1,'maxLength':6000},
         'observed_findings':{'type':'array','maxItems':8,'items':{'type':'string','minLength':1,'maxLength':320}},
         'stage':{'type':'string','enum':['NEW_RISK','PRE_CHANGE','PRE_PR']},
         'proactive_model_advice':{'type':'boolean',
                                  'description':'Must be true from an opted-in user/client.'}},
         'required':['task','observed_findings','stage','proactive_model_advice'],
         'additionalProperties':False}},
    {'name':'toolkit_prepare_task','description':'For a Codex task, compare client-reported existing skill/role names with relevant Toolkit guidance and return only needed skill and role contents. No project scans, copies, installation or agent spawning (read-only).',
     'inputSchema':{'type':'object','properties':{
         'task':TASK_SCHEMA,'explain':EXPLAIN_SCHEMA,'existing_skills':{'type':'array','items':{'type':'string'},'maxItems':256},
         'existing_roles':{'type':'array','items':{'type':'string'},'maxItems':256},
         'profile':{'type':'string'},'external_controller':{'type':'string','maxLength':128,
             'description':'Active original third-party controller; no Toolkit skills/roles or setup.'},
         'max_skills':{'type':'integer','minimum':1,'maximum':8,
             'description':'Default 3 priority skills, up to 8 on explicit request; remaining skills remain selectable'},
         'proactive_model_advice':{'type':'boolean',
             'description':'Explicit user opt-in: return bounded task-risk advisory metadata only; no models or calls.'}},
         'required':['task'],'additionalProperties':False}},
    {'name':'toolkit_prepare_stage','description':'Reassess one task stage and return a bounded batch of client-selected or heuristic-primary skill guidance. Client retains state; guidance only, with no installation.',
     'inputSchema':{'type':'object','properties':{
         'task':TASK_SCHEMA,'explain':EXPLAIN_SCHEMA,
         'stage':{'type':'string','minLength':1,'maxLength':STAGE_LIMIT,'pattern':r'\S'},
         'requested_skills':{'type':'array','maxItems':8,'items':{'type':'string'}},
         'consulted_skills':{'type':'object','maxProperties':256,'additionalProperties':{'type':'string'},
             'description':'Client-confirmed complete instruction SHA256 by name; send relevant names only.'},
         'excluded_skills':{'type':'array','maxItems':256,'items':{'type':'string'}},
         'active_controller':{'type':'string','enum':['','feature-delivery','make-feature','adaptive-delivery']},
         'external_controller':{'type':'string','maxLength':128,'description':'Active original third-party controller; do not load Toolkit guidance.'},
         'visual_approved':{'type':'boolean','description':'Client-provided boolean; this tool does not validate it.'},
         'max_skills':{'type':'integer','minimum':1,'maximum':8},
         'max_chars':{'type':'integer','minimum':1,'maximum':32000},
         'candidate_offset':{'type':'integer','minimum':0,
             'description':'Offset in the deterministic candidate metadata list; request another page only if needed.'}},
         'required':['task','stage'],'additionalProperties':False}},
    {'name':'toolkit_get_reference','description':'Read referenced Markdown/text/JSON/YAML files within one declared Toolkit skill (read-only).',
     'inputSchema':{'type':'object','properties':{'skill':{'type':'string'},'path':{'type':'string'},
                 'offset':{'type':'integer','minimum':0},'limit':{'type':'integer','minimum':1,'maximum':32000}},
                 'required':['skill','path'],'additionalProperties':False}},
    {'name':'toolkit_get_guide','description':'Read real Toolkit agent entrypoint/instructions AGENTS.md or AGENT_START.* from local source.',
     'inputSchema':{'type':'object','properties':{'name':{'type':'string','enum':['AGENT_START.ru.md','AGENT_START.md','AGENTS.md']},
              'offset':{'type':'integer','minimum':0},'limit':{'type':'integer','minimum':1,'maximum':32000}},'additionalProperties':False}},
    {'name':'toolkit_get_skill','description':'Read the real skill instructions from your local Toolkit checkout (not mere names).',
     'inputSchema':{'type':'object','properties':{'name':{'type':'string'},'offset':{'type':'integer','minimum':0},'limit':{'type':'integer','minimum':1,'maximum':32000}},'required':['name'],'additionalProperties':False}},
    {'name':'toolkit_get_role','description':'Read a real agent role file from your local Toolkit checkout.',
     'inputSchema':{'type':'object','properties':{'name':{'type':'string'},'offset':{'type':'integer','minimum':0},'limit':{'type':'integer','minimum':1,'maximum':32000}},'required':['name'],'additionalProperties':False}},
]

# Static native source schemas: tools/list never imports or executes project code.
def _native_project_tool_defs():
    string = lambda description: {"type": "string", "description": description}
    definitions = [
        {"name": "toolkit_prepare_handoff",
         "description": "Generate an unreviewed project-bound handoff packet in memory only. Does not save, approve, transfer or execute it.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Exact absolute local Git repository root"),
             "issue_url": string("Public Issue URL of the same GitHub repository"),
             "from_client": string("Sender client slug, e.g. codex"),
             "to_client": string("Recipient client slug, e.g. hermes"),
             "references": {"type": "array",
                            "items": string("Same-repo public Issue/PR URL"),
                            "maxItems": 8},
             "next_action": {"type": "string", "enum": [
                 "REVIEW_ISSUE", "REVIEW_PR", "RUN_TESTS", "CHECK_CI", "WAIT_FOR_OWNER", "NONE"]}},
             "required": ["project", "issue_url", "from_client", "to_client", "references",
                          "next_action"], "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
        {"name": "toolkit_search_handoffs",
         "description": "Search manually created project handoffs by exact GitHub Issue and recipient in an explicit external directory. No memory sync, no client authorization.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Absolute local Git repository root"),
             "directory": string("Explicit absolute directory of manual handoff packets outside the project"),
             "issue_url": string("Exact same-repository public GitHub Issue URL"),
             "to_client": string("Expected handoff recipient slug")},
             "required": ["project", "directory", "issue_url", "to_client"],
             "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
        {"name": "toolkit_verify_handoff",
         "description": "Verify one manual handoff packet against recipient and local Git metadata. Never execute instructions or grant trust.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Absolute local Git repository root"),
             "file": string("Explicit absolute handoff JSON file outside the project"),
             "to_client": string("Expected handoff recipient slug")},
             "required": ["project", "file", "to_client"],
             "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
        {"name": "toolkit_verify_portable_handoff",
         "description": "Compare an explicitly provided v2 handoff across machines using same GitHub origin and tracked Git state. Always requires human review; never authenticates sender or executes.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Exact absolute local Git repository root"),
             "file": string("Explicit absolute external v2 handoff JSON file"),
             "to_client": string("Expected recipient slug")},
             "required": ["project", "file", "to_client"], "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
        {"name": "toolkit_prepare_reviewed_memory",
         "description": "Preview an untrusted project-reviewed reference in memory; no confirmation, disk write or claimed human authentication.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Exact absolute local Git repository root"),
             "issue_url": string("Public Issue URL in this GitHub repository"),
             "review_url": string("Exact same-repo GitHub comment or PR-review permalink"),
             "kind": {"type": "string", "enum": ["DECISION", "PRACTICE", "LIMITATION"]},
             "summary": {"type": "string", "minLength": 8, "maxLength": 240},
             "references": {"type": "array", "items": string("Public same-repo Issue/PR"),
                            "maxItems": 8}},
             "required": ["project", "issue_url", "review_url", "kind", "summary", "references"],
             "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
        {"name": "toolkit_read_reviewed_memory",
         "description": "Read one explicit untrusted project memory reference outside the checkout. Requires external review; no execution.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Exact absolute local Git repository root"),
             "file": string("Explicit absolute external memory JSON file")},
             "required": ["project", "file"], "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
        {"name": "toolkit_search_reviewed_memory",
         "description": "Exact-Issue search within an explicit project memory directory; never silently loads session history or claims human identity.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Exact absolute local Git repository root"),
             "directory": string("Existing explicit absolute external memory directory"),
             "issue_url": string("Exact public GitHub Issue URL in this repository")},
             "required": ["project", "directory", "issue_url"], "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
        {"name": "toolkit_verify_owner_reviewed_memory",
         "description": "Explicit opt-in, read-only public GitHub account-owner review of one memory reference; never grants action permission.",
         "inputSchema": {"type": "object", "properties": {
             "project": string("Exact absolute local Git repository root"),
             "file": string("Existing external project-memory JSON file"),
             "attestation_url": {"type": "string", "minLength": 1, "maxLength": 256,
                                 "description": "Public owner comment on the exact same GitHub Issue"},
             "allow_public_github_fetch": {"type": "boolean"}},
             "required": ["project", "file", "attestation_url", "allow_public_github_fetch"],
             "additionalProperties": False},
         "annotations": {"readOnlyHint": True}},
    ]
    for entry in definitions:
        entry["annotations"] = {
            "readOnlyHint": True, "destructiveHint": False,
            "openWorldHint": entry["name"] == "toolkit_verify_owner_reviewed_memory",
            "idempotentHint": True,
        }
    return definitions


PROJECT_NATIVE_TOOLS = _native_project_tool_defs()
PROJECT_NATIVE_NAMES = frozenset(item["name"] for item in PROJECT_NATIVE_TOOLS)


def _native_project_module(tk: Toolkit):
    """Delegate explicit read-only tools to a clean, tracked native Toolkit source."""
    current_revision, current_status = tk._source_revision()
    if (tk.working_tree_status != "CLEAN_TRACKED" or
            current_status != "CLEAN_TRACKED" or
            current_revision != tk.source_revision or
            not re.fullmatch(r"[0-9a-f]{40}", current_revision)):
        raise ToolkitError("NATIVE_PROJECT_REQUIRES_CLEAN_GIT_CHECKOUT")
    try:
        path = tk._safe_file("scripts/toolkit_mcp.py")
        tracked = subprocess.run(
            ["git", "-C", str(tk.source), "ls-files", "--error-unmatch",
             "--", "scripts/toolkit_mcp.py"],
            capture_output=True, timeout=4, check=False,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
        if tracked.returncode != 0:
            raise ToolkitError("NATIVE_PROJECT_SOURCE_NOT_TRACKED")
        cache = getattr(tk, "_native_project_module_cache", None)
        if cache is not None:
            return cache
        spec = importlib.util.spec_from_file_location("_adt_personal_native_project", path)
        if spec is None or spec.loader is None:
            raise ToolkitError("NATIVE_PROJECT_SOURCE_UNAVAILABLE")
        module = importlib.util.module_from_spec(spec)
        original_bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(path.parent))
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path.pop(0)
            sys.dont_write_bytecode = original_bytecode
        actual = {tool["name"]: tool for tool in module._tool_defs()}
        for expected in PROJECT_NATIVE_TOOLS:
            current = actual.get(expected["name"])
            if (not isinstance(current, dict)
                    or current.get("inputSchema") != expected["inputSchema"]
                    or current.get("annotations", {}).get("readOnlyHint") is not True):
                raise ToolkitError("NATIVE_PROJECT_SCHEMA_MISMATCH")
        tk._native_project_module_cache = module
        return module
    except ToolkitError:
        raise
    except (OSError, ImportError, AttributeError, ValueError, TypeError,
            subprocess.TimeoutExpired) as exc:
        raise ToolkitError("NATIVE_PROJECT_SOURCE_UNAVAILABLE") from exc


def _native_project_call(tk: Toolkit, name: str, args: dict) -> dict:
    if name not in PROJECT_NATIVE_NAMES:
        raise ToolkitError("NATIVE_PROJECT_TOOL_NOT_ALLOWLISTED")
    native = _native_project_module(tk)
    # Native helpers import sibling modules lazily; resolve them only during
    # this explicit, bounded call and restore Python process state afterwards.
    original_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(tk.source / "scripts"))
    try:
        try:
            result = native.invoke(name, args)
        except (OSError, KeyError, TypeError, ValueError, ImportError,
                subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise ToolkitError("NATIVE_PROJECT_READONLY_REQUEST_REFUSED") from exc
    finally:
        sys.path.pop(0)
        sys.dont_write_bytecode = original_bytecode
    if not isinstance(result, dict):
        raise ToolkitError("NATIVE_PROJECT_INVALID_RESULT")
    return {
        **result, "personal_mcp_bridge": "PROJECT_READ_ONLY_OPT_IN",
        "owner_approval": "NOT_GRANTED", "action_authorized": False,
        "execution_authorized": False,
    }


for t in TOOLS:
    t['annotations'] = {'readOnlyHint': True, 'destructiveHint': False, 'openWorldHint': t['name'] in ('toolkit_discover_external_skill_candidates', 'toolkit_native_learning_review'), 'idempotentHint': True}

def dispatch(tk: Toolkit, name: str, args: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(args, dict):
        raise ToolkitError('Arguments must be an object')
    if name in PROJECT_NATIVE_NAMES:
        return _native_project_call(tk, name, args)
    if name in ('toolkit_codex_prepare_delegation', 'toolkit_codex_review_delegation'):
        try:
            return _host_orchestration_tool(tk, name, args)
        except (ValueError, TypeError, KeyError) as exc:
            raise ToolkitError(str(exc)[:160]) from exc
    if name == 'toolkit_native_learning_review':
        return tk.native_learning_review(args)
    if name == 'toolkit_info':
        return tk.info()
    if name == 'toolkit_catalog':
        return tk.catalog(args.get('kind', ''), args.get('query', ''))
    if name == 'toolkit_route_task':
        return tk.route(args.get('task', ''), args.get('profile', ''),
                        args.get('external_controller', ''), explain=args.get('explain', False))
    if name == 'toolkit_assess_skill_coverage':
        return tk.assess_skill_coverage(args.get('query', ''))
    if name == 'toolkit_discover_external_skill_candidates':
        return tk.discover_external_skill_candidates(
            args.get('query', ''), args.get('consent', False), args.get('allowed_repos'))
    if name == 'toolkit_model_review_checkpoint':
        return tk.model_review_checkpoint(args.get('task'), args.get('observed_findings'),
                                          args.get('stage'),
                                          args.get('proactive_model_advice', False))
    if name == 'toolkit_prepare_task':
        return tk.prepare_task(args.get('task',''), args.get('existing_skills'),
                               args.get('existing_roles'), args.get('profile',''), args.get('max_skills',3),
                               args.get('proactive_model_advice', False),
                               args.get('external_controller', ''), explain=args.get('explain', False))
    if name == 'toolkit_prepare_stage':
        allowed = next(tool['inputSchema']['properties'] for tool in TOOLS
                       if tool['name'] == 'toolkit_prepare_stage')
        if set(args) - set(allowed):
            raise ToolkitError('Unexpected toolkit_prepare_stage argument')
        return tk.prepare_stage(args.get('task', ''), args.get('stage', ''),
                                args.get('requested_skills'), args.get('consulted_skills'),
                                args.get('excluded_skills'), args.get('active_controller', ''),
                                args.get('visual_approved', False), args.get('max_skills', 3),
                                args.get('max_chars', 16000), args.get('candidate_offset', 0),
                                args.get('external_controller', ''), explain=args.get('explain', False))
    if name == 'toolkit_get_reference':
        return tk.reference(args.get('skill',''),args.get('path',''),args.get('offset',0),args.get('limit',16000))
    if name == 'toolkit_get_guide':
        return tk.guide(args.get('name','AGENT_START.ru.md'),args.get('offset',0),args.get('limit',16000))
    if name in ('toolkit_get_skill','toolkit_get_role'):
        return tk.read('skill' if name == 'toolkit_get_skill' else 'role',
                       args.get('name', ''), args.get('offset', 0), args.get('limit', 16000))
    raise KeyError(name)

def process(tk: Toolkit, request: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(request, dict) or request.get('jsonrpc') != '2.0':
        return {'jsonrpc':'2.0','id':request.get('id') if isinstance(request, dict) else None,
                'error':{'code':-32600,'message':'Invalid JSON-RPC request'}}
    if 'id' not in request:
        return None # Notifications require no reply.
    rid = request['id']
    method = request.get('method')
    try:
        if method == 'initialize':
            # Return the client's compatible version where appropriate.
            ver = request.get('params', {}).get('protocolVersion', PROTOCOL)
            if ver not in ('2024-11-05', '2025-03-26','2025-06-18','2025-11-25','2026-07-28'):
                ver = PROTOCOL
            result = {'protocolVersion':ver, 'capabilities':{'tools':{'listChanged':False}},
                      'serverInfo':{'name':NAME,'version':VERSION}}
        elif method == 'ping':
            result = {}
        elif method == 'tools/list':
            result = {'tools':TOOLS + PROJECT_NATIVE_TOOLS}
        elif method == 'tools/call':
            p = request.get('params', {})
            try:
                content = dispatch(tk, p.get('name',''), p.get('arguments', {}))
                result = {'content':[{'type':'text','text':json.dumps(content, ensure_ascii=False)}],
                          'structuredContent':content}
            except ToolkitError as exc:
                result = {'content':[{'type':'text','text':str(exc)}], 'isError':True}
            except KeyError as exc:
                raise ValueError('Unknown tool: '+str(exc)) from exc
        else:
            return {'jsonrpc':'2.0','id':rid,'error':{'code':-32601,'message':'Method not found'}}
        return {'jsonrpc':'2.0','id':rid,'result':result}
    except UnicodeError:
        raise  # Corrupt Toolkit content is a server-side error, not invalid tool input.
    except (TypeError, AttributeError, ValueError) as exc:
        return {'jsonrpc':'2.0','id':rid,'error':{'code':-32602,'message':str(exc)}}

def _reject_excessive_json_nesting(value: object) -> None:
    """Bound nested JSON-RPC structures independently of parser recursion limit."""
    stack = [(value, 0)]
    while stack:
        node, depth = stack.pop()
        if depth > 128:
            raise ValueError("JSON_NESTING_TOO_DEEP")
        if isinstance(node, dict):
            stack.extend((part, depth + 1) for part in node.values())
        elif isinstance(node, list):
            stack.extend((part, depth + 1) for part in node)


def _reject_duplicate_json_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Fail closed before dispatch on duplicate nested JSON-RPC object keys."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def serve(tk: Toolkit) -> None:
    """MCP JSON-RPC over UTF-8 stdio, with matching request IDs on errors.

    The client waits for the ID it sent. Returning a parse-error response with
    id=null after a valid tools/call can leave it waiting until its timeout.
    """
    for line in sys.stdin.buffer:
        try:
            request = json.loads(line, object_pairs_hook=_reject_duplicate_json_keys)
            _reject_excessive_json_nesting(request)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError,
        RecursionError, OverflowError) as exc:
            response = {'jsonrpc': '2.0', 'id': None,
                        'error': {'code': -32700, 'message': 'Parse error'}}
            print(f'{NAME}: invalid JSON request: {type(exc).__name__}', file=sys.stderr)
        else:
            try:
                response = process(tk, request)
            except Exception as exc:
                # Preserve the original ID, don't dump source contents to stdout.
                response = {'jsonrpc': '2.0',
                            'id': request.get('id') if isinstance(request, dict) else None,
                            'error': {'code': -32603, 'message': 'Internal MCP tool error'}}
                print(f'{NAME}: internal tool error: {type(exc).__name__}', file=sys.stderr)
        if response is not None:
            # MCP stdio requires UTF-8 on every platform. In Windows pipe mode
            # sys.stdout may use the active ANSI code page (e.g. cp1251), so
            # writing Unicode through TextIOWrapper can corrupt JSON-RPC.
            payload = (json.dumps(response, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')
            sys.stdout.buffer.write(payload)
            sys.stdout.buffer.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description='AI Development Toolkit personal MCP (read-only)')
    parser.add_argument('--source', type=Path, required=True, help='Absolute path to a local Toolkit checkout')
    parser.add_argument('--check', action='store_true', help='Validate source and print capability JSON')
    args = parser.parse_args()
    try:
        toolkit = Toolkit(args.source)
    except (ToolkitError, OSError) as exc:
        print(f'{NAME}: {exc}', file=sys.stderr)
        return 2
    if args.check:
        print(json.dumps(toolkit.info(), ensure_ascii=False, indent=2))
        return 0
    serve(toolkit)
    return 0

if __name__ == '__main__':
    sys.exit(main())
