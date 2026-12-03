---
id: alg-greedy
title: Жадные алгоритмы
summary: Жадный выбор — на каждом шаге лучшее сейчас, без возврата; размен монет — когда жадность работает, а когда нет; выбор заявок по раннему окончанию и доказательство обменом; непрерывный рюкзак; код Хаффмана на heapq; как проверить жадную идею перебором.
---

## Лучшее сейчас

**Жадный алгоритм** строит ответ по шагам и на каждом шаге берёт то, что выглядит лучшим **прямо сейчас**, никогда не пересматривая решение. Он прост и быстр — обычно это сортировка и один проход, `O(n log n)`. Но работает он не всегда: локально лучший выбор может испортить итог. Главный вопрос жадного алгоритма — **почему** он правилен.

## Монеты: когда работает

Выдать сдачу наименьшим числом монет: брать самую крупную монету, которая ещё помещается.

```python
def greedy_change(coins, amount):
    result = []
    for coin in sorted(coins, reverse=True):
        while amount >= coin:
            result.append(coin)
            amount -= coin
    return result if amount == 0 else None


print(greedy_change([1, 2, 5, 10, 20, 50, 100, 200], 289))
print(greedy_change([1, 3, 4], 6))
print(greedy_change([5, 10], 3))
```

Для евро и большинства настоящих наборов монет жадный выбор оптимален. Но для монет `1, 3, 4` и суммы 6 он даёт `4 + 1 + 1` — три монеты, а ДП (урок A 5.2) нашло `3 + 3`. Жадность «съела» четвёрку и лишила себя лучшего варианта.

## Как проверить идею

Прежде чем доверять жадному решению, его сверяют с медленным, но точным перебором или ДП на множестве маленьких случайных входов. Найдётся контрпример — идея неверна:

```python
import random


def greedy_count(coins, amount):
    count = 0
    for coin in sorted(coins, reverse=True):
        count += amount // coin
        amount %= coin
    return count if amount == 0 else None


def dp_count(coins, amount):
    best = [0] + [None] * amount
    for s in range(1, amount + 1):
        options = [best[s - c] for c in coins if c <= s and best[s - c] is not None]
        best[s] = min(options) + 1 if options else None
    return best[amount]


random.seed(3)
for coins in [[1, 2, 5, 10, 20, 50], [1, 3, 4], [1, 7, 10]]:
    bad = [a for a in range(1, 60) if greedy_count(coins, a) != dp_count(coins, a)]
    print(coins, "first counterexample:", bad[0] if bad else None)
```

## Выбор заявок

Есть заявки на одну переговорную: у каждой начало и конец. Сколько **наибольшее** число встреч можно провести без пересечений? Жадные идеи «самая короткая первой» или «самая ранняя по началу» ошибаются. Правильная — брать заявку, которая **раньше всех заканчивается**, и дальше — следующую совместимую:

```python
def max_meetings(meetings):
    chosen = []
    end = float("-inf")
    for name, start, finish in sorted(meetings, key=lambda m: m[2]):
        if start >= end:
            chosen.append(name)
            end = finish
    return chosen


meetings = [("a", 1, 4), ("b", 3, 5), ("c", 0, 6), ("d", 5, 7), ("e", 3, 9),
            ("f", 5, 9), ("g", 6, 10), ("h", 8, 11), ("i", 8, 12), ("j", 2, 14), ("k", 12, 16)]
print(max_meetings(meetings))
```

**Почему это верно** — доказательство **обменом**. Возьмём любой оптимальный набор. Его первая встреча заканчивается не раньше, чем наша первая (мы взяли самую рано заканчивающуюся). Заменим её на нашу — пересечений не появится, а встреч останется столько же. Повторяя рассуждение для следующих встреч, превратим оптимальный набор в наш — значит, наш тоже оптимален.

## Непрерывный рюкзак

Если предметы можно **делить** (крупы, жидкости), жадность работает: брать по убыванию ценности за килограмм, а последний — частично. Для неделимых предметов (рюкзак 0/1, урок A 5.3) та же идея ошибается:

