---
id: itertools
title: Модуль itertools
summary: Ленивые последовательности и list(); бесконечные count и cycle с islice; chain; product, permutations, combinations — перебор вариантов и их число; accumulate; pairwise и batched; groupby по отсортированным данным.
---

## Ленивые итераторы

Функции `itertools` возвращают не список, а **итератор** — объект, который выдаёт значения по одному, когда их просят (как `map` и `zip`, урок 6.5). Готовых значений в памяти нет, поэтому итератор может быть даже бесконечным. Чтобы увидеть значения, их собирают в список `list(...)` или перебирают в `for`. Подробно итераторы — в части 11.

## count, cycle и islice

`count(start, step)` считает без конца, `cycle(seq)` повторяет последовательность по кругу. Бесконечные итераторы ограничивают `islice(итератор, n)` — «первые `n`» — или `zip` с конечной последовательностью:

```python
from itertools import count, cycle, islice

print(list(islice(count(10, 5), 4)))
print(list(islice(cycle("AB"), 5)))
for number, player in zip(range(1, 6), cycle(["Ann", "Ben"])):
    print(number, player)
```

## chain

`chain` идёт по нескольким последовательностям подряд, не склеивая их в новый список:

```python
from itertools import chain

morning = ["coffee", "news"]
evening = ["walk", "book"]
for task in chain(morning, ["lunch"], evening):
    print(task, end=" ")
print()
print(list(chain.from_iterable([[1, 2], [3], [4, 5]])))
```

`chain.from_iterable` расплющивает список списков на один уровень.

## Перебор вариантов

Три функции перебирают все варианты выбора — вместо вложенных циклов:

| Функция | Что перебирает | Сколько для `n` элементов |
|---|---|---|
| `product(a, b)` | все пары «элемент из `a`, элемент из `b`» | `len(a) · len(b)` |
| `product(s, repeat=k)` | все последовательности длины `k` | `nᵏ` |
| `permutations(s, k)` | упорядоченные выборки без повторов | `n! / (n − k)!` |
| `combinations(s, k)` | неупорядоченные выборки без повторов | `C(n, k)` |

```python
from itertools import product, permutations, combinations

print(list(product("ab", [1, 2])))
print(["".join(p) for p in product("01", repeat=3)])
print(["".join(p) for p in permutations("abc")])
print(list(combinations([1, 2, 3, 4], 2)))
```

Пример — какие монеты из кошелька дают ровно 50:

```python
from itertools import combinations

coins = [5, 10, 10, 20, 25, 50]
for k in range(1, len(coins) + 1):
    for combo in combinations(coins, k):
        if sum(combo) == 50:
            print(combo)
```

Числа вариантов растут очень быстро: перестановок 10 элементов — 3 628 800, 15 — больше триллиона. Перебор всех вариантов годится только для маленьких задач (подробнее — часть 5 «Алгоритмов»).

## accumulate

`accumulate` даёт **накопленные** значения: по умолчанию — суммы с начала, а с функцией — например, текущий максимум:

```python
from itertools import accumulate

sales = [3, 1, 4, 1, 5, 9, 2]
print(list(accumulate(sales)))
print(list(accumulate(sales, max)))
```

## pairwise и batched

`pairwise` даёт соседние пары, `batched` (Python 3.12) режет последовательность на куски заданного размера:

```python
from itertools import pairwise, batched

temps = [12, 15, 11, 18, 18, 20]
print([b - a for a, b in pairwise(temps)])
print(list(batched("ABCDEFG", 3)))
```

## groupby

`groupby` объединяет **подряд идущие** элементы с одинаковым ключом. Значит, данные сначала сортируют по тому же ключу — иначе одна группа разобьётся на несколько:

```python
from itertools import groupby

words = ["apple", "avocado", "banana", "blueberry", "cherry", "apricot"]
for letter, group in groupby(words, key=lambda w: w[0]):
    print(letter, list(group))
print("---")
for letter, group in groupby(sorted(words), key=lambda w: w[0]):
    print(letter, list(group))
```

Без сортировки буква `a` встретилась дважды. Ещё одно применение — сжатие повторов (как в формате RLE):

```python
from itertools import groupby

text = "aaabccddddd"
print("".join(f"{ch}{len(list(g))}" for ch, g in groupby(text)))
```

```quiz
? Сколько элементов в `list(product("abc", repeat=2))`?
= 9

? Сколько элементов в `list(combinations("abcd", 2))`?
= 6

? Что выведет `list(accumulate([1, 2, 3]))`?
= [1, 3, 6]

? Почему перед `groupby` данные сортируют?
+ groupby объединяет только подряд идущие элементы с одинаковым ключом
- groupby работает только с отсортированными списками, иначе ошибка
- для скорости
```

## Практика

````task
id: py8-passwords-count
title: Перебор кодов
---
В строке ввода — набор цифр-кнопок (например, `137`) и длина кода `k`. Напечатайте, сколько существует кодов длины `k` из этих кнопок, если цифры могут повторяться, и сколько — если не могут; затем — все коды без повторов, в которых цифры идут по возрастанию, через пробел.
---starter
from itertools import product, permutations, combinations

buttons, k = input().split()
k = int(k)
---solution
from itertools import product, permutations, combinations

buttons, k = input().split()
k = int(k)
print("with repeats:", len(list(product(buttons, repeat=k))))
print("without repeats:", len(list(permutations(buttons, k))))
print(" ".join("".join(c) for c in combinations(sorted(buttons), k)))
---tests
stdin: 137 2
stdout:
with repeats: 9
without repeats: 6
13 17 37
===
stdin: 2580 3
stdout:
with repeats: 64
without repeats: 24
025 028 058 258
---hint
`combinations` из отсортированных кнопок выдаёт выборки именно в возрастающем порядке.
````

````task
id: py8-rle
title: Сжатие повторов
---
В строке ввода — текст. Сожмите подряд идущие одинаковые символы: группа из одного символа остаётся как есть, группа длиннее — записывается как `символ` и число (`aaab` → `a3b`). Затем напечатайте коэффициент сжатия — длину результата, делённую на длину исходной строки, с двумя знаками.
---starter
from itertools import groupby

text = input()
---solution
from itertools import groupby

text = input()
parts = []
for ch, group in groupby(text):
    n = len(list(group))
    parts.append(ch if n == 1 else f"{ch}{n}")
packed = "".join(parts)
print(packed)
print(f"{len(packed) / len(text):.2f}")
---tests
stdin: aaabccddddd
stdout:
a3bc2d5
0.64
===
stdin: abc
stdout:
abc
1.00
===
stdin: zzzzzzzzzzzz
stdout:
z12
0.25
---rules
require /groupby/ Use itertools.groupby.
---hint
`len(list(group))` — длина группы; группу можно перебрать только один раз.
````
