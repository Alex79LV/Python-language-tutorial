---
id: raise
title: raise — сообщить об ошибке
summary: raise создаёт исключение; проверка аргументов функции — ValueError и TypeError с понятным сообщением; ошибка «пролетает» через вызовы до ближайшего except; повторный raise после записи; raise ... from — цепочка причин; вернуть None или вызвать исключение.
---

## raise

Функция, которая получила неподходящие данные, не должна молча возвращать неверный результат. Она **сообщает** об ошибке инструкцией `raise` — создаёт исключение, как это делают встроенные функции:

```python error="ValueError"
def set_age(age):
    if age < 0 or age > 150:
        raise ValueError(f"age must be between 0 and 150, got {age}")
    return age


print(set_age(30))
print(set_age(-5))
```

После `raise` указывают объект исключения: тип и в скобках сообщение. Сообщение пишут так, чтобы по нему было понятно, **что** не так и **какое** значение пришло.

Какой тип выбрать:

| Тип | Когда |
|---|---|
| `ValueError` | тип правильный, значение неподходящее (возраст −5, пустой список) |
| `TypeError` | значение не того типа (строка вместо числа) |
| `KeyError`, `IndexError` | нет такого ключа или индекса |
| `RuntimeError` | что-то пошло не так, и ни один тип не подходит |

## Путь исключения

Исключение «пролетает» вверх по цепочке вызовов, пока не встретит подходящий `except`. Функции, через которые оно пролетело, прерываются. Поэтому проверять данные можно глубоко внутри, а решать, что делать с ошибкой, — там, где это известно:

```python
def parse_score(text):
    score = int(text)                         # may raise ValueError itself
    if not 0 <= score <= 100:
        raise ValueError(f"score out of range: {score}")
    return score


def average(texts):
    scores = [parse_score(t) for t in texts]
    return sum(scores) / len(scores)


for data in [["90", "80"], ["90", "abc"], ["90", "120"]]:
    try:
        print(data, "->", average(data))
    except ValueError as e:
        print(data, "-> error:", e)
```

`average` не знает об ошибках вообще — она просто пропускает их наверх, к коду, который решает, что показать пользователю.

## Перехватить и передать дальше

Иногда исключение нужно заметить (записать, освободить ресурс), но не обработать до конца. Пустой `raise` внутри `except` бросает **то же** исключение дальше:

```python error="ZeroDivisionError"
def risky(x):
    try:
        return 10 / x
    except ZeroDivisionError:
        print(f"log: risky({x}) failed")
        raise


print(risky(5))
print(risky(0))
```

## Цепочка причин

Когда одна ошибка становится причиной другой, их связывают `raise НоваяОшибка(...) from старая`. В traceback будут обе — с пояснением «прямой причиной стало...»:

```python error="ValueError"
def read_port(text):
    try:
        port = int(text)
    except ValueError as e:
        raise ValueError(f"invalid port setting: {text!r}") from e
    return port


read_port("80a")
```

Так вызывающий получает понятное сообщение своего уровня («неверный порт»), а исходная причина не теряется.

## None или исключение

Как функции сообщить «не получилось»? Два варианта:

- вернуть особое значение (`None`, `-1`) — как `str.find` (урок 4.4) или `dict.get`; подходит, когда «нет результата» — обычный исход, и вызывающий почти всегда это проверяет;
- вызвать исключение — как `str.index` или `int("abc")`; подходит, когда это ошибка, которую нельзя пропустить незамеченной.

Особое значение легко забыть проверить — и ошибка всплывёт далеко от места, где случилась (вспомните срез по `-1` в уроке 4.4). Исключение забыть нельзя: без обработки программа остановится и покажет, где.

```quiz
? Какой тип исключения подходит для `sqrt(-4)` в функции, работающей с вещественными числами?
+ ValueError
- TypeError
- KeyError
> Тип (число) правильный, значение — нет.

? Что делает пустой `raise` внутри `except`?
+ бросает перехваченное исключение дальше
- ничего
- создаёт новое пустое исключение

? Где будет обработано исключение, брошенное в функции, если в ней нет `try`?
+ в ближайшем подходящем except выше по цепочке вызовов
- нигде, программа всегда остановится
- в начале этой же функции

? Зачем `raise ... from e`?
+ сохранить исходную причину в новом исключении
- чтобы исключение не печаталось
- чтобы перехватить исключение
```

