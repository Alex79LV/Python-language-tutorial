---
id: monitor-project
title: Проект — монитор участка
summary: Программа из нескольких файлов — опрос модели прибора в потоке, очередь, журнал в SQLite, отчёт, команды run и report; почему слои разделены; окружение venv и пакеты pip; requirements.txt; сборка exe через PyInstaller; чем проверить программу до настоящего прибора.
---

## Что строим

Соберём всё из этой части в одну программу. Она опрашивает печь, пишет показания и аварии в базу и печатает отчёт:

```text
python monitor.py run --cycles 6 --limit 200
python monitor.py report
```

| Файл | Отвечает за | Не знает о |
|---|---|---|
| `oven.py` | связь: запрос, проверка ответа, числа | базе и командах |
| `storage.py` | таблицы и запросы SQL | приборе и потоках |
| `monitor.py` | потоки, очередь, командная строка | байтах и SQL |

Такое разделение окупается быстро: прибор другой марки — меняется только `oven.py`, а базу и отчёт можно проверить без прибора.

## Связь

Модель печи отвечает пакетом: метка `aa`, температура в десятых долях (`h`, старший байт первым), XOR байтов температуры. Четвёртый ответ приходит испорченным — помехи бывают и в жизни.

```file oven.py
import struct


class OvenError(Exception):
    """No valid answer from the oven."""


class FakeOven:
    """A model of the oven: gives prepared temperatures one by one."""

    def __init__(self, temperatures, broken=()):
        self.temperatures = temperatures
        self.broken = broken                  # numbers of damaged answers
        self.count = 0

    def ask(self):
        value = self.temperatures[self.count % len(self.temperatures)]
        self.count += 1
        body = struct.pack(">h", round(value * 10))
        check = body[0] ^ body[1]
        if self.count in self.broken:
            check ^= 0x40
        return b"\xaa" + body + bytes([check])


def read_temperature(port):
    answer = port.ask()
    if len(answer) != 4 or answer[0] != 0xAA:
        raise OvenError("no answer")
    if answer[1] ^ answer[2] != answer[3]:
        raise OvenError("damaged answer")
    return struct.unpack(">h", answer[1:3])[0] / 10
```

```python
from oven import FakeOven, OvenError, read_temperature

port = FakeOven([181.5, -4.0, 203.7], broken=[2])
for _ in range(3):
    try:
        print(read_temperature(port))
    except OvenError as error:
        print("error:", error)
```

## Хранение

```file storage.py
import sqlite3


class Storage:
    def __init__(self, path):
        self.con = sqlite3.connect(path)
        self.con.execute("CREATE TABLE IF NOT EXISTS temperature (cycle INTEGER, value REAL)")
        self.con.execute("CREATE TABLE IF NOT EXISTS alarms (cycle INTEGER, message TEXT)")

    def __enter__(self):
        return self

    def __exit__(self, *details):
        self.con.close()

    def add_value(self, cycle, value):
        with self.con:
            self.con.execute("INSERT INTO temperature VALUES (?, ?)", (cycle, value))

    def add_alarm(self, cycle, message):
        with self.con:
            self.con.execute("INSERT INTO alarms VALUES (?, ?)", (cycle, message))

    def totals(self):
        """Return (number of values, mean, maximum); mean and maximum may be None."""
        return self.con.execute("SELECT COUNT(*), AVG(value), MAX(value) FROM temperature").fetchone()

    def alarms(self):
        return self.con.execute("SELECT cycle, message FROM alarms ORDER BY cycle").fetchall()
```

Каждая запись — своя транзакция: если компьютер выключат, пропадёт самое большее одно показание. `Storage` — контекстный менеджер (урок 11.4), поэтому база закроется и при ошибке.

## Главная программа

```python local
import argparse
import queue
import sys
import threading

from oven import FakeOven, OvenError, read_temperature
from storage import Storage


def poll(port, cycles, pause, box, stop):
    """The thread of the device: only it talks to the port."""
    try:
        for cycle in range(1, cycles + 1):
            if stop.is_set():
                break
            try:
                box.put((cycle, "value", read_temperature(port)))
            except OvenError as error:
                box.put((cycle, "error", str(error)))
            stop.wait(pause)
    finally:
        box.put(None)


def run(args):
    port = FakeOven([181.5, 184.0, 203.7, 190.2, 188.8], broken=[4])
    box, stop = queue.Queue(), threading.Event()
    thread = threading.Thread(target=poll, args=(port, args.cycles, args.pause, box, stop))
    with Storage(args.db) as storage:
        thread.start()
        try:
            while (message := box.get()) is not None:
                cycle, kind, content = message
                if kind == "error":
                    storage.add_alarm(cycle, content)
                    continue
                storage.add_value(cycle, content)
                if content > args.limit:
                    storage.add_alarm(cycle, f"too hot: {content}")
        except KeyboardInterrupt:
            print("stopping", file=sys.stderr)
        finally:
            stop.set()
            thread.join()
    return 0


def report(args):
    with Storage(args.db) as storage:
        count, mean, highest = storage.totals()
        if not count:
            print("no data", file=sys.stderr)
            return 1
        print(f"values: {count}, mean: {mean:.1f}, max: {highest:.1f}")
        for cycle, message in storage.alarms():
            print(f"  cycle {cycle}: {message}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Oven monitor.")
    parser.add_argument("--db", default="oven.db")
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="poll the oven")
    run_parser.add_argument("--cycles", type=int, default=10)
    run_parser.add_argument("--limit", type=float, default=200)
    run_parser.add_argument("--pause", type=float, default=0.01)
    run_parser.set_defaults(action=run)
    commands.add_parser("report", help="print the totals").set_defaults(action=report)
    args = parser.parse_args(argv)
    return args.action(args)


print("code", main(["run", "--cycles", "6"]))
print("code", main(["report"]))
```

