---
id: functions
title: Свои функции
summary: Зачем функции; def, имя, параметры, тело; вызов и аргументы; return возвращает значение, print только печатает; функция без return возвращает None; несколько return и досрочный выход; возврат нескольких значений кортежем; docstring; функция сначала определяется, потом вызывается.
---

## Зачем

Мы уже пользуемся чужими функциями: `print`, `len`, `input`, `sorted`. Своя функция — это кусок кода с **именем**: его пишут один раз, а вызывают сколько угодно раз и с разными данными. Программа из функций короче, её легче читать и проверять по частям.

```python
def greet(name):
    print("Hello,", name + "!")


greet("Ann")
greet("Ben")
```

- `def` — начало определения, за ним **имя** функции и в скобках **параметры** — имена для входных данных;
- после двоеточия с отступом — **тело**, оно выполняется при каждом вызове;
- `greet("Ann")` — **вызов**: параметр `name` получает **аргумент** `"Ann"`, и выполняется тело.

Имена функций пишут как имена переменных: строчными буквами через `_` (урок 1.3), лучше глаголом — `greet`, `count_vowels`.

## return

Функция может **вернуть** результат — тогда вызов становится значением, которое можно сохранить, напечатать или использовать в выражении:

```python
def area(width, height):
    return width * height


a = area(3, 4)
print(a)
print(area(2, 5) + area(1, 1))
print(area(area(2, 3), 10))
```

`return` сразу завершает функцию: код после него в этом вызове не выполняется.

## return или print

Частая ошибка — печатать результат внутри функции вместо того, чтобы его вернуть. Напечатанное нельзя использовать дальше:

```python
def square_print(x):
    print(x * x)


def square_return(x):
    return x * x


result = square_print(5)
print("result:", result)
result = square_return(5)
print("result:", result, "doubled:", result * 2)
```

Функция без `return` (или с пустым `return`) возвращает особое значение `None` — «ничего». Поэтому `result` в первом случае — `None`, а попытка с ним считать даст `TypeError`. Правило: функция **вычисляет и возвращает**, а печатает тот, кто её вызвал.

## Несколько return

`return` может стоять в разных ветках. Удобно выходить из функции **досрочно**, как только ответ известен:

```python
def is_prime(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True


print([n for n in range(30) if is_prime(n)])
```

Сравните с уроком 3.5, где та же проверка требовала флага и `break`: `return` выходит сразу из функции, и флаг не нужен.

## Несколько значений

Чтобы вернуть несколько значений, их перечисляют через запятую — функция вернёт кортеж, а вызывающий распакует его (урок 5.3):

```python
def min_max(values):
    lo = hi = values[0]
    for v in values:
        if v < lo:
            lo = v
        if v > hi:
            hi = v
    return lo, hi


low, high = min_max([4, -2, 9, 0])
print(low, high)
print(min_max([7]))
```

## Docstring

Первая строка тела в тройных кавычках — **строка документации** (*docstring*): что делает функция, что принимает и что возвращает. Её видят инструменты и функция `help`, а сама она хранится в `__doc__`:

```python
def bmi(weight, height):
    """Return the body mass index: weight in kg divided by height in metres squared."""
    return weight / height ** 2


print(f"{bmi(70, 1.75):.1f}")
print(bmi.__doc__)
```

## Сначала определить

`def` — тоже инструкция: функция появляется, когда Python её выполнит. Вызвать функцию раньше её определения нельзя:

```python error="NameError"
print(double(4))


def double(x):
    return 2 * x
```

Поэтому определения функций пишут в начале программы, а основной код — после них. Внутри функции можно вызывать функции, определённые ниже по тексту: тело выполняется только при вызове, когда всё уже определено.

```quiz
? Что вернёт функция без `return`?
+ None
- 0
- пустую строку
- ошибку

? Что напечатает `def f(x): x * 2` и затем `print(f(3))`?
= None
> Значение посчитано, но не возвращено.

? Чем параметр отличается от аргумента?
+ параметр — имя в определении, аргумент — значение при вызове
- ничем
- аргумент — имя в определении

? Что вернёт `def f(): return 1, 2`?
+ кортеж (1, 2)
- 1
- список [1, 2]
```

## Практика

````task
id: py6-count-vowels
title: Функция подсчёта гласных
---
Напишите функцию `count_vowels(text)`, которая **возвращает** число гласных `aeiou` (без учёта регистра) в строке. Программа уже вызывает её для нескольких строк.
---starter
def count_vowels(text):
    pass


for s in ["Python", "AEIOU", "rhythm", "Hello, World!"]:
    print(s, count_vowels(s))
---solution
def count_vowels(text):
    count = 0
    for ch in text.lower():
        if ch in "aeiou":
            count += 1
    return count


for s in ["Python", "AEIOU", "rhythm", "Hello, World!"]:
    print(s, count_vowels(s))
---tests
stdout:
Python 1
AEIOU 5
rhythm 0
Hello, World! 3
---rules
require /return/ The function must return the count.
---hint
`pass` — пустое тело-заглушка. Замените его циклом и `return count`; печатать внутри функции не нужно.
````

````task
id: py6-grade
title: Оценка по баллам
---
Напишите функцию `grade(score)`, которая возвращает букву: `A` — от 90, `B` — от 80, `C` — от 70, `D` — от 60, иначе `F`. Для баллов вне 0–100 верните `?`. Используйте досрочные `return` вместо `elif`.
---starter
def grade(score):
    pass


for s in [95, 90, 89, 72, 60, 59, 0, 101, -5]:
    print(s, grade(s))
---solution
def grade(score):
    if score < 0 or score > 100:
        return "?"
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


for s in [95, 90, 89, 72, 60, 59, 0, 101, -5]:
    print(s, grade(s))
---tests
stdout:
95 A
90 A
89 B
72 C
60 D
59 F
0 F
101 ?
-5 ?
---rules
forbid /elif|else/ Return early instead of using elif and else.
---hint
После `return` функция заканчивается, поэтому каждая следующая проверка выполняется, только если предыдущие не сработали.
````

````task
id: py6-stats
title: Статистика списка
---
Напишите функцию `stats(values)`, которая возвращает кортеж `(количество, сумма, среднее)` для непустого списка чисел; среднее округлите до двух знаков `round(..., 2)`. Для пустого списка верните `(0, 0, None)`.
---starter
def stats(values):
    pass


print(stats([4, 8, 15, 16, 23, 42]))
print(stats([7]))
print(stats([]))
n, total, avg = stats([1, 2])
print(n, total, avg)
---solution
def stats(values):
    if not values:
        return 0, 0, None
    total = sum(values)
    return len(values), total, round(total / len(values), 2)


print(stats([4, 8, 15, 16, 23, 42]))
print(stats([7]))
print(stats([]))
n, total, avg = stats([1, 2])
print(n, total, avg)
---tests
stdout:
(6, 108, 18.0)
(1, 7, 7.0)
(0, 0, None)
2 3 1.5
---hint
Пустой список — ложь (урок 3.2); проверьте его первым и выйдите досрочно.
````
