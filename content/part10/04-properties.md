---
id: properties
title: Свойства и методы класса
summary: Соглашение _имя — «внутреннее»; @property — вычисляемый атрибут без скобок; setter с проверкой значения; атрибут только для чтения; @classmethod — альтернативный конструктор; @staticmethod — функция в пространстве имён класса; __slots__ коротко.
---

## Внутренние атрибуты

В Python нет «закрытых» атрибутов: прочитать и изменить можно любой. Вместо запрета действует **соглашение**: имя с одним подчёркиванием `_balance` означает «внутреннее, снаружи не трогать — может измениться без предупреждения». Двойное подчёркивание `__x` искажает имя (`_Класс__x`), чтобы его не задели наследники; для обычной «закрытости» его не используют.

## @property

Иногда значение удобно **вычислять** при обращении, а не хранить: площадь круга, полное имя. Декоратор `@property` превращает метод в атрибут — его читают без скобок:

```python
import math


class Circle:
    def __init__(self, radius):
        self.radius = radius

    @property
    def area(self):
        return math.pi * self.radius ** 2

    @property
    def diameter(self):
        return 2 * self.radius


c = Circle(2)
print(round(c.area, 2), c.diameter)
c.radius = 10
print(round(c.area, 2), c.diameter)
```

Площадь всегда согласована с радиусом: её не нужно пересчитывать вручную после изменения. Присвоить такому свойству нельзя — оно только для чтения:

```python error="AttributeError"
import math


class Circle:
    def __init__(self, radius):
        self.radius = radius

    @property
    def area(self):
        return math.pi * self.radius ** 2


Circle(1).area = 5
```

## Проверка при присваивании

Свойство с **setter** позволяет проверить значение при каждом присваивании, а снаружи это выглядит как обычный атрибут. Само значение хранят во «внутреннем» атрибуте с подчёркиванием:

```python
class Thermostat:
    MIN, MAX = 5, 30

    def __init__(self, target):
        self.target = target          # goes through the setter as well

    @property
    def target(self):
        return self._target

    @target.setter
    def target(self, value):
        if not self.MIN <= value <= self.MAX:
            raise ValueError(f"target must be {self.MIN}..{self.MAX}, got {value}")
        self._target = value


t = Thermostat(21)
t.target = 23
print(t.target)
for bad in [40, 2]:
    try:
        t.target = bad
    except ValueError as e:
        print("error:", e)
print(t.target)
```

Проверка срабатывает и в `__init__`: `self.target = target` идёт через setter. Поэтому неправильный объект нельзя даже создать.

Начинать лучше с обычных атрибутов: в Python не пишут `get_x()`/`set_x()` «на всякий случай». Если позже понадобится проверка, атрибут превращают в свойство — код, который им пользуется, менять не придётся.

## @classmethod

Метод класса получает первым параметром не объект, а **сам класс** (`cls`). Обычное применение — **альтернативный конструктор**: создать объект из строки, файла, другого формата:

```python
class Date:
    def __init__(self, year, month, day):
        self.year, self.month, self.day = year, month, day

    @classmethod
    def from_iso(cls, text):
        year, month, day = (int(p) for p in text.split("-"))
        return cls(year, month, day)

    @classmethod
    def from_dotted(cls, text):
        day, month, year = (int(p) for p in text.split("."))
        return cls(year, month, day)

    def __repr__(self):
        return f"Date({self.year}, {self.month}, {self.day})"


print(Date.from_iso("2026-12-03"))
print(Date.from_dotted("31.12.2026"))
```

Так устроены `datetime.fromisoformat` и `dict.fromkeys` из стандартной библиотеки. `cls(...)` вместо `Date(...)` важно для наследников: метод создаст объект именно того класса, у которого вызван.

## @staticmethod

Статический метод не получает ни объекта, ни класса — это обычная функция, которая лежит в классе, потому что относится к нему по смыслу:

