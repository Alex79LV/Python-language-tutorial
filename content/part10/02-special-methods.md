---
id: dunder-methods
title: Специальные методы
summary: Методы с двойным подчёркиванием, которые Python вызывает сам; __str__ и __repr__ — как объект печатается; __eq__ — сравнение; __lt__ и functools.total_ordering — сортировка; __len__, __contains__, __getitem__ — объект как коллекция; __add__ и __mul__ — арифметика; NotImplemented.
---

## Python вызывает их сам

Методы с именами вида `__имя__` («dunder» — *double underscore*) — **специальные**: их не вызывают напрямую, их вызывает Python, когда объект участвует в обычных операциях. `__init__` — первый из них. Запись `len(x)` превращается в `x.__len__()`, `a + b` — в `a.__add__(b)`, `print(x)` — в `x.__str__()`. Определив такой метод, мы учим свой класс работать со встроенными функциями и операторами.

## __str__ и __repr__

- `__str__` — строка «для человека», её показывают `print` и `str()`;
- `__repr__` — строка «для программиста», её показывают `repr()`, интерактивный режим и списки при печати. Хороший `__repr__` выглядит как код, создающий такой же объект.

```python
class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __repr__(self):
        return f"Point({self.x}, {self.y})"

    def __str__(self):
        return f"({self.x}; {self.y})"


p = Point(3, 4)
print(p)
print(repr(p))
print([p, Point(0, 0)])
print(f"{p} and {p!r}")
```

Список печатает элементы через `repr`. Если `__str__` нет, Python использует `__repr__` и для `print` — поэтому, если писать только один, пишут `__repr__`.

## Сравнение

Без `__eq__` два объекта равны, только если это один и тот же объект (`is`). Обычно же нужно сравнение по значению:

```python
class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __repr__(self):
        return f"Point({self.x}, {self.y})"

    def __eq__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        return (self.x, self.y) == (other.x, other.y)


print(Point(1, 2) == Point(1, 2), Point(1, 2) == Point(2, 1))
print(Point(1, 2) != Point(1, 2))
print(Point(1, 2) == (1, 2))
print(Point(3, 4) in [Point(1, 1), Point(3, 4)])
```

`NotImplemented` — особое значение «не умею сравнивать с этим»: Python тогда попробует сравнение с другой стороны и в итоге решит, что объекты не равны. `!=` и `in` работают сами через `__eq__`.

## Порядок и сортировка

Для `<` нужен `__lt__` (*less than*). Достаточно определить `__eq__` и `__lt__`, а декоратор `functools.total_ordering` допишет `<=`, `>`, `>=`. С `__lt__` объекты сортируются `sorted` и находятся `min`/`max`:

```python
from functools import total_ordering


@total_ordering
class Version:
    def __init__(self, text):
        self.parts = tuple(int(p) for p in text.split("."))

    def __repr__(self):
        return "Version('" + ".".join(map(str, self.parts)) + "')"

    def __eq__(self, other):
        return self.parts == other.parts

    def __lt__(self, other):
        return self.parts < other.parts


versions = [Version("1.10.0"), Version("1.2.3"), Version("1.9"), Version("2.0")]
print(sorted(versions))
print(max(versions), Version("1.10") > Version("1.9"))
```

Строки `"1.10"` и `"1.9"` сравнились бы неправильно (урок 4.1), а кортежи чисел — правильно.

## Объект как коллекция

`__len__` даёт `len()`, `__contains__` — оператор `in`, `__getitem__` — индексы `[]` (и заодно перебор в `for`):

```python
class Playlist:
    def __init__(self, name, songs):
        self.name = name
        self.songs = list(songs)

    def __len__(self):
        return len(self.songs)

    def __contains__(self, song):
        return song in self.songs

    def __getitem__(self, index):
        return self.songs[index]


p = Playlist("road", ["Intro", "Drive", "Rain", "Home"])
print(len(p), "Rain" in p, "Snow" in p)
print(p[0], p[-1], p[1:3])
for song in p:
    print(song, end=" ")
print()
print(bool(Playlist("empty", [])))
```

Пустой плейлист — ложь: при проверке истинности Python смотрит на `__len__` (урок 3.2).

## Арифметика

`__add__`, `__sub__`, `__mul__` и другие определяют операторы. Метод возвращает **новый** объект и не меняет операнды:

```python
class Vector:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def __repr__(self):
        return f"Vector({self.x}, {self.y})"

    def __add__(self, other):
        return Vector(self.x + other.x, self.y + other.y)

    def __mul__(self, k):
        return Vector(self.x * k, self.y * k)

    def __rmul__(self, k):
        return self * k

    def __abs__(self):
        return (self.x ** 2 + self.y ** 2) ** 0.5


a = Vector(1, 2)
b = Vector(3, 4)
print(a + b, a * 3, 3 * a, abs(b))
```

`3 * a` сначала пробует `int.__mul__(3, a)` — число не умеет умножаться на вектор и возвращает `NotImplemented`, — тогда Python вызывает «правый» метод `a.__rmul__(3)`.

