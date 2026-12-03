---
id: inheritance
title: Наследование
summary: Класс-наследник получает атрибуты и методы родителя; переопределение методов; super() — вызвать метод родителя, в том числе __init__; isinstance и issubclass; полиморфизм — один вызов, разное поведение; абстрактный метод через NotImplementedError и модуль abc; наследование или композиция.
---

## Наследник

Если несколько классов похожи, общее выносят в **родительский** (базовый) класс, а различия — в **наследников**. Наследник указывает родителя в скобках и получает все его методы:

```python
class Animal:
    def __init__(self, name):
        self.name = name

    def describe(self):
        return f"{self.name} the {type(self).__name__.lower()}"

    def speak(self):
        return "..."


class Dog(Animal):
    def speak(self):
        return "Woof"


class Cat(Animal):
    def speak(self):
        return "Meow"


for pet in [Dog("Rex"), Cat("Tom"), Animal("Generic")]:
    print(pet.describe(), "says", pet.speak())
```

`Dog` не определяет `__init__` и `describe` — они взяты у `Animal`. А `speak` наследник **переопределил**: Python ищет метод сначала в классе объекта, потом в родителе.

## super()

Часто наследнику нужно **дополнить** метод родителя, а не заменить. `super()` даёт доступ к методам родителя. Особенно часто так пишут `__init__`: родитель заполняет общие атрибуты, наследник — свои:

```python
class Employee:
    def __init__(self, name, salary):
        self.name = name
        self.salary = salary

    def yearly(self):
        return self.salary * 12

    def __repr__(self):
        return f"{type(self).__name__}({self.name!r}, {self.salary})"


class Manager(Employee):
    def __init__(self, name, salary, bonus):
        super().__init__(name, salary)
        self.bonus = bonus

    def yearly(self):
        return super().yearly() + self.bonus


staff = [Employee("Ann", 2000), Manager("Ben", 3000, 5000)]
for e in staff:
    print(e, e.yearly())
print(sum(e.yearly() for e in staff))
```

Если в наследнике забыть `super().__init__(...)`, атрибуты родителя (`name`, `salary`) не появятся, и первый же метод родителя упадёт с `AttributeError`.

## isinstance

`isinstance(obj, Класс)` истинно и для объектов наследников: менеджер — тоже сотрудник. `issubclass` проверяет отношение между классами:

```python
class Employee:
    pass


class Manager(Employee):
    pass


m = Manager()
print(isinstance(m, Manager), isinstance(m, Employee), isinstance(Employee(), Manager))
print(issubclass(Manager, Employee), issubclass(bool, int))
print(Manager.__mro__)
```

`__mro__` — порядок, в котором Python ищет методы: класс, его родитель и так до `object` — общего предка всех классов. `bool` — наследник `int`, поэтому `True + True == 2`.

## Полиморфизм

Код, который работает с базовым классом, работает и со всеми наследниками — каждый объект сам решает, **как** выполнить метод. Это **полиморфизм**: один вызов — разное поведение.

```python
import math


class Shape:
    def area(self):
        raise NotImplementedError("subclasses must implement area()")

    def __repr__(self):
        return f"{type(self).__name__} with area {self.area():.2f}"


class Circle(Shape):
    def __init__(self, r):
        self.r = r

    def area(self):
        return math.pi * self.r ** 2


class Rect(Shape):
    def __init__(self, w, h):
        self.w, self.h = w, h

    def area(self):
        return self.w * self.h


shapes = [Circle(1), Rect(2, 3), Circle(0.5)]
for s in sorted(shapes, key=lambda s: s.area()):
    print(s)
print(f"total {sum(s.area() for s in shapes):.2f}")
```

`Shape.area` вызывает `NotImplementedError` — так помечают метод, который **обязан** определить наследник.

## Абстрактный класс

Модуль `abc` делает это требование строгим: класс с абстрактным методом нельзя даже создать, пока наследник не определит все такие методы.

```python error="TypeError"
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self):
        ...


class Square(Shape):
    def __init__(self, side):
        self.side = side


Square(3)
```

`@abstractmethod` — декоратор (часть 11): пометка над методом. `...` — пустое тело, как `pass`.

## Наследование или композиция

Наследование выражает отношение «**является**»: менеджер является сотрудником, круг — фигурой. Если же объект просто **содержит** другой («машина имеет двигатель»), используют **композицию** — объект хранит другой объект в атрибуте:

