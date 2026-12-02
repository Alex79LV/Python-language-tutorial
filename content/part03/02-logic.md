---
id: logic
title: Логические операции
summary: and, or, not и их таблицы истинности; порядок действий; сокращённое вычисление; истинность чисел и строк; законы де Моргана; проверка диапазона и частые ошибки вроде x == 1 or 2.
---

## and, or, not

Сложные условия собирают из простых тремя словами:

| Операция | Истинна, когда | Пример |
|---|---|---|
| `a and b` | истинны **оба** | `age >= 18 and has_ticket` |
| `a or b` | истинно **хотя бы одно** | `day == "Sat" or day == "Sun"` |
| `not a` | `a` ложно | `not is_raining` |

```python
print("False and False:", False and False, "   False or False:", False or False)
print("False and True :", False and True, "   False or True :", False or True)
print("True  and False:", True and False, "   True  or False:", True or False)
print("True  and True :", True and True, "    True  or True :", True or True)
print("not True:", not True, "   not False:", not False)
```

Таблицу легко запомнить: `and` — «нужны оба», `or` — «хватит одного».

```python stdin="Sat\n11"
day = input()
hour = int(input())
weekend = day == "Sat" or day == "Sun"
if weekend and hour >= 10:
    print("Shop is open.")
elif not weekend and 8 <= hour < 20:
    print("Shop is open.")
else:
    print("Shop is closed.")
```

Удобно сохранять части сложного условия в переменные с понятными именами, как `weekend` выше: условие читается как фраза.

## Порядок действий

`not` выполняется раньше `and`, а `and` — раньше `or`. Сравнения выполняются раньше их всех. Поэтому `a or b and c` значит `a or (b and c)`:

```python
print(True or False and False)       # True or (False and False)
print((True or False) and False)
print(not 1 == 2)                    # not (1 == 2)
```

Если в условии есть и `and`, и `or`, ставьте скобки — так понятнее и вам, и читателю.

## Сокращённое вычисление

Python вычисляет логическое выражение **слева направо и останавливается**, как только ответ ясен: у `False and …` ответ — `False`, что бы ни стояло справа; у `True or …` — `True`. Правая часть тогда **не вычисляется**. Этим пользуются, чтобы сначала проверить, что вторую часть вообще можно считать:

```python stdin="0"
d = int(input())
if d != 0 and 100 / d > 5:
    print("big ratio")
else:
    print("d is zero or the ratio is small")
```

