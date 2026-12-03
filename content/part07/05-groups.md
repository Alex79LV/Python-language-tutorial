---
id: exception-groups
title: Группы исключений
summary: Когда ошибок несколько сразу — проверка всех полей формы, пачка задач; ExceptionGroup собирает исключения; except* обрабатывает каждый тип из группы отдельно; необработанное летит дальше; группа или первая ошибка.
---

## Несколько ошибок сразу

Обычное исключение сообщает об **одной** ошибке: функция останавливается на первой. Но иногда полезно собрать **все** проблемы — например, проверить всю форму и показать пользователю все неверные поля, а не по одному за попытку. Для этого есть группа исключений `ExceptionGroup`: сообщение и список исключений внутри.

```python
def validate(form):
    errors = []
    if not form.get("name"):
        errors.append(ValueError("name is empty"))
    if "@" not in form.get("email", ""):
        errors.append(ValueError("email has no @"))
    if not isinstance(form.get("age"), int):
        errors.append(TypeError("age must be an integer"))
    if errors:
        raise ExceptionGroup("invalid form", errors)
    return "form ok"


try:
    print(validate({"name": "Ann", "email": "ann@example.com", "age": 25}))
    print(validate({"name": "", "email": "nobody", "age": "25"}))
except ExceptionGroup as group:
    print(group)
    for e in group.exceptions:
        print(" -", type(e).__name__, e)
```

`str(group)` показывает сообщение и число исключений, а `group.exceptions` — кортеж самих исключений.

## except*

`except*` (со звёздочкой) разбирает группу **по типам**: каждый блок получает подгруппу только своих исключений. Выполняются **все** подходящие блоки, а не только первый, как у обычного `except`:

```python
def validate(form):
    errors = []
    if not form.get("name"):
        errors.append(ValueError("name is empty"))
    if "@" not in form.get("email", ""):
        errors.append(ValueError("email has no @"))
    if not isinstance(form.get("age"), int):
        errors.append(TypeError("age must be an integer"))
    if errors:
        raise ExceptionGroup("invalid form", errors)
    return "form ok"


try:
    validate({"name": "", "email": "nobody", "age": "25"})
except* ValueError as group:
    print("value problems:", [str(e) for e in group.exceptions])
except* TypeError as group:
    print("type problems:", [str(e) for e in group.exceptions])
```

Исключения, которые не подошли ни к одному `except*`, летят дальше — тоже группой:

```python error
try:
    raise ExceptionGroup("batch", [ValueError("bad value"), KeyError("missing")])
except* ValueError as group:
    print("handled:", group.exceptions)
```

`KeyError` никто не обработал — он вылетел наружу в группе, и traceback показывает её дерево.

## Где это бывает

- **Пачка независимых задач**: каждую выполняют, ошибки копят и в конце сообщают обо всех.
- **Параллельные задачи** (`asyncio.TaskGroup`, потоки): несколько задач могут упасть одновременно — для этого группы и появились (Python 3.11).
- **Проверка данных**: все ошибки формы, файла настроек, строки таблицы.

```python
def run_all(tasks):
    errors = []
    for name, func in tasks:
        try:
            print(name, "->", func())
        except Exception as e:
            e.add_note(f"in task {name!r}")
            errors.append(e)
    if errors:
        raise ExceptionGroup(f"{len(errors)} of {len(tasks)} tasks failed", errors)


tasks = [("sum", lambda: sum([1, 2, 3])), ("div", lambda: 1 / 0), ("idx", lambda: [][1]), ("len", lambda: len("abc"))]
try:
    run_all(tasks)
except* ZeroDivisionError as g:
    print("math:", [e.__notes__[0] for e in g.exceptions])
except* IndexError as g:
    print("index:", [e.__notes__[0] for e in g.exceptions])
```

Заметки (`add_note`, урок 7.4) хранятся в списке `__notes__` исключения — по ним видно, в какой задаче случилась ошибка.

Если ошибка одна и после неё продолжать бессмысленно, группы не нужны — хватит обычного `raise`.

```quiz
? Чем `except*` отличается от `except`?
+ разбирает группу по типам, и могут выполниться несколько блоков
- ловит все исключения
- работает быстрее

? Что произойдёт с исключениями группы, которые не подошли ни к одному `except*`?
+ полетят дальше в виде группы
- пропадут
- будут напечатаны и программа продолжится

? Где хранятся исключения группы?
+ в атрибуте exceptions
- в сообщении
- в __notes__
```

## Практика

````task
id: py7-validate-rows
title: Проверка строк таблицы
---
Напишите `check_rows(rows)`: каждая строка — `"имя,возраст"`. Ошибки: нет запятой — `ValueError("row N: no comma")`; возраст не число — `ValueError("row N: bad age")`; возраст вне 0–150 — `ValueError("row N: age out of range")`. Пустое имя — `KeyError("row N: empty name")`. Нумерация строк с 1. Функция возвращает список кортежей `(имя, возраст)` для хороших строк, а если были ошибки — вызывает `ExceptionGroup("bad rows", ошибки)`. Программа обрабатывает группу через `except*`.
---starter
def check_rows(rows):
    pass


for rows in [["Ann,25", "Ben,31"], ["Ann,25", "Bob", ",40", "Cid,x", "Dan,200"]]:
    try:
        print(check_rows(rows))
    except* ValueError as g:
        for e in g.exceptions:
            print("value:", e)
    except* KeyError as g:
        for e in g.exceptions:
            print("key:", e.args[0])
---solution
def check_rows(rows):
    good = []
    errors = []
    for i, row in enumerate(rows, 1):
        name, sep, age_text = row.partition(",")
        if not sep:
            errors.append(ValueError(f"row {i}: no comma"))
            continue
        if not name:
            errors.append(KeyError(f"row {i}: empty name"))
            continue
        try:
            age = int(age_text)
        except ValueError:
            errors.append(ValueError(f"row {i}: bad age"))
            continue
        if not 0 <= age <= 150:
            errors.append(ValueError(f"row {i}: age out of range"))
            continue
        good.append((name, age))
    if errors:
        raise ExceptionGroup("bad rows", errors)
    return good


for rows in [["Ann,25", "Ben,31"], ["Ann,25", "Bob", ",40", "Cid,x", "Dan,200"]]:
    try:
        print(check_rows(rows))
    except* ValueError as g:
        for e in g.exceptions:
            print("value:", e)
    except* KeyError as g:
        for e in g.exceptions:
            print("key:", e.args[0])
---tests
stdout:
[('Ann', 25), ('Ben', 31)]
value: row 2: no comma
value: row 4: bad age
value: row 5: age out of range
key: row 3: empty name
---rules
require /ExceptionGroup\(/ Collect the errors into an ExceptionGroup.
---hint
Не вызывайте исключения сразу — складывайте их в список и переходите к следующей строке (`continue`). `e.args[0]` — сообщение без кавычек, которые `str()` добавляет к `KeyError`.
````
