---
id: pathlib
title: Пути и папки — pathlib
summary: Path — путь как объект; соединение оператором /; name, stem, suffix, parent; exists, is_file, is_dir; mkdir(parents, exist_ok); read_text и write_text; iterdir, glob и rglob — с sorted; stat().st_size; rename, unlink, rmdir; os.path в старом коде.
---

## Path

Путь к файлу — не просто строка: у него есть имя, расширение, родительская папка. Модуль `pathlib` представляет путь объектом `Path` с удобными свойствами. Папки соединяют оператором `/`:

```python
from pathlib import Path

p = Path("data") / "2026" / "report.final.txt"
print(p.as_posix())
print(p.name, p.stem, p.suffix)
print(p.parent.as_posix(), p.parent.name)
print(p.with_suffix(".csv").as_posix())
print(p.parts)
```

| Свойство | Значение для `data/2026/report.final.txt` |
|---|---|
| `name` | `report.final.txt` |
| `stem` | `report.final` — имя без последнего расширения |
| `suffix` | `.txt` |
| `parent` | `data/2026` |

`Path` сам использует разделитель системы: `print(p)` на Windows напечатает `data\2026\…`, а в Linux и в браузерном учебнике — `data/2026/…`. Поэтому пути собирают через `/` и `Path`, а не склейкой строк. `as_posix()` даёт запись с прямыми `/` на любой системе — так примеры этого урока печатают одинаково везде.

## Проверки и создание папок

```python
from pathlib import Path

folder = Path("archive") / "2026"
print(folder.exists())
folder.mkdir(parents=True, exist_ok=True)
print(folder.exists(), folder.is_dir(), folder.is_file())
folder.mkdir(parents=True, exist_ok=True)
print("second mkdir is fine")
```

`parents=True` создаёт и все недостающие папки по пути, `exist_ok=True` не считает ошибкой, если папка уже есть.

## Чтение и запись одной строкой

Для небольших файлов у `Path` есть короткие методы — они сами открывают и закрывают файл:

```python
from pathlib import Path

note = Path("notes") / "todo.txt"
note.parent.mkdir(exist_ok=True)
note.write_text("buy milk\ncall Ann\n", encoding="utf-8", newline="\n")
print(note.read_text(encoding="utf-8").splitlines())
print(note.stat().st_size, "bytes")
```

`stat().st_size` — размер файла в байтах. `newline="\n"` записывает переводы строк как есть: без него на Windows каждый `\n` в файле станет двумя байтами `\r\n` (урок 9.3), и размер будет другим.

## Содержимое папки

`iterdir()` перечисляет всё в папке, `glob("*.txt")` — подходящее под шаблон, `rglob` — то же во всех вложенных папках. Порядок, в котором система выдаёт файлы, **не гарантирован** — его сортируют:

```python
from pathlib import Path

base = Path("project")
for name in ["main.py", "README.md", "src/util.py", "src/data/table.csv", "tests/test_util.py"]:
    path = base / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# " + name + "\n", encoding="utf-8", newline="\n")

print(sorted(p.name for p in base.iterdir()))
print(sorted(p.name for p in base.glob("*.py")))
print(sorted(p.relative_to(base).as_posix() for p in base.rglob("*.py")))
total = sum(p.stat().st_size for p in base.rglob("*") if p.is_file())
print("total bytes:", total)
```

`relative_to(base)` — путь относительно папки, `as_posix()` — запись с прямыми `/` на любой системе.

## Переименовать и удалить

```python
from pathlib import Path

draft = Path("draft.txt")
draft.write_text("text\n", encoding="utf-8")
final = draft.rename("final.txt")
print(draft.exists(), final.exists(), final)
final.unlink()
print(final.exists())
final.unlink(missing_ok=True)
print("nothing to delete, no error")
```

`unlink` удаляет файл, `rmdir` — **пустую** папку. Удалённое так не попадает в корзину — будьте осторожны с путями.

## os.path в старом коде

До `pathlib` пути разбирали функциями `os.path` над строками. Они до сих пор встречаются в чужом коде:

