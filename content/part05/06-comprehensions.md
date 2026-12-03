---
id: comprehensions
title: Включения
summary: Включение списка [выражение for x in ...] вместо цикла с append; условие if; условное выражение внутри; вложенные циклы и плоский список; таблица включением без ловушки общей строки; включения словаря и множества; any и all; когда цикл понятнее.
---

## Список одной строкой

Мы много раз писали цикл «пустой список, перебор, `append`». У этой схемы есть короткая запись — **включение списка** (*list comprehension*):

```python
squares = []
for n in range(1, 6):
    squares.append(n * n)
print(squares)

squares = [n * n for n in range(1, 6)]
print(squares)
```

В квадратных скобках: сначала **что** положить в список, потом `for` — **откуда** брать. Читается почти как математика: «квадраты `n` для `n` от 1 до 5».

```python
words = ["apple", "kiwi", "banana"]
print([w.upper() for w in words])
print([len(w) for w in words])
numbers = [int(s) for s in "4 8 15 16 23 42".split()]
print(numbers, sum(numbers))
```

Последняя строка — привычный приём: прочитать числа из строки в список.

## Отбор по условию

После `for` можно поставить `if` — в список попадут только подходящие элементы:

```python
numbers = [5, -3, 12, 0, -8, 7]
print([x for x in numbers if x > 0])
print([x * 2 for x in numbers if x % 2 == 0])
words = ["level", "python", "noon", "code"]
print([w for w in words if w == w[::-1]])
```

Не путайте с **условным выражением** (урок 3.1) — оно стоит **перед** `for` и не отбирает, а выбирает значение для каждого элемента:

```python
numbers = [5, -3, 12, 0, -8]
print([x if x > 0 else 0 for x in numbers])
print(["even" if x % 2 == 0 else "odd" for x in numbers])
```

## Несколько for

Во включении может быть несколько `for` — они вложены в том же порядке, что и в обычных циклах:

```python
pairs = [(a, b) for a in "xy" for b in [1, 2, 3]]
print(pairs)
grid = [[1, 2, 3], [4, 5, 6]]
flat = [x for row in grid for x in row]
print(flat)
```

Включение внутри включения строит таблицу. Каждая строка создаётся заново, поэтому ловушки `[[0] * 3] * 3` (урок 5.2) здесь нет:

```python
table = [[0] * 3 for _ in range(3)]
table[0][0] = 1
print(table)
mult = [[r * c for c in range(1, 5)] for r in range(1, 4)]
for row in mult:
    print(row)
```

## Словари и множества

Так же строят словари — в фигурных скобках с `ключ: значение` — и множества:

```python
words = ["apple", "kiwi", "banana", "fig"]
lengths = {w: len(w) for w in words}
print(lengths)
first_letters = {w[0] for w in words}
print(sorted(first_letters))
prices = {"tea": 1.8, "cake": 3.2, "coffee": 2.5}
cheap = {k: v for k, v in prices.items() if v < 3}
print(cheap)
swapped = {v: k for k, v in lengths.items()}
print(swapped)
```

В `swapped` ключи и значения поменялись местами. Здесь все длины разные, и потерь нет; если бы два слова имели одинаковую длину, в «перевёрнутом» словаре осталось бы только последнее из них: ключи не повторяются.

## any и all

`any` возвращает `True`, если **хоть один** элемент истинный, `all` — если **все**. Вместе с включением это короткая проверка условия для всего списка:

```python
numbers = [4, 8, 15, 16, 23, 42]
print(any(x > 40 for x in numbers))
print(all(x > 0 for x in numbers))
print(all(x % 2 == 0 for x in numbers))
password = "Secret2026"
print(any(ch.isdigit() for ch in password), any(ch.isupper() for ch in password))
```

Здесь скобки включения пропущены — внутри вызова функции можно писать просто `x > 40 for x in numbers`. Такая запись — *генераторное выражение*: оно не строит список целиком, а выдаёт значения по одному (подробнее — в части 11), и `any` останавливается на первом `True`.

## Когда цикл лучше

Включение хорошо, когда в нём одна мысль: «преобразовать» или «отобрать». Если внутри нужны несколько шагов, печать, `break` или сложные условия — обычный цикл понятнее. Включение ради побочного эффекта (`[print(x) for x in items]`) — плохой стиль: оно строит ненужный список.

```quiz
? Что даёт `[x * x for x in range(4)]`?
= [0, 1, 4, 9]

? Что даёт `[x for x in [3, -1, 4, -5] if x < 0]`?
= [-1, -5]

? Чем отличаются `[a if c else b for x in s]` и `[a for x in s if c]`?
+ первое выбирает значение для каждого элемента, второе отбирает элементы
- ничем
- второе — ошибка

? Что вернёт `all(x > 0 for x in [])`?
+ True
- False
> Для пустой последовательности «все удовлетворяют» — истинно, как и в математике.
```

## Практика

````task
id: py5-matrix-sum
title: Сумма матриц
---
В первой строке ввода — размеры `r c`, дальше две матрицы по `r` строк из `c` целых чисел. Напечатайте их сумму построчно. Прочитайте матрицы и посчитайте сумму **включениями** (без `append`).
---starter
r, c = [int(s) for s in input().split()]
---solution
r, c = [int(s) for s in input().split()]
a = [[int(s) for s in input().split()] for _ in range(r)]
b = [[int(s) for s in input().split()] for _ in range(r)]
total = [[a[i][j] + b[i][j] for j in range(c)] for i in range(r)]
for row in total:
    print(" ".join(str(x) for x in row))
---tests
stdin: 2 3\n1 2 3\n4 5 6\n10 20 30\n40 50 60
stdout:
11 22 33
44 55 66
===
stdin: 1 1\n-5\n5
stdout:
0
---rules
forbid /append/ Build the matrices with comprehensions.
---hint
Матрица — список строк: `[[int(s) for s in input().split()] for _ in range(r)]`. Сумма — включение внутри включения по индексам `i` и `j`.
````

````task
id: py5-word-lengths
title: Слова по длине
---
В строке ввода — слова. Напечатайте словарь «длина → отсортированный список **разных** слов этой длины» для длин по возрастанию, каждую длину на своей строке: `3: ['cat', 'dog']`. Слова сравниваются без учёта регистра и печатаются в нижнем регистре.
---starter
words = input().lower().split()
---solution
words = input().lower().split()
lengths = sorted({len(w) for w in words})
for n in lengths:
    print(f"{n}: {sorted({w for w in words if len(w) == n})}")
---tests
stdin: The cat and the dog saw a Bird near the Tree
stdout:
1: ['a']
3: ['and', 'cat', 'dog', 'saw', 'the']
4: ['bird', 'near', 'tree']
===
stdin: one
stdout:
3: ['one']
---hint
Множество длин `{len(w) for w in words}` даёт длины без повторов; для каждой длины множество слов этой длины убирает повторы, `sorted` упорядочивает.
````
