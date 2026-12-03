---
id: classes
title: Классы и объекты
summary: Класс — свой тип данных, объект — его экземпляр; __init__ и self; атрибуты объекта; методы — функции объекта; объекты независимы; атрибуты класса против атрибутов объекта; печать объекта по умолчанию; зачем классы — данные и действия вместе.
---

## Свой тип

Мы пользовались готовыми типами: `int`, `str`, `list`, `dict`. У каждого есть **данные** (символы строки, элементы списка) и **действия** — методы (`upper`, `append`). **Класс** позволяет описать свой тип: какие данные хранит объект и что с ним можно делать. Конкретное значение этого типа — **объект** (экземпляр класса).

```python
class Dog:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def bark(self):
        return f"{self.name} says woof"


rex = Dog("Rex", 3)
lucky = Dog("Lucky", 5)
print(rex.name, rex.age)
print(lucky.bark())
print(type(rex).__name__, isinstance(rex, Dog))
```

- `class Dog:` — определение класса; имена классов пишут с заглавной буквы (`CamelCase`).
- `Dog("Rex", 3)` — создание объекта: Python создаёт пустой объект и вызывает `__init__`, передавая аргументы.
- `__init__` — **инициализатор**: заполняет объект данными. Его первый параметр `self` — это сам создаваемый объект.
- `self.name = name` — **атрибут** объекта: переменная, которая живёт внутри объекта.
- `bark` — **метод**: функция, определённая в классе. Вызов `rex.bark()` передаёт `rex` в параметр `self`.

## self

`self` — обычный параметр, просто первый. Запись `rex.bark()` — сокращение для `Dog.bark(rex)`:

```python
class Dog:
    def __init__(self, name):
        self.name = name

    def bark(self):
        return f"{self.name} says woof"


rex = Dog("Rex")
print(rex.bark())
print(Dog.bark(rex))
```

Внутри методов к данным объекта обращаются **только** через `self`: просто `name` — это была бы локальная переменная метода (урок 6.4).

## Объекты независимы

У каждого объекта свои атрибуты: изменение одного не трогает другие. Методы могут менять состояние объекта:

```python
class Counter:
    def __init__(self):
        self.value = 0

    def increment(self, step=1):
        self.value += step

    def reset(self):
        self.value = 0


a = Counter()
b = Counter()
a.increment()
a.increment(5)
b.increment()
print(a.value, b.value)
a.reset()
print(a.value, b.value)
```

Сравните с замыканием `make_counter` из урока 6.4: класс делает то же, но понятнее и с несколькими методами сразу.

## Пример: банковский счёт

Класс собирает вместе данные и правила работы с ними. Проверки — внутри методов, поэтому неверное изменение невозможно «снаружи» по ошибке:

```python
class Account:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance
        self.history = []

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("deposit must be positive")
        self.balance += amount
        self.history.append(("deposit", amount))

    def withdraw(self, amount):
        if amount > self.balance:
            raise ValueError(f"insufficient funds: {self.balance} < {amount}")
        self.balance -= amount
        self.history.append(("withdraw", amount))


acc = Account("Ann", 100)
acc.deposit(50)
acc.withdraw(30)
try:
    acc.withdraw(500)
except ValueError as e:
    print("error:", e)
print(acc.owner, acc.balance)
print(acc.history)
```

Список `history` создаётся в `__init__` — у каждого счёта свой. (Если бы он был значением по умолчанию параметра, все счета делили бы один список — урок 6.2.)

## Атрибуты класса

Переменная, объявленная прямо в теле класса, — **атрибут класса**: она одна на все объекты. Так хранят общие константы и счётчики:

```python
class Ticket:
    price = 12.5
    issued = 0

    def __init__(self, seat):
        self.seat = seat
        Ticket.issued += 1


t1 = Ticket("A1")
t2 = Ticket("B7")
print(t1.price, t2.price, Ticket.price)
print(Ticket.issued)
t2.price = 10.0
print(t1.price, t2.price, Ticket.price)
```

