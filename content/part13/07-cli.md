---
id: argparse-subprocess
title: Свои утилиты — argparse и subprocess
summary: Программа с параметрами командной строки; argparse — обязательные аргументы, ключи, типы, choices, флаги, готовая справка и сообщения об ошибках; подкоманды; код завершения и stderr; subprocess.run — запуск других программ, вывод, ошибки, таймаут; почему список, а не строка.
---

## Параметры вместо правки кода

Утилиту запускают много раз с разными данными: другой порт, другой файл. Менять для этого программу неудобно — параметры передают в командной строке:

```text
python convert.py log.bin --format csv -v
```

Всё, что после имени файла, лежит в списке `sys.argv` (строки). Разбирать его вручную долго, для этого есть модуль **`argparse`**:

```python args="log.bin --limit 200 -v"
import argparse

parser = argparse.ArgumentParser(description="Convert a machine log.")
parser.add_argument("file", help="log file to read")
parser.add_argument("-l", "--limit", type=float, default=100, help="alarm limit (default: 100)")
parser.add_argument("-f", "--format", choices=["csv", "json"], default="csv")
parser.add_argument("-v", "--verbose", action="store_true", help="print every step")
args = parser.parse_args()

print(args.file, args.limit, args.format, args.verbose)
```

- Имя **без дефиса** (`file`) — обязательный аргумент, его узнают по месту.
- Имя **с дефисами** (`--limit`) — ключ, он необязателен; `-l` — короткая запись.
- `type` превращает строку в число; подойдёт любая функция от строки, например `pathlib.Path`.
- `choices` — допустимые значения; `default` — если ключа нет.
- `action="store_true"` — флаг без значения: есть — `True`, нет — `False`.
- `nargs="+"` у аргумента — «один или больше», получится список.

## Справка и ошибки — даром

Ключ `-h` есть у программы сразу. Тексты берутся из `description` и `help`:

```python args="-h"
import argparse

parser = argparse.ArgumentParser(description="Convert a machine log.")
parser.add_argument("file", help="log file to read")
parser.add_argument("-l", "--limit", type=float, default=100, help="alarm limit (default: 100)")
parser.parse_args()
print("this line is not reached")
```

Неверный параметр тоже обрабатывается сам: сообщение, что не так, и конец программы.

```python args="log.bin --limit high" error
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("file")
parser.add_argument("--limit", type=float, default=100)
args = parser.parse_args()
print(args.limit)
```

Свою проверку подключают туда же: `parser.error("limit must be positive")` печатает сообщение в том же виде и завершает программу.

## Код завершения

Каждая программа, закончив, оставляет число — **код завершения**: `0` — всё хорошо, другое — ошибка (у `argparse` это 2). Его видят планировщик заданий, командный файл и другие программы. Поэтому утилита при неудаче не просто печатает «ошибка», а завершается через `sys.exit`, а сообщения об ошибках пишет в отдельный поток `stderr` — тогда они не попадут в файл с результатом:

```python args="missing.csv" error
import argparse
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    args = parser.parse_args()
    try:
        with open(args.file, encoding="utf-8") as f:
            print(len(f.readlines()), "lines")
    except FileNotFoundError:
        print("no such file:", args.file, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

`main` возвращает код, `sys.exit` отдаёт его системе — обычное устройство утилиты.

## Подкоманды

У программ вроде `git commit` и `git push` первое слово выбирает действие, и у каждого действия свои параметры. В `argparse` это `add_subparsers`:

```python
import argparse


def build_parser():
    parser = argparse.ArgumentParser(prog="press")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="poll the press")
    run.add_argument("--cycles", type=int, default=10)
    report = commands.add_parser("report", help="print the totals")
    report.add_argument("--day")
    return parser


parser = build_parser()
print(parser.parse_args(["run", "--cycles", "3"]))
print(parser.parse_args(["report"]))
```

`parse_args` принимает и свой список строк — так разбор параметров проверяют в тестах, не запуская программу заново.

## Запустить другую программу

Компилятор, конвертер, `git`, прошивальщик — их вызывает `subprocess.run`. Команда — **список**: программа и её аргументы по одному. Для примера запустим второй Python: путь к нему — в `sys.executable`.

```python local
import subprocess
import sys

command = [sys.executable, "-c", "print('hello from another program')"]
result = subprocess.run(command, capture_output=True, encoding="utf-8")
print("code:", result.returncode)
print("text:", result.stdout.strip())
```

`run` ждёт конца программы. `capture_output=True` собирает её вывод в `stdout` и `stderr`; без него она пишет прямо на экран. С `encoding` (или `text=True`) вывод — строка, без него — `bytes`. Программы Windows иногда печатают по-русски в кодировке `cp866`: увидели «кракозябры» — поменяйте `encoding`.

Ненулевой код сам по себе **не** вызывает исключения. Либо проверяйте `returncode`, либо просите `check=True`. А `timeout` не даст ждать вечно:

```python local
import subprocess
import sys