В настоящем файле `monitor.py` последние две строки заменяет обычное `if __name__ == "__main__": sys.exit(main())`; здесь мы вызвали обе команды сами, чтобы увидеть их подряд.

- `poll` общается только с портом, главный поток — только с базой, между ними очередь (урок 13.5).
- `finally: box.put(None)` — главный поток узнает о конце, даже если в опросе случилась непредвиденная ошибка.
- `KeyboardInterrupt` приходит по Ctrl+C: программа просит поток остановиться и закрывает базу.
- `set_defaults(action=run)` связывает подкоманду с функцией.
- Испорченный ответ записан как авария, а не как ноль градусов.

## До настоящего прибора

Подключать прибор стоит последним. Сначала всё проверяют на модели, и в первую очередь то, что на столе трудно получить нарочно: тишину, испорченный ответ, превышение, остановку посередине. Затем модель заменяют объектом с тем же методом `ask`, который работает с портом, и начинают с **одного чтения**.

## Окружение: venv и pip

Программе понадобился пакет, скажем `pyserial`. Если ставить пакеты в общий Python, однажды двум проектам потребуются разные версии. Поэтому каждому проекту делают своё **виртуальное окружение** — папку `.venv` со своими пакетами:

```text
python -m venv .venv                          создать (один раз)
.venv\Scripts\Activate.ps1                    включить в PowerShell
source .venv/bin/activate                     включить в Linux и macOS
python -m pip install pyserial                поставить пакет в него
python -m pip freeze > requirements.txt       записать пакеты и версии
python -m pip install -r requirements.txt     поставить те же на другом компьютере
```

Папку `.venv` не копируют и не кладут в git: внутри неё пути этого компьютера. Переносят код и `requirements.txt`, а окружение создают заново.

> [!NOTE]
> Если PowerShell отказывается выполнять `Activate.ps1`, окружение можно не включать: запускайте его Python напрямую — `.venv\Scripts\python.exe monitor.py report`.

> [!WARNING]
> `pip` ставит чужой код, и он выполняется с вашими правами. Сверяйте название пакета с официальной страницей: опечатка может привести к подделке с похожим именем. Последовательный порт — это `pyserial`, а не `serial`: пакет `serial` — другой.

## Один файл exe

На компьютере в цехе Python может не быть. **PyInstaller** собирает программу вместе с интерпретатором и пакетами:

```text
python -m pip install pyinstaller
python -m PyInstaller --onefile monitor.py
```

Готовый файл — `dist\monitor.exe`. Что нужно знать:

- собирают на той же системе, для которой программа: exe для Windows — в Windows;
- файл большой, а запускается медленнее скрипта: сначала он распаковывается во временную папку;
- антивирус иногда ложно срабатывает на такие файлы; тогда помогает сборка без `--onefile` — папкой;
- проверяют exe на **другом** компьютере, где Python нет: на своём легко не заметить забытый файл.

Если Python на месте есть, проще перенести папку с кодом и `requirements.txt`.

```quiz
? Почему модуль связи не должен знать о базе?
+ прибор можно заменить, не трогая хранение, и проверить части по отдельности
- иначе программа не запустится
- так меньше строк

? Пришёл пакет с неверной суммой. Что записать в журнал?
+ событие «испорченный ответ»
- ноль
- предыдущее значение, ничего не сообщая

? Как перенести окружение на другой компьютер?
+ скопировать requirements.txt и создать venv заново
- скопировать папку .venv
- отправить файл python.exe

? Каким пакетом pip ставят поддержку последовательного порта?
= pyserial

? Где проверять собранный exe?
+ на компьютере, где Python не установлен
- только на своём
- проверять не нужно
```

## Практика

````task
id: py13-monitor-limits
title: Авария с гистерезисом
---
Температура колеблется возле порога, и журнал заполняется десятками одинаковых аварий. Помогает **гистерезис**: авария начинается при значении **выше** `high`, а заканчивается, только когда оно опустится **ниже** `low`.