Чтение `t1.price` ищет атрибут сначала в объекте, потом в классе. А **присваивание** `t2.price = 10.0` создаёт атрибут у самого объекта `t2` — класс и другие объекты не меняются.

## Как объект печатается

По умолчанию `print` показывает объект малоинформативно: имя класса и адрес в памяти, который меняется от запуска к запуску:

```python nondet
class Dog:
    def __init__(self, name):
        self.name = name


print(Dog("Rex"))
print(vars(Dog("Rex")))
```

`vars(объект)` показывает его атрибуты словарём. Как научить объект печататься понятно — в следующем уроке.

```quiz
? Что такое `self` в методе?
+ объект, у которого вызван метод
- класс
- имя метода

? Когда вызывается `__init__`?
+ при создании объекта: Dog("Rex")
- при каждом вызове метода
- при печати объекта

? Что напечатает `a = Counter(); b = Counter(); a.increment(); print(b.value)` для класса из урока?
= 0

? Чем атрибут класса отличается от атрибута объекта?
+ атрибут класса один на все объекты
- атрибут класса нельзя читать
- ничем
```

## Практика

````task
id: py10-rectangle
title: Прямоугольник
---
Опишите класс `Rectangle` с атрибутами `width` и `height` и методами `area()`, `perimeter()`, `is_square()` и `scale(k)` — умножить обе стороны на `k` (изменяет объект). Программа уже создаёт прямоугольники и печатает результаты.
---starter
class Rectangle:
    pass


r = Rectangle(3, 4)
s = Rectangle(5, 5)
print(r.area(), r.perimeter(), r.is_square())
print(s.area(), s.perimeter(), s.is_square())
r.scale(2)
print(r.width, r.height, r.area())
---solution
class Rectangle:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def area(self):
        return self.width * self.height

    def perimeter(self):
        return 2 * (self.width + self.height)

    def is_square(self):
        return self.width == self.height

    def scale(self, k):
        self.width *= k
        self.height *= k


r = Rectangle(3, 4)
s = Rectangle(5, 5)
print(r.area(), r.perimeter(), r.is_square())
print(s.area(), s.perimeter(), s.is_square())
r.scale(2)
print(r.width, r.height, r.area())
---tests
stdout:
12 14 False
25 20 True
6 8 48
---hint
В каждом методе первый параметр — `self`, а стороны берутся как `self.width` и `self.height`.
````

````task
id: py10-stack-class
title: Стек-класс
---
Опишите класс `Stack` (урок A 3.1) с методами `push(x)`, `pop()` (с пустого стека — `IndexError("pop from empty stack")`), `peek()` (верхний без снятия, на пустом — `None`), `is_empty()` и `size()`. Данные храните в списке, созданном в `__init__`.
---starter
class Stack:
    pass


s = Stack()
print(s.is_empty(), s.size(), s.peek())
for x in [1, 2, 3]:
    s.push(x)
print(s.peek(), s.size())
print(s.pop(), s.pop())
other = Stack()
other.push("x")
print(s.size(), other.size())
s.pop()
try:
    s.pop()
except IndexError as e:
    print("error:", e)
---solution
class Stack:
    def __init__(self):
        self.items = []

    def push(self, x):
        self.items.append(x)

    def pop(self):
        if not self.items:
            raise IndexError("pop from empty stack")
        return self.items.pop()

    def peek(self):
        return self.items[-1] if self.items else None

    def is_empty(self):
        return not self.items

    def size(self):
        return len(self.items)


s = Stack()
print(s.is_empty(), s.size(), s.peek())
for x in [1, 2, 3]:
    s.push(x)
print(s.peek(), s.size())
print(s.pop(), s.pop())
other = Stack()
other.push("x")
print(s.size(), other.size())
s.pop()
try:
    s.pop()
except IndexError as e:
    print("error:", e)
---tests
stdout:
True 0 None
3 3
3 2
1 1
error: pop from empty stack
---hint
Если список создать в теле класса, а не в `__init__`, все стеки будут делить один список — и `other` «увидит» элементы `s`.
````
