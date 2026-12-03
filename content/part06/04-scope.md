---
id: scope
title: Области видимости
summary: Локальные переменные живут внутри вызова; глобальные видны из функций, но присваивание создаёт локальную; UnboundLocalError; global и почему его избегают; вложенные функции, nonlocal, правило LEGB; замыкание — функция, запомнившая переменные.
---

## Локальные переменные

Переменные, созданные внутри функции (и её параметры), — **локальные**: они появляются при вызове и исчезают, когда функция закончилась. Снаружи их не видно:

```python error="NameError"
def make_greeting(name):
    message = "Hello, " + name
    return message


print(make_greeting("Ann"))
print(message)
```

У каждого вызова свои локальные переменные, поэтому одинаковые имена в разных функциях не мешают друг другу:

```python
def f():
    x = 1
    return x


def g():
    x = 2
    return x


x = 100
print(f(), g(), x)
```

Три разных `x`: локальный в `f`, локальный в `g` и **глобальный** — созданный на верхнем уровне программы.

## Глобальные переменные

Функция может **читать** глобальную переменную:

```python
TAX_RATE = 0.21


def with_tax(price):
    return round(price * (1 + TAX_RATE), 2)


print(with_tax(100))
```

Константы (урок 2.1) так и используют. Но если внутри функции переменной что-то **присваивается**, Python считает её локальной во **всей** функции — даже в строках до присваивания. Попытка сначала прочитать её даёт ошибку:

```python error="UnboundLocalError"
counter = 0


def increment():
    counter = counter + 1
    return counter


increment()
```

`UnboundLocalError` — «локальная переменная использована до того, как получила значение».

## global

Объявление `global имя` разрешает функции присваивать глобальной переменной:

```python
counter = 0


def increment():
    global counter
    counter += 1


increment()
increment()
print(counter)
```

Так можно, но обычно не нужно: функция, которая тайно меняет глобальные переменные, труднее для понимания и проверки — её результат зависит не только от аргументов. Лучше передать значение параметром и вернуть новое:

```python
def increment(counter):
    return counter + 1


counter = 0
counter = increment(counter)
counter = increment(counter)
print(counter)
```

## Вложенные функции и LEGB

Функцию можно определить внутри другой. Внутренняя видит переменные внешней. Имя Python ищет по правилу **LEGB**: **L**ocal (своя функция) → **E**nclosing (объемлющие функции) → **G**lobal (модуль) → **B**uilt-in (встроенные: `print`, `len`):

```python
x = "global"


def outer():
    x = "enclosing"

    def inner():
        print("inner sees:", x)

    inner()
    print("outer sees:", x)


outer()
print("module sees:", x)
```

Встроенное имя можно случайно **заслонить** своим — после `list = [1, 2]` функция `list()` в этом модуле уже недоступна. Не называйте переменные `list`, `dict`, `str`, `sum`, `max`.

## nonlocal и замыкания

Чтобы присвоить переменной объемлющей функции, её объявляют `nonlocal`. Вместе с тем, что внутренняя функция может пережить внешнюю, это даёт **замыкание** — функцию, которая помнит своё окружение:

```python
def make_counter():
    count = 0

    def tick():
        nonlocal count
        count += 1
        return count

    return tick


a = make_counter()
b = make_counter()
print(a(), a(), a())
print(b())
```

`make_counter` вернула функцию `tick` — не результат вызова, а саму функцию (без скобок). У каждой такой функции свой `count`: счётчики `a` и `b` независимы. Функции — такие же значения, как числа и строки (подробнее — урок 6.5).

```quiz
? Что будет при `def f(): y = 5` и затем `f(); print(y)`?
+ NameError: y — локальная переменная f
- 5
- None

? Почему `counter = counter + 1` внутри функции без `global` даёт ошибку?
+ присваивание делает counter локальной во всей функции, а читается она до присваивания
- глобальные переменные нельзя читать
- нельзя складывать с 1

? В каком порядке Python ищет имя?
+ локальные → объемлющие → глобальные → встроенные
- встроенные → глобальные → локальные
- глобальные → локальные

? Что напечатает `c = make_counter(); c(); print(c())`?
= 2
```

## Практика

````task
id: py6-make-multiplier
title: Фабрика умножителей
---
Напишите функцию `make_multiplier(k)`, которая возвращает **функцию** одного аргумента, умножающую его на `k`.
---starter
def make_multiplier(k):
    pass


double = make_multiplier(2)
triple = make_multiplier(3)
print(double(5), triple(5))
print(make_multiplier(10)(7))
print([double(x) for x in range(5)])
---solution
def make_multiplier(k):
    def multiply(x):
        return x * k
    return multiply


double = make_multiplier(2)
triple = make_multiplier(3)
print(double(5), triple(5))
print(make_multiplier(10)(7))
print([double(x) for x in range(5)])
---tests
stdout:
10 15
70
[0, 2, 4, 6, 8]
---rules
forbid /global/ Use a closure, not a global variable.
---hint
Определите внутри `make_multiplier` функцию `multiply(x)` и верните её имя без скобок. Она «помнит» `k` того вызова, в котором была создана.
````

````task
id: py6-running-average
title: Скользящее среднее с памятью
---
Напишите `make_averager()`: она возвращает функцию `add(x)`, которая запоминает все переданные ей числа и возвращает среднее всех чисел на данный момент (округлённое до двух знаков). Используйте `nonlocal` для суммы и количества — список хранить не нужно.
---starter
def make_averager():
    pass


avg = make_averager()
for x in [10, 20, 60, 5]:
    print(avg(x))
other = make_averager()
print(other(1))
---solution
def make_averager():
    total = 0
    count = 0

    def add(x):
        nonlocal total, count
        total += x
        count += 1
        return round(total / count, 2)

    return add


avg = make_averager()
for x in [10, 20, 60, 5]:
    print(avg(x))
other = make_averager()
print(other(1))
---tests
stdout:
10.0
15.0
30.0
23.75
1.0
---rules
require /nonlocal/ Keep the running sum in the enclosing function with nonlocal.
---hint
`nonlocal total, count` в начале `add` разрешает менять переменные `make_averager`.
````