## Практика

````task
id: py7-validate-triangle
title: Проверка треугольника
---
Напишите функцию `triangle_area(a, b, c)`, которая возвращает площадь треугольника по формуле Герона (округлённую до 2 знаков). Если какая-то сторона не число (`int` или `float`) — `TypeError("sides must be numbers")`; если сторона не положительна — `ValueError("sides must be positive")`; если не выполнено неравенство треугольника — `ValueError("not a triangle")`. Программа перехватывает ошибки и печатает их тип и сообщение.
---starter
import math


def triangle_area(a, b, c):
    pass


for sides in [(3, 4, 5), (1, 1, 1), (1, 2, 3), (0, 4, 5), (3, "4", 5), (2.5, 2.5, 4)]:
    try:
        print(sides, triangle_area(*sides))
    except (TypeError, ValueError) as e:
        print(sides, f"{type(e).__name__}: {e}")
---solution
import math


def triangle_area(a, b, c):
    for side in (a, b, c):
        if not isinstance(side, (int, float)):
            raise TypeError("sides must be numbers")
    if min(a, b, c) <= 0:
        raise ValueError("sides must be positive")
    if a + b <= c or a + c <= b or b + c <= a:
        raise ValueError("not a triangle")
    s = (a + b + c) / 2
    return round(math.sqrt(s * (s - a) * (s - b) * (s - c)), 2)


for sides in [(3, 4, 5), (1, 1, 1), (1, 2, 3), (0, 4, 5), (3, "4", 5), (2.5, 2.5, 4)]:
    try:
        print(sides, triangle_area(*sides))
    except (TypeError, ValueError) as e:
        print(sides, f"{type(e).__name__}: {e}")
---tests
stdout:
(3, 4, 5) 6.0
(1, 1, 1) 0.43
(1, 2, 3) ValueError: not a triangle
(0, 4, 5) ValueError: sides must be positive
(3, '4', 5) TypeError: sides must be numbers
(2.5, 2.5, 4) 3.0
---rules
require /raise TypeError/ Raise TypeError for non-numbers.
require /raise ValueError/ Raise ValueError for bad values.
---hint
`isinstance(x, (int, float))` проверяет тип (урок 6.6). Сначала проверьте типы — иначе сравнение строки с нулём само вызовет `TypeError` с непонятным сообщением.
````

````task
id: py7-parse-time
title: Время с причиной
---
Напишите `parse_time(text)` для строки `ЧЧ:ММ`: возвращает число минут от полуночи. Любая проблема (нет `:`, не числа, часы вне 0–23, минуты вне 0–59) — `ValueError` с сообщением `bad time: '...'`; если причиной была ошибка `int`, свяжите её через `from`. Программа печатает сообщение и, если есть, тип причины (`e.__cause__`).
---starter
def parse_time(text):
    pass


for t in ["09:30", "23:59", "24:00", "7-15", "ab:cd", "12:60"]:
    try:
        print(t, parse_time(t))
    except ValueError as e:
        cause = type(e.__cause__).__name__ if e.__cause__ else "-"
        print(t, "error:", e, "| cause:", cause)
---solution
def parse_time(text):
    hours, sep, minutes = text.partition(":")
    if not sep:
        raise ValueError(f"bad time: {text!r}")
    try:
        h = int(hours)
        m = int(minutes)
    except ValueError as e:
        raise ValueError(f"bad time: {text!r}") from e
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(f"bad time: {text!r}")
    return h * 60 + m


for t in ["09:30", "23:59", "24:00", "7-15", "ab:cd", "12:60"]:
    try:
        print(t, parse_time(t))
    except ValueError as e:
        cause = type(e.__cause__).__name__ if e.__cause__ else "-"
        print(t, "error:", e, "| cause:", cause)
---tests
stdout:
09:30 570
23:59 1439
24:00 error: bad time: '24:00' | cause: -
7-15 error: bad time: '7-15' | cause: -
ab:cd error: bad time: 'ab:cd' | cause: ValueError
12:60 error: bad time: '12:60' | cause: -
---rules
require /from e/ Chain the int() error with raise ... from.
---hint
`raise ValueError(...) from e` записывает исходное исключение в `__cause__` нового.
````
