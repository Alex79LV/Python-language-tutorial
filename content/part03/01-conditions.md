---
id: conditions
title: Условия: if, elif, else
summary: Сравнения и цепочки сравнений; if с блоком по отступу; else; цепочка elif и порядок проверок; вложенные условия; условное выражение; частые ошибки — = вместо ==, забытое двоеточие, переменная, заданная не на всех путях.
---

## Сравнения

Условие — выражение со значением `True` или `False` (урок 2.2). Чаще всего его дают **сравнения**:

| Запись | Смысл |
|---|---|
| `a == b` | равно |
| `a != b` | не равно |
| `a < b`, `a > b` | меньше, больше |
| `a <= b`, `a >= b` | меньше или равно, больше или равно |

```python
age = 17
print(age >= 18, age == 17, age != 17)
print("abc" == "abc", "Abc" == "abc")
print(3 == 3.0)
```

Строки сравниваются с учётом регистра: `"Abc"` и `"abc"` разные. Целое и дробное с одинаковым значением равны: `3 == 3.0`.

Python умеет **цепочки сравнений**, как в математике: `0 <= x < 10` значит «x не меньше 0 **и** меньше 10»:

```python
x = 7
print(0 <= x < 10)
print(1 < x < 5)
```

## if

`if` выполняет блок кода, только если условие истинно. После условия — **двоеточие**, а блок пишется с **отступом** в 4 пробела (урок 1.3). Конец отступа — конец блока:

```python stdin="-5"
temperature = int(input())
if temperature < 0:
    print("Below zero!")
    print("Wear a hat.")
print("Have a nice day.")
```