```python
import os.path

path = os.path.join("data", "2026", "report.txt")
print(os.path.basename(path), os.path.splitext(path)[1])
print(os.path.dirname(path) == str(os.path.join("data", "2026")))
```

`os.path.join` ↔ `Path(...) / ...`, `basename` ↔ `.name`, `splitext` ↔ `.stem` и `.suffix`, `exists` ↔ `.exists()`.

```quiz
? Чему равно `Path("a/b/c.tar.gz").suffix`?
= .gz

? Чему равно `Path("a/b/c.txt").parent.name`?
= b

? Зачем `sorted` вокруг `glob`?
+ порядок файлов, который выдаёт система, не гарантирован
- glob возвращает файлы в случайном порядке специально
- иначе glob не работает

? Что делает `mkdir(parents=True, exist_ok=True)`?
+ создаёт папку со всеми недостающими родительскими и не падает, если она уже есть
- удаляет и создаёт папку заново
- создаёт только последнюю папку
```

## Практика

````task
id: py9-sort-files
title: Разложить по папкам
---
Программа создаёт в папке `inbox` несколько файлов. Разложите их по подпапкам по расширению (без точки, в нижнем регистре; файлы без расширения — в `other`) с помощью `rename`, а затем напечатайте содержимое `inbox`: для каждой подпапки по алфавиту — `папка: файл1, файл2` (файлы по алфавиту).
---starter
from pathlib import Path

inbox = Path("inbox")
inbox.mkdir(exist_ok=True)
for name in ["photo.JPG", "notes.txt", "song.mp3", "todo.txt", "Makefile", "cat.jpg"]:
    (inbox / name).write_text("x", encoding="utf-8")
---solution
from pathlib import Path

inbox = Path("inbox")
inbox.mkdir(exist_ok=True)
for name in ["photo.JPG", "notes.txt", "song.mp3", "todo.txt", "Makefile", "cat.jpg"]:
    (inbox / name).write_text("x", encoding="utf-8")

for path in sorted(inbox.iterdir()):
    if path.is_file():
        folder = inbox / (path.suffix[1:].lower() or "other")
        folder.mkdir(exist_ok=True)
        path.rename(folder / path.name)

for folder in sorted(p for p in inbox.iterdir() if p.is_dir()):
    files = sorted(f.name for f in folder.iterdir())
    print(f"{folder.name}: {', '.join(files)}")
---tests
stdout:
jpg: cat.jpg, photo.JPG
mp3: song.mp3
other: Makefile
txt: notes.txt, todo.txt
---rules
require /rename/ Move the files with rename.
---hint
`path.suffix[1:]` — расширение без точки; пустая строка значит, что расширения нет: `… or "other"`.
````

````task
id: py9-tree
title: Дерево папок
---
Программа создаёт папку `site` с файлами. Напечатайте её дерево: каждая папка и файл на своей строке с отступом в 2 пробела на уровень, папки с `/` в конце, в каждой папке сначала подпапки, потом файлы, всё по алфавиту. Напишите рекурсивную функцию `show(path, depth)`.
---starter
from pathlib import Path

for name in ["index.html", "css/main.css", "css/print.css", "img/logo.png", "img/icons/home.svg", "about.html"]:
    p = Path("site") / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("", encoding="utf-8")
---solution
from pathlib import Path

for name in ["index.html", "css/main.css", "css/print.css", "img/logo.png", "img/icons/home.svg", "about.html"]:
    p = Path("site") / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("", encoding="utf-8")


def show(path, depth):
    print("  " * depth + path.name + "/")
    children = list(path.iterdir())
    for d in sorted(c for c in children if c.is_dir()):
        show(d, depth + 1)
    for f in sorted(c for c in children if c.is_file()):
        print("  " * (depth + 1) + f.name)


show(Path("site"), 0)
---tests
stdout:
site/
  css/
    main.css
    print.css
  img/
    icons/
      home.svg
    logo.png
  about.html
  index.html
---rules
require /def show/ Write the recursive function show.
---hint
Функция печатает имя папки, затем вызывает себя для подпапок (с `depth + 1`) и печатает файлы (урок 6.6).
````
