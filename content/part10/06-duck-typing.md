---
id: duck-typing
title: Утиная типизация и протоколы
summary: Важно не происхождение объекта, а его методы — «если крякает как утка»; полиморфизм без общего родителя; встроенные функции работают со всем, что поддерживает протокол — len, for, sorted; __call__ — объект как функция; hasattr и EAFP; typing.Protocol для аннотаций; небольшой проект из нескольких классов.
---

## Если крякает как утка

В уроке 10.3 полиморфизм шёл через наследование: фигуры имели общего родителя `Shape`. В Python общий родитель **не обязателен**. Функции важно лишь, чтобы у объекта был нужный метод. Это **утиная типизация**: «если оно ходит как утка и крякает как утка — это утка».

```python
class Duck:
    def speak(self):
        return "Quack"


class Robot:
    def speak(self):
        return "Beep"


class Person:
    def __init__(self, name):
        self.name = name

    def speak(self):
        return f"Hello, I am {self.name}"


def chorus(things):
    return " / ".join(t.speak() for t in things)


print(chorus([Duck(), Robot(), Person("Ann")]))
```

`Duck`, `Robot` и `Person` ничем не связаны, но все годятся для `chorus`.

## Протоколы встроенных функций

Встроенные функции и операторы — тоже «утки»: `len` вызывает `__len__`, `for` — `__iter__` или `__getitem__`, `sorted` — `__lt__`, `with` — `__enter__` и `__exit__`. Набор методов, которого ждёт операция, называют **протоколом**. Поддержите протокол — и ваш объект заработает со всем, что его использует (урок 10.2):

```python
class Countdown:
    def __init__(self, start):
        self.start = start

    def __len__(self):
        return self.start

    def __getitem__(self, i):
        if i >= self.start:
            raise IndexError(i)
        return self.start - i


c = Countdown(5)
print(len(c), list(c), sum(c), max(c), 3 in c)
print(sorted(c))
```

`list`, `sum`, `max`, `in` и `sorted` ничего не знают о классе `Countdown`, но умеют перебирать его через `__getitem__`. Отдельный, более удобный протокол итерации — `__iter__` и `__next__` — в части 11.

## Объект как функция

Метод `__call__` делает объект **вызываемым**, как функцию. Это удобно, когда «функции» нужно помнить состояние и настройки:

```python
class Multiplier:
    def __init__(self, k):
        self.k = k
        self.calls = 0

    def __call__(self, x):
        self.calls += 1
        return x * self.k


triple = Multiplier(3)
print(triple(5), triple(10))
print(list(map(triple, [1, 2, 3])))
print(triple.calls, callable(triple), callable(42))
```

Такой объект можно передать везде, где ждут функцию: в `map`, в `key=` у `sorted` (урок 6.5). Сравните с замыканием `make_multiplier` из урока 6.4.

## Проверять или пробовать

Чтобы узнать, умеет ли объект что-то, можно спросить `hasattr(obj, "имя")`, но в духе утиной типизации чаще просто **пробуют** и обрабатывают ошибку (EAFP, урок 7.2):

```python
class Duck:
    def speak(self):
        return "Quack"


class Rock:
    pass


for thing in [Duck(), Rock(), "text"]:
    print(type(thing).__name__, "has speak:", hasattr(thing, "speak"))
    try:
        print("  ", thing.speak())
    except AttributeError:
        print("   cannot speak")
```

`isinstance` уместен там, где объекты разных типов действительно надо обрабатывать по-разному (урок 6.6, `deep_sum`), а не для проверки «умеет ли».

## Protocol для аннотаций

Утиная типизация не мешает аннотациям. `typing.Protocol` описывает «любой объект с такими методами», без наследования. Проверяльщики типов (mypy, pyright) по нему проверят вызовы; при запуске это ничего не меняет:

```python
from typing import Protocol


class Speaker(Protocol):
    def speak(self) -> str: ...


class Duck:
    def speak(self) -> str:
        return "Quack"


def greet(s: Speaker) -> str:
    return "It says: " + s.speak()


print(greet(Duck()))
```

## Проект: библиотека

Соберём несколько классов вместе: книги (`dataclass`, урок 10.5), читатели, библиотека, которая хранит их и выдаёт книги, со своими исключениями (урок 7.4).

