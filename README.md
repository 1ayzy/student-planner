# Student Planner – User Guide (English / Русский)

[English](#english) · [Русский](#русский) · [Feedback / Обратная связь](https://forms.gle/GGftvLgoshPTvkpH8)

---

# English

Student Planner is a desktop planner for coursework, exams and study materials. Put work sessions on the calendar, set a separate deadline and drag tasks into **В процессе** when you start them.

The interface is in Russian. This guide includes the exact button names so you can follow along.

## Installation & first launch

**Student Planner 0.11.0** includes Python and Qt. Extract the entire archive before starting the app. Keep the Windows and Linux launchers next to the `planner`, `packages` and `runtime` folders.

| System | Archive | Launch |
| --- | --- | --- |
| Windows x64 | [x64.zip](executables/StudentPlanner-0.11.0-Windows-x64.zip) | Open `StudentPlanner/StudentPlanner.exe`. |
| macOS on Apple silicon | [arm64.zip](executables/StudentPlanner-0.11.0-macOS-arm64.zip) | Move `Student Planner.app` to Applications and open it. |
| Linux x86-64 | [x64.tar.gz](executables/StudentPlanner-0.11.0-Linux-x64.tar.gz) | In a terminal, run `cd StudentPlanner && ./StudentPlanner`. |

Windows has no publisher signature. The Mac app is ad hoc signed and has no Apple notarization. Your OS may show a warning. Linux needs glibc and a graphical session. See `START.txt` for Qt libraries and file permissions.

Check your download against [SHA-256 checksums](executables/SHA256SUMS.txt) with `Get-FileHash <file> -Algorithm SHA256` in PowerShell or `shasum -a 256 <file>` on macOS. On Linux use `sha256sum <file>`.

The first time you open the planner, a six-step tour appears. Use **← / →** or click a topic. **Пропустить** or **Esc** closes the tour. Replay it from **Настройки → Обучение** or **Справка → Обучение**.

## Run from source

You need Python 3.10 or later, pip and a desktop environment. Open a terminal in the folder containing `main.py`.

**macOS / Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

For later launches, run only the last command for your system.

## Plan your first assignment

1. **Add a subject.** Open **Предметы → Новый предмет**. Enter a name, choose a color and select the assessment type. **Экзамен** requires a date and appears in orange.
2. **Choose work days.** In **Календарь**, click one day or drag across a range. Hold **Shift** and click the last day to extend the range. Hold **Ctrl** or **⌘** to add separate days or another range.
3. **Create the task.** Click **Создать задачу**, enter a title, select a subject and set the priority. For example, schedule a graph theory assignment for June 9–12 and set **Дедлайн** to June 15. Without a separate deadline, the last planned day is the due date.
4. **Start and finish.** Drag the task into **В процессе** on the right. Drag it back to the main list to return it to the plan. Tick the checkbox to finish. **Выполненные** opens completed tasks.
5. **Update the plan.** Double-click a task to edit it or drag either edge of its calendar card to change its dates. The vertical line marks the current time. Faded portions show elapsed time, irrespective of completion.

A star marks an important task. A flame replaces the star when two days or less remain and stays on overdue tasks until completion. The red outline marks an overdue task.

## Organize a semester

- **Метки дат** lets several tasks share one deadline. Create a date label, then select it under **Дедлайн** in each task. Moving the label updates all linked deadlines.
- **Материалы** keeps links and files by subject. Click **Ссылка** or drag a file into the window. Search from the left sidebar and press Enter to see results grouped by type.
- **Предметы** shows progress for each course. Tick **Сдано** after you pass. If tasks are still open, the planner asks before completing them. Passed subjects disappear from the calendar.
- **Настройки** lets you change the theme, accent color and notifications. Use **Настройки → Обратная связь** to open the [feedback form](https://forms.gle/GGftvLgoshPTvkpH8) in your browser.

## Controls

On macOS, use ⌘ in place of Ctrl for the shortcuts below.

| Input | Action |
| --- | --- |
| ← / → in the tour | Previous / next topic |
| Arrow keys in the calendar | Move by a day or a week |
| 1–4 / 5 | Show 1–4 consecutive weeks starting Monday / a full month |
| Wheel down / up over the calendar | Previous / next week, or month in month view |
| Ctrl + N / Ctrl + F | Create a task / focus search |
| Ctrl + Z / Ctrl + Shift + Z | Undo / redo |
| Esc in the calendar | Clear the selection |

## Data & backups

> **Before clearing a semester**, choose **Настройки → Семестры → Сохранить архив**. The ZIP includes your records and attached files. Copy it to a separate location for a backup.

The packaged app stores your work in `%APPDATA%\StudentPlanner` on Windows, `~/Library/Application Support/StudentPlanner` on macOS and `$XDG_DATA_HOME/StudentPlanner` (usually `~/.local/share/StudentPlanner`) on Linux.

The planner uses the project’s `data/` folder if it exists. Otherwise it uses the system’s application data folder for `StudentPlanner`. Open **Настройки → Файлы → Открыть папку** to locate attachments. The parent folder contains `data.json`, `settings.json` and `backups/semesters/`.

JSON export contains records only. CSV export contains a task table. Importing JSON replaces the current records. Clearing or restoring a semester creates a safety archive first. Keep personal data and archives out of public repositories.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| A task is missing | Clear the selected days, select **Все предметы**, reset **Фильтры** and check **В процессе** and **Выполненные**. |
| A subject is missing from the calendar | Open **Предметы** and check **Сдано**. |
| The tour no longer opens automatically | Go to **Настройки → Обучение** to replay it. |
| Python cannot find PyQt6 | Run the installation and launch commands with the same virtual environment. |

## Licensing

The original Student Planner code is available under [MIT](LICENSE). The application combined with the bundled PyQt6 is distributed under [GPLv3](Licenses/GPL-3.0.txt). See [third-party notices and sources](THIRD_PARTY_NOTICES.md) and [build scripts](packaging/).

[Русский ↓](#русский)

---

# Русский

Student Planner помогает планировать учёбу, следить за дедлайнами и хранить материалы по предметам. В календаре можно выделить несколько дней для работы над задачей, а дату сдачи задать отдельно.

## Установка и первый запуск

**Student Planner 0.11.0** уже включает Python и Qt. Распакуй архив целиком. В Windows и Linux оставь папки `planner`, `packages` и `runtime` рядом с исполняемым файлом.

| Система | Архив | Как запустить |
| --- | --- | --- |
| Windows x64 | [x64.zip](executables/StudentPlanner-0.11.0-Windows-x64.zip) | Открой `StudentPlanner/StudentPlanner.exe`. |
| macOS на Apple silicon | [arm64.zip](executables/StudentPlanner-0.11.0-macOS-arm64.zip) | Перенеси `Student Planner.app` в «Программы» и открой его. |
| Linux x86-64 | [x64.tar.gz](executables/StudentPlanner-0.11.0-Linux-x64.tar.gz) | В терминале выполни `cd StudentPlanner && ./StudentPlanner`. |

У Windows-сборки нет подписи издателя. На Mac подпись локальная, приложение не проходило нотариализацию Apple. Система может показать предупреждение. Для Linux нужны glibc и графическая среда. Права запуска и список библиотек Qt описаны в `START.txt`.

Сверь [контрольную сумму SHA-256](executables/SHA256SUMS.txt) с результатом команды `Get-FileHash <файл> -Algorithm SHA256` в PowerShell, `shasum -a 256 <файл>` на macOS или `sha256sum <файл>` в Linux.

При первом открытии появится обучение из шести шагов. Листай вкладки стрелками **← / →** или выбирай темы слева. Кнопка **Пропустить** и клавиша **Esc** закрывают обучение. Открыть его снова можно через **Настройки → Обучение** или **Справка → Обучение**.

## Запуск из исходников

Понадобятся Python 3.10 или новее, pip и графическая среда. Открой терминал в папке с `main.py`.

**macOS / Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Для следующих запусков достаточно последней команды для твоей системы.

## Как запланировать первую задачу

1. **Добавь предмет.** Открой **Предметы → Новый предмет**, введи название, выбери цвет и вид аттестации. Для экзамена укажи дату. В календаре он появится оранжевым.
2. **Выбери дни работы.** В календаре нажми на один день или протяни мышью по нескольким. Чтобы продлить выделение, зажми **Shift** и нажми на последний день. С **Ctrl** или **⌘** можно добавить отдельные дни и интервалы.
3. **Создай задачу.** Нажми **Создать задачу**, укажи название, предмет и приоритет. Например, запланируй работу над задачами по графам на 9–12 июня, а в поле **Дедлайн** выбери 15 июня. По умолчанию срок сдачи совпадает с последним днём работы.
4. **Возьми задачу в работу.** Перетащи её вправо в **В процессе**. Чтобы вернуть задачу в план, перетащи её обратно в основной список. Галочка завершает задачу. Кнопка **Выполненные** открывает список завершённых задач.
5. **Измени план.** Дважды нажми на задачу для редактирования или потяни за край карточки в календаре, чтобы поменять даты. Вертикальная линия показывает текущее время. Прошедшая часть карточки становится бледнее независимо от статуса задачи.

Звезда отмечает важную задачу. Когда до дедлайна остаётся два дня или меньше, звезду заменяет огонёк. После дедлайна появляется красная обводка, а огонёк остаётся до завершения задачи.

## Как организовать семестр

- **Метки дат** позволяют задать общий срок для нескольких задач. Создай метку и выбери её в поле **Дедлайн** у каждой задачи. Если перенести метку, сроки всех связанных задач изменятся вместе.
- **Материалы** хранят ссылки и файлы по предметам. Нажми **Ссылка** или перетащи файл в окно. Для поиска по всему планеру введи запрос слева и нажми Enter. Результаты сгруппированы по типу.
- **Предметы** показывают прогресс по каждому курсу. После сдачи поставь галочку **Сдано**. Если остались открытые задачи, планер предложит завершить их. Сданные предметы исчезнут из календаря.
- **Настройки** позволяют выбрать тему, акцентный цвет и уведомления. Нажми **Обратная связь**, чтобы перейти к [форме обратной связи](https://forms.gle/GGftvLgoshPTvkpH8).

## Управление

На macOS в этих сочетаниях используй ⌘ вместо Ctrl.

| Действие | Результат |
| --- | --- |
| ← / → в обучении | Предыдущая или следующая тема |
| Стрелки в календаре | Переход на день или неделю |
| 1–4 / 5 | От одной до четырёх недель с понедельника или целый месяц |
| Колесо вниз / вверх над календарём | Предыдущая или следующая неделя, в режиме месяца — месяц |
| Ctrl + N / Ctrl + F | Создать задачу или перейти к поиску |
| Ctrl + Z / Ctrl + Shift + Z | Отменить или вернуть действие |
| Esc в календаре | Сбросить выделение |

## Данные и резервные копии

> **Перед очисткой семестра** выбери **Настройки → Семестры → Сохранить архив**. В ZIP войдут записи и вложения. Для резервной копии сохрани архив ещё и в другом месте.

Готовая сборка хранит данные в `%APPDATA%\StudentPlanner` на Windows, в `~/Library/Application Support/StudentPlanner` на macOS и в `$XDG_DATA_HOME/StudentPlanner` (обычно `~/.local/share/StudentPlanner`) на Linux.

Если в папке проекта есть каталог `data/`, планер использует его. Иначе данные хранятся в системной папке приложения `StudentPlanner`. Чтобы найти вложения, открой **Настройки → Файлы → Открыть папку**. Уровнем выше находятся `data.json`, `settings.json` и `backups/semesters/`.

Экспорт в JSON сохраняет только записи. Экспорт в CSV создаёт таблицу задач. Импорт JSON заменяет текущие записи. Перед очисткой и восстановлением семестра планер автоматически создаёт архив. Не публикуй личные данные и резервные копии в открытом репозитории.

## Частые вопросы

| Проблема | Что проверить |
| --- | --- |
| Задача пропала | Сбрось выделение дней, выбери **Все предметы**, сбрось **Фильтры** и проверь **В процессе** и **Выполненные**. |
| Предмет исчез из календаря | Открой **Предметы** и проверь галочку **Сдано**. |
| Обучение больше не появляется при запуске | Открой **Настройки → Обучение**. |
| Python не находит PyQt6 | Устанавливай зависимости и запускай планер из одного виртуального окружения. |

## Лицензии

Исходный код самого Student Planner доступен по [MIT](LICENSE). Приложение в комплекте с PyQt6 распространяется по [GPLv3](Licenses/GPL-3.0.txt). В проекте есть [лицензии и исходники зависимостей](THIRD_PARTY_NOTICES.md) и [скрипты сборки](packaging/).

[English ↑](#english)
