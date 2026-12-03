---
id: collections-module
title: Модуль collections
summary: Counter — подсчёт одной строкой, most_common, сложение и вычитание счётчиков; defaultdict — значение по умолчанию для нового ключа, группировка; namedtuple — кортеж с именами полей; deque — напоминание; ChainMap — поиск по нескольким словарям.
---

## Counter

В уроке 5.4 мы считали слова словарём и `get(word, 0) + 1`. `Counter` делает это сам: передайте ему последовательность — получите словарь «элемент → сколько раз».

```python
from collections import Counter

words = "the cat and the dog and the bird".split()
counts = Counter(words)
print(counts)
print(counts["the"], counts["fish"])
print(counts.most_common(2))
print(Counter("mississippi").most_common())
```

Для отсутствующего ключа `Counter` возвращает 0, а не `KeyError`. `most_common(k)` — `k` самых частых по убыванию; при равенстве — в порядке первого появления.

Счётчики можно обновлять, складывать и вычитать:

```python
from collections import Counter

stock = Counter(apple=5, pear=2)
stock.update(["apple", "plum", "plum"])
print(stock)
sold = Counter(apple=4, plum=1)
print(stock - sold)
print(stock + sold)
print(sum(stock.values()), stock.total())
```

Вычитание `-` убирает элементы с нулевым и отрицательным результатом. `total()` — сумма всех количеств.

## defaultdict

`defaultdict` — словарь, который для **нового** ключа сам создаёт значение, вызывая заданную функцию: `list` даёт пустой список, `int` — ноль, `set` — пустое множество. Это замена `setdefault` (урок 5.4):

```python
from collections import defaultdict

words = ["apple", "avocado", "banana", "blueberry", "cherry", "apricot"]
by_letter = defaultdict(list)
for w in words:
    by_letter[w[0]].append(w)
print(dict(by_letter))

lengths = defaultdict(int)
for w in words:
    lengths[len(w)] += 1
print(sorted(lengths.items()))
```

Значение создаётся при **обращении** к ключу — даже при чтении. Поэтому проверку «есть ли ключ» делают через `in`, а не через `d[key]`:

```python
from collections import defaultdict

d = defaultdict(list)
print("x" in d)
print(d["x"])
print("x" in d, dict(d))
```

## namedtuple

Кортеж `(3, 4)` не говорит, что в нём. `namedtuple` создаёт тип кортежа с **именами полей**: к элементам можно обращаться и по имени, и по индексу, а печатается он понятно.

```python
from collections import namedtuple

Point = namedtuple("Point", ["x", "y"])
p = Point(3, 4)
print(p)
print(p.x, p[1])
x, y = p
print(x + y)
q = p._replace(x=10)
print(q, p)
print(p._asdict())
```

Это по-прежнему кортеж: неизменяемый, распаковывается, сравнивается по полям. `_replace` возвращает **новый** кортеж с изменённым полем. Для записей с поведением и изменяемыми полями в части 10 будет `dataclass`.

```python
from collections import namedtuple

City = namedtuple("City", "name country population")
cities = [City("Riga", "LV", 605), City("Tartu", "EE", 97), City("Vilnius", "LT", 592)]
for c in sorted(cities, key=lambda c: c.population, reverse=True):
    print(f"{c.name:8} {c.country} {c.population:4}")
```

Поля можно перечислить и одной строкой через пробел.

## deque

`deque` — двусторонняя очередь с быстрыми операциями на обоих концах, `rotate` и `maxlen`; подробно — урок A 3.2.

```python
from collections import deque

last_three = deque(maxlen=3)
for x in range(1, 6):
    last_three.append(x)
print(list(last_three))
```

## ChainMap

`ChainMap` ищет ключ в нескольких словарях по очереди и берёт первое найденное значение. Так удобно складывать настройки слоями: заданные пользователем перекрывают значения по умолчанию.

```python
from collections import ChainMap

defaults = {"theme": "light", "font": 12, "lang": "en"}
user = {"theme": "dark"}
settings = ChainMap(user, defaults)
print(settings["theme"], settings["font"])
print(dict(settings))
```

```quiz
? Что вернёт `Counter("banana")["a"]`?
= 3

? Что вернёт `Counter("abc")["z"]`?
+ 0
- KeyError
- None

? Что создаст `defaultdict(list)` для нового ключа?
+ пустой список
- None
- ошибку KeyError

? Как получить поле `y` у `p = Point(3, 4)` из namedtuple?
+ p.y или p[1]
- только p[1]
- p["y"]
```

## Практика

````task
id: py8-anagram-check
title: Анаграммы через Counter
---
В строке ввода — две фразы через `|`. Напечатайте `anagrams`, если они состоят из одних и тех же букв (без учёта регистра, пробелов и знаков препинания). Иначе напечатайте `not anagrams` и на второй строке — буквы, которых не хватает во второй фразе, и буквы, которые в ней лишние: `missing: …` и `extra: …` (буквы с повторами, по алфавиту, слитно; пусто — `-`).
---starter
from collections import Counter

first, second = input().split("|")
---solution
from collections import Counter

first, second = input().split("|")
a = Counter(ch for ch in first.lower() if ch.isalpha())
b = Counter(ch for ch in second.lower() if ch.isalpha())
if a == b:
    print("anagrams")
else:
    print("not anagrams")
    missing = "".join(sorted((a - b).elements()))
    extra = "".join(sorted((b - a).elements()))
    print("missing:", missing or "-")
    print("extra:", extra or "-")
---tests
stdin: Dormitory|Dirty room!
stdout:
anagrams
===
stdin: listen|silent
stdout:
anagrams
===
stdin: hello world|hello word
stdout:
not anagrams
missing: l
extra: -
===
stdin: abc|abcd
stdout:
not anagrams
missing: -
extra: d
---rules
require /Counter/ Compare letter counts with Counter.
---hint
`(a - b).elements()` перечисляет буквы с повторами — столько раз, сколько их не хватает.
````

````task
id: py8-group-by-dept
title: Сотрудники по отделам
---
В первой строке — число `n`, дальше `n` строк `имя отдел зарплата`. Опишите запись `namedtuple("Employee", "name dept salary")`, сгруппируйте сотрудников по отделам с `defaultdict(list)` и напечатайте отделы по алфавиту: `отдел: N people, total T, top имя` (top — самая высокая зарплата, при равенстве — первый по вводу).
---starter
from collections import defaultdict, namedtuple

n = int(input())
---solution
from collections import defaultdict, namedtuple

Employee = namedtuple("Employee", "name dept salary")
n = int(input())
by_dept = defaultdict(list)
for _ in range(n):
    name, dept, salary = input().split()
    e = Employee(name, dept, int(salary))
    by_dept[e.dept].append(e)
for dept in sorted(by_dept):
    people = by_dept[dept]
    top = max(people, key=lambda e: e.salary)
    total = sum(e.salary for e in people)
    print(f"{dept}: {len(people)} people, total {total}, top {top.name}")
---tests
stdin: 5\nAnn it 3000\nBen sales 2000\nCid it 3500\nDan hr 2500\nEve sales 2000
stdout:
hr: 1 people, total 2500, top Dan
it: 2 people, total 6500, top Cid
sales: 2 people, total 4000, top Ben
===
stdin: 1\nZoe ops 100
stdout:
ops: 1 people, total 100, top Zoe
---rules
require /namedtuple/ Describe the record with namedtuple.
require /defaultdict/ Group with defaultdict.
---hint
`max(people, key=lambda e: e.salary)` вернёт первого из равных — как раз то, что нужно.
````
