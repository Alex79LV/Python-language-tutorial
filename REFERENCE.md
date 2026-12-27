# Вводная: обновить справочник Library

Для новой сессии Claude (или человека), которой поручили добавить или исправить статьи справочника (`#/ref`): NumPy, OpenCV, scikit-learn, PyTorch, Linux — и пересобрать `Py-Reference.exe`. Общие правила — [CLAUDE.md](CLAUDE.md), состояние — [SESSION.md](SESSION.md), раздел «Справочник Library», источники — [SOURCES.md](SOURCES.md), формат блоков — [README.md](README.md) и начало `build.py`.

## Где работать

| Где | Что это |
|---|---|
| `C:\projects\_projects_claude\CLANG\py-tutorial` | **рабочая папка**: правки делают здесь |
| https://github.com/Alex79LV/Python-language-tutorial | публичная копия, ветка `main`; отправляет только владелец |
| `E:\Py-tutorial\source` | копия на съёмном диске (клон того же репозитория), рядом `Py-Reference.exe`; обновляется по просьбе пользователя |

Рабочей папки нет (другой компьютер) — работайте в клоне с GitHub или в `source`, начав с `git pull --ff-only`. Книги и документация (`library/`) в git не входят.

## Ветки (вкладки)

| Вкладка | Файлы `content/ref/` | `branch` | Чем проверяются примеры |
|---|---|---|---|
| NumPy · OpenCV | `01…08-np-*`, `11…19-cv-*` | нет строки (это `python`) | Python 3.14 и браузер |
| scikit-learn | `21…27-sk-*` | `ml` | Python 3.14 и браузер |
| PyTorch | `51…57-th-*` | `ml` | только Python 3.14, блоки `python local` |
| Linux | `31…42-lx-*` | `linux` | `tools/linux_check.py` в WSL Ubuntu, блоки `console` |

Для проверки нужны `python` 3.15 и `py -3.14` с пакетами: numpy 2.4.6, scipy 1.18.0, pandas 3.0.2, matplotlib 3.10.8, scikit-learn 1.8.0, pillow 12.2.0, OpenCV 4.11, torch 2.15.0, torchvision 0.29.2. Версии совпадают с Pyodide в `web/vendor/pyodide`; новую версию или пакет ставить только с разрешения пользователя.

Справочника по самому Python (`print`, `sorted`, `str`), pandas и matplotlib **нет** — предложено, пользователем не утверждено.

## Статья

`## np.zeros, np.ones — назначение {#zeros}`: подпись (`python norun`), смысл важных параметров, типичная ошибка, короткий пример. Образцы: `01-np-create.md`, `51-th-tensor.md`, `33-lx-text.md`. Текст русский, код и вывод английские. Имя может быть только в одной статье своей ветки; `id` не меняйте — на них ссылаются уроки.

Подписи и поведение сверяются с установленным пакетом (`help(np.sort)`, `cv2.resize.__doc__`) и запуском: книги описывают другие версии.

Новая вкладка — в двух местах: список `BRANCHES` в `web/js/ref.js` и допустимые `branch` в `check_ref_names` в `build.py`.

## Порядок

1. `git status`, `git log --oneline -5`, занять файлы строкой в [WORK.md](WORK.md) и закоммитить её.
2. Правка статьи. Для Linux вывод команд пишет инструмент: `python tools/linux_check.py --fill --only lx-text`, затем тот же запуск без `--fill` — расхождений 0. Команды с root, сетью или устройством — `console norun`.
3. Быстрая проверка раздела: `python build.py --check --only ref-np-stats`; весь справочник — `--only ref-` (около 2,5 минуты). Готово при 0 ошибок.
4. `python build.py`, затем `python server.py` и просмотр статьи на `#/ref/<раздел>/<статья>`: пример запускается, поиск находит статью по имени и по-русски.
5. Полная `python build.py --check` (около 9 минут). Только она обновляет `web/tests/lesson-cases.json`, поэтому страница сверки с браузером `/tests/index.html?only=ref-` проверяет новые примеры **после** неё. Готово, когда в обеих 0 ошибок (примеры PyTorch страница пропускает).
6. `python tools/make_exe.py` → `dist/Py-Reference.exe`. Запустить и открыть новую статью.
7. SESSION.md (число статей, проверки), SOURCES.md (откуда факты), WORK.md, коммит только своих путей, `git push`, резервная копия `git bundle` (правила в CLAUDE.md).

## Обновить диск E

Только по просьбе пользователя, после `git push`:

```text
git -C E:/Py-tutorial/source status --short         пусто? если нет — сначала разобраться, чьи правки
git -C E:/Py-tutorial/source pull --ff-only
copy dist\Py-Reference.exe E:\Py-tutorial\
```

Проверка: `git rev-parse HEAD` одинаков в обеих папках, sha256 обоих exe совпадает, exe запускается с E (ключ `--no-browser` — без открытия браузера).

## Подвохи

- exe — это маленький сервер (порт 8780–8799), он работает, пока открыто его окно. Старая копия, оставленная открытой, покажет прежний текст, а файл не даст перезаписать: закройте её окно.
- В exe нет настоящего Python: PyTorch и другие примеры `local` там можно только читать.
- `web/content.js` и `web/tests/lesson-cases.json` создаёт сборка: руками не править.
- В выводе Linux инструмент заменяет имя пользователя и компьютера на `user` и `host`; перед коммитом всё равно поискать личные пути в `content/ref`: репозиторий публичный.
- Отличия браузера от Windows (numpy без предупреждений, `int32`, OpenCV) — раздел «Ловушки» в CLAUDE.md.
