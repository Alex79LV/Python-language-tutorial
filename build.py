"""Сборка учебника Python: уроки из content/ → web/content.js, проверка примеров и задач.

Уроки — файлы Markdown в content/ (порядок — content/course.json) с особыми блоками:

    ```python                    пример с кнопкой Run
    ```python norun              просто листинг (не выполняется и не проверяется)
    ```python stdin="3\\n4"       пример с заранее заданным вводом (\\n — перевод строки)
    ```python args="-n 5"        пример с аргументами командной строки (sys.argv)
    ```python error="NameError"  пример с намеренной ошибкой: программа должна завершиться
                                 этим исключением (error без значения — любой ошибкой)
    ```python nondet             вывод меняется от запуска к запуску (random без seed, время):
                                 выполняется, но не сравнивается
    ```python approx             числа в выводе сравниваются с допуском 1e-6 (approx="1e-4" — свой):
                                 numpy в браузере и на компьютере может разойтись в последних знаках
    ```python local              только локальный Python (PyTorch, потоки, сокеты, sqlite3): в браузере Run идёт
                                 на сервер, страница /tests/ такой пример пропускает

    Раздел (track) в course.json может задать "python": "3.14" — эталон раздела (а не 3.15; второй
    версией раздел не сверяется) и "timeout": секунды на программу. В шапке задачи: «local: yes»,
    «approx: 1e-6».
    ```file data.txt             файл урока: его видят все примеры урока (open), он редактируется на странице

    ```quiz                      вопросы:
    ? Текст вопроса              (строки "| " — код к вопросу)
    - неверный вариант
    + верный вариант
    = текстовый ответ            (вместо вариантов; строк "=" может быть несколько)
    > пояснение

    ````task                     задача с автопроверкой (внешний блок — четыре обратные кавычки):
    id: unique-id
    title: Title
    ---
    условие (Markdown)
    ---starter
    код-заготовка
    ---solution
    эталонное решение
    ---file имя                  (необязательно) файл в папке программы
    ---tests
    args: -n 5                   (необязательно)
    stdin: 3\\n4                  (необязательно, одна строка, \\n — перевод строки)
    stdout:
    ожидаемый вывод              (одна строка "?" — заполнить решением: python build.py --fill)
    ===                          (следующий тест)
    ---rules                     (необязательно) требования к тексту решения:
    forbid /регулярка/ пояснение    код не должен ей соответствовать
    require /регулярка/ пояснение   код обязан ей соответствовать
    ---hint
    подсказка                    (разделов ---hint может быть несколько)

Справочник (#/ref): content/ref/*.md, файл — раздел. Шапка: id, title, branch (python, ml или linux),
    group, track (чьим Python выполняются примеры), summary. Блоки ```console (команды и вывод Linux)
    остаются текстом: их выполняет и сверяет tools/linux_check.py. «## np.zeros, np.ones — назначение {#zeros}» начинает статью; блоки
    те же, что в уроках, без задач и файлов. Ссылки #/ref/<раздел>/<статья> проверяются при сборке.

Запуск:
    python build.py                  # пишет web/content.js
    python build.py --fill           # сначала заполняет "?" в тестах выводом эталонного решения
    python build.py --check          # выполняет все примеры и решения эталонным Python (3.15)
                                     # и Python 3.14 (версия Pyodide), сверяет тесты и выводы двух версий,
                                     # пишет web/tests/lesson-cases.json для страницы /tests/
    python build.py --check --only part01   # только уроки, путь или id которых содержит part01
"""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "web" / "content.js"
CASES = ROOT / "web" / "tests" / "lesson-cases.json"
REF = CONTENT / "ref"                     # справочник (#/ref): по файлу на раздел

# Версия Python, под которую пишутся уроки: та, что внутри Pyodide (web/vendor/pyodide).
# Программы уроков обязаны давать один и тот же вывод на ней и на эталонном Python сервера.
COMPAT_VERSION = "3.14"
WORKERS = 6        # сколько программ --check выполняет одновременно


class BuildError(Exception):
    """Ошибка в тексте урока: сборка останавливается с сообщением, где именно."""


def parse_front_matter(text, path):
    """Отделяет шапку урока между строками '---' (id, title, summary). Возвращает (meta, остальной текст)."""
    meta = {}
    if text.startswith("---\n"):
        end = text.index("\n---\n", 4)
        for line in text[4:end].splitlines():
            if line.strip():
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip()
        text = text[end + 5:]
    if "id" not in meta or "title" not in meta:
        raise BuildError(f"{path}: front matter needs id and title")
    return meta, text


