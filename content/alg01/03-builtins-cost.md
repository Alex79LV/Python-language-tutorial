---
id: alg-builtins-cost
title: Сколько стоят операции Python
summary: Сложность операций списка, словаря и множества; почему x in set быстрее x in list; замер времени модулем timeit; задачи, которые множество решает за O(n).
---

## Список

Список Python — **динамический массив**: элементы лежат подряд, и по индексу до любого можно дойти сразу. Но вставка или удаление в начале сдвигает все остальные элементы.

| Операция | Сложность |
|---|---|
| `a[i]`, `a[i] = x`, `len(a)` | `O(1)` |
| `a.append(x)`, `a.pop()` (с конца) | `O(1)` в среднем |
| `a.insert(0, x)`, `a.pop(0)` | `O(n)` — сдвиг всех элементов |
| `x in a`, `a.index(x)`, `a.count(x)`, `a.remove(x)` | `O(n)` — проход по списку |
| `a[i:j]`, `a.copy()` | `O(длины результата)` |
| `sorted(a)`, `a.sort()` | `O(n log n)` |

## Словарь и множество

`dict` и `set` устроены как **хеш-таблицы** (подробно — в части 3). По ключу они находят место элемента сразу, без перебора:

| Операция | Сложность |
|---|---|
| `x in s`, `s.add(x)`, `s.remove(x)` | `O(1)` в среднем |
| `d[key]`, `d[key] = v`, `key in d`, `del d[key]` | `O(1)` в среднем |
| цикл по всем элементам | `O(n)` |

Плата за скорость — память и порядок: множество не хранит повторы и не умеет «элемент номер 5».

## Замер времени: timeit

Модуль `timeit` выполняет код много раз и измеряет время. Сравним поиск в списке и в множестве из 10 000 чисел:

```python nondet
import timeit

n = 10_000
numbers = list(range(n))
numbers_set = set(numbers)

t_list = timeit.timeit(lambda: n - 1 in numbers, number=1000)
t_set = timeit.timeit(lambda: n - 1 in numbers_set, number=100_000) / 100   # longer run: too fast for the timer otherwise
print(f"list: {t_list * 1000:.2f} ms for 1000 searches")
print(f"set:  {t_set * 1000:.2f} ms for 1000 searches")
print(f"set is about {t_list / t_set:.0f} times faster")
```

Числа у вас будут свои (и разные в браузере и на сервере), но разница — в сотни раз. Увеличьте `n` в 10 раз и запустите снова: время списка вырастет примерно в 10 раз, время множества почти не изменится. Это и есть `O(n)` против `O(1)`.

> [!NOTE]
> Пример помечен как «недетерминированный»: время работы при каждом запуске разное, поэтому проверка учебника его вывод не сравнивает.

Так же видно, чем `insert(0, …)` хуже `append`:

```python nondet
import timeit

def fill_front(n):
    a = []
    for i in range(n):
        a.insert(0, i)

def fill_back(n):
    a = []
    for i in range(n):
        a.append(i)

for n in (2_000, 4_000, 8_000):
    front = timeit.timeit(lambda: fill_front(n), number=3)
    back = timeit.timeit(lambda: fill_back(n), number=3)
    print(f"n={n}: insert(0) {front * 1000:.1f} ms, append {back * 1000:.1f} ms")
```

При удвоении `n` время `insert(0, …)` растёт примерно вчетверо: `n` вставок по `O(n)` — это `O(n²)`.

## Множество превращает O(n²) в O(n)

Типичная задача: есть ли в списке повторы? Наивно — сравнить каждую пару, `O(n²)`. С множеством — один проход: помним, что уже видели:

```python
def has_duplicates(values):
    seen = set()
    for x in values:
        if x in seen:          # O(1)
            return True
        seen.add(x)            # O(1)
    return False

print(has_duplicates([3, 1, 4, 1, 5]))
print(has_duplicates([2, 7, 1, 8]))
print(len(set([3, 1, 4, 1, 5])) != 5)    # the same idea in one line
```

Задача прошлого урока — пары с заданной суммой — тоже решается за один проход. Для каждого `x` нужна пара `target − x`; если она уже встречалась, пара найдена. Словарь помнит, **сколько раз** встречалось каждое число:

```python
def count_pairs(values, target):
    seen = {}               # number -> how many times it occurred before
    pairs = 0
    for x in values:
        pairs += seen.get(target - x, 0)
        seen[x] = seen.get(x, 0) + 1
    return pairs

print(count_pairs([1, 9, 5, 5, 3, 7], 10))
print(count_pairs([2, 2, 2], 4))
```

```quiz
? Какая сложность у `x in some_list`?
- O(1)
+ O(n)
- O(log n)
> Список просматривается элемент за элементом.

? Какая сложность у `x in some_set` в среднем?
= O(1)
> Хеш-таблица находит место элемента сразу.

? Почему `a.insert(0, x)` медленнее `a.append(x)`?
+ вставка в начало сдвигает все элементы списка
- `insert` проверяет повторы
- `append` пишет в конец без проверки типа
> Элементы массива лежат подряд, место в начале освобождается сдвигом.

? Почему пример с `timeit` помечен как недетерминированный?
+ время работы меняется от запуска к запуску и от компьютера к компьютеру
- `timeit` выдаёт случайные числа
- пример содержит ошибку
> Проверка учебника не может сравнить такой вывод с эталоном.
```

## Практика

````task
id: alg-ex-1-unique-order
title: Убрать повторы, сохранив порядок
---
В строке ввода — слова через пробел. Напечатайте их без повторов, в порядке **первого** появления, через пробел. Решение должно быть линейным: не используйте `in` для списка (проверку «уже было?» делайте по множеству).
---starter
words = input().split()
result = []
for w in words:
    if w not in result:      # O(n) check inside a loop: O(n^2)
        result.append(w)
print(" ".join(result))
---solution
words = input().split()
seen = set()
result = []
for w in words:
    if w not in seen:
        seen.add(w)
        result.append(w)
print(" ".join(result))
---tests
stdin: to be or not to be
stdout:
to be or not
===
stdin: a a a b a c
stdout:
a b c
===
stdin: one
stdout:
one
---rules
require /\bset\(|\{\s*\}|dict\.fromkeys/ Remember the words you have seen in a set (or a dict).
forbid /not in result\b|\bin result\b/ Do not search in the result list: that is O(n) per word.
---hint
Заведите `seen = set()`: проверка `w not in seen` и добавление `seen.add(w)` — по `O(1)`.
````

````task
id: alg-ex-1-pair-sum-fast
title: Есть ли пара за O(n)
---
В первой строке ввода — `target`, во второй — целые числа. Напечатайте `YES`, если есть два элемента на **разных** позициях с суммой `target`, иначе `NO`. Решение — один проход с множеством.
---starter
target = int(input())
a = list(map(int, input().split()))
---solution
target = int(input())
a = list(map(int, input().split()))
seen = set()
found = False
for x in a:
    if target - x in seen:
        found = True
        break
    seen.add(x)
print("YES" if found else "NO")
---tests
stdin: 10\n1 9 5 3
stdout:
YES
===
stdin: 10\n5 1 2
stdout:
NO
===
stdin: 10\n5 5
stdout:
YES
===
stdin: 7\n\n
stdout:
NO
---rules
require /\bset\(/ Use a set of the numbers seen so far.
---hint
Перед тем как добавить `x` в множество, проверьте, нет ли там `target - x`. Так элемент не станет парой самому себе.
````
