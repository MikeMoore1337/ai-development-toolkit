# Локальный Toolkit MCP для Codex и Claude Code

[English](../MCP_INSTALL.md) · [Установка](INSTALLATION.md) · [Обновление](UPDATING.md) · [Выбор интеграции](INTEGRATIONS.md)

## Возможности и ограничения

Project MCP работает через stdio на Python 3.12+ (`scripts/toolkit_mcp.py`). Для него не нужны платные API или запросы к моделям. Актуальный список инструментов выдаёт запрос MCP `tools/list`. Вот несколько примеров из этого списка.

- `toolkit_catalog`, `toolkit_search_skills` и `toolkit_read_skill` помогают найти и прочитать навык.
- `toolkit_list_roles` и `toolkit_read_role` открывают инструкции для ролей. Чтение роли не запускает агента.
- `toolkit_preview_install` показывает план установки навыков, а `toolkit_status` проверяет их состояние.

**Через MCP доступно только чтение.** Агент не может незаметно установить навык или изменить пользовательский проект. Когда требуется установка, агент предлагает предварительный план, а человек отдельно запускает Skill Manager с `--apply`. Установщик ниже меняет лишь конфигурацию MCP выбранного проекта **после явного --apply**. ИИ-клиенты автоматически не устанавливаются.

## Перед первым запуском

1. Установите Codex или Claude Code отдельно. Сначала выберите [Desktop, CLI, IDE или облако](INSTALLATION.md). MCP не является ИИ-клиентом.
2. Откройте терминал **в корне клонированного Toolkit**. Требуется Python 3.12+. `py -3.12` и `python3.12` ниже - примеры: при установленной Python 3.13/3.14 замените **все** вызовы соответствующей командой (`py -3.14` или `python3.14`).
3. Замените пример пути к проекту на **существующий каталог**. Установщик не создаёт проект.
4. Выберите клиент через `--client codex` или `--client claude`, просмотрите план **без `--apply`** и только затем разрешайте запись.

## Один проектный установщик для Desktop и CLI

- **Codex Desktop:** выберите локальный проект, используйте `--client codex` ниже, перезапустите Desktop и проверьте реальные MCP-инструменты. Отдельный Codex CLI этому установщику **не требуется**.
- **Codex CLI:** выполните те же команды с `--client codex`, запустите `codex` из целевого проекта и проверьте `/mcp`.
- **Claude Code Desktop:** выберите локальный проект во **вкладке Code**, используйте `--client claude`, начните новую сессию и подтвердите проектный MCP.
- **Claude Code CLI:** выполните те же команды с `--client claude`, запустите `claude` из целевого проекта и проверьте `/mcp`.

Установщик пишет `.codex/config.toml` или `.mcp.json` в выбранном проекте и не вызывает CLI клиентов. В IDE/WSL/SSH/контейнере интерпретатор и абсолютные пути Toolkit должны существовать на фактическом хосте выполнения. Шаблоны ниже не настраивают облачную среду или обычный чат Claude/ChatGPT.

**Проверка Project MCP:** запросите `toolkit_catalog`, затем чтение `qa-strategy` через `toolkit_read_skill` в выбранном клиенте. `toolkit_info` и `toolkit_prepare_task` относятся к отдельному [Personal MCP](ONE_COMMAND_SETUP.md), а не Project MCP. Не устанавливайте оба подключения под одним именем, не разрешив конфликт.

## Проверка планов в Codex рядом с Personal MCP

Если Personal MCP уже использует имя `ai-development-toolkit`, Codex может загрузить отдельную проектную запись `adt-project`. Сначала проверьте список инструментов в клиенте. Если у существующего подключения уже есть все три инструмента ниже, сохраните его. Установщик проверяет только `.codex/config.toml` выбранного проекта. Остальные уровни конфигурации, доверие и запущенный сервер он не проверяет.

```bash
python scripts/toolkit_mcp.py install --client codex --parallel-preflight --project "/абсолютный/путь/к/проекту"
python scripts/toolkit_mcp.py doctor --client codex --parallel-preflight --project "/абсолютный/путь/к/проекту"
python scripts/toolkit_mcp.py uninstall --client codex --parallel-preflight --project "/абсолютный/путь/к/проекту"
```

