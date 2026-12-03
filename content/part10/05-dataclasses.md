---
id: dataclasses
title: dataclass
summary: Класс для данных без шаблонного кода — @dataclass пишет __init__, __repr__ и __eq__ по аннотациям полей; значения по умолчанию и field(default_factory=list); order=True — сортировка по полям; frozen=True — неизменяемые объекты и ключи словаря; __post_init__ для проверки и вычисляемых полей; asdict и replace.
---

## Меньше кода

Многие классы — просто записи с полями: точка, товар, сотрудник. Для каждого приходится писать одинаковые `__init__`, `__repr__`, `__eq__` (урок 10.2). Декоратор `@dataclass` из модуля `dataclasses` пишет их сам — по списку полей с аннотациями типов (урок 6.7):

```python
from dataclasses import dataclass


@dataclass
class Point:
    x: float
    y: float


p = Point(3, 4)
print(p)
print(p.x, p == Point(3, 4), p == Point(4, 3))
p.x = 10
print(p)
```

`__init__(self, x, y)`, `__repr__` вида `Point(x=3, y=4)` и сравнение по полям появились сами. Аннотации здесь обязательны — по ним `dataclass` находит поля, — но типы по-прежнему не проверяются: `Point("a", None)` создастся.

## Значения по умолчанию

Поля со значениями по умолчанию идут после полей без них (как параметры функции, урок 6.2). Для изменяемых значений — списка, словаря — нужен `field(default_factory=...)`: он создаёт **новый** список для каждого объекта, а не один на всех:

```python
from dataclasses import dataclass, field


@dataclass
class Task:
    title: str
    priority: int = 3
    tags: list[str] = field(default_factory=list)
    done: bool = False


a = Task("write report")
b = Task("fix bug", 1, ["urgent"])
a.tags.append("work")
print(a)
print(b)
print(Task("x").tags)
```

`tags: list[str] = []` `dataclass` просто не разрешит: он помнит ловушку общего списка (урок 6.2) и вызовет `ValueError`.

## Методы и свойства

`dataclass` — обычный класс: в нём можно писать методы и свойства (урок 10.4).

```python
from dataclasses import dataclass


@dataclass
class Item:
    name: str
    price: float
    qty: int = 1

    @property
    def total(self):
        return round(self.price * self.qty, 2)

    def label(self):
        return f"{self.name} x{self.qty} = {self.total:.2f}"


cart = [Item("pen", 1.5, 4), Item("book", 12.0), Item("cup", 4.25, 2)]
for item in cart:
    print(item.label())
print("sum:", sum(i.total for i in cart))
```

## Сортировка и неизменяемость

`@dataclass(order=True)` добавляет `<`, `>` и остальные сравнения — объекты сравниваются как кортежи полей **в порядке объявления**. `frozen=True` запрещает менять поля после создания; такие объекты можно класть в множества и использовать ключами словаря:

```python
from dataclasses import dataclass


@dataclass(order=True, frozen=True)
class Version:
    major: int
    minor: int
    patch: int = 0


versions = [Version(1, 10), Version(1, 2, 3), Version(2, 0), Version(1, 2)]
print(sorted(versions))
print(max(versions))
releases = {Version(1, 2): "spring", Version(2, 0): "winter"}
print(releases[Version(2, 0)])
try:
    versions[0].major = 5
except AttributeError as e:
    print("frozen:", type(e).__name__)
```

`Version(1, 2)` и `Version(1, 2, 0)` — один и тот же объект по значению, поэтому ключ словаря находится.

## __post_init__

Метод `__post_init__` вызывается сразу после сгенерированного `__init__`. В нём проверяют значения и вычисляют производные поля; поле, которое не передаётся в конструктор, объявляют `field(init=False)`:

```python
from dataclasses import dataclass, field


@dataclass
class Rectangle:
    width: float
    height: float
    area: float = field(init=False)

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0:
            raise ValueError("sides must be positive")
        self.area = self.width * self.height


print(Rectangle(3, 4))
try:
    Rectangle(-1, 2)
except ValueError as e:
    print("error:", e)
```

## asdict и replace

