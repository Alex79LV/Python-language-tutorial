---
id: match-case
title: Сопоставление с образцом: match
summary: match и case со значениями; несколько значений через |; образец _ для всего остального; захват значения в имя; условие-охранник if; когда match, а когда цепочка elif.
---

## match и case

Когда одну переменную сравнивают со многими **значениями**, цепочка `elif` получается однообразной: `if command == "start": … elif command == "stop": …`. В Python 3.10 появилась конструкция **`match`** — сопоставление с образцом:

```python stdin="stop"
command = input()
match command:
    case "start":
        print("Starting the engine")
    case "stop":
        print("Stopping")
    case "pause":
        print("Pausing")
    case _:
        print("Unknown command:", command)
```

Python сравнивает значение после `match` с образцами `case` **сверху вниз** и выполняет **первый** подходящий блок — как в цепочке `elif`. Образец `_` подходит к чему угодно — это «всё остальное», как `else`. Если ни один `case` не подошёл и `_` нет, ничего не выполняется. Схема — [match-case](#/flow/match).

## Несколько значений

Через `|` («или») в одном `case` перечисляют несколько значений:

```python stdin="Sat"
day = input()
match day:
    case "Sat" | "Sun":
        print("weekend")
    case "Mon" | "Tue" | "Wed" | "Thu" | "Fri":
        print("working day")
    case _:
        print("not a day:", day)
```

## Захват и охранник

Вместо значения в образце может стоять **имя**: оно подходит к любому значению и **запоминает** его. А после образца можно добавить условие `if` — **охранник** (*guard*): `case` сработает, только если и образец подошёл, и условие истинно:

```python stdin="7"
n = int(input())
match n:
    case 0:
        print("zero")
    case x if x < 0:
        print("negative:", x)
    case x if x % 2 == 0:
        print("even positive:", x)
    case x:
        print("odd positive:", x)
```

Одиночное имя в `case` (как `case x:`) подходит ко **всему** — поэтому его ставят последним, иначе следующие `case` никогда не сработают. Python это проверяет: `case x:` не на последнем месте без охранника — синтаксическая ошибка.

## Внимание: имя — не значение

Самая коварная ошибка с `match`: хотели сравнить с переменной, а написали её имя в образце. В образце имя без точки не сравнивает, а **захватывает** — подходит ко всему. Python замечает, что следующие `case` после такого образца недостижимы, и не запускает программу:

```python error="SyntaxError"
LIMIT = 10
value = 3
match value:
    case LIMIT:
        print("equal to LIMIT")
    case _:
        print("something else")
```

Сравнивать с переменной нужно охранником `if` (или через имя с точкой, например `case Color.RED:` — это будет в части 10):

```python stdin="10"
LIMIT = 10
value = int(input())
match value:
    case v if v == LIMIT:
        print("equal to LIMIT")
    case _:
        print("something else")
```

## match или elif

| Когда | Что выбрать |
|---|---|
| одна переменная, много конкретных значений (команды, коды, дни) | `match` |
| условия с диапазонами, разными переменными, `and`/`or` | `if`/`elif` |

Настоящая сила `match` — в **структурных** образцах: он умеет разбирать кортежи, списки и словари (`case [x, y]:`, `case {"name": name}:`). Такие образцы разобраны в уроке 5.3 «[Кортежи и распаковка](#/l/tuples)», после знакомства с коллекциями.

```quiz
? Что делает `case _:`?
+ подходит к любому значению — «всё остальное»
- ничего не делает
- проверяет, что значение пустое
> Как else в цепочке elif.

? Как в одном case перечислить несколько значений?
+ через |: case "Sat" | "Sun":
- через or: case "Sat" or "Sun":
- через запятую в скобках
> | — «или» в образцах.

? Что такое охранник в case?
+ условие if после образца: case сработает, только если оно истинно
- образец _
- ключевое слово match
> case x if x < 0:

? Что делает `case limit:`, если `limit` — переменная со значением 10?
+ подходит к любому значению и записывает его в limit
- сравнивает значение с 10
- вызывает ошибку
> Имя в образце захватывает, а не сравнивает.
```

## Практика

````task
id: py3-calculator
title: Калькулятор
---
В строке ввода — выражение из двух целых и операции через пробел: `12 / 5`. Операции: `+`, `-`, `*`, `/` (дробное, 2 знака), `//`, `%`, `**`. Выберите действие через `match`. При делении на ноль (для `/`, `//`, `%`) напечатайте `division by zero`, при неизвестной операции — `unknown operator OP`. Иначе — `= RESULT`.
---starter
a, op, b = input().split()
a, b = int(a), int(b)
---solution
a, op, b = input().split()
a, b = int(a), int(b)
match op:
    case "+":
        print("=", a + b)
    case "-":
        print("=", a - b)
    case "*":
        print("=", a * b)
    case "/" | "//" | "%" if b == 0:
        print("division by zero")
    case "/":
        print(f"= {a / b:.2f}")
    case "//":
        print("=", a // b)
    case "%":
        print("=", a % b)
    case "**":
        print("=", a ** b)
    case _:
        print("unknown operator", op)
---tests
stdin: 12 / 5
stdout:
= 2.40
===
stdin: 12 // 5
stdout:
= 2
===
stdin: 2 ** 10
stdout:
= 1024
===
stdin: 7 % 0
stdout:
division by zero
===
stdin: 3 ^ 4
stdout:
unknown operator ^
---rules
require /match\s/ Use match.
---hint
Деление на ноль удобно поймать одним `case "/" | "//" | "%" if b == 0:` **перед** обычными `case` этих операций.
````

````task
id: py3-traffic
title: Сигнал светофора
---
Во вводе — сигналы светофора по одному на строке, последняя строка — `off`. Для каждого сигнала напечатайте действие: `red` и `red+yellow` — `stop`, `green` — `go`, `yellow` — `prepare to stop`, `green blinking` — `hurry or stop`, любой другой — `broken: SIGNAL`. После `off` напечатайте `signals N` — сколько сигналов обработано (без `off`).
---starter
count = 0
---solution
count = 0
while True:
    signal = input()
    if signal == "off":
        break
    count += 1
    match signal:
        case "red" | "red+yellow":
            print("stop")
        case "green":
            print("go")
        case "yellow":
            print("prepare to stop")
        case "green blinking":
            print("hurry or stop")
        case _:
            print("broken:", signal)
print("signals", count)
---tests
stdin: red\nred+yellow\ngreen\ngreen blinking\nyellow\noff
stdout:
stop
stop
go
hurry or stop
prepare to stop
signals 5
===
stdin: blue\noff
stdout:
broken: blue
signals 1
---rules
require /case\s+_\s*:/ Handle the unknown signals with case _.
---hint
`while True` с `break` на `off` (урок 3.5), внутри — `match`.
````