Указывайте флаг во всех трёх командах. После предпросмотра повторите нужную команду `install` или `uninstall` с `--apply`. Без флага команды по-прежнему работают с `ai-development-toolkit`. При конфликте с существующей записью операция останавливается. Удаление требует точного совпадения с созданным блоком. Сохраните изменённую вручную запись для проверки.

[Список инструментов Codex](https://learn.chatgpt.com/docs/extend/mcp?surface=app) в `enabled_tools` содержит `toolkit_catalog`, `toolkit_read_skill` и `toolkit_preflight_parallel_plan`. Прямому подключению по stdio по-прежнему доступен весь каталог Project MCP. После загрузки доверенного проекта проверьте оба подключения в клиенте. Через `adt-project` запросите каталог, прочтите `qa-strategy` и [проверьте план](FEATURE_DELIVERY_ORCHESTRA.md). Корректный статический план вернёт `STATIC_PLAN_VALIDATED`, `authorization=NOT_GRANTED` и `model_execution=NOT_RUN`.

## Windows (PowerShell)

В `$toolkit` укажите папку ADT с `scripts\toolkit_mcp.py`, в `$project` - существующую папку проекта. Они совпадают только при настройке ADT для разработки самого Toolkit.

**1. Сначала проверьте Python.** Выполните в PowerShell `py --list-paths` и `py -3 --version`. Выбранная версия должна быть **3.12 или новее**. Команда `py -3.12` работает только при наличии именно Python 3.12; `py -3` выбирает доступный Python 3. Если `py` недоступен, проверьте `python --version` и замените `py -3` в примерах на `python` (если версия 3.12+). Если подходящего Python нет, установите его с [python.org](https://www.python.org/downloads/windows/), заново откройте PowerShell и повторите проверку. Ошибка `No suitable Python runtime found` означает, что **установщик даже не запустился**.

**2. Укажите обе папки и проверьте их.** Замените пути в примере на свои. Команды можно выполнять **из любой папки PowerShell**: для скрипта используется абсолютный путь.

~~~powershell
$toolkit = 'C:\path\to\ai-development-toolkit'
$project = 'C:\path\to\my-project'
$script = Join-Path $toolkit 'scripts\toolkit_mcp.py'
if (-not (Test-Path -LiteralPath $script -PathType Leaf)) { throw 'Не найдена папка Toolkit: проверьте $toolkit' }
if (-not (Test-Path -LiteralPath $project -PathType Container)) { throw 'Не найдена папка проекта: проверьте $project' }
py -3 -c "import sys; print(sys.version); sys.exit(0 if sys.version_info >= (3, 12) else 'Нужен Python 3.12+')"
if ($LASTEXITCODE -ne 0) { throw 'Проверьте Python перед продолжением' }
~~~

**3. Просмотрите план (без изменений файлов).** В **том же окне PowerShell** выполните:

~~~powershell
py -3 $script install --client codex --project $project
~~~

Проверьте поля `client`, `project`, `path` и `action`. Предпросмотр ничего не записывает.

**4. Примените изменения, только если план корректен.**

~~~powershell
py -3 $script install --client codex --project $project --apply
~~~

Команда создаёт или обновляет проектный `.codex/config.toml`, не удаляя посторонние настройки.

**5. Проверьте конфигурацию.**

~~~powershell
py -3 $script doctor --client codex --project $project
~~~

Затем перезапустите **Codex Desktop** с выбранным проектом и попросите вызвать `toolkit_catalog`, а затем `toolkit_read_skill` для `qa-strategy`. Команда `doctor` проверяет конфигурацию, но не обнаружение инструментов самим клиентом. **Codex CLI не требуется.** Если между шагами открыли новое окно PowerShell, заново выполните шаг 2, чтобы восстановить переменные.

Если Toolkit должен быть доступен **сразу во всех проектах Codex**, вместо этого используйте [Personal MCP](ONE_COMMAND_SETUP.md): это другое подключение, с другими командами и именами инструментов.

## Linux (bash)

~~~bash
project="$HOME/projects/existing-project"
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project"
~~~

**Проверьте план.** Сверьте клиент, проект и путь к файлу конфигурации. Затем выполните следующий шаг отдельно.

~~~bash
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project" --apply
python3.12 scripts/toolkit_mcp.py doctor --client codex --project "$project"
~~~

## macOS (Apple Silicon и Intel)

~~~bash
python3.12 --version
project="$HOME/Projects/existing-project"
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project"
~~~

**Проверьте план.** Сверьте клиент, проект и путь к файлу конфигурации. Затем выполните следующий шаг отдельно.

~~~bash
python3.12 scripts/toolkit_mcp.py install --client codex --project "$project" --apply
python3.12 scripts/toolkit_mcp.py doctor --client codex --project "$project"
~~~

Для **Claude Code** используйте `--client claude` вместо `--client codex`. Codex получает проектный `.codex/config.toml`, Claude Code - `.mcp.json`. Существующие чужие настройки сохраняются; конфликты и символические ссылки блокируются. Глобальные настройки не изменяются. После применения переподключите MCP, при необходимости подтвердите доверие к проекту и проверьте список инструментов. Для Codex может помочь `codex mcp list`, но наличие записи **не доказывает активацию**.

## Что показывает doctor

Запускайте `doctor` с теми же Python, исходниками, клиентом и проектом, что и при установке. Код выхода 0 означает, что проверка завершилась. В успешном отчёте `doctor` всегда возвращает `"applied": false`, поскольку проверка ничего не записывает.

| Фрагмент результата | Что делать дальше |
| --- | --- |
| `"action": "INSTALL"` | Записи нет. Это ожидаемо до установки и после удаления. Для подключения проверьте `client`, `project` и `path` в плане установки, затем отдельно примените его с `--apply`. |
| `"action": "ALREADY_INSTALLED"` | Запись совпала. Повторно устанавливать не нужно. Перезапустите клиент и проверьте вызовы. |
| `Existing Toolkit MCP entry differs` | Код выхода 2. Существующая запись отличается и сохранена. Проверьте путь к Python и прежней копии ADT, сохраните конфигурацию. Не перезаписывайте чужую запись. Для переноса используйте прежние Python и ADT, чтобы сначала посмотреть план удаления старой записи. |

## Проверка в самом клиенте

Откройте тот же проект в новой сессии. Если доверяете проекту, подтвердите подключение MCP при запросе. Проверьте список инструментов и попросите клиента выполнить два вызова.

1. Вызовите `toolkit_catalog` с `{}`. В ответе ожидаются `version` и список `skills` с `qa-strategy`.
2. Вызовите `toolkit_read_skill` с `{"skill":"qa-strategy"}`. Проверьте `reference` со значением `SKILL.md`, непустой `text` и статус `SOURCE_READ_NOT_CLIENT_ACTIVATION`.

Проверьте оба вызова и ответы в истории клиента. Успешный тест stdio подтверждает ответ сервера. Если в клиенте вызовов нет, проверьте доверие к проекту, путь к Python и папку Toolkit в среде запуска.

## Удаление и обновление

В Codex удаляются только три строки, созданные установщиком для `[mcp_servers.ai-development-toolkit]`. Соседние комментарии и другие таблицы сохраняются, включая заголовки с отступом. Если вы добавили ключи, изменили форматирование или скопировали блок в многострочную строку, удаление может остановиться без записи. В таком случае проверьте файл проекта и удалите вручную только нужную запись.

Удаление соответствующей записи также начинается с предпросмотра:

~~~bash
python3.12 scripts/toolkit_mcp.py uninstall --client codex --project /absolute/existing-project
~~~

**Проверьте план.** Сверьте клиент, проект и путь к файлу конфигурации. Затем выполните следующий шаг отдельно.

~~~bash
python3.12 scripts/toolkit_mcp.py uninstall --client codex --project /absolute/existing-project --apply
~~~

В Windows используйте тот же интерпретатор, что при установке, например `py -3`, и настоящий путь Windows. Удаление MCP не удаляет установленные навыки.

Конфигурация содержит **абсолютные пути** к уже полученной копии Toolkit. Перед переносом копии удалите совпадающую запись с прежним интерпретатором и исходниками. Затем подключите ADT из новой папки. MCP **не обновляется сам в фоне**. Обновление доверенной копии Toolkit выполняется после просмотра изменений Git ([UPDATING.md](UPDATING.md)); затем MCP переподключается. Управляемые навыки обновляются через отдельный предпросмотр Skill Manager.

Реализован MCP stdio JSON-RPC (протокол 2025-11-25 с обычной инициализацией). HTTP-сервера для браузерного ChatGPT, OAuth, фонового демона и автоматического скачивания навыков **нет**. Плагин ChatGPT работает отдельно. CI проверяет протокол и настройки, а работу настоящего Codex/Claude Code с моделью необходимо испытывать отдельно.