```python
def fractional(items, capacity):
    total = 0.0
    for name, weight, value in sorted(items, key=lambda it: it[2] / it[1], reverse=True):
        take = min(weight, capacity)
        total += value * take / weight
        capacity -= take
        if capacity == 0:
            break
    return round(total, 2)


def greedy_01(items, capacity):
    total = 0
    for name, weight, value in sorted(items, key=lambda it: it[2] / it[1], reverse=True):
        if weight <= capacity:
            total += value
            capacity -= weight
    return total


items = [("gold dust", 10, 60), ("silver", 20, 100), ("bronze", 30, 120)]
print(fractional(items, 50))
print(greedy_01(items, 50), "but the best 0/1 choice is 220 (silver + bronze)")
```

## Код Хаффмана

Жадный алгоритм, который работает всегда, — **код Хаффмана** для сжатия: частые символы получают короткие двоичные коды, редкие — длинные. Алгоритм: положить символы с частотами в кучу (урок A 3.5); пока в куче больше одного узла — достать два самых редких и вернуть их объединение с суммой частот. Получится дерево (урок A 4.1): путь налево — `0`, направо — `1`.

```python
import heapq
from collections import Counter


def huffman(text):
    heap = [(count, i, ch) for i, (ch, count) in enumerate(sorted(Counter(text).items()))]
    heapq.heapify(heap)
    counter = len(heap)                        # a tiebreaker so tuples never compare subtrees
    while len(heap) > 1:
        c1, _, left = heapq.heappop(heap)
        c2, _, right = heapq.heappop(heap)
        heapq.heappush(heap, (c1 + c2, counter, (left, right)))
        counter += 1
    codes = {}

    def walk(node, code):
        if isinstance(node, str):
            codes[node] = code or "0"
        else:
            walk(node[0], code + "0")
            walk(node[1], code + "1")

    walk(heap[0][2], "")
    return codes


text = "abracadabra"
codes = huffman(text)
for ch in sorted(codes, key=lambda c: (len(codes[c]), c)):
    print(repr(ch), codes[ch])
bits = "".join(codes[ch] for ch in text)
print(len(bits), "bits instead of", 8 * len(text))
```

Ни один код не является началом другого (*префиксный код*) — поэтому битовую строку можно однозначно расшифровать без разделителей. Хаффман лежит в основе форматов ZIP, PNG и JPEG.

## Жадный алгоритм или ДП

- Жадный — когда можно **доказать**, что локально лучший шаг не портит итог (обменом или как в Хаффмане). Быстрый и простой.
- ДП — когда решения влияют друг на друга и нужен перебор вариантов подзадач. Надёжнее, но медленнее и требует памяти.
- Не уверены — напишите оба и сравните на маленьких случайных входах.

Мы уже встречали жадный алгоритм: Краскал (урок A 4.4) жадно берёт самые короткие рёбра — и это доказуемо оптимально.

```quiz
? Что делает жадный алгоритм?
+ на каждом шаге берёт лучший сейчас вариант и не пересматривает выбор
- перебирает все варианты
- запоминает ответы подзадач

? Сколько монет даст жадный алгоритм для монет 1, 3, 4 и суммы 6?
= 3
> 4 + 1 + 1, хотя можно 3 + 3.

? Какую заявку брать первой в задаче о встречах?
+ ту, что раньше всех заканчивается
- самую короткую
- ту, что раньше всех начинается

? Почему коды Хаффмана можно расшифровать без разделителей?
+ ни один код не является началом другого
- все коды одной длины
- между кодами вставляются нули
```

## Практика

````task
id: alg-ex-5-platforms
title: Сколько платформ
---
Поезда приходят и уходят по расписанию (`(приход, уход)` в минутах от полуночи; поезд занимает платформу включительно по обе границы). Найдите наименьшее число платформ, чтобы ни одному поезду не пришлось ждать, и момент, когда платформ нужно больше всего (первый такой). Жадный подход: отсортировать события и пройти по ним, считая занятые платформы.
---starter
def platforms(trains):
    pass


