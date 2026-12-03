---
id: parameters
title: Параметры и аргументы
summary: Позиционные и именованные аргументы; значения по умолчанию; ловушка изменяемого значения по умолчанию и приём с None; функция может изменить переданный список; только именованные (после *) и только позиционные (до /) параметры; TypeError при неверном вызове.
---

## Позиционные и именованные

Аргументы сопоставляются с параметрами **по порядку** — это позиционные аргументы. Их можно передать и **по имени** — тогда порядок не важен, а вызов читается яснее:

```python
def describe(name, age, city):
    return f"{name}, {age}, from {city}"


print(describe("Ann", 25, "Riga"))
print(describe(city="Tartu", name="Ben", age=31))
print(describe("Cid", city="Vilnius", age=19))
```

Можно смешивать, но сначала позиционные, потом именованные. Каждый параметр должен получить значение ровно один раз, иначе — `TypeError`:

```python error="TypeError"
def describe(name, age, city):
    return f"{name}, {age}, from {city}"


print(describe("Ann", 25))
```

## Значения по умолчанию

Параметру можно дать значение по умолчанию — тогда аргумент можно не передавать. Так устроены `print(..., sep=" ", end="\n")` и `sorted(..., reverse=False)`:

```python
def power(base, exponent=2):
    return base ** exponent


print(power(5))
print(power(2, 10))
print(power(exponent=3, base=4))
```

Параметры со значением по умолчанию идут **после** обязательных.

## Ловушка: изменяемое значение по умолчанию

Значение по умолчанию вычисляется **один раз** — когда выполняется `def`, а не при каждом вызове. Если это список, он один на все вызовы и копит данные:

```python
def add_item(item, items=[]):
    items.append(item)
    return items


print(add_item("a"))
print(add_item("b"))
print(add_item("c", ["x"]))
print(add_item("d"))
```

Второй вызов «помнит» `a`, хотя мы ждали `['b']`. Правильный приём — значение по умолчанию `None` и новый список внутри:

```python
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items


print(add_item("a"))
print(add_item("b"))
```

`is None` — принятая проверка на `None` (урок 5.2: `is` сравнивает объекты, а `None` существует в одном экземпляре).

## Функция и переданный список

Параметр — новое **имя** для того же объекта, что передан в аргументе (урок 5.2). Если функция **меняет** список, изменение видно снаружи; если она **связывает** параметр с новым значением — нет:

```python
def append_zero(values):
    values.append(0)          # changes the caller's list


def replace(values):
    values = [99]             # only the local name now points elsewhere


nums = [1, 2]
append_zero(nums)
print(nums)
replace(nums)
print(nums)
```

Хорошая функция либо меняет переданный список (и тогда обычно возвращает `None`, как `list.sort`), либо возвращает новый, не трогая исходный (как `sorted`). Делать и то, и другое — путать читателя.

## Только именованные и только позиционные

Звёздочка `*` в списке параметров означает: все параметры после неё передаются **только по имени**. Так защищают вызов от путаницы, когда флаги легко перепутать:

```python
def connect(host, port, *, timeout=10, secure=False):
    return f"{host}:{port} timeout={timeout} secure={secure}"


print(connect("example.com", 443, secure=True))
print(connect("localhost", 8080, timeout=3))
```

```python error="TypeError"
def connect(host, port, *, timeout=10, secure=False):
    return f"{host}:{port} timeout={timeout} secure={secure}"


print(connect("example.com", 443, 5, True))
```

Косая черта `/` означает обратное: параметры **до** неё передаются только по позиции. Так объявлены многие встроенные функции — например, `len(obj, /)`: писать `len(obj=[1])` нельзя.

```python
def clamp(value, /, low=0, high=100):
    return max(low, min(value, high))


print(clamp(150), clamp(-5), clamp(42, high=40))
```

```quiz
? Что напечатает `def f(a, b=2): return a + b` и затем `print(f(1))`?
= 3

? Где ошибка: `def f(a=1, b):`?
+ параметр без значения по умолчанию не может идти после параметра со значением
- нигде
- нельзя давать значение по умолчанию первому параметру

? Почему `def f(items=[])` — плохая идея?
+ список создаётся один раз и общий для всех вызовов
- так нельзя писать
- список каждый раз пустой, и данные теряются

? Как передать `timeout` в `def connect(host, *, timeout=10)`?
+ только по имени: `connect("h", timeout=5)`
- только по позиции: `connect("h", 5)`
- любым способом
```

## Практика

````task
id: py6-format-price
title: Цена с параметрами
---
Напишите функцию `format_price(amount, currency="EUR", *, decimals=2, sep=" ")`: число с `decimals` знаками после точки и разделителем тысяч `sep` (в f-строке `:,` даёт запятую — замените её на `sep`), затем пробел и валюта.
---starter
def format_price(amount, currency="EUR", *, decimals=2, sep=" "):
    pass


print(format_price(1234567.891))
print(format_price(99.5, "USD"))
print(format_price(1234.5, decimals=0))
print(format_price(1234567, "GBP", sep="'", decimals=1))
---solution
def format_price(amount, currency="EUR", *, decimals=2, sep=" "):
    text = f"{amount:,.{decimals}f}".replace(",", sep)
    return f"{text} {currency}"


print(format_price(1234567.891))
print(format_price(99.5, "USD"))
print(format_price(1234.5, decimals=0))
print(format_price(1234567, "GBP", sep="'", decimals=1))
---tests
stdout:
1 234 567.89 EUR
99.50 USD
1 234 EUR
1'234'567.0 GBP
---hint
Точность из переменной пишется во вложенных скобках (урок 4.6): `f"{amount:,.{decimals}f}"`.
````

````task
id: py6-safe-append
title: Без общего списка
---
Функция `collect` должна возвращать **новый** список из `item`, добавленного к копии `items` (исходный список не меняется), а без `items` — список из одного `item`. Сейчас в ней две ошибки: изменяемое значение по умолчанию и изменение переданного списка. Исправьте их.
---starter
def collect(item, items=[]):
    items.append(item)
    return items


print(collect(1))
print(collect(2))
base = [10, 20]
print(collect(30, base))
print(base)
---solution
def collect(item, items=None):
    if items is None:
        items = []
    result = items.copy()
    result.append(item)
    return result


print(collect(1))
print(collect(2))
base = [10, 20]
print(collect(30, base))
print(base)
---tests
stdout:
[1]
[2]
[10, 20, 30]
[10, 20]
---rules
forbid /=\s*\[\]\s*\)/ Do not use a mutable default value.
---hint
Значение по умолчанию — `None`, внутри — `items.copy()` или `items + [item]`: оба способа дают новый список.
````
