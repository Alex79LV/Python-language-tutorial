---
id: sorting
title: Сортировка
summary: sorted возвращает новый список, sort меняет список на месте и возвращает None; reverse; сортировка строк и регистр; key=len, key=str.lower, key=abs; сортировка кортежей по полям; устойчивость и сортировка в два прохода; min и max с key; словарь по значениям — sorted(d, key=d.get).
---

## sorted и sort

`sorted(...)` принимает любую последовательность и возвращает **новый** отсортированный список. Метод `sort()` сортирует **сам список** на месте и, как другие методы списка, возвращает `None`:

```python
nums = [5, 2, 9, 1]
print(sorted(nums), nums)
nums.sort()
print(nums)
print(sorted("python"))
print(sorted({"b": 1, "a": 2}))
```

`sorted` строки даёт список символов, `sorted` словаря — список ключей. Ловушка — сохранить результат `sort()`:

```python
nums = [3, 1, 2]
nums = nums.sort()
print(nums)
```

Обратный порядок — `reverse=True`:

```python
print(sorted([5, 2, 9, 1], reverse=True))
```

## Строки и регистр

Строки сортируются по кодам символов (урок 4.1), поэтому все заглавные идут раньше строчных:

```python
names = ["bob", "Alice", "carol", "Dave"]
print(sorted(names))
```

Чтобы сортировать «как в словаре», нужен **ключ сортировки**.

## Ключ сортировки

Параметр `key` — функция, которую Python применяет к каждому элементу; сортируются элементы по её результату, а в список попадают сами элементы. Функцию передают **без скобок** — её не вызывают, а отдают `sorted`, чтобы тот вызывал её сам:

```python
names = ["bob", "Alice", "carol", "Dave"]
print(sorted(names, key=str.lower))
words = ["kiwi", "fig", "banana", "apple"]
print(sorted(words, key=len))
print(sorted([3, -10, 2, -1], key=abs))
print(max(words, key=len), min(words, key=len))
```

`str.lower` — метод строки, взятый как функция: `str.lower("Alice")` — то же, что `"Alice".lower()`. `min` и `max` тоже принимают `key`. Свои функции для ключа научимся писать в части 6.

## Кортежи

Кортежи и списки сравниваются **по полям**: сначала первые элементы, при равенстве — вторые и так далее. Поэтому список пар сортируется по первому полю, а равные — по второму:

```python
results = [("Ben", 95), ("Ann", 81), ("Cid", 95), ("Ann", 77)]
print(sorted(results))
by_score = sorted([(score, name) for name, score in results], reverse=True)
print(by_score)
```

Во второй строке пары переставлены в `(оценка, имя)`, чтобы сортировать по оценке.

## Устойчивость

Сортировка Python **устойчивая**: элементы с равными ключами остаются в исходном порядке (урок A 2.2). На этом держится сортировка по нескольким признакам в несколько проходов — от второстепенного к главному:

```python
from operator import itemgetter

people = [("Ann", "Riga"), ("Ben", "Tartu"), ("Cid", "Riga"), ("Abe", "Tartu"), ("Bea", "Riga")]
step1 = sorted(people)                          # by name
print(step1)
step2 = sorted(step1, key=itemgetter(1))        # by city; names stay sorted inside each city
for p in step2:
    print(p)
```

`itemgetter(1)` из модуля `operator` — готовая функция «взять элемент с индексом 1»: для пары это город.

## Словарь по значениям

`sorted(словарь)` сортирует ключи. Чтобы упорядочить их по **значениям**, ключом сортировки служит метод `get` того же словаря — он по ключу возвращает значение:

```python
counts = {"the": 7, "cat": 2, "and": 4, "dog": 2}
for word in sorted(counts, key=counts.get, reverse=True):
    print(word, counts[word])
```

`cat` и `dog` встретились по 2 раза и остались в порядке вставки — сортировка устойчива.

```quiz
? Что напечатает `a = [3, 1, 2]; print(a.sort())`?
= None

? В каком порядке `sorted(["b", "A", "a", "B"])`?
+ ['A', 'B', 'a', 'b']
- ['A', 'a', 'B', 'b']
- ['a', 'A', 'b', 'B']
> Заглавные буквы идут раньше строчных.

? Что даёт `sorted(["ccc", "a", "bb"], key=len)`?
= ['a', 'bb', 'ccc']

? Почему пишут `key=len`, а не `key=len()`?
+ sorted сам вызывает функцию для каждого элемента — её нужно передать, а не вызвать
- так короче
- len() без аргумента возвращает длину списка
```

## Практика

````task
id: py5-sort-students
title: Таблица успеваемости
---
В первой строке — число учеников `n`, дальше `n` строк `имя балл`. Напечатайте таблицу по убыванию балла, а при равных баллах — по имени в алфавитном порядке: `1. Ann 95`. Нумерация мест — подряд.
---starter
n = int(input())
---solution
n = int(input())
rows = []
for _ in range(n):
    name, score = input().split()
    rows.append((-int(score), name))
rows.sort()
for place, (neg_score, name) in enumerate(rows, 1):
    print(f"{place}. {name} {-neg_score}")
---tests
stdin: 5\nCid 81\nAnn 95\nBen 81\nDan 99\nEve 81
stdout:
1. Dan 99
2. Ann 95
3. Ben 81
4. Cid 81
5. Eve 81
===
stdin: 1\nSolo 50
stdout:
1. Solo 50
---hint
Пара `(-балл, имя)` сортируется ровно как нужно: минус переворачивает порядок баллов, а при равенстве имена идут по алфавиту. В `for` кортеж из `enumerate` можно распаковать вложенно: `for place, (a, b) in ...`.
````

````task
id: py5-top-words
title: Три самых частых
---
В строке ввода — текст из слов в нижнем регистре. Напечатайте три самых частых слова с числом повторений (`word N`), по убыванию частоты, а при равной частоте — в порядке первого появления. Если разных слов меньше трёх — сколько есть.
---starter
words = input().split()
---solution
words = input().split()
counts = {}
for w in words:
    counts[w] = counts.get(w, 0) + 1
for w in sorted(counts, key=counts.get, reverse=True)[:3]:
    print(w, counts[w])
---tests
stdin: b a c a b d a e b c
stdout:
b 3
a 3
c 2
===
stdin: x y x
stdout:
x 2
y 1
---hint
Посчитайте частоты словарём (урок 5.4) и отсортируйте его ключи по значениям: `sorted(counts, key=counts.get, reverse=True)`. Устойчивость сохранит порядок появления равных — `reverse=True` её не ломает.
````