```python
from dataclasses import dataclass, field


class LibraryError(Exception):
    pass


@dataclass
class Book:
    isbn: str
    title: str
    author: str
    borrowed_by: str | None = None


@dataclass
class Reader:
    name: str
    limit: int = 2
    books: list[str] = field(default_factory=list)


class Library:
    def __init__(self):
        self.books: dict[str, Book] = {}
        self.readers: dict[str, Reader] = {}

    def add_book(self, book):
        self.books[book.isbn] = book

    def add_reader(self, reader):
        self.readers[reader.name] = reader

    def lend(self, isbn, name):
        book, reader = self.books[isbn], self.readers[name]
        if book.borrowed_by is not None:
            raise LibraryError(f"{book.title!r} is already borrowed by {book.borrowed_by}")
        if len(reader.books) >= reader.limit:
            raise LibraryError(f"{name} has reached the limit of {reader.limit} books")
        book.borrowed_by = name
        reader.books.append(isbn)

    def give_back(self, isbn):
        book = self.books[isbn]
        self.readers[book.borrowed_by].books.remove(isbn)
        book.borrowed_by = None

    def available(self):
        return sorted(b.title for b in self.books.values() if b.borrowed_by is None)


lib = Library()
for isbn, title, author in [("1", "Dune", "Herbert"), ("2", "Emma", "Austen"), ("3", "Ulysses", "Joyce")]:
    lib.add_book(Book(isbn, title, author))
lib.add_reader(Reader("Ann"))
lib.add_reader(Reader("Ben", limit=1))
for isbn, name in [("1", "Ann"), ("1", "Ben"), ("2", "Ben"), ("3", "Ben"), ("3", "Ann")]:
    try:
        lib.lend(isbn, name)
        print(f"lent {isbn} to {name}")
    except LibraryError as e:
        print("refused:", e)
lib.give_back("1")
print("available:", lib.available())
print("Ann has:", lib.readers["Ann"].books)
```

Каждый класс отвечает за своё: `Book` и `Reader` хранят данные, `Library` следит за правилами выдачи. Так программы и растут: из небольших классов, у каждого — одна задача.

```quiz
? Что важно функции при утиной типизации?
+ чтобы у объекта были нужные методы
- чтобы объект был наследником нужного класса
- чтобы объект был встроенного типа

? Какой метод делает объект вызываемым как функция?
= __call__

? Что ждёт `len(obj)` от объекта?
+ метод __len__
- атрибут length
- наследование от list

? Что делает `typing.Protocol` при запуске программы?
+ ничего не проверяет: это подсказка для инструментов проверки типов
- запрещает объекты без нужных методов
- создаёт методы автоматически
```

## Практика

````task
id: py10-shapes-protocol
title: Фигуры без общего родителя
---
Опишите три независимых класса — `Square(side)`, `Circle(r)`, `Triangle(a, b, c)` (площадь — по формуле Герона) — с методами `area()` и `name()`. Функция `report(shapes)` (уже написана) печатает их по убыванию площади. Наследование не используйте.
---starter
import math


def report(shapes):
    for s in sorted(shapes, key=lambda s: s.area(), reverse=True):
        print(f"{s.name():8} {s.area():8.2f}")
    print(f"{'total':8} {sum(s.area() for s in shapes):8.2f}")


report([Square(3), Circle(2), Triangle(3, 4, 5), Square(1.5)])
---solution
import math


class Square:
    def __init__(self, side):
        self.side = side

    def area(self):
        return self.side ** 2

    def name(self):
        return "square"


class Circle:
    def __init__(self, r):
        self.r = r

    def area(self):
        return math.pi * self.r ** 2

    def name(self):
        return "circle"


class Triangle:
    def __init__(self, a, b, c):
        self.a, self.b, self.c = a, b, c

    def area(self):
        s = (self.a + self.b + self.c) / 2
        return math.sqrt(s * (s - self.a) * (s - self.b) * (s - self.c))

    def name(self):
        return "triangle"


def report(shapes):
    for s in sorted(shapes, key=lambda s: s.area(), reverse=True):
        print(f"{s.name():8} {s.area():8.2f}")
    print(f"{'total':8} {sum(s.area() for s in shapes):8.2f}")


report([Square(3), Circle(2), Triangle(3, 4, 5), Square(1.5)])
---tests
stdout:
circle      12.57
square       9.00
triangle     6.00
square       2.25
total       29.82
---rules
forbid /class\s+\w+\s*\(/ Do not use inheritance: duck typing is enough.
---hint
Каждому классу хватит `__init__`, `area` и `name`: `report` не знает классов, она только вызывает методы.
````

````task
id: py10-call-counter
title: Считающая функция
---
Напишите класс `Memo(func)`: объект вызывается как функция одного аргумента, запоминает результаты в словаре и не вызывает `func` повторно для того же аргумента. Атрибуты `hits` (ответ взят из памяти) и `misses` (пришлось вызвать `func`). Проверьте на медленной рекурсивной функции Фибоначчи (урок 6.6).
---starter
class Memo:
    pass


def slow_fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


fib = Memo(slow_fib)
print(fib(30), fib(50))
print("misses:", fib.misses, "hits:", fib.hits)
print(fib(30), "hits:", fib.hits)
---solution
class Memo:
    def __init__(self, func):
        self.func = func
        self.cache = {}
        self.hits = 0
        self.misses = 0

    def __call__(self, x):
        if x in self.cache:
            self.hits += 1
            return self.cache[x]
        self.misses += 1
        result = self.func(x)
        self.cache[x] = result
        return result


def slow_fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


fib = Memo(slow_fib)
print(fib(30), fib(50))
print("misses:", fib.misses, "hits:", fib.hits)
print(fib(30), "hits:", fib.hits)
---tests
stdout:
832040 12586269025
misses: 51 hits: 49
832040 hits: 50
---rules
require /def __call__/ Make the objects callable with __call__.
---hint
`slow_fib` вызывает не себя, а `fib` — то есть объект `Memo`. Поэтому каждое повторное значение берётся из словаря, и рекурсия становится быстрой.
````