jobs = {
    "good": "print('done')",
    "bad": "import sys; print('no paper', file=sys.stderr); sys.exit(3)",
    "slow": "import time; time.sleep(30)",
}
for name, code in jobs.items():
    try:
        done = subprocess.run([sys.executable, "-c", code], capture_output=True,
                              encoding="utf-8", check=True, timeout=1.5)
        print(name, "->", done.stdout.strip())
    except subprocess.CalledProcessError as error:
        print(name, "-> code", error.returncode, error.stderr.strip())
    except subprocess.TimeoutExpired:
        print(name, "-> stopped: too long")
```

Если программы с таким именем нет, будет `FileNotFoundError`.

> [!WARNING]
> Не собирайте команду одной строкой с `shell=True`, если в ней есть что-то введённое пользователем: имя файла `a.txt & del *.*` станет второй командой. В списке каждый элемент — ровно один аргумент, и пробелы в именах тоже не мешают.

```quiz
? Как в argparse отличают обязательный аргумент от ключа?
+ имя ключа начинается с дефиса
- у ключа всегда есть type
- обязательный пишут большими буквами

? Какой код завершения означает успех?
= 0

? Что станет с `args.verbose`, если задано `action="store_true"`, а ключа в команде нет?
= False

? Программа, запущенная через `subprocess.run([...])` без `check`, закончилась с кодом 3. Что будет?
+ исключения нет, код лежит в returncode
- CalledProcessError
- вернётся None

? Почему команду передают списком?
+ каждый элемент — один аргумент, пробелы и знаки в нём не станут командой
- список работает быстрее
- строку нельзя передать вообще
```

## Практика

````task
id: py13-stats-cli
title: Утилита stats
---
Напишите утилиту: `numbers` — одно или больше чисел (`float`), ключ `--round N` (целое, по умолчанию 2), ключ `--unit` (строка, по умолчанию пустая) и флаг `--minmax`.

Печатает `mean: X`, округляя до N знаков, а с флагом — ещё `min: …` и `max: …` с тем же числом знаков. После числа, если единица задана, — пробел и единица. Если `--round` отрицателен — `parser.error(...)` (тесты этого не проверяют).
---starter
import argparse

parser = argparse.ArgumentParser(description="Mean of measurements.")
---solution
import argparse

parser = argparse.ArgumentParser(description="Mean of measurements.")
parser.add_argument("numbers", type=float, nargs="+")
parser.add_argument("--round", type=int, default=2)
parser.add_argument("--unit", default="")
parser.add_argument("--minmax", action="store_true")
args = parser.parse_args()
if args.round < 0:
    parser.error("--round must not be negative")


def show(name, value):
    print(f"{name}: {value:.{args.round}f} {args.unit}".rstrip())


show("mean", sum(args.numbers) / len(args.numbers))
if args.minmax:
    show("min", min(args.numbers))
    show("max", max(args.numbers))
---tests
args: 20.01 19.98 20.03
stdout:
mean: 20.01
===
args: 181 184 203.7 --unit C --minmax --round 1
stdout:
mean: 189.6 C
min: 181.0 C
max: 203.7 C
===
args: --round 0 5
stdout:
mean: 5
===
args: 0.5 --minmax --unit bar
stdout:
mean: 0.50 bar
min: 0.50 bar
max: 0.50 bar
---rules
require /add_argument/ Разберите параметры через argparse.
---hint
Список чисел: `parser.add_argument("numbers", type=float, nargs="+")`.
---hint
Число знаков подставляется в формат во вложенных скобках: `f"{value:.{args.round}f}"`.
````

````task
id: py13-run-checks
title: Запустить проверки
local: yes
---
В файле `check.py` — программа-проверка: ей передают размер, она печатает результат и завершается с кодом 0 (годен), 1 (брак) или другим (сбой, причина — в `stderr`).

На входе — размеры через пробел. Для каждого запустите `check.py` через `subprocess.run` тем же Python (`sys.executable`) и напечатайте `размер: ok`, `размер: reject` или `размер: failed (текст из stderr)`. В конце — `exit code: 0`, если все годны, иначе `exit code: 1`.
---file check.py
import sys

try:
    size = float(sys.argv[1])
except ValueError:
    print("not a number", file=sys.stderr)
    sys.exit(2)
print("size", size)
sys.exit(0 if 19.95 <= size <= 20.05 else 1)
---starter
import subprocess
import sys

sizes = input().split()
---solution
import subprocess
import sys

sizes = input().split()
all_good = True
for size in sizes:
    done = subprocess.run([sys.executable, "check.py", size], capture_output=True, encoding="utf-8")
    if done.returncode == 0:
        print(f"{size}: ok")
        continue
    all_good = False
    if done.returncode == 1:
        print(f"{size}: reject")
    else:
        print(f"{size}: failed ({done.stderr.strip()})")
print("exit code:", 0 if all_good else 1)
---tests
stdin: 20.01 20.3 2O.0
stdout:
20.01: ok
20.3: reject
2O.0: failed (not a number)
exit code: 1
===
stdin: 19.95 20.05
stdout:
19.95: ok
20.05: ok
exit code: 0
---rules
require /subprocess\.run/ Запускайте проверку через subprocess.run.
---hint
Команда: `[sys.executable, "check.py", size]`; результат — в `returncode` и `stderr`.
````