```python
class Temperature:
    @staticmethod
    def c_to_f(c):
        return c * 9 / 5 + 32

    @staticmethod
    def f_to_c(f):
        return (f - 32) * 5 / 9


print(Temperature.c_to_f(100), round(Temperature.f_to_c(98.6), 1))
```

Если функции не нужен ни класс, ни объект, часто проще сделать её обычной функцией модуля.

## __slots__

По умолчанию атрибуты объекта хранятся в словаре, и можно создать любой новый атрибут — даже по опечатке. `__slots__` перечисляет допустимые атрибуты: опечатка станет ошибкой, а объекты займут меньше памяти:

```python
class Pixel:
    __slots__ = ("x", "y", "color")

    def __init__(self, x, y, color):
        self.x, self.y, self.color = x, y, color


p = Pixel(1, 2, "red")
p.color = "blue"
try:
    p.colour = "green"
except AttributeError as e:
    print("error:", e)
```

```quiz
? Как читают свойство, объявленное `@property def area(self)`?
+ obj.area
- obj.area()
- obj.get_area()

? Что означает имя атрибута `_cache`?
+ внутренний атрибут: снаружи не трогать по соглашению
- атрибут, к которому нельзя обратиться
- атрибут класса

? Что получает первым параметром метод с `@classmethod`?
+ класс
- объект
- ничего

? Зачем `@classmethod from_iso` вместо отдельной функции?
+ это альтернативный конструктор, который работает и для наследников
- так быстрее
- иначе нельзя создать объект
```

## Практика

````task
id: py10-temperature-property
title: Температура в двух шкалах
---
Опишите класс `Temperature`, который хранит температуру в градусах Цельсия во внутреннем атрибуте `_celsius`. Свойства `celsius` и `fahrenheit` читаются и записываются (запись в `fahrenheit` пересчитывает Цельсий); значение ниже абсолютного нуля (−273,15 °C) — `ValueError("below absolute zero")`. Метод класса `from_fahrenheit(f)` создаёт объект по Фаренгейту.
---starter
class Temperature:
    pass


t = Temperature(25)
print(t.celsius, t.fahrenheit)
t.fahrenheit = 212
print(t.celsius, t.fahrenheit)
u = Temperature.from_fahrenheit(-40)
print(u.celsius)
for bad in [-300]:
    try:
        t.celsius = bad
    except ValueError as e:
        print("error:", e)
try:
    Temperature.from_fahrenheit(-500)
except ValueError as e:
    print("error:", e)
print(t.celsius)
---solution
class Temperature:
    def __init__(self, celsius):
        self.celsius = celsius

    @property
    def celsius(self):
        return self._celsius

    @celsius.setter
    def celsius(self, value):
        if value < -273.15:
            raise ValueError("below absolute zero")
        self._celsius = value

    @property
    def fahrenheit(self):
        return self._celsius * 9 / 5 + 32

    @fahrenheit.setter
    def fahrenheit(self, value):
        self.celsius = (value - 32) * 5 / 9

    @classmethod
    def from_fahrenheit(cls, f):
        t = cls(0)
        t.fahrenheit = f
        return t


t = Temperature(25)
print(t.celsius, t.fahrenheit)
t.fahrenheit = 212
print(t.celsius, t.fahrenheit)
u = Temperature.from_fahrenheit(-40)
print(u.celsius)
for bad in [-300]:
    try:
        t.celsius = bad
    except ValueError as e:
        print("error:", e)
try:
    Temperature.from_fahrenheit(-500)
except ValueError as e:
    print("error:", e)
print(t.celsius)
---tests
stdout:
25 77.0
100.0 212.0
-40.0
error: below absolute zero
error: below absolute zero
100.0
---rules
require /@property/ Use properties.
require /@classmethod/ Make from_fahrenheit a class method.
---hint
Setter для `fahrenheit` пересчитывает значение и присваивает его `self.celsius` — тогда проверка абсолютного нуля в одном месте работает для обеих шкал.
````