def unescape(value):
    """Раскрывает \\n, \\t, \\\\ и \\" в значении параметра блока (stdin="1\\n2"), не трогая кириллицу."""
    return re.sub(r'\\(.)', lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), value)


def parse_info(info):
    """'python stdin="1 2" norun' → ('python', {'stdin': '1 2', 'norun': True})."""
    parts = re.findall(r'(\w+)="((?:[^"\\]|\\.)*)"|(\S+)', info)
    lang, opts = None, {}
    for k, v, word in parts:
        if word:
            if lang is None:
                lang = word
            else:
                opts[word] = True
        else:
            opts[k] = unescape(v)
    return lang or "", opts


def split_args(text):
    """Аргументы командной строки, разделённые как в оболочке (кавычки объединяют слова)."""
    import shlex
    return shlex.split(text) if text.strip() else []


def parse_quiz(body, path):
    """Разбирает блок ```quiz в список вопросов {q, code, options[{text, ok}], answers, explain}."""
    questions, q = [], None
    for raw in body.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        tag, rest = line[:1], line[2:] if len(line) > 1 else ""
        if tag == "?":
            if q:
                questions.append(q)
            q = {"q": rest, "code": "", "options": [], "answers": [], "explain": ""}
        elif q is None:
            raise BuildError(f"{path}: quiz must start with '? question'")
        elif tag == "|":
            q["code"] += rest + "\n"
        elif tag in "+-":
            q["options"].append({"text": rest, "ok": tag == "+"})
        elif tag == "=":
            q["answers"].append(rest)
        elif tag == ">":
            q["explain"] += (" " if q["explain"] else "") + rest
        else:
            raise BuildError(f"{path}: bad quiz line: {line}")
    if q:
        questions.append(q)
    for x in questions:
        if x["options"] and not any(o["ok"] for o in x["options"]):
            raise BuildError(f"{path}: question without a correct option: {x['q']}")
        if not x["options"] and not x["answers"]:
            raise BuildError(f"{path}: question needs options or '=' answers: {x['q']}")
    return questions


def parse_test(chunk, path, task_id):
    """Один тест задачи: строки 'args:' и 'stdin:' (необязательные), затем 'stdout:' и ожидаемый вывод."""
    test = {"stdin": "", "args": [], "stdout": ""}
    lines = chunk.strip("\n").split("\n")
    for i, line in enumerate(lines):
        key, _, value = line.partition(":")
        key = key.strip()
        if key == "stdout":
            test["stdout"] = "\n".join(lines[i + 1:]).strip("\n") + "\n"
            return test
        if key == "args":
            test["args"] = split_args(value.strip())
        elif key == "stdin":
            stdin = unescape(value[1:] if value.startswith(" ") else value)
            if stdin and not stdin.endswith("\n"):
                stdin += "\n"
            test["stdin"] = stdin
        elif line.strip():
            break
    raise BuildError(f"{path}: task {task_id}: bad test block:\n{chunk}")


# Комментарии и строковые литералы Python (тройные кавычки — первыми). Правила ---rules
# проверяют только код: слово sum в комментарии или в строке нарушением не считается.
# То же выражение — в браузере (W.codeOnly в web/js/widgets.js); менять их нужно вместе.
PY_NOISE = re.compile(r'''("""|\'\'\')[\s\S]*?\1|#[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*\'''')


def code_only(source):
    """Программа без комментариев (заменены пробелом) и без содержимого строк (остаются пустые кавычки)."""
    def repl(m):
        s = m.group(0)
        return " " if s[0] == "#" else s[0] * 2
    return PY_NOISE.sub(repl, source)


def parse_rules(content, path, task_id):
    """Разбирает раздел ---rules: строки «forbid /выражение/ пояснение» и «require /…/ …».

    Выражение выполняется и в Python, и в JavaScript, поэтому допустим только общий синтаксис.
    Возвращает список {kind, re, text}; при ошибке бросает BuildError.
    """
    rules = []
    for line in content.strip().splitlines():
        # Выражение — до первой неэкранированной «/»: в пояснении косая черта тоже может встретиться.
        m = re.match(r"(forbid|require)\s+/((?:\\.|[^\\/])+)/\s+(.+)$", line.strip())
        if not m:
            raise BuildError(f"{path}: task {task_id}: bad rule: {line}")
        try:
            re.compile(m.group(2))
        except re.error as e:
            raise BuildError(f"{path}: task {task_id}: bad rule regex {m.group(2)}: {e}")
        rules.append({"kind": m.group(1), "re": m.group(2), "text": m.group(3)})
    return rules


def broken_rules(rules, source):
    """Пояснения правил, которые программа source нарушает."""
    code = code_only(source)
    return [r["text"] for r in rules if bool(re.search(r["re"], code)) != (r["kind"] == "require")]