`asdict` превращает объект в словарь — удобно для JSON (урок 9.6); `replace` создаёт копию с изменёнными полями (как `_replace` у `namedtuple`, урок 8.3):

```python
import json
from dataclasses import dataclass, asdict, replace


@dataclass(frozen=True)
class User:
    name: str
    age: int
    email: str = ""


u = User("Ann", 25, "ann@example.com")
older = replace(u, age=26)
print(older)
print(json.dumps(asdict(u)))
print(User(**json.loads('{"name": "Ben", "age": 31}')))
```

## dataclass, namedtuple или класс

| Что нужно | Выбор |
|---|---|
| неизменяемая запись, кортежное поведение (распаковка, индексы) | `namedtuple` |
| запись с полями, может быть изменяемой, со значениями по умолчанию и методами | `dataclass` |
| объект со сложным поведением и правилами, где поля — детали реализации | обычный класс |

```quiz
? Какие методы пишет `@dataclass` по умолчанию?
+ __init__, __repr__ и __eq__
- только __init__
- __init__ и __lt__

? Как задать поле-список по умолчанию в dataclass?
+ field(default_factory=list)
- tags: list = []
- tags = list

? Что даёт `frozen=True`?
+ поля нельзя менять после создания, объект можно использовать как ключ словаря
- объект нельзя скопировать
- класс нельзя наследовать

? Когда вызывается `__post_init__`?
+ сразу после сгенерированного __init__
- перед __init__
- при печати
```

## Практика

````task
id: py10-inventory
title: Склад на dataclass
---
Опишите `@dataclass Product(name: str, price: float, qty: int = 0)` с проверкой в `__post_init__` (цена и количество не отрицательны, иначе `ValueError`) и свойством `value` (цена × количество, 2 знака). Класс `Inventory` хранит товары в словаре по имени; методы: `add(product)`, `remove(name, qty)` (не больше, чем есть, иначе `ValueError`), `report()` — список строк `name: qty x price = value`, отсортированный по убыванию `value`.
---starter
from dataclasses import dataclass, field


inv = Inventory()
inv.add(Product("pen", 1.5, 40))
inv.add(Product("book", 12.0, 5))
inv.add(Product("lamp", 25.0, 2))
inv.remove("pen", 10)
for bad in [lambda: inv.remove("lamp", 5), lambda: Product("x", -1)]:
    try:
        bad()
    except ValueError as e:
        print("error:", e)
for line in inv.report():
    print(line)
---solution
from dataclasses import dataclass, field


@dataclass
class Product:
    name: str
    price: float
    qty: int = 0

    def __post_init__(self):
        if self.price < 0 or self.qty < 0:
            raise ValueError(f"{self.name}: price and qty must be non-negative")

    @property
    def value(self):
        return round(self.price * self.qty, 2)


@dataclass
class Inventory:
    products: dict[str, Product] = field(default_factory=dict)

    def add(self, product):
        self.products[product.name] = product

    def remove(self, name, qty):
        product = self.products[name]
        if qty > product.qty:
            raise ValueError(f"{name}: only {product.qty} in stock")
        product.qty -= qty

    def report(self):
        items = sorted(self.products.values(), key=lambda p: p.value, reverse=True)
        return [f"{p.name}: {p.qty} x {p.price} = {p.value}" for p in items]


inv = Inventory()
inv.add(Product("pen", 1.5, 40))
inv.add(Product("book", 12.0, 5))
inv.add(Product("lamp", 25.0, 2))
inv.remove("pen", 10)
for bad in [lambda: inv.remove("lamp", 5), lambda: Product("x", -1)]:
    try:
        bad()
    except ValueError as e:
        print("error:", e)
for line in inv.report():
    print(line)
---tests
stdout:
error: lamp: only 2 in stock
error: x: price and qty must be non-negative
book: 5 x 12.0 = 60.0
lamp: 2 x 25.0 = 50.0
pen: 30 x 1.5 = 45.0
---rules
require /@dataclass/ Describe Product with @dataclass.
require /__post_init__/ Validate in __post_init__.
---hint
`Inventory` тоже может быть dataclass с одним полем-словарём: `field(default_factory=dict)`.
````