При `d = 0` деления не происходит: `d != 0` ложно, и до `100 / d` дело не доходит. Переставьте части — и при нуле будет `ZeroDivisionError`. Ход такого вычисления показан на блок-схеме [and / or short-circuit](#/flow/and-or).

## Истинность значений

В условии может стоять не только `True` или `False`. Любое значение Python умеет считать истинным или ложным: **ложны** `0`, `0.0`, пустая строка `""`, `None` (и пустые коллекции — часть 5), а всё остальное **истинно**. Проверить можно функцией `bool`:

```python
print(bool(0), bool(42), bool(-1))
print(bool(""), bool("no"), bool(" "))
```

```python stdin="Anna"
name = input()
if name:
    print("Hello,", name)
else:
    print("Name is empty.")
```

`if name:` — короткая запись «если строка не пустая». Сотрите имя в поле stdin, оставив пустую строку, и запустите снова. Строка `" "` (пробел) не пустая, поэтому истинна.

## Законы де Моргана

Как отрицать сложное условие? «Не (A и B)» — это «не A **или** не B»; «не (A или B)» — «не A **и** не B». Например, «x **не** в диапазоне от 1 до 10» — это `x < 1 or x > 10`:

```python
x = 15
print(not (1 <= x <= 10))
print(x < 1 or x > 10)
```

Обе строки дают одно и то же. Частая ошибка — отрицать части, забыв заменить `and` на `or`.

## Частая ошибка: x == 1 or 2

По-русски говорят «если x равен 1 или 2», и так и хочется написать `x == 1 or 2`. Но Python читает это как `(x == 1) or 2`, а `2` — истинное значение, поэтому условие **всегда** истинно:

```python
x = 5
print(x == 1 or 2)          # wrong: this is (x == 1) or 2
print(x == 1 or x == 2)     # right
print(x in (1, 2))          # also right: "x is one of"
```

Первая строка печатает даже не `True`, а `2`: `or` возвращает не `True`/`False`, а сам операнд, решивший дело, — и в `if` значение 2 считается истинным. Каждую часть нужно писать целиком: `x == 1 or x == 2`. Короче — оператор `in`: `x in (1, 2)` значит «x — одно из значений» (подробнее о `in` — в частях 4 и 5).

```quiz
? Когда истинно `a or b`?
+ когда истинно хотя бы одно из a и b
- только когда истинны оба
- только когда ложны оба
> or — «хватит одного».

? Что напечатает `print(True or False and False)`?
= True
> and выполняется раньше: True or (False and False).

? Будет ли ошибка в `x = 0` и затем `print(x != 0 and 10 / x > 1)`?
- да, ZeroDivisionError
+ нет: левая часть ложна, деление не выполняется
> Сокращённое вычисление.

? Почему `if x == 1 or 2:` срабатывает при любом x?
+ это (x == 1) or 2, а 2 всегда истинно
- or в Python работает наоборот
- Python сравнивает x с 1 и 2 одновременно
> Нужно `x == 1 or x == 2` или `x in (1, 2)`.
```

## Практика

````task
id: py3-triangle
title: Существует ли треугольник
---
В строке ввода — три длины отрезков (целые, через пробел). Из них можно сложить треугольник, если каждая сторона меньше суммы двух других. Напечатайте `yes` или `no`, а если `yes` — на второй строке тип: `equilateral` (все стороны равны), `isosceles` (ровно две равны), `scalene` (все разные).
---starter
a, b, c = input().split()
a, b, c = int(a), int(b), int(c)
---solution
a, b, c = input().split()
a, b, c = int(a), int(b), int(c)
if a < b + c and b < a + c and c < a + b:
    print("yes")
    if a == b == c:
        print("equilateral")
    elif a == b or b == c or a == c:
        print("isosceles")
    else:
        print("scalene")
else:
    print("no")
---tests
stdin: 3 4 5
stdout:
yes
scalene
===
stdin: 2 2 2
stdout:
yes
equilateral
===
stdin: 5 5 8
stdout:
yes
isosceles
===
stdin: 1 2 3
stdout:
no
---rules
require /\band\b/ Combine the three checks with and.
---hint
Три условия «сторона меньше суммы двух других» должны выполняться **все** — `and`. «Хотя бы две стороны равны» — `or`.
````

````task
id: py3-ticket-price
title: Цена билета
---
В первой строке ввода — возраст (целое), во второй — `yes`, если посетитель студент, иначе `no`, в третьей — день недели (`Mon` … `Sun`). Базовая цена — 500. Бесплатно — детям младше 6 лет. Скидка 50 % — детям от 6 до 17 лет включительно **или** студентам, **но** только не в субботу и воскресенье (в выходные цена для них полная, если они не младше 6). Напечатайте `price N` (целое).
---starter
age = int(input())
student = input() == "yes"
day = input()
---solution
age = int(input())
student = input() == "yes"
day = input()
weekend = day == "Sat" or day == "Sun"
if age < 6:
    price = 0
elif (6 <= age <= 17 or student) and not weekend:
    price = 250
else:
    price = 500
print("price", price)
---tests
stdin: 4\nno\nSat
stdout:
price 0
===
stdin: 12\nno\nTue
stdout:
price 250
===
stdin: 20\nyes\nWed
stdout:
price 250
===
stdin: 20\nyes\nSun
stdout:
price 500
===
stdin: 40\nno\nMon
stdout:
price 500
---hint
Сначала — самый частный случай (младше 6). Скидка: `(ребёнок or студент) and not выходной` — скобки обязательны.
````
