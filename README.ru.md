<div align="center">

[![AI Development Toolkit · Навыки, роли и проверка результата](docs/visuals/hero-evidence.svg)](docs/ru/BEGINNER_START.md)

**AI Development Toolkit** помогает дать агенту конкретную задачу, выбрать нужные инструкции и проверить изменения в коде.

[English](README.md) · **Русский** · [Сайт](https://adt.mikemoore.top/) · [Каталог](docs/ru/SKILLS_CATALOG.md) · [Установка](#быстрый-старт) · [Релизы](https://github.com/MikeMoore1337/ai-development-toolkit/releases/latest)

[![CI](https://github.com/MikeMoore1337/ai-development-toolkit/actions/workflows/validate.yml/badge.svg)](https://github.com/MikeMoore1337/ai-development-toolkit/actions/workflows/validate.yml)

</div>

## Начните с задачи

Выберите один из трёх способов. Для первых двух установка не нужна.

| Где вы работаете | С чего начать |
| --- | --- |
| [В обычном чате](docs/ru/BEGINNER_START.md) | Опишите цель и приложите обезличенный пример. |
| [В открытом проекте](docs/ru/EXISTING_PROJECT.md) | Убедитесь, что агент видит файлы. Скопируйте запрос ниже и замените первую строку. |
| [Локально с набором навыков](#быстрый-старт) | Выберите профиль и проверьте список файлов до установки. |

### Первый запрос в открытом проекте

```text
Исправь падающий тест API в этом проекте.
Используй MikeMoore1337/ai-development-toolkit на GitHub только как справочник.
Не устанавливай инструменты и не подключай платные сервисы.
Сначала воспроизведи сбой. Объясни причину, внеси минимальную правку
и запусти связанные тесты. Покажи изменённые файлы и результаты проверок.
Отдельно перечисли, что проверить не удалось.
```

Ссылка на Toolkit не даёт агенту доступ к проекту. Оставляйте код и отчёты в рабочем репозитории. Перед подключением инструментов проверьте [права и стоимость](docs/ru/CLIENT_ROUTE_SECURITY_MATRIX.md).

[Интеграции и эксперименты](#интеграции-и-эксперименты) · [Выбор профиля](#какой-профиль-выбрать) · [Документация](#документация-и-участие)

## Как это работает на практике

Примеры показывают, какие результаты запросить у агента. Фактические проверки нужно выполнить в своём проекте.

| Исходный запрос | Маршрут | Условие готовности |
| :--- | :--- | :--- |
| «Создай необычный сайт фитнес-клуба» | [UX/UI Design Orchestra](docs/ru/UX_UI_DESIGN.md): концепции, критика, настоящие эскизы | Владелец согласует визуальный вариант **до** изменения интерфейса |
| «Найди причину падения API-теста» | [QA Engineering Pack](docs/ru/CURATED_SKILL_PACKS.md): воспроизведение, диагностика, правка | Результаты тестов и список изменённых файлов |
| «Помоги подготовить выпуск» | [Контроль качества релиза](docs/ru/RELEASE_PROCESS.md): риски, прослеживаемость и доказательства | Решение о публикации принимает человек |

## Что входит?

**Навык** описывает, как выполнить задачу. **Роль** задаёт область ответственности агента. **Профиль** объединяет навыки для установки. В [каталоге](docs/ru/SKILLS_CATALOG.md) можно подобрать набор, а в [таблице совместимости](docs/ru/CLIENT_COMPATIBILITY.md) проверить, что испытано в конкретном клиенте.

[Тематические наборы навыков](docs/ru/CURATED_SKILL_PACKS.md) · [Оценка навыков](docs/ru/SKILL_EVALS.md) · [Make Feature](docs/ru/MAKE_FEATURE_INTEGRATION.md) · [Clear Voice](docs/ru/CLEAR_VOICE_INTEGRATION.md)

<details>
<summary>Состав каталога (количества проверяются в CI)</summary>

[![Skills](https://img.shields.io/badge/skills-98-0E7A6B?style=flat-square)](docs/SKILLS_CATALOG.md)
[![Roles](https://img.shields.io/badge/roles-16-5162A9?style=flat-square)](docs/SKILLS_CATALOG.md)
[![Profiles](https://img.shields.io/badge/profiles-62-0E7A6B?style=flat-square)](docs/SKILLS_CATALOG.md)

| Раздел | Количество |
| :--- | ---: |
| **Core skills** | 25 |
| **Frontend / Backend / Fullstack** | 14 |
| **QA Engineering Pack** | 27 |

</details>

## Интеграции и эксперименты

Подключайте инструменты в пределах своих полномочий. До оплаты, передачи файлов или изменения настроек клиента сверьтесь с [таблицей прав и расходов](docs/ru/CLIENT_ROUTE_SECURITY_MATRIX.md).

- **Клиенты** - [плагин ChatGPT](integrations/chatgpt-plugin/README.ru.md) · [MCP для Codex](integrations/personal-mcp/README.ru.md) · [плагин Cursor](integrations/cursor-plugin/README.ru.md) · [DeepSeek Chat](integrations/deepseek-chat/README.ru.md) · [DeepSeek Harness](integrations/deepseek-harness/README.ru.md).
- **Настройка** - [Windows, Linux и macOS](docs/ru/INTEGRATIONS.md) · [Инструкции для ИИ-агента](AGENT_START.ru.md).
- **Локальный анализ кода** - [Graphify](docs/ru/GRAPHIFY.md) подключается по желанию и работает без внешних API.
- **[Эксперименты](docs/ru/CLIENT_CAPABILITIES.md#поддержка-экспериментальных-функций)** - [ручная очередь Issue Orchestrator](docs/ISSUE_ORCHESTRATOR.md) обрабатывает по одной задаче в активной сессии. Для [оценки навыков](docs/ru/SKILL_EVALS.md) и [испытаний с агентами](docs/ru/REAL_AGENT_PILOT.md) нужно отдельное решение о запуске.

## Локальный MCP для ИИ-агентов

**Быстрый старт:** [Установка Personal MCP одной командой (Windows/Linux/macOS) и локальный каталог плагина ChatGPT/Codex](docs/ru/ONE_COMMAND_SETUP.md). Используются прежние установщики; публикация в общем каталоге ChatGPT требует отдельной проверки.

[Установить Toolkit MCP на Windows, Linux или macOS](docs/ru/MCP_INSTALL.md) - подключение к Codex / Claude Code, поиск навыков без записи и настройка только после подтверждения. Плагин ChatGPT устанавливается отдельно.

## Установка по операционным системам

Сначала **[выберите ИИ-клиент и интерфейс](docs/ru/INSTALLATION.md)**: Codex Desktop/CLI/IDE/Cloud, Claude Code Desktop/CLI, чаты ChatGPT/Claude и другие документированно совместимые coding-клиенты. Затем используйте команды для своей ОС ниже.

[Windows](docs/ru/INSTALL_WINDOWS.md) · [Linux](docs/ru/INSTALL_LINUX.md) · [macOS (Apple Silicon / Intel)](docs/ru/INSTALL_MACOS.md) · [Безопасные обновления](docs/ru/UPDATING.md)

Менеджер навыков общий, различаются вызов Python и команды оболочки. macOS проверяется на виртуальных runner CI, не на личном Mac и не с настоящим ИИ-клиентом.

## Быстрый старт

Для установки нужны Git, Python 3.12+ и папка проекта. Выберите клиент по [руководству](docs/ru/INSTALLATION.md) и замените `/path/to/your-project` на путь к проекту. Сначала выполните только предпросмотр. Для записи файлов требуется ваше согласие.

Для новой установки рекомендуется **Skill Manager v2**: предпросмотр, учёт установленных им файлов, безопасное обновление и восстановление.

```bash
# 1. Клонировать существующий репозиторий
git clone https://github.com/MikeMoore1337/ai-development-toolkit.git
cd ai-development-toolkit

# 2. Посмотреть профили без установки
python scripts/skill_manager.py catalog

# 3. Предпросмотр без записи файлов
python scripts/skill_manager.py install --target /path/to/your-project --profile general
```

Проверьте путь и список изменений. Если согласны, выполните команды ниже.

```bash
# 4. Установить после проверки изменений
python scripts/skill_manager.py install --target /path/to/your-project --profile general --apply

# 5. Проверить состояние
python scripts/skill_manager.py status --target /path/to/your-project
```

Для Codex используется `.agents/skills/`, для Claude Code - `.claude/skills/` (добавьте `--layout claude` к командам установки и проверки). Чужие навыки и `AGENTS.md` / `CLAUDE.md` не перезаписываются. Установка файлов не подтверждает их обнаружение или использование моделью. Подробнее об [установке, обновлении и откате](docs/ru/INSTALLATION.md), а также о простом одноразовом `install.py`.

Откройте проект в клиенте и отправьте [первый запрос](#первый-запрос-в-открытом-проекте). Уточните, какие файлы агент смог прочитать и какие тесты выполнил.

## Какой профиль выбрать

Эти профили пригодятся при локальной установке. В открытом проекте можно сразу описать задачу.

| Задача | Профиль | Подробнее |
| :--- | :--- | :--- |
| Реализовать существующую функцию | `codex-feature` | [Маршрут разработки](docs/ru/END_TO_END_WORKFLOW.md) |
| Фронтенд, сервер или интеграция | `frontend` / `backend` / `fullstack` | [Инженерные навыки](docs/ru/UNIVERSAL_ENGINEERING.md) |
| Спроектировать или улучшить интерфейс | `ui-orchestra` | [UX/UI Design](docs/ru/UX_UI_DESIGN.md) |
| Тесты, нестабильный CI, релиз | `qa-python` / `qa-ci` / `qa-release` | [QA-навыки](docs/ru/CURATED_SKILL_PACKS.md) |
| Безопасность, доступность и инциденты | Профиль под задачу | [Полный каталог](docs/ru/SKILLS_CATALOG.md) |

См. [все навыки и профили](docs/ru/SKILLS_CATALOG.md) и [миграцию между клиентами](docs/ru/CLIENT_MIGRATION.md). Профиль не выдаёт разрешений и не доказывает, что клиент активировал навыки.

## Проверка перед использованием

```bash
python -m pip install -r requirements-dev.txt
python scripts/validate_pack.py
python scripts/check_public_package.py
python -m unittest discover -s tests -v
```

В обязательном CI на Ubuntu/Python 3.12 также работает официальный
[валидатор Agent Skills](docs/AGENT_SKILLS_SPEC.md): все навыки из актуального MANIFEST.json
из реестра, включая QA и Make Feature. Локальный запуск в изолированном
виртуальном окружении:

```bash
python -m pip install "git+https://github.com/agentskills/agentskills.git@69ef37e9424c0a7ea9dd2293b559e43ec8176379#subdirectory=skills-ref"
python scripts/validate_with_skills_ref.py --scope all
```

Установка производится из закреплённого коммита официального GitHub-репозитория,
а не из одноимённого стороннего пакета PyPI. Структурная валидация не доказывает
безопасность исполнения или эффективность навыков на реальных моделях.
Правила целевого репозитория и разрешения на выпуск остаются обязательными.

## История релизов

**Последний опубликованный релиз:** [v5.5.10](https://github.com/MikeMoore1337/ai-development-toolkit/releases/tag/v5.5.10) (08.11.2026), точный SHA `1960ff03bc9bd9552621646f3965e280d33fbf34`. [Состав и ограничения](docs/ru/releases/v5.5.10.md), [история изменений](CHANGELOG.md), [регламент](docs/ru/RELEASE_PROCESS.md). Публикация исходников не обновляет установленные клиенты. Клиентская E2E-проверка и доверенное внешнее свидетельствование НЕ ПОДТВЕРЖДЕНЫ.

## Документация и участие

[Четыре проверяемых офлайн-примера](docs/ru/VERIFIED_EXAMPLES.md) · [Все русские материалы](docs/ru/README.md) · [Первый запуск](docs/ru/GETTING_STARTED.md) · [Словарь терминов](docs/ru/GLOSSARY.md) · [Установка](docs/ru/INSTALLATION.md) · [Каталог](docs/ru/SKILLS_CATALOG.md) · [Проверка первого запуска](docs/ru/ACCEPTANCE.md) · [Маршрут новичка](docs/ru/BEGINNER_WORKFLOW.md) · [Совместимость клиентов](docs/ru/CLIENT_COMPATIBILITY.md)

[Make Feature](docs/ru/MAKE_FEATURE_INTEGRATION.md) · [Clear Voice](docs/ru/CLEAR_VOICE_INTEGRATION.md) · [Актуальность переводов](docs/ru/LANGUAGE_POLICY.md) · [Качество навыков](docs/ru/SKILL_QUALITY_V2.md) · [Универсальная разработка](docs/ru/UNIVERSAL_ENGINEERING.md) · [Agent Skills](docs/ru/AGENT_SKILLS_SPEC.md) · [Порядок релиза](docs/ru/RELEASE_PROCESS.md)

[Методика оценки (EN)](docs/QUALITY_RUBRIC.md) · [Политика публикации](docs/ru/PUBLICATION_POLICY.md) · [План развития](docs/ru/ROADMAP.md) · [Roadmap (EN)](docs/ROADMAP.md) · [Участие в проекте](CONTRIBUTING.ru.md)

Ядро распространяется по MIT. Отдельные компоненты, включая Make Feature, имеют собственные сведения об авторах и лицензиях. См. [политику публикации](docs/PUBLICATION_POLICY.md). Проект не является официальным дистрибутивом Codex, Claude Code или Agent Skills.

**Права на распространение:** см. [аудит происхождения (EN)](docs/PROVENANCE_AUDIT.md) и [реестр](provenance/skills.json). Владелец сообщил о разрешении ID1337 для текущих файлов Make Feature, QA Pack и графики. Их SHA256 закреплены в реестре, но независимая юридическая проверка **не заявляется**. Для нового релиза требуется отдельное согласование владельцем конкретного архива. Успешный CI не подтверждает права на публикацию.