```quiz
? Какой метод вызывает `print(obj)`?
+ __str__ (а если его нет — __repr__)
- __print__
- __init__

? Что будет при `Point(1, 2) == Point(1, 2)` без `__eq__` в классе?
+ False: это разные объекты
- True
- ошибка

? Какой метод нужен, чтобы работал `len(obj)`?
= __len__

? Зачем `__rmul__`?
+ чтобы работало умножение, когда объект стоит справа: 3 * v
- для умножения матриц
- чтобы умножение меняло объект
```

## Практика

````task
id: py10-money
title: Деньги
---
Опишите класс `Money(amount, currency)` — сумма хранится в центах (целое число). Нужны: `__repr__` вида `Money('12.50 EUR')`, `__str__` вида `12.50 EUR`, `__eq__`, `__lt__` (сравнивать можно только одну валюту — иначе `ValueError("currency mismatch")`), `__add__` (тоже только одна валюта). Конструктор принимает сумму строкой `"12.5"` и переводит её в центы без `float`: целая и дробная части отдельно.
---starter
class Money:
    pass


a = Money("12.5", "EUR")
b = Money("0.75", "EUR")
print(a, repr(b))
print(a + b, a == Money("12.50", "EUR"), b < a)
print(sorted([a, b, Money("3", "EUR")]))
try:
    a + Money("1", "USD")
except ValueError as e:
    print("error:", e)
---solution
class Money:
    def __init__(self, amount, currency):
        whole, _, frac = amount.partition(".")
        self.cents = int(whole) * 100 + int((frac + "00")[:2])
        self.currency = currency

    def __str__(self):
        return f"{self.cents // 100}.{self.cents % 100:02d} {self.currency}"

    def __repr__(self):
        return f"Money('{self}')"

    def _check(self, other):
        if self.currency != other.currency:
            raise ValueError("currency mismatch")

    def __eq__(self, other):
        return (self.cents, self.currency) == (other.cents, other.currency)

    def __lt__(self, other):
        self._check(other)
        return self.cents < other.cents

    def __add__(self, other):
        self._check(other)
        result = Money("0", self.currency)
        result.cents = self.cents + other.cents
        return result


a = Money("12.5", "EUR")
b = Money("0.75", "EUR")
print(a, repr(b))
print(a + b, a == Money("12.50", "EUR"), b < a)
print(sorted([a, b, Money("3", "EUR")]))
try:
    a + Money("1", "USD")
except ValueError as e:
    print("error:", e)
---tests
stdout:
12.50 EUR Money('0.75 EUR')
13.25 EUR True True
[Money('0.75 EUR'), Money('3.00 EUR'), Money('12.50 EUR')]
error: currency mismatch
---rules
forbid /float/ Keep money in integer cents, without float.
---hint
`"12.5".partition(".")` даёт `("12", ".", "5")`; дробную часть дополните нулями до двух цифр: `(frac + "00")[:2]`. Для `sorted` хватит `__lt__`.
````

````task
id: py10-matrix
title: Матрица 2 × 2
---
Опишите класс `Matrix2` для матриц 2 × 2 (строки — кортежи): `__repr__` вида `Matrix2((1, 2), (3, 4))`, `__eq__`, `__add__`, `__mul__` (произведение матриц, а на число — умножение всех элементов), `__rmul__` для `число * матрица` и метод `det()` — определитель.
---starter
class Matrix2:
    def __init__(self, row0, row1):
        self.rows = (tuple(row0), tuple(row1))


a = Matrix2((1, 2), (3, 4))
b = Matrix2((0, 1), (1, 0))
print(a + b)
print(a * b, b * a)
print(a * 2, 2 * a)
print(a.det(), (a * b).det())
print(a * b == b * a, b * b == Matrix2((1, 0), (0, 1)))
---solution
class Matrix2:
    def __init__(self, row0, row1):
        self.rows = (tuple(row0), tuple(row1))

    def __repr__(self):
        return f"Matrix2({self.rows[0]}, {self.rows[1]})"

    def __eq__(self, other):
        return self.rows == other.rows

    def __add__(self, other):
        return Matrix2(*[[self.rows[i][j] + other.rows[i][j] for j in range(2)] for i in range(2)])

    def __mul__(self, other):
        if isinstance(other, Matrix2):
            return Matrix2(*[[sum(self.rows[i][k] * other.rows[k][j] for k in range(2)) for j in range(2)]
                             for i in range(2)])
        return Matrix2(*[[x * other for x in row] for row in self.rows])

    def __rmul__(self, k):
        return self * k

    def det(self):
        (a, b), (c, d) = self.rows
        return a * d - b * c


a = Matrix2((1, 2), (3, 4))
b = Matrix2((0, 1), (1, 0))
print(a + b)
print(a * b, b * a)
print(a * 2, 2 * a)
print(a.det(), (a * b).det())
print(a * b == b * a, b * b == Matrix2((1, 0), (0, 1)))
---tests
stdout:
Matrix2((1, 3), (4, 4))
Matrix2((2, 1), (4, 3)) Matrix2((3, 4), (1, 2))
Matrix2((2, 4), (6, 8)) Matrix2((2, 4), (6, 8))
-2 2
False True
---hint
Элемент произведения `[i][j]` — сумма `self[i][k] * other[k][j]` по `k`. Распаковка `(a, b), (c, d) = self.rows` даёт четыре элемента сразу.
````
