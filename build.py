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

Запуск:
    python build.py                  # пишет web/content.js
    python build.py --fill           # сначала заполняет "?" в тестах выводом эталонного решения
    python build.py --check          # выполняет все примеры и решения эталонным Python (3.15)
                                     # и Python 3.14 (версия Pyodide), сверяет тесты и выводы двух версий,
                                     # пишет web/tests/lesson-cases.json для страницы /tests/
    python build.py --check --only part01   # только уроки, путь или id которых содержит part01
"""

import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "web" / "content.js"
CASES = ROOT / "web" / "tests" / "lesson-cases.json"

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
    if not task["tests"]:
        raise BuildError(f"{path}: task {task['id']} has no tests")
    return task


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
                           "error": "any" if err is True else err, "nondet": bool(opts.get("nondet"))})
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


def check_names(lessons):
    """id задач не повторяются, ссылки #/l/<id> ведут на существующие уроки. Нарушение — BuildError."""
    seen = {}
    for lid, lesson in lessons.items():
        for b in lesson["blocks"]:
            for link in re.findall(r"#/l/([\w-]+)", b.get("text", "")):
                if link not in lessons:
                    raise BuildError(f"{lid}: link to an unknown lesson #/l/{link}")
            if b["type"] == "task":
                if b["id"] in seen:
                    raise BuildError(f"task id {b['id']} is used in {seen[b['id']]} and {lid}")
                seen[b["id"]] = lid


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
                lessons[lesson["id"]] = lesson
                ids.append(lesson["id"])
            part["lessons"] = ids
    check_names(lessons)
    course["pythonVersion"] = COMPAT_VERSION
    data = {"course": course, "lessons": lessons}
    js = "// Generated by build.py — do not edit.\nwindow.COURSE_DATA = " + \
         json.dumps(data, ensure_ascii=False, indent=1) + ";\n"
    OUT.write_text(js, encoding="utf-8", newline="\n")
    ntask = sum(1 for l in lessons.values() for b in l["blocks"] if b["type"] == "task")
    print(f"content.js: {len(lessons)} lessons, {ntask} tasks")
    return data


def normalize(s):
    """Вывод для сравнения с ожидаемым: без пробелов в концах строк и пустых строк в конце."""
    return "\n".join(line.rstrip() for line in s.replace("\r\n", "\n").rstrip("\n").split("\n"))


def find_compat_python():
    """Путь к Python COMPAT_VERSION для --check: переменная PYTUT_PYTHON_COMPAT или запускатель py -3.14.

    Возвращает None, если такого интерпретатора нет (тогда --check предупреждает и проверяет только эталон).
    """
    if os.environ.get("PYTUT_PYTHON_COMPAT"):
        return os.environ["PYTUT_PYTHON_COMPAT"]
    try:
        r = subprocess.run(["py", f"-{COMPAT_VERSION}", "-c", "import sys; print(sys.executable)"],
                           capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def programs(data, only=""):
    """Перечисляет все выполняемые программы курса: примеры и решения задач на каждом тесте.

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
                            "files": lesson["files"], "kind": "example", "block": b})
            elif b["type"] == "task":
                for t_i, t in enumerate(b["tests"]):
                    out.append({"name": f"{lid}/{b['id']} #{t_i + 1}", "code": b["solution"], "stdin": t["stdin"],
                                "args": t["args"], "files": b["files"], "kind": "task", "block": b, "test": t})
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
    обе версии Python дают одинаковые stdout, stderr и код завершения (кроме nondet).
    Пишет web/tests/lesson-cases.json (вывод эталона — для сверки с Pyodide). Возвращает число ошибок.
    """
    sys.path.insert(0, str(ROOT))
    import server  # noqa: E402 — те же настройки запуска, что у сайта
    compat = find_compat_python()
    print(f"reference: Python {server.VERSION} ({server.PYTHON})")
    print(f"compat:    Python {server.python_version(compat) if compat else 'NOT FOUND'} ({compat or '-'})")
    progs = programs(data, only)
    failures = []

    def run_both(p):
        # Разные PYTHONHASHSEED у двух версий: вывод, зависящий от порядка в set строк, разойдётся.
        ref = server.run_python(p["code"], p["stdin"], p["args"], p["files"], hashseed="0")
        cmp = server.run_python(p["code"], p["stdin"], p["args"], p["files"], python=compat,
                                hashseed="12345") if compat else None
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
                elif normalize(ref["stdout"]) != normalize(t["stdout"]):
                    fail(f"expected\n{t['stdout']}got\n{ref['stdout']}")
            nondet = p["kind"] == "example" and b["nondet"]
            if cmp is not None and not nondet:
                if not cmp["ok"]:
                    fail(f"Python {COMPAT_VERSION}: {cmp['error']}")
                elif (cmp["stdout"], cmp["stderr"], cmp["exitCode"]) != (ref["stdout"], ref["stderr"], ref["exitCode"]):
                    fail(f"Python {COMPAT_VERSION} differs from the reference:\n--- reference\n{ref['stdout']}{ref['stderr']}"
                         f"exit {ref['exitCode']}\n--- {COMPAT_VERSION}\n{cmp['stdout']}{cmp['stderr']}exit {cmp['exitCode']}")
            cases.append({"name": name, "code": p["code"], "stdin": p["stdin"], "args": p["args"],
                          "files": p["files"], "nondet": nondet, "stdout": ref["stdout"],
                          "stderr": ref["stderr"], "exitCode": ref["exitCode"]})

    # Правила задач и заготовки: правило должно отличать решение от заготовки.
    for lid, lesson in data["lessons"].items():
        if only and only not in lid and only not in lesson["path"]:
            continue
        for b in lesson["blocks"]:
            if b["type"] != "task":
                continue
            name = f"{lid}/{b['id']}"
            for text in broken_rules(b["rules"], b["solution"]):
                failures.append(name)
                print(f"FAIL {name}: the solution breaks the rule: {text}")
            if starter_passes(server, b):
                failures.append(name)
                print(f"FAIL {name}: the starter already passes all tests and rules")

    if not only:
        CASES.write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"wrote {CASES.relative_to(ROOT)}")
    print(f"check: {len(progs)} programs, {len(failures)} failures")
    return len(failures)


def starter_passes(server, task):
    """True, если заготовка без правок проходит все тесты и правила задачи (так быть не должно)."""
    if broken_rules(task["rules"], task["starter"]):
        return False
    for t in task["tests"]:
        r = server.run_python(task["starter"], t["stdin"], t["args"], task["files"])
        if not r["ok"] or r["exitCode"] != 0 or normalize(r["stdout"]) != normalize(t["stdout"]):
            return False
    return True


def fill():
    """Помощник автора: заменяет ожидаемый вывод теста, записанный одной строкой '?',
    выводом эталонного решения. Результат обязательно просмотреть глазами."""
    sys.path.insert(0, str(ROOT))
    import server  # noqa: E402
    for path in sorted(CONTENT.rglob("*.md")):
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if "stdout:\n?\n" not in text:
            continue
        lesson = parse_lesson(path)
        for b in lesson["blocks"]:
            if b["type"] != "task" or not any(t["stdout"] == "?\n" for t in b["tests"]):
                continue
            start = text.index(f"id: {b['id']}\n")
            end = text.index("\n````", start)
            region = text[start:end]
            for t in b["tests"]:
                if t["stdout"] != "?\n":
                    continue
                r = server.run_python(b["solution"], t["stdin"], t["args"], b["files"])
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
            stream.reconfigure(encoding="utf-8", errors="replace")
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