def parse_task(body, path):
    """Разбирает блок задачи: шапка (id, title) и разделы ---имя. Возвращает словарь задачи."""
    sections = re.split(r"^---(\w*)(?:[ \t]+(\S+))?[ \t]*$", body, flags=re.M)
    task = {"id": "", "title": "", "text": "", "starter": "", "solution": "", "tests": [], "hints": [],
            "files": {}, "rules": []}
    for line in sections[0].strip().splitlines():
        k, _, v = line.partition(":")
        task[k.strip()] = v.strip()
    for i in range(1, len(sections), 3):
        name, arg, content = sections[i], sections[i + 1], sections[i + 2]
        if name == "":
            task["text"] = content.strip()
        elif name in ("starter", "solution"):
            task[name] = content.strip("\n") + "\n"
        elif name == "hint":
            task["hints"].append(content.strip())
        elif name == "file":
            if not arg:
                raise BuildError(f"{path}: ---file needs a file name")
            text = content.strip("\n")
            task["files"][arg] = text + "\n" if text else ""
        elif name == "rules":
            task["rules"] = parse_rules(content, path, task["id"])
        elif name == "tests":
            for chunk in re.split(r"^===[ \t]*$", content, flags=re.M):
                if chunk.strip():
                    task["tests"].append(parse_test(chunk, path, task["id"]))
        else:
            raise BuildError(f"{path}: unknown task section ---{name}")
    if not task["id"] or not task["title"]:
        raise BuildError(f"{path}: task needs id and title")
    # Шапка задачи: «local: yes» — только локальный Python (PyTorch), «approx: 1e-6» — допуск для чисел.
    task["localOnly"] = task.pop("local", "") == "yes"
    task["approx"] = parse_approx(task.get("approx", ""), path)
    if not task["tests"]:
        raise BuildError(f"{path}: task {task['id']} has no tests")
    return task


DEFAULT_APPROX = 1e-6     # допуск по умолчанию для флага approx без значения


def parse_approx(value, path):
    """Допуск сравнения чисел: флаг approx (True → DEFAULT_APPROX), approx="1e-4" или пусто (0 — точно)."""
    if not value:
        return 0
    if value is True or value == "yes":
        return DEFAULT_APPROX
    try:
        tol = float(value)
    except ValueError:
        raise BuildError(f"{path}: bad approx value {value!r}")
    if not 0 < tol < 1:
        raise BuildError(f"{path}: approx must be between 0 and 1, got {value}")
    return tol


# Огороженный блок из 3+ обратных кавычек; закрывающая строка той же длины,
# поэтому блок ````task может содержать внутри блоки ```.
FENCE = re.compile(r"^(`{3,})([^\n`]*)\n(.*?)^\1[ \t]*$", re.M | re.S)


def parse_blocks(body, path):
    """Делит Markdown урока на блоки: текст, примеры, вопросы, задачи, файлы.

    Возвращает (blocks, files): список блоков для app.js и файлы урока {имя: текст}.
    """
    blocks, pos, files = [], 0, {}
    for m in FENCE.finditer(body):
        md = body[pos:m.start()]
        if md.strip():
            blocks.append({"type": "md", "text": md})
        lang, opts = parse_info(m.group(2).strip())
        content = m.group(3)
        if lang == "python":
            err = opts.get("error", "")
            blocks.append({"type": "code", "code": content, "run": not opts.get("norun"),
                           "stdin": opts.get("stdin", ""), "args": split_args(opts.get("args", "")),
                           "error": "any" if err is True else err, "nondet": bool(opts.get("nondet")),
                           "localOnly": bool(opts.get("local")), "approx": parse_approx(opts.get("approx"), path)})
        elif lang == "quiz":
            blocks.append({"type": "quiz", "questions": parse_quiz(content, path)})
        elif lang == "task":
            blocks.append({"type": "task", **parse_task(content, path)})
        elif lang == "file":
            words = m.group(2).strip().split(None, 1)
            if len(words) < 2:
                raise BuildError(f"{path}: ```file needs a file name")
            files[words[1]] = content
            blocks.append({"type": "file", "name": words[1], "content": content})
        else:
            blocks.append({"type": "md", "text": m.group(0)})
        pos = m.end()
    if body[pos:].strip():
        blocks.append({"type": "md", "text": body[pos:]})
    return blocks, files