Последняя строка без отступа — уже после `if`: она выполняется всегда. Попробуйте ввести положительное число. Ход выполнения нарисован на блок-схеме [if](#/flow/if) — пройдите её по шагам.

## else

`else` («иначе») — блок, который выполняется, когда условие **ложно**. Ровно один из двух блоков выполнится всегда:

```python stdin="14"
n = int(input())
if n % 2 == 0:
    print(n, "is even")
else:
    print(n, "is odd")
```

У `else` нет своего условия, и он стоит на том же уровне отступа, что и `if`. Схема — [if-else](#/flow/if-else).

## Цепочка elif

Когда вариантов больше двух, пишут `elif` («иначе если»). Python проверяет условия **сверху вниз** и выполняет **первый** блок, чьё условие истинно; остальные пропускаются. `else` в конце ловит всё, что не подошло:

```python stdin="78"
score = int(input())
if score >= 90:
    grade = "A"
elif score >= 75:
    grade = "B"
elif score >= 60:
    grade = "C"
else:
    grade = "F"
print("grade:", grade)
```

Порядок важен. При 78 условие `score >= 60` тоже истинно, но до него дело не доходит: уже сработало `score >= 75`. Если переставить проверки (`>= 60` первым), все от 60 до 100 получат C — частая логическая ошибка. Схема — [if-elif-else](#/flow/elif).

## Вложенные условия

Внутри блока может стоять ещё один `if` — со своим отступом:

```python stdin="25\nyes"
age = int(input())
has_ticket = input() == "yes"
if age >= 18:
    if has_ticket:
        print("Come in.")
    else:
        print("Buy a ticket first.")
else:
    print("Adults only.")
```

Глубокая вложенность читается тяжело; часто её заменяют одним условием с `and` (урок 3.2).

## Условное выражение

Когда нужно выбрать одно из двух **значений**, есть короткая запись `значение1 if условие else значение2`:

```python
n = 7
parity = "even" if n % 2 == 0 else "odd"
print(n, "is", parity)
print("max:", 10 if 10 > 7 else 7)
```

## Частые ошибки

1. **`=` вместо `==`** в условии — синтаксическая ошибка; Python подскажет: «Maybe you meant '==' …».
2. **Забытое двоеточие** после условия — тоже синтаксическая ошибка.
3. **Переменная задана не на всех путях.** Если ни один блок не выполнился, переменная может остаться без значения — и программа упадёт с `NameError` только при «неудачном» вводе:

```python error="NameError" stdin="0"
temperature = int(input())
if temperature < 0:
    state = "ice"
elif temperature > 0:
    state = "water"
print("state:", state)
```

При вводе 0 ни одно условие не истинно, и `state` не получает значения. Решение — `else` или условие, включающее границу (`<= 0`). Проверяйте программу с условиями на **граничных** значениях: ровно на пороге и по обе стороны от него.

```python error="SyntaxError"
x = 5
if x = 5:
    print("five")
```

```quiz
? Что напечатает `print(5 <= 5 < 6)`?
= True
> 5 <= 5 истинно, 5 < 6 истинно.

? Сколько блоков выполнится в цепочке if-elif-else?
+ ровно один — первый с истинным условием, или else
- все блоки с истинным условием
- ни одного, если есть else
> Остальные проверки после сработавшей пропускаются.

? При score = 95 что выведет цепочка `if score >= 60: … "C"`, `elif score >= 90: … "A"`?
+ C
- A
- ошибку
> Условия проверяются по порядку; первым истинно `score >= 60`.

? Чем опасна переменная, которой значение присваивается только внутри if и elif?
+ при вводе, не подошедшем ни к одному условию, она останется без значения — NameError
- она будет равна 0
- Python не разрешит такой код
> Нужен else или условия, покрывающие все случаи.
```

## Практика

````task
id: py3-sign
title: Знак числа
---
В строке ввода — целое число. Напечатайте `positive`, `negative` или `zero`.
---starter
n = int(input())
---solution
n = int(input())
if n > 0:
    print("positive")
elif n < 0:
    print("negative")
else:
    print("zero")
---tests
stdin: 15
stdout:
positive
===
stdin: -3
stdout:
negative
===
stdin: 0
stdout:
zero
---hint
Три варианта: `if`, `elif`, `else`.
````

````task
id: py3-leap
title: Високосный год
---
В строке ввода — год. Год високосный, если он делится на 4, но не на 100, — или делится на 400. Напечатайте `YEAR is a leap year` или `YEAR is not a leap year`.
---starter
year = int(input())
---solution
year = int(input())
if year % 400 == 0:
    leap = True
elif year % 100 == 0:
    leap = False
elif year % 4 == 0:
    leap = True
else:
    leap = False
if leap:
    print(year, "is a leap year")
else:
    print(year, "is not a leap year")
---tests
stdin: 2024
stdout:
2024 is a leap year
===
stdin: 1900
stdout:
1900 is not a leap year
===
stdin: 2000
stdout:
2000 is a leap year
===
stdin: 2026
stdout:
2026 is not a leap year
---hint
Проверяйте от самого частного правила к общему: сначала деление на 400, потом на 100, потом на 4. Делимость — `year % k == 0`.
````

````task
id: py3-bmi
title: Индекс массы тела
---
В строке ввода — масса в килограммах и рост в метрах (через пробел). Индекс массы тела — `масса / рост²`. Напечатайте его с 1 знаком (`BMI 22.9`) и на второй строке категорию: меньше 18.5 — `underweight`, от 18.5 до 25 (не включая 25) — `normal`, от 25 до 30 (не включая 30) — `overweight`, 30 и больше — `obese`. Категорию определяйте по точному значению, а не по округлённому.
---starter
weight, height = input().split()
---solution
weight, height = input().split()
weight, height = float(weight), float(height)
bmi = weight / height ** 2
print(f"BMI {bmi:.1f}")
if bmi < 18.5:
    print("underweight")
elif bmi < 25:
    print("normal")
elif bmi < 30:
    print("overweight")
else:
    print("obese")
---tests
stdin: 70 1.75
stdout:
BMI 22.9
normal
===
stdin: 50 1.7
stdout:
BMI 17.3
underweight
===
stdin: 90 1.8
stdout:
BMI 27.8
overweight
===
stdin: 81 1.8
stdout:
BMI 25.0
overweight
---hint
Цепочка `elif` с проверками снизу вверх: если `bmi < 18.5` не сработало, во втором условии уже известно, что `bmi >= 18.5`.
````
