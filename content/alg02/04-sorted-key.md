---
id: alg-sorted-key
title: sorted, ключи и сортировка подсчётом
summary: Встроенная сортировка в работе — key, reverse, сортировка по нескольким полям, устойчивость; сортировка подсчётом за O(n + k) и когда она выгоднее.
---

## sorted и list.sort

Две встроенные сортировки делают одно и то же:

- `sorted(iterable)` — возвращает **новый** список, исходные данные не меняются; принимает что угодно перебираемое: строку, кортеж, множество, ключи словаря;
- `a.sort()` — сортирует **сам список** на месте и возвращает `None`.

```python
words = ["pear", "Apple", "fig", "banana"]
print(sorted(words))                 # uppercase letters go before lowercase
print(sorted(words, reverse=True))
print(sorted("python"))              # a string gives a list of characters
words.sort()
print(words)
print(words.sort())                  # a common mistake: sort() returns None
```

## Параметр key

`key` — функция, которая по элементу возвращает **ключ сравнения**. Сортировка сравнивает ключи, а в результат кладёт сами элементы. Функция вызывается один раз для каждого элемента.

```python
words = ["pear", "Apple", "fig", "banana"]
print(sorted(words, key=len))                 # by length
print(sorted(words, key=str.lower))           # ignoring case
print(sorted(words, key=lambda w: w[-1]))     # by the last letter

prices = {"tea": 120, "coffee": 250, "juice": 90}
print(sorted(prices, key=prices.get))         # dict keys by their values
print(max(prices, key=prices.get))            # min and max accept key too
```

## По нескольким полям

Ключ может быть **кортежем**: кортежи сравниваются по первому элементу, при равенстве — по второму и так далее. Чтобы одно поле шло по убыванию, а другое по возрастанию, у числа меняют знак:

```python
students = [("Bob", 4, 17), ("Ann", 5, 16), ("Dan", 4, 16), ("Cid", 5, 17)]

# grade descending, then name ascending
for name, grade, age in sorted(students, key=lambda s: (-s[1], s[0])):
    print(name, grade, age)
```

Другой способ — воспользоваться **устойчивостью**: отсортировать сначала по второстепенному полю, потом по главному. Равные по главному полю останутся в порядке второстепенного:

```python
students = [("Bob", 4, 17), ("Ann", 5, 16), ("Dan", 4, 16), ("Cid", 5, 17)]
result = sorted(students, key=lambda s: s[0])                     # by name
result = sorted(result, key=lambda s: s[1], reverse=True)         # by grade, stable
print(result)
```

Так можно сортировать и строки по убыванию, где минус не применить.

## Сортировка подсчётом

Сортировки сравнениями не бывают быстрее `O(n log n)` в худшем случае — это доказанная граница. Но если значения — **небольшие целые числа** из известного диапазона `0..k`, можно вовсе не сравнивать: посчитать, сколько раз встречается каждое значение, и выписать значения по порядку. Это **сортировка подсчётом**, `O(n + k)`:

```python
def counting_sort(values, k):
    counts = [0] * (k + 1)
    for x in values:          # O(n): count every value
        counts[x] += 1
    result = []
    for value in range(k + 1):    # O(k): write values in order
        result.extend([value] * counts[value])
    return result

grades = [5, 3, 4, 5, 2, 4, 4, 5, 3]
print(counting_sort(grades, 5))
print(sorted(grades))
```

Для миллиона оценок от 2 до 5 это миллион шагов вместо двадцати миллионов. Но при больших `k` (например, числа до миллиарда) массив счётчиков слишком велик — тогда выгоднее обычная сортировка.

Для подсчёта есть готовый `collections.Counter`:

```python
from collections import Counter

grades = [5, 3, 4, 5, 2, 4, 4, 5, 3]
counts = Counter(grades)
print(counts)
print(sorted(counts.items()))
print(counts.most_common(2))
```

```quiz
? Чем `sorted(a)` отличается от `a.sort()`?
+ `sorted` возвращает новый список, `a.sort()` меняет сам список и возвращает None
- `sorted` работает быстрее
- `a.sort()` устойчива, а `sorted` нет
> Обе устойчивы и одинаково быстры.

? Что выведет `print(sorted(["bb", "a", "ccc"], key=len))`?
= ['a', 'bb', 'ccc']
> Сортировка по длине строки.

? Как отсортировать записи по оценке по убыванию, а при равной оценке — по имени по возрастанию?
+ `key=lambda s: (-s.grade, s.name)`
- `key=lambda s: (s.grade, s.name), reverse=True`
- `key=lambda s: -s.grade - s.name`
> `reverse=True` перевернёт и порядок имён; минус у числа меняет направление только для оценки.

? Когда сортировка подсчётом хуже обычной?
+ когда диапазон значений k намного больше числа элементов
- когда элементов много
- когда есть повторы
> Нужен массив счётчиков длины k + 1 и проход по нему.
```

## Практика

````task
id: alg-ex-2-leaderboard
title: Таблица результатов
---
В первой строке ввода — число участников `n`, далее `n` строк `name points time`: имя, очки и время в секундах. Напечатайте таблицу: больше очков — выше; при равных очках выше тот, у кого меньше время; при равенстве и того и другого — по имени по алфавиту. Формат строки: `место. name points time`.
---starter
n = int(input())
rows = []
for _ in range(n):
    name, points, time = input().split()
    rows.append((name, int(points), int(time)))
---solution
n = int(input())
rows = []
for _ in range(n):
    name, points, time = input().split()
    rows.append((name, int(points), int(time)))
rows.sort(key=lambda r: (-r[1], r[2], r[0]))
for place, (name, points, time) in enumerate(rows, start=1):
    print(f"{place}. {name} {points} {time}")
---tests
stdin: 5\nann 10 300\nbob 12 500\ncid 10 250\ndan 12 500\neve 7 100
stdout:
1. bob 12 500
2. dan 12 500
3. cid 10 250
4. ann 10 300
5. eve 7 100
===
stdin: 1\nzed 0 0
stdout:
1. zed 0 0
---rules
require /\bkey\s*=/ Use sort or sorted with a key.
---hint
Ключ — кортеж `(-points, time, name)`: минус делает очки «по убыванию».
````

````task
id: alg-ex-2-counting
title: Сортировка подсчётом
---
В первой строке ввода — числа от 0 до 100 (возраст посетителей). Отсортируйте их подсчётом за `O(n + k)` и напечатайте через пробел. Второй строкой напечатайте самый частый возраст (если таких несколько — наименьший). Без `sorted`, `sort` и `Counter`.
---starter
ages = list(map(int, input().split()))
counts = [0] * 101
---solution
ages = list(map(int, input().split()))
counts = [0] * 101
for a in ages:
    counts[a] += 1
result = []
for age in range(101):
    result.extend([age] * counts[age])
print(*result)
best = 0
for age in range(101):
    if counts[age] > counts[best]:
        best = age
print(best)
---tests
stdin: 30 25 30 41 25 30 7
stdout:
7 25 25 30 30 30 41
30
===
stdin: 100 0 100 0
stdout:
0 0 100 100
0
---rules
forbid /\bsorted\b|\.sort\b|\bCounter\b/ Count the values in a list of 101 counters.
---hint
`counts[a] += 1` для каждого возраста; потом пройдите по `range(101)` и выпишите каждое значение столько раз, сколько оно встретилось.
````
