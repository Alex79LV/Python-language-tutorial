---
id: alg-queue
title: Очередь и deque
summary: Очередь — «первым пришёл, первым ушёл»; почему list.pop(0) стоит O(n); кольцевой буфер своими руками; collections.deque — O(1) с обоих концов, rotate, maxlen; обработка задач по очереди, считалка, скользящее окно.
---

## Очередь

**Очередь** (*queue*) — как очередь в магазине: встают в конец, обслуживают с начала. Первый пришедший уходит первым — принцип **FIFO** (*first in, first out*). Операции: `enqueue(x)` — встать в конец, `dequeue()` — взять из начала.

Список для этого плох. Добавить в конец — `append`, `O(1)`, а взять из начала — `pop(0)`: после удаления первого элемента все остальные сдвигаются на место влево, это `O(n)`.

```python nondet
import timeit

for n in [10_000, 100_000]:
    t = timeit.timeit("q.pop(0); q.append(0)", setup=f"q = list(range({n}))", number=10_000)
    print(f"list of {n:>7}: {t * 1e6 / 10_000:.2f} µs per pop(0)")
```

Время одного `pop(0)` растёт вместе с длиной списка — ровно так, как обещает `O(n)`.

## Кольцевой буфер

Чтобы не сдвигать элементы, можно сдвигать **указатель начала**. Заведём список фиксированной ёмкости, индекс первого элемента `head` и счётчик `size`. Новый элемент кладётся на место `(head + size) % capacity` — при выходе за конец индекс «заворачивается» в начало, как стрелка часов.

```python
class RingQueue:
    """FIFO queue of fixed capacity in a list: no shifting, every operation is O(1)."""

    def __init__(self, capacity):
        self.data = [None] * capacity
        self.head = 0          # index of the first element
        self.size = 0

    def enqueue(self, x):
        if self.size == len(self.data):
            raise OverflowError("queue is full")
        self.data[(self.head + self.size) % len(self.data)] = x
        self.size += 1

    def dequeue(self):
        if self.size == 0:
            raise IndexError("queue is empty")
        x = self.data[self.head]
        self.data[self.head] = None
        self.head = (self.head + 1) % len(self.data)
        self.size -= 1
        return x


q = RingQueue(3)
for x in "abc":
    q.enqueue(x)
print(q.dequeue(), q.dequeue())
q.enqueue("d")
q.enqueue("e")
print(q.data, "head =", q.head)
print(q.dequeue(), q.dequeue(), q.dequeue())
```

После двух `dequeue` и двух `enqueue` элементы `d` и `e` легли в начало списка, а очередь по-прежнему выдаёт их по порядку: `c`, `d`, `e`. Класс здесь — просто способ держать три переменные вместе; подробно классы разобраны в части 10 основного курса. Такой буфер стоит в драйверах устройств и в звуковых программах: память выделяется один раз.

## deque

В стандартной библиотеке есть готовая двусторонняя очередь `collections.deque` (читается «дек»): добавлять и снимать с **обоих** концов — `O(1)`.

```python
from collections import deque

q = deque()
q.append("first")
q.append("second")
q.appendleft("urgent")
print(q)
print(q.popleft(), q.popleft())
print(q, len(q))
```

| Операция | `list` | `deque` |
|---|---|---|
| `append`, `pop()` (конец) | `O(1)` | `O(1)` |
| `appendleft`, `popleft` (начало) | `O(n)` (`insert(0, x)`, `pop(0)`) | `O(1)` |
| `x[i]` в середине | `O(1)` | `O(n)` |

Плата за быстрые концы — медленный доступ по индексу в середину. Поэтому для очереди — `deque`, для индексов — `list`.

```python nondet
import timeit

for n in [10_000, 100_000]:
    t = timeit.timeit("q.popleft(); q.append(0)",
                      setup=f"from collections import deque; q = deque(range({n}))", number=10_000)
    print(f"deque of {n:>7}: {t * 1e6 / 10_000:.3f} µs per popleft")
```

## Обработка по очереди

Типичная схема: задачи приходят в очередь, обработчик берёт по одной; обработка может поставить новые задачи в конец.

```python
from collections import deque

tasks = deque(["download", "parse", "save"])
step = 0
while tasks:
    task = tasks.popleft()
    step += 1
    print(step, task)
    if task == "parse":
        tasks.append("index")     # new work goes to the end of the queue
```

Так устроен обход в ширину — главный алгоритм на графах (часть 6 «Алгоритмов»).

## rotate и maxlen