def parse_lesson(path):
    """Читает урок: шапку (id, title, summary) и блоки."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta, body = parse_front_matter(text, path)
    blocks, files = parse_blocks(body, path)
    return {"id": meta["id"], "title": meta["title"], "summary": meta.get("summary", ""),
            "path": path.relative_to(CONTENT).as_posix(), "blocks": blocks, "files": files}


REF_HEAD = re.compile(r"^## +(.+?)(?: +— +(.+?))?(?: +\{#([\w-]+)\})? *$")


def split_ref_sections(body):
    """Делит текст файла справочника на вступление и статьи: (intro, [(строка заголовка «## …», текст)]).

    Строки внутри огороженных блоков (```) не считаются заголовками: в примерах бывает «## …».
    """
    intro, sections, fence = [], [], ""
    for line in body.split("\n"):
        m = re.match(r"(`{3,})", line)
        if m:
            if not fence:
                fence = m.group(1)
            elif line.strip() == fence:
                fence = ""
        if not fence and line.startswith("## "):
            sections.append((line, []))
        else:
            (sections[-1][1] if sections else intro).append(line)
    return "\n".join(intro), [(head, "\n".join(lines)) for head, lines in sections]


def parse_ref(path):
    """Читает один файл справочника (content/ref/*.md) — раздел из нескольких статей.

    Возвращает {id, title, branch, group, track, summary, path, intro (блоки), entries: [{id, names, brief, blocks}]}.
    branch — ветка справочника, вкладка на странице: python (по умолчанию), ml или linux.
    track — раздел курса, чьим Python выполняются примеры («ai» — 3.14 с numpy и OpenCV).
    Неверная строка «## …», повтор id статьи, задача или ```file в статье — BuildError.
    """
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta, body = parse_front_matter(text, path)
    intro, sections = split_ref_sections(body)
    entries, seen = [], set()
    for head, chunk in sections:
        m = REF_HEAD.match(head)
        if not m or not m.group(3):
            raise BuildError(f"{path}: reference heading needs names and {{#id}}: {head}")
        eid = m.group(3)
        if eid in seen:
            raise BuildError(f"{path}: repeated entry id in: {head}")
        seen.add(eid)
        blocks, files = parse_blocks(chunk, path)
        if any(b["type"] in ("task", "file") for b in blocks) or files:
            raise BuildError(f"{path}: {eid}: tasks and files are not used in the reference")
        entries.append({"id": eid, "names": [n.strip() for n in m.group(1).split(",") if n.strip()],
                        "brief": m.group(2) or "", "blocks": blocks})
    return {"id": meta["id"], "title": meta["title"], "group": meta.get("group", ""),
            "branch": meta.get("branch", "python"), "track": meta.get("track", "main"), "summary": meta.get("summary", ""),
            "path": path.relative_to(CONTENT).as_posix(), "intro": parse_blocks(intro, path)[0], "entries": entries}


def ref_blocks(ref):
    """Перечисляет блоки справочника тройками (имя для сообщений, раздел, блок): вступления и статьи."""
    for h in ref:
        for i, b in enumerate(h["intro"]):
            yield f"ref-{h['id']}#{i}", h, b
        for e in h["entries"]:
            for i, b in enumerate(e["blocks"]):
                yield f"ref-{h['id']}/{e['id']}#{i}", h, b


def check_ref_names(lessons, ref, tracks):
    """Проверяет справочник: id разделов не повторяются, одно имя (np.sum) — в одной статье своей ветки, раздел курса
    существует, ссылки #/ref/… из уроков и справочника и #/l/… из справочника ведут на существующие
    страницы. Нарушение — BuildError."""
    if len({h["id"] for h in ref}) != len(ref):
        raise BuildError("two reference files have the same id")
    targets, owner = {h["id"] for h in ref}, {}
    for h in ref:
        if h["track"] not in tracks:
            raise BuildError(f"{h['path']}: unknown track {h['track']}")
        if h["branch"] not in ("python", "ml", "linux"):
            raise BuildError(f"{h['path']}: unknown branch {h['branch']}")
        for e in h["entries"]:
            targets.add(f"{h['id']}/{e['id']}")
            for name in e["names"]:
                key = (h["branch"], name)      # a.dtype есть и в NumPy, и в PyTorch: это разные вкладки
                if key in owner:
                    raise BuildError(f"reference name {name} is in {owner[key]} and {h['id']}/{e['id']}")
                owner[key] = f"{h['id']}/{e['id']}"
    texts = [(lid, b.get("text", "")) for lid, l in lessons.items() for b in l["blocks"]]
    texts += [(name, b.get("text", "")) for name, _, b in ref_blocks(ref)]
    for where, text in texts:
        for link in re.findall(r"#/ref/([\w-]+(?:/[\w-]+)?)", text):
            if link not in targets:
                raise BuildError(f"{where}: link to an unknown reference entry #/ref/{link}")
    for where, _, b in ref_blocks(ref):
        for link in re.findall(r"#/l/([\w-]+)", b.get("text", "")):
            if link not in lessons:
                raise BuildError(f"{where}: link to an unknown lesson #/l/{link}")


MAP_DATA = ROOT / "web" / "js" / "maps-data.js"     # данные карт языка: блок-схемы и граф понятий


def map_ids():
    """id блок-схем и понятий графа из web/js/maps-data.js: ({схемы}, {понятия}).

    Файл — JavaScript, поэтому id берутся регулярными выражениями по его формату:
    схема — «id: 'имя', group:», понятие — строка массива «['имя', 'группа', …», где группа — ключ GROUPS
    (узлы схем выглядят похоже, но вторым идёт форма узла: start, proc, cond…).
    """
    text = MAP_DATA.read_text(encoding="utf-8") if MAP_DATA.exists() else ""
    charts = set(re.findall(r"\bid: '([\w-]+)', group:", text))
    # Ключи групп из блока «const GROUPS = { basics: 'Basics', … };» — по ним понятие отличается от узла схемы.
    groups = set(re.findall(r"(\w+): '[^']+'", text.split("const GROUPS", 1)[-1].split("};", 1)[0]))
    concepts = {cid for cid, g in re.findall(r"^\s*\['([\w-]+)', '([a-z]+)', '", text, re.M) if g in groups}
    return charts, concepts


def check_names(lessons):
    """id задач не повторяются; ссылки #/l/<id>, #/flow/<id>, #/deps/<id> в тексте уроков ведут
    на существующие уроки, блок-схемы и понятия; уроки, указанные в картах, существуют.
    Нарушение — BuildError."""
    charts, concepts = map_ids()
    targets = {"l": set(lessons), "flow": charts, "deps": concepts}
    seen = {}
    for lid, lesson in lessons.items():
        for b in lesson["blocks"]:
            for kind, link in re.findall(r"#/(l|flow|deps)/([\w-]+)", b.get("text", "")):
                if link not in targets[kind]:
                    raise BuildError(f"{lid}: link to an unknown page #/{kind}/{link}")
            if b["type"] == "task":
                if b["id"] in seen:
                    raise BuildError(f"task id {b['id']} is used in {seen[b['id']]} and {lid}")
                seen[b["id"]] = lid
    # Уроки, на которые ссылаются карты: опечатку в id сайт молча скрыл бы, здесь она — ошибка.
    text = MAP_DATA.read_text(encoding="utf-8") if MAP_DATA.exists() else ""
    for group in re.findall(r"lessons: \[([^\]]*)\]", text) + re.findall(r"\], \[([^\[\]]*)\], '", text):
        for ref in re.findall(r"'([\w-]+)'", group):
            if ref not in lessons:
                raise BuildError(f"maps-data.js: link to an unknown lesson {ref}")


def build():
    """Читает course.json и все уроки, проверяет имена и пишет web/content.js. Возвращает данные курса."""
    course = json.loads((CONTENT / "course.json").read_text(encoding="utf-8"))
    lessons = {}
    for track in course["tracks"]:
        for part in track["parts"]:
            ids = []
            for rel in part["lessons"]:
                lesson = parse_lesson(CONTENT / rel)
                if lesson["id"] in lessons:
                    raise BuildError(f"duplicate lesson id {lesson['id']}")
                lesson["track"] = track["id"]          # check() берёт из раздела эталонный Python
                lessons[lesson["id"]] = lesson
                ids.append(lesson["id"])
            part["lessons"] = ids
    check_names(lessons)
    ref = [parse_ref(p) for p in sorted(REF.glob("*.md"))] if REF.is_dir() else []
    check_ref_names(lessons, ref, {t["id"] for t in course["tracks"]})
    course["pythonVersion"] = COMPAT_VERSION
    data = {"course": course, "lessons": lessons, "ref": ref}
    js = "// Generated by build.py — do not edit.\nwindow.COURSE_DATA = " + \
         json.dumps(data, ensure_ascii=False, indent=1) + ";\n"
    OUT.write_text(js, encoding="utf-8", newline="\n")
    # Список файлов данных web/data для воркера Pyodide (сервер смотрит в папку сам: server.data_files_used).
    data_dir = ROOT / "web" / "data"
    if data_dir.is_dir():
        names = sorted(p.name for p in data_dir.iterdir()
                       if p.is_file() and p.name not in ("README.md", "index.json"))
        (data_dir / "index.json").write_text(json.dumps(names) + "\n", encoding="utf-8", newline="\n")
    ntask =sum(1 for l in lessons.values() for b in l["blocks"] if b["type"] == "task")
    nentry = sum(len(h["entries"]) for h in ref)
    print(f"content.js: {len(lessons)} lessons, {ntask} tasks; reference: {len(ref)} sections, {nentry} entries")
    return data


def normalize(s):
    """Вывод для сравнения с ожидаемым: без пробелов в концах строк и пустых строк в конце."""
    return "\n".join(line.rstrip() for line in s.replace("\r\n", "\n").rstrip("\n").split("\n"))


NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def same_output(got, want, tol=0):
    """Совпадает ли вывод с ожидаемым; tol > 0 — числа с допуском (как sameOutput в widgets.js).

    Текст между числами должен совпасть точно, числа — с относительной погрешностью tol
    (около нуля — с абсолютной tol).
    """
    if got == want:
        return True
    if not tol or NUMBER.sub("#", got) != NUMBER.sub("#", want):
        return False
    a, b = NUMBER.findall(got), NUMBER.findall(want)
    return len(a) == len(b) and all(abs(float(x) - float(y)) <= tol * max(1.0, abs(float(x)), abs(float(y)))
                                    for x, y in zip(a, b))


LIB_FRAME = re.compile(r'^  File "<(?:stdlib|site-packages)>/[^\n]*\n(?:    [^\n]*\n)*', re.M)
LIB_WARNING = re.compile(r'^(<(?:stdlib|site-packages)>/[^:\n]+):\d+:([^\n]*\n)(?:  [^\n]*\n)?', re.M)


def comparable_stderr(text):
    """stderr для сравнения разных версий Python: без кадров traceback внутри библиотек.

    Кадры <stdlib>/… и <site-packages>/… (пути укорачивает runner.py) зависят от версии библиотеки:
    номера строк и сам код в них разные у 3.14.2 (Pyodide), 3.14.6 и 3.15. Из предупреждений библиотек
    убираются номер строки и строка кода. Ученик видит полный текст — так только сравнивают.
    Та же функция — comparableStderr в web/tests/index.html.
    """
    text = LIB_FRAME.sub("", text)
    return LIB_WARNING.sub(lambda m: f"{m.group(1)}:N:{m.group(2)}", text)


def find_compat_python():
    """Путь к Python COMPAT_VERSION для --check: переменная PYTUT_PYTHON_COMPAT или запускатель py -3.14.

    Возвращает None, если такого интерпретатора нет (тогда --check предупреждает и проверяет только эталон).
    """
    sys.path.insert(0, str(ROOT))
    import server  # noqa: E402 — поиск интерпретатора общий с сервером
    return server.find_python(COMPAT_VERSION)


def track_settings(course):
    """Настройки запуска разделов: {id раздела: {"python": путь или None, "timeout": секунды}}.

    Раздел с "python" в course.json (раздел AI — "3.14") выполняется этим Python и только им;
    остальные — эталонным Python сервера и сверяются с COMPAT_VERSION. Нет нужного Python — BuildError.
    """
    sys.path.insert(0, str(ROOT))
    import server  # noqa: E402
    out = {}
    for track in course["tracks"]:
        python = None
        if track.get("python"):
            python = server.find_python(track["python"])
            if not python:
                raise BuildError(f"track {track['id']}: Python {track['python']} not found")
        out[track["id"]] = {"python": python, "timeout": track.get("timeout") or server.RUN_TIMEOUT}
    return out


def lesson_tracks(course):
    """{путь урока относительно content/: id раздела} — для --fill, которому не нужна полная сборка."""
    return {rel: track["id"] for track in course["tracks"] for part in track["parts"] for rel in part["lessons"]}


def programs(data, only=""):
    """Перечисляет все выполняемые программы: примеры и решения задач уроков, примеры справочника.

    Возвращает список словарей {name, code, stdin, args, files, kind, block, test}; kind — "example"
    или "task". only — подстрока пути или id урока: остальные уроки пропускаются.
    """
    out = []
    for lid, lesson in data["lessons"].items():
        if only and only not in lid and only not in lesson["path"]:
            continue
        for i, b in enumerate(lesson["blocks"]):
            if b["type"] == "code" and b["run"]:
                out.append({"name": f"{lid}#{i}", "code": b["code"], "stdin": b["stdin"], "args": b["args"],
                            "files": lesson["files"], "kind": "example", "block": b, "track": lesson["track"]})
            elif b["type"] == "task":
                for t_i, t in enumerate(b["tests"]):
                    out.append({"name": f"{lid}/{b['id']} #{t_i + 1}", "code": b["solution"], "stdin": t["stdin"],
                                "args": t["args"], "files": b["files"], "kind": "task", "block": b, "test": t,
                                "track": lesson["track"]})
    for name, h, b in ref_blocks(data.get("ref", [])):
        if b["type"] == "code" and b["run"] and (not only or only in name or only in h["path"]):
            out.append({"name": name, "code": b["code"], "stdin": b["stdin"], "args": b["args"],
                        "files": {}, "kind": "example", "block": b, "track": h["track"]})
    return out


def last_error(stderr):
    """Имя исключения из последней строки traceback ("NameError") или пустая строка."""
    lines = [l for l in stderr.strip().splitlines() if l.strip()]
    m = re.match(r"([\w.]+)(?::|$)", lines[-1]) if lines else None
    return m.group(1).rsplit(".", 1)[-1] if m else ""


def check(data, only=""):
    """Выполняет все программы курса эталонным Python и Python COMPAT_VERSION, печатает ошибки.

    Проверяется: пример без error завершается с кодом 0 и пустым stderr, пример с error — нужным
    исключением; решение задачи проходит каждый тест и выполняет правила, заготовка — не проходит;
    обе версии Python дают одинаковые stdout, stderr и код завершения (кроме nondet; approx — с допуском).
    Раздел со своим Python (раздел AI, 3.14 с пакетами тех же версий, что в Pyodide) выполняется только им.
    Пишет web/tests/lesson-cases.json (вывод эталона — для сверки с Pyodide). Возвращает число ошибок.
    """
    sys.path.insert(0, str(ROOT))
    import server  # noqa: E402 — те же настройки запуска, что у сайта
    compat = find_compat_python()
    tracks = track_settings(data["course"])
    track_python = {t["id"]: t.get("python", "") for t in data["course"]["tracks"]}   # "3.14" у раздела AI
    print(f"reference: Python {server.VERSION} ({server.PYTHON})")
    print(f"compat:    Python {server.python_version(compat) if compat else 'NOT FOUND'} ({compat or '-'})")
    for tid, s in tracks.items():
        if s["python"]:
            print(f"track {tid}: only Python {server.python_version(s['python'])}, timeout {s['timeout']} s")
    progs = programs(data, only)
    failures = []

    def run_both(p):
        s = tracks[p["track"]]
        if s["python"]:            # раздел со своим эталоном: один запуск, без второй версии
            return p, server.run_python(p["code"], p["stdin"], p["args"], p["files"], python=s["python"],
                                        timeout=s["timeout"]), None
        # Разные PYTHONHASHSEED у двух версий: вывод, зависящий от порядка в set строк, разойдётся.
        ref = server.run_python(p["code"], p["stdin"], p["args"], p["files"], hashseed="0", timeout=s["timeout"])
        cmp = server.run_python(p["code"], p["stdin"], p["args"], p["files"], python=compat,
                                hashseed="12345", timeout=s["timeout"]) if compat else None
        return p, ref, cmp

    cases = []
    with ThreadPoolExecutor(WORKERS) as pool:
        for p, ref, cmp in pool.map(run_both, progs):
            b, name = p["block"], p["name"]

            def fail(msg):
                failures.append(name)
                print(f"FAIL {name}: {msg}")

            if not ref["ok"]:
                fail(ref["error"])
                continue
            if p["kind"] == "example":
                if b["error"]:
                    if ref["exitCode"] == 0:
                        fail("expected an error, but the program finished normally")
                    elif b["error"] != "any" and last_error(ref["stderr"]) != b["error"]:
                        fail(f"expected {b['error']}, got:\n{ref['stderr']}")
                elif ref["exitCode"] != 0 or ref["stderr"]:
                    fail(f"exit code {ref['exitCode']}, stderr:\n{ref['stderr']}")
            else:
                t = p["test"]
                if ref["exitCode"] != 0 or ref["stderr"]:
                    fail(f"solution: exit code {ref['exitCode']}, stderr:\n{ref['stderr']}")
                elif not same_output(normalize(ref["stdout"]), normalize(t["stdout"]), b["approx"]):
                    fail(f"expected\n{t['stdout']}got\n{ref['stdout']}")
            nondet = p["kind"] == "example" and b["nondet"]
            if cmp is not None and not nondet:
                if not cmp["ok"]:
                    fail(f"Python {COMPAT_VERSION}: {cmp['error']}")
                elif not (same_output(cmp["stdout"], ref["stdout"], b["approx"])
                          and comparable_stderr(cmp["stderr"]) == comparable_stderr(ref["stderr"])
                          and cmp["exitCode"] == ref["exitCode"]):
                    fail(f"Python {COMPAT_VERSION} differs from the reference:\n--- reference\n{ref['stdout']}{ref['stderr']}"
                         f"exit {ref['exitCode']}\n--- {COMPAT_VERSION}\n{cmp['stdout']}{cmp['stderr']}exit {cmp['exitCode']}")
            # Для страницы /tests/: approx — сравнивать с допуском, localOnly — пропустить (в Pyodide нет PyTorch),
            # python — версия, которой получен эталонный вывод.
            cases.append({"name": name, "code": p["code"], "stdin": p["stdin"], "args": p["args"],
                          "files": p["files"], "nondet": nondet, "approx": b["approx"], "localOnly": b["localOnly"],
                          "python": track_python[p["track"]],
                          "stdout": ref["stdout"], "stderr": ref["stderr"], "exitCode": ref["exitCode"]})

    # Правила задач и заготовки: правило должно отличать решение от заготовки.
    # Заготовки выполняются по WORKERS сразу, как и программы выше: по одной они занимали
    # заметную часть полной проверки. Сообщения печатает только главный поток, по порядку задач.
    tasks = []
    for lid, lesson in data["lessons"].items():
        if only and only not in lid and only not in lesson["path"]:
            continue
        for b in lesson["blocks"]:
            if b["type"] != "task":
                continue
            tasks.append((f"{lid}/{b['id']}", b, tracks[lesson["track"]]))
    with ThreadPoolExecutor(WORKERS) as pool:
        passed = pool.map(lambda item: starter_passes(server, item[1], item[2]), tasks)
        for (name, b, _), starter_ok in zip(tasks, passed):
            for text in broken_rules(b["rules"], b["solution"]):
                failures.append(name)
                print(f"FAIL {name}: the solution breaks the rule: {text}")
            if starter_ok:
                failures.append(name)
                print(f"FAIL {name}: the starter already passes all tests and rules")

    if not only:
        CASES.write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"wrote {CASES.relative_to(ROOT)}")
    print(f"check: {len(progs)} programs, {len(failures)} failures")
    return len(failures)


def starter_passes(server, task, settings):
    """True, если заготовка без правок проходит все тесты и правила задачи (так быть не должно).

    settings — настройки раздела из track_settings (Python и таймаут).
    """
    if broken_rules(task["rules"], task["starter"]):
        return False
    for t in task["tests"]:
        r = server.run_python(task["starter"], t["stdin"], t["args"], task["files"], python=settings["python"],
                              timeout=settings["timeout"])
        if not r["ok"] or r["exitCode"] != 0 or not same_output(normalize(r["stdout"]), normalize(t["stdout"]), task["approx"]):
            return False
    return True


def fill():
    """Помощник автора: заменяет ожидаемый вывод теста, записанный одной строкой '?',
    выводом эталонного решения. Результат обязательно просмотреть глазами."""
    sys.path.insert(0, str(ROOT))
    import server  # noqa: E402
    course = json.loads((CONTENT / "course.json").read_text(encoding="utf-8"))
    tracks, where = track_settings(course), lesson_tracks(course)
    for path in sorted(CONTENT.rglob("*.md")):
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if "stdout:\n?\n" not in text:
            continue
        lesson = parse_lesson(path)
        # Урок раздела AI заполняется его Python (3.14 с пакетами), остальные — эталоном.
        s = tracks.get(where.get(path.relative_to(CONTENT).as_posix(), ""), {"python": None, "timeout": server.RUN_TIMEOUT})
        for b in lesson["blocks"]:
            if b["type"] != "task" or not any(t["stdout"] == "?\n" for t in b["tests"]):
                continue
            start = text.index(f"id: {b['id']}\n")
            end = text.index("\n````", start)
            region = text[start:end]
            for t in b["tests"]:
                if t["stdout"] != "?\n":
                    continue
                r = server.run_python(b["solution"], t["stdin"], t["args"], b["files"], python=s["python"],
                                      timeout=s["timeout"])
                if not r["ok"] or r["exitCode"] != 0:
                    raise BuildError(f"{b['id']}: solution failed: {r.get('error') or r['stderr']}")
                out = normalize(r["stdout"])
                region = region.replace("stdout:\n?\n", "stdout:\n" + out + "\n", 1)
                print(f"filled {path.name} {b['id']}:\n{out}\n")
            text = text[:start] + region + text[end:]
        path.write_text(text, encoding="utf-8", newline="\n")


def main():
    """Разбирает ключи --fill, --check, --only и выполняет сборку; код выхода 1 — есть ошибки."""
    for stream in (sys.stdout, sys.stderr):
        try:
            # line_buffering: ход проверки виден сразу, даже если вывод направлен в файл.
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
        except (AttributeError, ValueError):
            pass
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    try:
        if "--fill" in sys.argv:
            fill()
        data = build()
    except BuildError as e:
        print("build error:", e)
        sys.exit(1)
    if "--check" in sys.argv:
        sys.exit(1 if check(data, only) else 0)


if __name__ == "__main__":
    main()
