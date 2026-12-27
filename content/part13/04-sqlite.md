---
id: sqlite-log
title: Журнал в базе — sqlite3
summary: Когда CSV уже неудобен; база в одном файле; таблица, INSERT с подстановкой через ?, SELECT с условием и порядком; COUNT, AVG и GROUP BY; транзакция — всё или ничего, commit и with; строки с именами полей; почему нельзя вставлять значения f-строкой; закрывать соединение.
---

## Зачем база, если есть CSV

Журнал измерений удобно начать с CSV (урок 9.5). Неудобства приходят с объёмом: чтобы найти аварии за вчера, надо прочитать весь файл; чтобы исправить одну строку — переписать его целиком; если питание пропадёт во время записи, останется половина строки.

**SQLite** — база данных в **одном файле**, без сервера и установки: модуль `sqlite3` входит в Python. Данные лежат в таблицах, а запросы пишут на языке **SQL**.

> [!NOTE]
> В браузерном Python этого учебника модуля `sqlite3` нет. Примеры урока выполняются, когда сайт запущен командой `python server.py`.

## Создать таблицу и записать

```python local
import sqlite3

con = sqlite3.connect("log.db")
con.execute("""
    CREATE TABLE IF NOT EXISTS measurements (
        id INTEGER PRIMARY KEY,
        time TEXT NOT NULL,
        sensor TEXT NOT NULL,
        value REAL NOT NULL
    )
""")
rows = [
    ("2026-12-27 08:00", "oven", 181.5),
    ("2026-12-27 08:00", "water", 14.2),
    ("2026-12-27 08:10", "oven", 184.0),
    ("2026-12-27 08:20", "oven", 203.7),
]
con.executemany("INSERT INTO measurements (time, sensor, value) VALUES (?, ?, ?)", rows)
con.commit()

for row in con.execute("SELECT * FROM measurements"):
    print(row)
con.close()
```

- `connect` открывает файл, а если его нет — создаёт. Имя `":memory:"` даёт временную базу в памяти, удобную для проб и тестов.
- Столбцы: `TEXT` — строка, `INTEGER` — целое, `REAL` — дробное, `BLOB` — байты. `NOT NULL` запрещает пустое значение.
- `INTEGER PRIMARY KEY` — номер строки, SQLite ставит его сам.
- `execute` выполняет один запрос, `executemany` — один запрос для каждой строки списка.
- **`commit()` сохраняет изменения.** Без него после закрытия программы записей в файле не будет.
- Время удобно хранить текстом «год-месяц-день часы:минуты»: такие строки сортируются и сравниваются как даты.

## Найти и посчитать

`WHERE` выбирает строки, `ORDER BY` сортирует (`DESC` — по убыванию), `LIMIT` ограничивает число. Функции `COUNT`, `MIN`, `MAX`, `AVG`, `SUM` считают по группам, заданным в `GROUP BY`:

```python local
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE measurements (time TEXT, sensor TEXT, value REAL)")
con.executemany("INSERT INTO measurements VALUES (?, ?, ?)", [
    ("08:00", "oven", 181.5), ("08:00", "water", 14.2), ("08:10", "oven", 184.0),
    ("08:20", "oven", 203.7), ("08:20", "water", 15.0),
])

limit = 183
query = "SELECT time, value FROM measurements WHERE sensor = ? AND value > ? ORDER BY value DESC"
for time, value in con.execute(query, ("oven", limit)):
    print(time, value)

query = "SELECT sensor, COUNT(*), AVG(value), MAX(value) FROM measurements GROUP BY sensor ORDER BY sensor"
for sensor, count, average, highest in con.execute(query):
    print(f"{sensor:6} {count} {average:7.2f} {highest:7.1f}")

print(con.execute("SELECT MAX(value) FROM measurements").fetchone())
con.close()
```

Результат запроса перебирают в цикле; `fetchone()` возвращает одну строку (кортеж) или `None`, `fetchall()` — список всех. Даже одно число приходит кортежем: `(203.7,)`.

## Только через `?`