`rotate(k)` сдвигает дек по кругу на `k` шагов вправо (`k < 0` — влево). Им удобно моделировать считалку: дети стоят в круге, каждый `k`-й выбывает.

```python
from collections import deque

circle = deque(["Ann", "Ben", "Cid", "Dan", "Eve"])
k = 2
while len(circle) > 1:
    circle.rotate(-(k - 1))       # the k-th person comes to the front
    print("out:", circle.popleft())
print("winner:", circle[0])
```

`deque(maxlen=n)` хранит не больше `n` последних элементов: при добавлении в полный дек с другого конца выпадает самый старый. Это готовое «скользящее окно» — например, среднее последних трёх измерений:

```python
from collections import deque

window = deque(maxlen=3)
for value in [10, 20, 30, 40, 100]:
    window.append(value)
    print(list(window), sum(window) / len(window))
```

```quiz
? В каком порядке выйдут элементы из очереди после `enqueue(1)`, `enqueue(2)`, `enqueue(3)`?
= 1 2 3
> Первым пришёл — первым ушёл.

? Сколько стоит `list.pop(0)` для списка длины n?
+ O(n)
- O(1)
- O(log n)
> Остальные элементы сдвигаются.

? Что напечатает `d = deque([1, 2, 3, 4]); d.rotate(1); print(list(d))`?
= [4, 1, 2, 3]

? Что останется в `deque(maxlen=2)` после `append(1)`, `append(2)`, `append(3)`?
+ 2 и 3
- 1 и 2
- 1, 2 и 3
```

## Практика

````task
id: alg-ex-3-josephus
title: Считалка
---
Напишите функцию `josephus(n, k)`: `n` человек с номерами от 1 до `n` стоят в круге, счёт начинается с первого, каждый `k`-й выбывает. Функция возвращает список номеров в порядке выбывания (последний в списке — победитель). Используйте `deque`.
---starter
from collections import deque


def josephus(n, k):
    pass


print(josephus(7, 3))
print(josephus(5, 1))
print(josephus(1, 4))
print(josephus(6, 2)[-1])
---solution
from collections import deque


def josephus(n, k):
    circle = deque(range(1, n + 1))
    order = []
    while circle:
        circle.rotate(-(k - 1))
        order.append(circle.popleft())
    return order


print(josephus(7, 3))
print(josephus(5, 1))
print(josephus(1, 4))
print(josephus(6, 2)[-1])
---tests
stdout:
[3, 6, 2, 7, 5, 1, 4]
[1, 2, 3, 4, 5]
[1]
5
---rules
require /deque/ Use collections.deque.
---hint
`rotate(-(k - 1))` переносит первых `k − 1` человек в конец круга, и `k`-й оказывается первым.
````

````task
id: alg-ex-3-recent-max
title: Скользящий максимум
---
Напишите функцию `window_max(values, k)`: для каждого окна из `k` подряд идущих чисел — его максимум. Сделайте это за `O(n)`: храните в `deque` **индексы** чисел-кандидатов в порядке убывания самих чисел. Перед добавлением нового числа снимайте с правого края все меньшие или равные ему (они больше никогда не станут максимумом), а с левого — индекс, вышедший из окна. Максимум окна — число по индексу на левом краю.
---starter
from collections import deque


def window_max(values, k):
    pass


print(window_max([1, 3, -1, -3, 5, 3, 6, 7], 3))
print(window_max([9, 8, 7, 6], 2))
print(window_max([4, 2], 1))
print(window_max([2, 2, 2], 3))
---solution
from collections import deque


def window_max(values, k):
    result = []
    q = deque()                       # indexes; values[q[0]] is the maximum of the window
    for i, x in enumerate(values):
        while q and values[q[-1]] <= x:
            q.pop()
        q.append(i)
        if q[0] <= i - k:
            q.popleft()               # the left candidate left the window
        if i >= k - 1:
            result.append(values[q[0]])
    return result


print(window_max([1, 3, -1, -3, 5, 3, 6, 7], 3))
print(window_max([9, 8, 7, 6], 2))
print(window_max([4, 2], 1))
print(window_max([2, 2, 2], 3))
---tests
stdout:
[3, 3, 5, 5, 6, 7]
[9, 8, 7]
[4, 2]
[2]
---rules
require /deque/ Use collections.deque.
forbid /\bmax\(/ Keep the maximum in the deque instead of calling max() for each window.
---hint
Каждый индекс один раз попадает в дек и не больше одного раза покидает его — поэтому всего `O(n)` операций, хотя внутри цикла есть `while`.
````