```python
class Engine:
    def __init__(self, power):
        self.power = power

    def start(self):
        return f"engine {self.power} hp started"


class Car:
    def __init__(self, model, power):
        self.model = model
        self.engine = Engine(power)     # a car HAS an engine

    def drive(self):
        return f"{self.model}: {self.engine.start()}"


print(Car("Roadster", 150).drive())
```

Глубокие цепочки наследования трудно понимать; правило «предпочитай композицию наследованию» помогает держать классы простыми.

```quiz
? Что делает `super().__init__(name)` в наследнике?
+ вызывает инициализатор родителя
- создаёт новый объект родителя
- вызывает __init__ самого наследника

? Что вернёт `isinstance(Manager(...), Employee)`, если `class Manager(Employee)`?
+ True
- False

? Что такое полиморфизм?
+ один и тот же вызов метода по-разному работает для объектов разных классов
- наличие нескольких родителей
- изменение класса объекта

? Отношение «машина имеет двигатель» лучше выразить…
+ композицией: атрибут engine
- наследованием: class Car(Engine)
```

## Практика

````task
id: py10-accounts
title: Виды счетов
---
Есть базовый класс `Account` с балансом, `deposit` и `withdraw`. Добавьте наследников: `SavingsAccount(owner, balance, rate)` — метод `add_interest()` начисляет `rate` процентов (баланс округлить до 2 знаков); `CreditAccount(owner, balance, limit)` — снимать можно, пока баланс не уходит ниже `-limit`. Инициализаторы наследников вызывают инициализатор родителя через `super()`. Метод `info()` базового класса возвращает тип счёта, владельца и баланс.
---starter
class Account:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        self.balance += amount

    def can_withdraw(self, amount):
        return amount <= self.balance

    def withdraw(self, amount):
        if not self.can_withdraw(amount):
            raise ValueError(f"{self.owner}: cannot withdraw {amount}")
        self.balance -= amount

    def info(self):
        return f"{type(self).__name__} {self.owner}: {self.balance}"


s = SavingsAccount("Ann", 1000, 2.5)
s.add_interest()
c = CreditAccount("Ben", 100, 500)
c.withdraw(450)
for acc, amount in [(s, 2000), (c, 200), (c, 100)]:
    try:
        acc.withdraw(amount)
    except ValueError as e:
        print("error:", e)
for acc in [s, c, Account("Cid", 5)]:
    print(acc.info())
---solution
class Account:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        self.balance += amount

    def can_withdraw(self, amount):
        return amount <= self.balance

    def withdraw(self, amount):
        if not self.can_withdraw(amount):
            raise ValueError(f"{self.owner}: cannot withdraw {amount}")
        self.balance -= amount

    def info(self):
        return f"{type(self).__name__} {self.owner}: {self.balance}"


class SavingsAccount(Account):
    def __init__(self, owner, balance, rate):
        super().__init__(owner, balance)
        self.rate = rate

    def add_interest(self):
        self.balance = round(self.balance * (1 + self.rate / 100), 2)


class CreditAccount(Account):
    def __init__(self, owner, balance, limit):
        super().__init__(owner, balance)
        self.limit = limit

    def can_withdraw(self, amount):
        return self.balance - amount >= -self.limit


s = SavingsAccount("Ann", 1000, 2.5)
s.add_interest()
c = CreditAccount("Ben", 100, 500)
c.withdraw(450)
for acc, amount in [(s, 2000), (c, 200), (c, 100)]:
    try:
        acc.withdraw(amount)
    except ValueError as e:
        print("error:", e)
for acc in [s, c, Account("Cid", 5)]:
    print(acc.info())
---tests
stdout:
error: Ann: cannot withdraw 2000
error: Ben: cannot withdraw 200
SavingsAccount Ann: 1025.0
CreditAccount Ben: -450
Account Cid: 5
---rules
require /super\(\)/ Call the parent class through super().
require /class SavingsAccount\(Account\)/ SavingsAccount must inherit from Account.
require /class CreditAccount\(Account\)/ CreditAccount must inherit from Account.
---hint
Кредитному счёту достаточно переопределить проверку `can_withdraw`: сам `withdraw` родителя вызовет её и спишет деньги. Это и есть полиморфизм.
````