Значения передают **отдельно** от запроса, на места знаков `?`. Собирать запрос f-строкой нельзя:

```python local
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE tools (name TEXT, life INTEGER)")
con.executemany("INSERT INTO tools VALUES (?, ?)", [("drill 5", 120), ("mill 12", 80), ("O'Brien tap", 40)])

name = "x' OR '1'='1"                       # typed by a user
print("f-string:", con.execute(f"SELECT name FROM tools WHERE name = '{name}'").fetchall())
print("with ?:  ", con.execute("SELECT name FROM tools WHERE name = ?", (name,)).fetchall())
print(con.execute("SELECT life FROM tools WHERE name = ?", ("O'Brien tap",)).fetchone())
con.close()
```

В первом запросе введённый текст стал частью команды, и условие оказалось верным для всех строк. Это **SQL-инъекция**: так читают чужие данные. Знак `?` защищает и от неё, и от обычной кавычки в названии. Параметры — всегда кортеж или список, поэтому у одного значения стоит запятая: `(name,)`.

## Транзакция: всё или ничего

Партия деталей и её измерения должны записаться вместе. Группа изменений до `commit()` — **транзакция**: её либо сохраняют целиком, либо отменяют (`rollback`). Удобнее всего `with con:` — в конце блока он сохраняет, а при исключении отменяет:

```python local
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE parts (serial TEXT UNIQUE, size REAL)")

for batch in [[("A1", 20.01), ("A2", 19.98)], [("A3", 20.00), ("A1", 20.05)]]:
    try:
        with con:
            con.executemany("INSERT INTO parts VALUES (?, ?)", batch)
        print("saved", len(batch))
    except sqlite3.IntegrityError as error:
        print("cancelled:", error)
print(con.execute("SELECT serial FROM parts ORDER BY serial").fetchall())
con.close()
```

`UNIQUE` запрещает повтор. Во второй партии номер `A1` уже занят, поэтому не записалась **вся** партия, и `A3` тоже.

> [!WARNING]
> `with con:` управляет транзакцией, но **не закрывает** соединение. Закрывайте его сами (`con.close()`) или через `with closing(sqlite3.connect(...)) as con:` из модуля `contextlib`.

Транзакции нужны и для скорости: каждый `commit` ждёт, пока данные попадут на диск. Тысяча вставок в одной транзакции намного быстрее тысячи отдельных.

## Поля по именам

С `row_factory = sqlite3.Row` к полям обращаются по имени — перестановка столбцов в запросе уже ничего не сломает:

```python local
import sqlite3
from contextlib import closing

with closing(sqlite3.connect(":memory:")) as con:
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE alarms (time TEXT, code INTEGER, message TEXT)")
    with con:
        con.execute("INSERT INTO alarms VALUES (?, ?, ?)", ("08:21", 17, "oven too hot"))
    row = con.execute("SELECT * FROM alarms").fetchone()
    print(row["code"], row["message"])
    print(dict(row))
```

Изменяют строки запросом `UPDATE alarms SET message = ? WHERE code = ?`, удаляют — `DELETE FROM alarms WHERE time < ?`. Без `WHERE` оба действуют на **все** строки.

```quiz
? Что нужно вызвать, чтобы вставленные строки сохранились в файле?
+ commit() (или писать внутри with con:)
- fetchall()
- ничего

? Почему значения передают через `?`, а не f-строкой?
+ иначе введённый текст может стать частью команды SQL
- f-строки не работают с числами
- так короче

? Что вернёт `con.execute("SELECT COUNT(*) FROM t").fetchone()` для трёх строк?
= (3,)
> Строка результата — кортеж, даже с одним полем.

? Внутри `with con:` третья вставка из пяти вызвала исключение. Сколько строк сохранится?
= 0

? Закроет ли `with con:` соединение?
+ нет, он только сохраняет или отменяет транзакцию
- да
```

## Практика