print(platforms([(540, 550), (560, 1140), (590, 1200), (660, 680), (900, 1000), (1080, 1100)]))
print(platforms([(600, 700), (700, 800)]))
print(platforms([(100, 200)]))
---solution
def platforms(trains):
    events = []
    for arrive, leave in trains:
        events.append((arrive, 0))        # arrivals before departures at the same minute
        events.append((leave, 1))
    events.sort()
    busy = best = 0
    when = None
    for time, kind in events:
        if kind == 0:
            busy += 1
            if busy > best:
                best, when = busy, time
        else:
            busy -= 1
    return best, when


print(platforms([(540, 550), (560, 1140), (590, 1200), (660, 680), (900, 1000), (1080, 1100)]))
print(platforms([(600, 700), (700, 800)]))
print(platforms([(100, 200)]))
---tests
stdout:
(3, 660)
(2, 700)
(1, 100)
---hint
Если в одну минуту один поезд приходит, а другой уходит, они **оба** на платформах (границы включительны) — значит, при сортировке приход должен идти раньше ухода: событие `(время, 0)` для прихода и `(время, 1)` для ухода.
````

````task
id: alg-ex-5-jump
title: Прыжки по массиву
---
В массиве `a` число `a[i]` — наибольшая длина прыжка из позиции `i`. Начиная с позиции 0, нужно попасть в последнюю. Напишите `min_jumps(a)` — наименьшее число прыжков (или `None`, если нельзя) жадно за `O(n)`: идите «уровнями», как в обходе в ширину, — от текущей границы досягаемости до следующей. Проверьте ответы перебором-ДП `min_jumps_dp` на случайных массивах.
---starter
import random


def min_jumps(a):
    pass


def min_jumps_dp(a):
    INF = float("inf")
    best = [0] + [INF] * (len(a) - 1)
    for i in range(len(a)):
        for j in range(i + 1, min(len(a), i + a[i] + 1)):
            best[j] = min(best[j], best[i] + 1)
    return None if best[-1] == INF else best[-1]


print(min_jumps([2, 3, 1, 1, 4]), min_jumps([3, 2, 1, 0, 4]), min_jumps([0]), min_jumps([1, 1, 1, 1]))
random.seed(7)
ok = all(min_jumps(a) == min_jumps_dp(a)
         for a in ([random.randint(0, 3) for _ in range(random.randint(1, 12))] for _ in range(500)))
print("greedy agrees with dp:", ok)
---solution
import random


def min_jumps(a):
    jumps = 0
    reach = 0              # the farthest index reachable with `jumps` jumps
    next_reach = 0
    for i in range(len(a) - 1):
        if i > reach:
            return None
        next_reach = max(next_reach, i + a[i])
        if i == reach:     # we must jump once more to go past this point
            jumps += 1
            reach = next_reach
    return jumps if reach >= len(a) - 1 else None


def min_jumps_dp(a):
    INF = float("inf")
    best = [0] + [INF] * (len(a) - 1)
    for i in range(len(a)):
        for j in range(i + 1, min(len(a), i + a[i] + 1)):
            best[j] = min(best[j], best[i] + 1)
    return None if best[-1] == INF else best[-1]


print(min_jumps([2, 3, 1, 1, 4]), min_jumps([3, 2, 1, 0, 4]), min_jumps([0]), min_jumps([1, 1, 1, 1]))
random.seed(7)
ok = all(min_jumps(a) == min_jumps_dp(a)
         for a in ([random.randint(0, 3) for _ in range(random.randint(1, 12))] for _ in range(500)))
print("greedy agrees with dp:", ok)
---tests
stdout:
2 None 0 3
greedy agrees with dp: True
---hint
`reach` — граница, достижимая за текущее число прыжков; пока идёте до неё, копите `next_reach` — как далеко можно попасть ещё одним прыжком. Дойдя до границы, делаете прыжок: `reach = next_reach`. Если позиция `i` дальше границы — туда не попасть.
````
