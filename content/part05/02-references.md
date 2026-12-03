---
id: lists-copy
title: Ссылки, копии и вложенные списки
summary: Переменная — имя, а не коробка; две переменные на один список; is и ==; копии — срез, copy, list(); вложенные списки и таблицы; ловушка [[0] * 3] * 3; мелкая и глубокая копия; изменение списка во время перебора; enumerate и zip.
---

## Два имени — один список

Переменная — это **имя**, привязанное к значению (урок 2.1). Присваивание `b = a` не копирует список: оно привязывает второе имя к **тому же** списку. Изменение через одно имя видно через другое:

```python
a = [1, 2, 3]
b = a
b.append(4)
print(a)
print(a is b)
```

`is` проверяет, один ли это объект; `==` — равны ли значения. Два разных списка с одинаковыми элементами равны, но не одно и то же:

```python
a = [1, 2, 3]
c = [1, 2, 3]
print(a == c, a is c)
c.append(4)
print(a, c)
```

Со строками и числами такого сюрприза не бывает: они неизменяемы, и любое «изменение» создаёт новое значение (урок 4.1).

## Копия

Чтобы получить независимый список, его копируют — срезом `[:]`, методом `copy()` или функцией `list()`:

```python
original = ["a", "b", "c"]
copy1 = original[:]
copy2 = original.copy()
copy3 = list(original)
copy1.append("d")
print(original, copy1)
print(copy2 == original, copy2 is original)
```

## Вложенные списки

Элементом списка может быть другой список. Так хранят таблицы: список строк, каждая строка — список чисел. Индексы пишут подряд: сначала строка, потом столбец.

```python
grid = [
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9],
]
print(grid[1])
print(grid[1][2])
grid[0][0] = 100
for row in grid:
    print(row)
print("sum of all:", sum(grid[0]) + sum(grid[1]) + sum(grid[2]))
```

Ловушка — создать таблицу умножением списка. `[[0] * 3] * 3` повторяет **ссылку** на одну и ту же строку три раза:

```python
bad = [[0] * 3] * 3
bad[0][0] = 1
print(bad)
print(bad[0] is bad[1])
```

Правильно — создавать каждую строку заново, в цикле (или включением, урок 5.6):

```python
good = []
for _ in range(3):
    good.append([0] * 3)
good[0][0] = 1
print(good)
```

`[0] * 3` при этом безопасно: числа неизменяемы, общая ссылка на `0` ничему не мешает.

## Мелкая и глубокая копия

`copy()` и срез копируют только **внешний** список — внутренние списки остаются общими. Это **мелкая** копия. Полностью независимую копию делает `copy.deepcopy`:

```python
import copy

grid = [[1, 2], [3, 4]]
shallow = grid.copy()
deep = copy.deepcopy(grid)
grid[0][0] = 99
print(shallow)
print(deep)
```

## Не меняйте список, который перебираете

Удаление элементов из списка внутри `for` по этому же списку сбивает перебор: элементы сдвигаются, и цикл перескакивает через следующий.

```python
nums = [1, 2, 2, 3, 2, 4]
for x in nums:
    if x == 2:
        nums.remove(x)
print(nums)
```

Одна двойка осталась. Надёжно — строить **новый** список из нужных элементов (или перебирать копию: `for x in nums[:]`):

```python
nums = [1, 2, 2, 3, 2, 4]
kept = []
for x in nums:
    if x != 2:
        kept.append(x)
print(kept)
```

## enumerate и zip

`enumerate` даёт пары «номер, элемент» — не нужно писать `range(len(...))`. Второй аргумент задаёт, с какого числа считать:

```python
names = ["Ann", "Ben", "Cid"]
for i, name in enumerate(names):
    print(i, name)
for place, name in enumerate(names, 1):
    print(f"{place}. {name}")
```

`zip` идёт по нескольким спискам **параллельно** и даёт кортежи (урок 5.3) из элементов с одинаковыми номерами. Он останавливается на самом коротком списке:

```python
names = ["Ann", "Ben", "Cid"]
scores = [81, 95, 67]
for name, score in zip(names, scores):
    print(f"{name:5}{score:4}")
print(list(zip([1, 2, 3], "ab")))
```

```quiz
? Что напечатает `a = [1]; b = a; b.append(2); print(a)`?
= [1, 2]
> `a` и `b` — имена одного списка.

? Что вернёт `[1, 2] == [1, 2]` и `[1, 2] is [1, 2]`?
+ True и False
- True и True
- False и False

? Что напечатает `t = [[0] * 2] * 2; t[0][0] = 5; print(t)`?
= [[5, 0], [5, 0]]
> Обе строки — один и тот же список.

? Сколько пар даст `zip([1, 2, 3], ["a", "b"])`?
= 2
> zip останавливается на самом коротком.
```

## Практика

````task
id: py5-transpose
title: Поворот таблицы
---
В первой строке ввода — число строк `r` и столбцов `c`, дальше `r` строк по `c` целых чисел. Напечатайте транспонированную таблицу (строки становятся столбцами): `c` строк по `r` чисел через пробел.
---starter
r, c = input().split()
r, c = int(r), int(c)
---solution
r, c = input().split()
r, c = int(r), int(c)
table = []
for _ in range(r):
    row = []
    for part in input().split():
        row.append(int(part))
    table.append(row)
for j in range(c):
    column = []
    for i in range(r):
        column.append(str(table[i][j]))
    print(" ".join(column))
---tests
stdin: 2 3\n1 2 3\n4 5 6
stdout:
1 4
2 5
3 6
===
stdin: 1 1\n7
stdout:
7
===
stdin: 3 2\n1 2\n3 4\n5 6
stdout:
1 3 5
2 4 6
---hint
Сначала прочитайте таблицу в список строк; элемент `j`-го столбца в `i`-й строке — `table[i][j]`.
````

````task
id: py5-zip-scores
title: Две контрольные
---
В трёх строках ввода — имена учеников, оценки за первую контрольную и за вторую (через пробел, в одном порядке). Напечатайте для каждого `имя: a + b = сумма`, отметив `*` в конце тех, у кого вторая оценка выше первой. В последней строке — `best: имя` с наибольшей суммой (при равенстве — первый).
---starter
names = input().split()
first = input().split()
second = input().split()
---solution
names = input().split()
first = input().split()
second = input().split()
best_name = ""
best_total = -1
for name, a, b in zip(names, first, second):
    a, b = int(a), int(b)
    mark = " *" if b > a else ""
    print(f"{name}: {a} + {b} = {a + b}{mark}")
    if a + b > best_total:
        best_name, best_total = name, a + b
print("best:", best_name)
---tests
stdin: Ann Ben Cid\n7 9 6\n8 9 10
stdout:
Ann: 7 + 8 = 15 *
Ben: 9 + 9 = 18
Cid: 6 + 10 = 16 *
best: Ben
===
stdin: Zoe\n5\n3
stdout:
Zoe: 5 + 3 = 8
best: Zoe
---rules
require /zip\(/ Walk the three lists together with zip.
---hint
`zip` может идти сразу по трём спискам: `for name, a, b in zip(names, first, second)`.
````