````task
id: py13-alarm-report
title: Частые аварии
local: yes
---
На вход подаётся журнал: строки `время;код;длительность` (длительность в минутах, целая). Запишите их в таблицу базы `":memory:"` и **запросом SQL** получите для каждого кода число аварий и суммарный простой. Порядок — по простою от большего к меньшему, при равенстве — по коду. Напечатайте строки вида `code 17: 3 times, 25 min`.

Затем напечатайте `longest: ` и время самой долгой аварии (если таких несколько — самой ранней).
---starter
import sqlite3
import sys

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE alarms (time TEXT, code INTEGER, minutes INTEGER)")
rows = [line.strip().split(";") for line in sys.stdin]
---solution
import sqlite3
import sys

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE alarms (time TEXT, code INTEGER, minutes INTEGER)")
rows = [line.strip().split(";") for line in sys.stdin]
with con:
    con.executemany("INSERT INTO alarms VALUES (?, ?, ?)", rows)

query = """
    SELECT code, COUNT(*), SUM(minutes) AS total FROM alarms
    GROUP BY code ORDER BY total DESC, code
"""
for code, count, total in con.execute(query):
    print(f"code {code}: {count} times, {total} min")
row = con.execute("SELECT time FROM alarms ORDER BY minutes DESC, time LIMIT 1").fetchone()
print("longest:", row[0])
con.close()
---tests
stdin: 08:10;17;5\n09:00;3;40\n10:30;17;12\n13:05;17;8\n
stdout:
code 3: 1 times, 40 min
code 17: 3 times, 25 min
longest: 09:00
===
stdin: 08:00;9;10\n09:00;2;10\n
stdout:
code 2: 1 times, 10 min
code 9: 1 times, 10 min
longest: 08:00
===
stdin: 23:59;101;1\n
stdout:
code 101: 1 times, 1 min
longest: 23:59
---rules
require /GROUP\s+BY|execute/ Считайте запросом SQL, а не словарём.
---hint
`SELECT code, COUNT(*), SUM(minutes) AS total … GROUP BY code ORDER BY total DESC, code`.
---hint
Самая долгая: `ORDER BY minutes DESC, time LIMIT 1` и `fetchone()`.
````

````task
id: py13-batch-import
title: Партия целиком
local: yes
---
Напишите `save_batch(con, rows)`: она вставляет строки `(serial, size)` в таблицу `parts` **одной транзакцией** и возвращает `True`; если база отказала (`sqlite3.IntegrityError`: повтор номера или размер не больше нуля) — не должна сохраниться ни одна строка партии, а функция возвращает `False`.

Каждая строка ввода — партия: `номер=размер` через пробел. Для каждой напечатайте `saved` или `rejected`, в конце — число деталей в таблице и их средний размер с тремя знаками (или `empty`).
---starter
import sqlite3
import sys

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE parts (serial TEXT UNIQUE, size REAL CHECK (size > 0))")


def save_batch(con, rows):
    pass
---solution
import sqlite3
import sys

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE parts (serial TEXT UNIQUE, size REAL CHECK (size > 0))")


def save_batch(con, rows):
    try:
        with con:
            con.executemany("INSERT INTO parts VALUES (?, ?)", rows)
    except sqlite3.IntegrityError:
        return False
    return True


for line in sys.stdin:
    rows = []
    for item in line.split():
        serial, size = item.split("=")
        rows.append((serial, float(size)))
    print("saved" if save_batch(con, rows) else "rejected")
count, average = con.execute("SELECT COUNT(*), AVG(size) FROM parts").fetchone()
print(f"{count} parts, average {average:.3f}" if count else "empty")
con.close()
---tests
stdin: A1=20.01 A2=19.98\nA3=20.00 A1=20.05\nA3=20.02\n
stdout:
saved
rejected
saved
3 parts, average 20.003
===
stdin: B1=5 B2=0\n
stdout:
rejected
empty
===
stdin: C1=1.5\nC2=2.5 C3=-1\nC2=2.5\n
stdout:
saved
rejected
saved
2 parts, average 2.000
---hint
`with con:` внутри `try`, `except sqlite3.IntegrityError` — снаружи блока `with`.
---hint
`AVG` пустой таблицы — `None`: сначала проверьте число строк.
````