Напишите класс `Alarm(low, high)` с методом `update(value)`: он возвращает `"on"` в момент начала аварии, `"off"` в момент окончания, иначе `None`. Испорченный ответ (`None` вместо числа) состояние не меняет.

Ввод: `low high`, затем строка показаний; `x` — испорченный ответ. Напечатайте события `номер: on/off (значение)`, номера с 1; в конце — `active` или `normal`, а если испорченных ответов подряд было три и больше — ещё строку `sensor failure`.
---starter
class Alarm:
    def __init__(self, low, high):
        pass

    def update(self, value):
        pass


low, high = map(float, input().split())
values = [None if text == "x" else float(text) for text in input().split()]
---solution
class Alarm:
    def __init__(self, low, high):
        self.low = low
        self.high = high
        self.active = False

    def update(self, value):
        if value is None:
            return None
        if not self.active and value > self.high:
            self.active = True
            return "on"
        if self.active and value < self.low:
            self.active = False
            return "off"
        return None


low, high = map(float, input().split())
values = [None if text == "x" else float(text) for text in input().split()]
alarm = Alarm(low, high)
silent = longest = 0
for number, value in enumerate(values, start=1):
    event = alarm.update(value)
    if event:
        print(f"{number}: {event} ({value})")
    silent = silent + 1 if value is None else 0
    longest = max(longest, silent)
print("active" if alarm.active else "normal")
if longest >= 3:
    print("sensor failure")
---tests
stdin: 190 200\n180 199 201 199 202 195 189 191\n
stdout:
3: on (201.0)
7: off (189.0)
normal
===
stdin: 190 200\n200 201 x x 190 x x x\n
stdout:
2: on (201.0)
active
sensor failure
===
stdin: -5 0\nx x 1 -5 -6 x\n
stdout:
3: on (1.0)
5: off (-6.0)
normal
---hint
Авария продолжается между порогами: `value > high` проверяют, пока она не активна, `value < low` — пока активна.
---hint
Счётчик `silent` обнуляйте при каждом нормальном ответе, а в `longest` храните его наибольшее значение.
````

````task
id: py13-monitor-report
title: Отчёт по сменам
local: yes
---
Файл `make_db.py` создаёт базу `plant.db` с таблицей `log (time TEXT, machine TEXT, state TEXT, minutes INTEGER)`, где `state` — `run`, `idle` или `fault`. Напишите утилиту отчёта на `argparse`:

- `--machine NAME` — только один станок (по умолчанию все);
- `--worst` — напечатать только станок с наибольшей долей `fault`.

Для каждого станка по алфавиту печатайте `имя: run 75%, fault 10%` — доли минут от всего времени станка, до целых. С `--worst` — одну такую строку. Если станка нет — `no data`.
---file make_db.py
import sqlite3


def create(path):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE log (time TEXT, machine TEXT, state TEXT, minutes INTEGER)")
    con.executemany("INSERT INTO log VALUES (?, ?, ?, ?)", [
        ("08:00", "press", "run", 300), ("13:00", "press", "fault", 40), ("13:40", "press", "idle", 60),
        ("08:00", "lathe", "run", 380), ("14:20", "lathe", "idle", 20),
        ("08:00", "saw", "fault", 90), ("09:30", "saw", "run", 210), ("13:00", "saw", "fault", 60),
    ])
    con.commit()
    con.close()
---starter
import argparse
import sqlite3
from contextlib import closing

from make_db import create

create("plant.db")
---solution
import argparse
import sqlite3
from contextlib import closing

from make_db import create

create("plant.db")

parser = argparse.ArgumentParser(description="Machine time report.")
parser.add_argument("--machine")
parser.add_argument("--worst", action="store_true")
args = parser.parse_args()

query = """
    SELECT machine,
           100.0 * SUM(CASE WHEN state = 'run' THEN minutes ELSE 0 END) / SUM(minutes),
           100.0 * SUM(CASE WHEN state = 'fault' THEN minutes ELSE 0 END) / SUM(minutes)
    FROM log GROUP BY machine ORDER BY machine
"""
with closing(sqlite3.connect("plant.db")) as con:
    rows = con.execute(query).fetchall()
if args.machine:
    rows = [row for row in rows if row[0] == args.machine]
if args.worst and rows:
    rows = [max(rows, key=lambda row: row[2])]
for machine, run, fault in rows:
    print(f"{machine}: run {run:.0f}%, fault {fault:.0f}%")
if not rows:
    print("no data")
---tests
stdout:
lathe: run 95%, fault 0%
press: run 75%, fault 10%
saw: run 58%, fault 42%
===
args: --worst
stdout:
saw: run 58%, fault 42%
===
args: --machine press
stdout:
press: run 75%, fault 10%
===
args: --machine robot --worst
stdout:
no data
---hint
Проще всего запросить `SELECT machine, state, SUM(minutes) … GROUP BY machine, state` и сложить доли в словаре Python.
---hint
В одном запросе помогает `CASE`: `SUM(CASE WHEN state = 'run' THEN minutes ELSE 0 END)`.
````
