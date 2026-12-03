---
id: lists
title: Списки
summary: Список — изменяемая последовательность любых значений; индексы и срезы как у строк; замена элемента; append, insert, extend, pop, remove, del, clear; in, len, sum, min, max, count, index; list(range) и list("abc"); перебор и накопление в список.
---

## Список значений

Строка — последовательность символов. **Список** (`list`) — последовательность **любых** значений: чисел, строк, других списков. Его пишут в квадратных скобках через запятую:

```python
primes = [2, 3, 5, 7, 11]
names = ["Ann", "Ben", "Cid"]
mixed = [42, "text", 3.14, True]
empty = []
print(primes)
print(len(names), len(empty))
print(type(primes))
```

Мы уже встречали списки: их возвращает `split()` (урок 4.5).

## Индексы и срезы

Всё, что мы знаем об индексах и срезах строк (уроки 4.1–4.2), работает и со списками: счёт с нуля, отрицательные индексы с конца, срез даёт **новый** список.

```python
nums = [10, 20, 30, 40, 50]
print(nums[0], nums[-1])
print(nums[1:3])
print(nums[::-1])
print(nums[:2] + nums[3:])
print(30 in nums, 35 in nums)
```

## Список можно изменять

Главное отличие от строки: список **изменяемый**. Элементу можно присвоить новое значение — список меняется на месте:

```python
colors = ["red", "green", "blue"]
colors[1] = "yellow"
print(colors)
colors[-1] = colors[-1].upper()
print(colors)
```

Присвоить можно и срезу — тогда заменяется целый кусок, даже другой длины:

```python
nums = [1, 2, 3, 4, 5]
nums[1:3] = [20, 30, 35]
print(nums)
nums[:2] = []
print(nums)
```

## Добавление и удаление

| Метод | Что делает |
|---|---|
| `append(x)` | добавить `x` в конец |
| `insert(i, x)` | вставить `x` перед индексом `i` |
| `extend(seq)` | добавить в конец все элементы `seq` |
| `pop()` / `pop(i)` | удалить и вернуть последний / элемент с индексом `i` |
| `remove(x)` | удалить первый элемент, равный `x` |
| `clear()` | удалить всё |

```python
tasks = ["wash", "cook"]
tasks.append("read")
tasks.insert(0, "wake up")
tasks.extend(["walk", "sleep"])
print(tasks)
last = tasks.pop()
first = tasks.pop(0)
print(first, last, tasks)
tasks.remove("cook")
print(tasks)
del tasks[1]
print(tasks)
```

Методы списка меняют **сам список** и возвращают `None` (кроме `pop`, который возвращает удалённый элемент). Это не так, как у строк, — частая ошибка:

```python
nums = [3, 1, 2]
result = nums.append(4)
print(result)
print(nums)
```

`nums = nums.append(4)` потеряет список: в `nums` окажется `None`.

`remove` элемента, которого нет, и `pop` из пустого списка — ошибки:

```python error="ValueError"
items = ["a", "b"]
items.remove("z")
```

## Полезные функции

```python
scores = [7, 9, 4, 9, 10, 6]
print(len(scores), sum(scores), min(scores), max(scores))
print(sum(scores) / len(scores))
print(scores.count(9), scores.index(9))
print(list(range(1, 6)))
print(list("abc"))
```

`list(...)` делает список из любой последовательности: из `range`, из строки (по символам).

## Накопление в список

Частая схема: начать с пустого списка и добавлять в него в цикле.

```python stdin="5\n3\n8\n0"
numbers = []
x = int(input())
while x != 0:
    numbers.append(x)
    x = int(input())
print(numbers)
print("count:", len(numbers), "max:", max(numbers))
```

Перебирать список можно в `for` — как строку. Если нужен ещё и номер, есть `enumerate` (урок 5.2).

```python
words = ["apple", "kiwi", "banana", "fig"]
long_words = []
for w in words:
    if len(w) > 4:
        long_words.append(w)
print(long_words)
```

```quiz
? Что напечатает `a = [1, 2, 3]; a[0] = 9; print(a)`?
= [9, 2, 3]

? Что вернёт `[1, 2].append(3)`?
+ None
- [1, 2, 3]
- 3
> Метод меняет список на месте и возвращает None.

? Чем `append([4, 5])` отличается от `extend([4, 5])`?
+ append добавит один элемент-список, extend — два числа
- ничем
- extend добавляет в начало

? Что делает `nums.pop(0)`?
+ удаляет и возвращает первый элемент
- удаляет элемент, равный 0
- возвращает первый элемент, не удаляя
```

## Практика

````task
id: py5-above-average
title: Выше среднего
---
В строке ввода — целые числа через пробел (хотя бы одно). Напечатайте среднее с двумя знаками (`average 5.25`), а на второй строке — числа больше среднего в исходном порядке через пробел (или `none`).
---starter
line = input()
---solution
numbers = []
for part in input().split():
    numbers.append(int(part))
avg = sum(numbers) / len(numbers)
print(f"average {avg:.2f}")
above = []
for x in numbers:
    if x > avg:
        above.append(str(x))
if above:
    print(" ".join(above))
else:
    print("none")
---tests
stdin: 3 8 1 9 5
stdout:
average 5.20
8 9
===
stdin: 4 4 4
stdout:
average 4.00
none
===
stdin: -2 10
stdout:
average 4.00
10
---hint
Сначала соберите числа в список (`append(int(part))`), потом посчитайте среднее и пройдите по списку второй раз.
````

````task
id: py5-remove-all
title: Удалить все вхождения
---
В первой строке ввода — слова через пробел, во второй — слово, которое надо удалить. Удалите **все** его вхождения из списка (а не только первое) и напечатайте оставшиеся слова через пробел, а на второй строке — `removed N`.
---starter
words = input().split()
target = input()
---solution
words = input().split()
target = input()
removed = 0
while target in words:
    words.remove(target)
    removed += 1
print(" ".join(words))
print("removed", removed)
---tests
stdin: a b a c a\na
stdout:
b c
removed 3
===
stdin: x y z\nw
stdout:
x y z
removed 0
===
stdin: one two one\none
stdout:
two
removed 2
---hint
`remove` удаляет только первое вхождение — повторяйте его, пока слово есть в списке (`while target in words`).
````

````task
id: py5-running-max
title: Новые рекорды
---
В строке ввода — результаты спортсмена по порядку (целые числа через пробел). Рекорд — результат, который больше всех предыдущих (первый результат — тоже рекорд). Напечатайте список рекордов и на второй строке их индексы.
---starter
results = input().split()
---solution
results = input().split()
records = []
positions = []
for i in range(len(results)):
    x = int(results[i])
    if not records or x > records[-1]:
        records.append(x)
        positions.append(i)
print(records)
print(positions)
---tests
stdin: 5 3 7 7 2 9 8 12
stdout:
[5, 7, 9, 12]
[0, 2, 5, 7]
===
stdin: 4
stdout:
[4]
[0]
===
stdin: 9 8 7
stdout:
[9]
[0]
---hint
Последний рекорд всегда равен `records[-1]`; пустой список — ложь (урок 3.2), так что `not records` значит «рекордов ещё нет».
````
