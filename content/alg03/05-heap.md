---
id: alg-heap
title: Куча и heapq
summary: Очередь с приоритетом; двоичная куча в списке — родитель (i − 1) // 2, дети 2i + 1 и 2i + 2; просеивание вверх и вниз за O(log n); построение кучи за O(n); модуль heapq — heappush, heappop, heapify, nsmallest, nlargest, merge; кортежи (приоритет, номер, задача); k наибольших; сортировка кучей.
---

## Очередь с приоритетом

Обычная очередь выдаёт элементы в порядке прихода. **Очередь с приоритетом** выдаёт **самый важный** — с наименьшим числом-приоритетом: больного в тяжёлом состоянии принимают раньше, чем пришедшего первым, планировщик задач берёт самую срочную.

Простые реализации не годятся: в несортированном списке `min` ищется за `O(n)`, а в сортированном за `O(n)` обходится вставка. **Куча** делает обе операции за `O(log n)`.

## Двоичная куча

**Двоичная куча** (*min-heap*) — двоичное дерево, в котором каждый родитель **не больше** своих детей. Значит, наименьший элемент — в корне. Дерево заполняется по уровням слева направо, поэтому его удобно хранить прямо в списке, без узлов и ссылок:

| | индекс |
|---|---|
| корень | `0` |
| дети узла `i` | `2i + 1` и `2i + 2` |
| родитель узла `i` | `(i - 1) // 2` |

```text
список:  [1, 3, 2, 7, 4, 5]

             1          индекс 0
           /   \
          3     2       индексы 1, 2
         / \   /
        7   4 5         индексы 3, 4, 5
```

Куча **не отсортирована**: `2` стоит правее `3`. Порядок гарантирован только между родителем и детьми — этого хватает, чтобы минимум всегда был в `heap[0]`.

## Вставка: просеивание вверх

Новый элемент кладут в конец списка (на первое свободное место дерева). Если он меньше родителя — меняют их местами и повторяют, пока элемент не встанет на место. Высота дерева из `n` элементов — около `log₂ n`, столько и обменов в худшем случае.

```python
def push(heap, x):
    heap.append(x)
    i = len(heap) - 1
    while i > 0:
        parent = (i - 1) // 2
        if heap[parent] <= heap[i]:
            break
        heap[parent], heap[i] = heap[i], heap[parent]
        i = parent


heap = []
for x in [5, 3, 8, 1, 9, 2]:
    push(heap, x)
    print(f"push {x}: {heap}")
```

## Извлечение минимума: просеивание вниз

Минимум — в корне. Чтобы его забрать, на место корня ставят **последний** элемент и просеивают его вниз: меняют с **меньшим** из детей, пока он больше кого-то из них.

```python
def push(heap, x):
    heap.append(x)
    i = len(heap) - 1
    while i > 0 and heap[(i - 1) // 2] > heap[i]:
        heap[(i - 1) // 2], heap[i] = heap[i], heap[(i - 1) // 2]
        i = (i - 1) // 2


def pop(heap):
    top = heap[0]
    last = heap.pop()
    if heap:
        heap[0] = last
        i = 0
        while True:
            smallest = i
            for child in (2 * i + 1, 2 * i + 2):
                if child < len(heap) and heap[child] < heap[smallest]:
                    smallest = child
            if smallest == i:
                break
            heap[i], heap[smallest] = heap[smallest], heap[i]
            i = smallest
    return top


heap = []
for x in [5, 3, 8, 1, 9, 2]:
    push(heap, x)
print(heap)
while heap:
    print(pop(heap), heap)
```

Минимумы выходят по возрастанию: 1, 2, 3, 5, 8, 9. Если извлечь из кучи все элементы, получится сортировка — **пирамидальная сортировка** (*heapsort*), `O(n log n)`.

## heapq

Модуль `heapq` стандартной библиотеки делает то же самое с обычным списком: функции `heappush` и `heappop` поддерживают свойство кучи.

```python
import heapq

heap = []
for x in [5, 3, 8, 1, 9, 2]:
    heapq.heappush(heap, x)
print(heap)
print(heapq.heappop(heap), heapq.heappop(heap))
print(heap[0], "is the next smallest")

data = [9, 4, 7, 1, 8, 2, 6]
heapq.heapify(data)            # an existing list becomes a heap in O(n)
print(data)
```

`heapify` превращает готовый список в кучу за `O(n)` — быстрее, чем `n` вставок по `O(log n)`.

| Функция | Что делает | Стоимость |
|---|---|---|
| `heappush(h, x)` | добавить | `O(log n)` |
| `heappop(h)` | снять наименьший | `O(log n)` |
| `h[0]` | посмотреть наименьший | `O(1)` |
| `heapify(list)` | список → куча | `O(n)` |
| `heappushpop(h, x)` | добавить, затем снять наименьший | `O(log n)` |

Эти функции работают с кучей минимумов. Для кучи максимумов в Python 3.14 появились парные функции `heappush_max`, `heappop_max`, `heapify_max`; в старом коде (и в любой версии) вместо них кладут числа с минусом: `heappush(h, -x)`, а снятое значение снова умножают на −1.

```python
import heapq

h = [3, 9, 1, 7]
heapq.heapify_max(h)
print(heapq.heappop_max(h), h[0])

h = []
for x in [3, 9, 1, 7]:
    heapq.heappush(h, -x)
print(-heapq.heappop(h), -h[0])
```

## Задачи с приоритетом

Элементами кучи часто служат кортежи `(приоритет, …)`: кортежи сравниваются по первому полю, при равенстве — по второму. Второе поле — порядковый номер: он сохраняет порядок прихода при равных приоритетах и не даёт Python сравнивать сами задачи.

```python
import heapq

queue = []
counter = 0
for priority, task in [(2, "write report"), (1, "fix server"), (3, "lunch"), (1, "call client")]:
    heapq.heappush(queue, (priority, counter, task))
    counter += 1
while queue:
    priority, _, task = heapq.heappop(queue)
    print(priority, task)
```

`fix server` и `call client` — оба с приоритетом 1 и выходят в порядке прихода.

## k наименьших и наибольших

Найти `k` наибольших из `n` чисел можно, отсортировав всё (`O(n log n)`), а можно держать кучу из `k` лучших: новый элемент сравнивают с наименьшим из них (`heap[0]`) и, если он больше, заменяют. Это `O(n log k)` — при маленьком `k` почти линейно. Готовые функции — `nlargest` и `nsmallest`; они принимают и `key`:

```python
import heapq

scores = [("Ann", 81), ("Ben", 95), ("Cid", 67), ("Dan", 95), ("Eve", 88), ("Fay", 72)]
print(heapq.nlargest(3, scores, key=lambda p: p[1]))
print(heapq.nsmallest(2, scores, key=lambda p: p[1]))

top = []
for name, score in scores:
    if len(top) < 3:
        heapq.heappush(top, (score, name))
    elif score > top[0][0]:
        heapq.heapreplace(top, (score, name))   # pop the smallest, push the new one
print(sorted(top, reverse=True))
```

`heapq.merge` сливает несколько **уже отсортированных** последовательностей в одну, держа в куче по одному текущему элементу от каждой:

```python
import heapq

a = [1, 4, 9]
b = [2, 3, 10]
c = [0, 5]
print(list(heapq.merge(a, b, c)))
```

```quiz
? Где в куче минимумов наименьший элемент?
+ в `heap[0]`
- в `heap[-1]`
- где угодно, куча не упорядочена
> Каждый родитель не больше детей, значит, корень — минимум.

? Какие индексы у детей узла с индексом 2?
+ 5 и 6
- 3 и 4
- 4 и 5

? Отсортирован ли список-куча `[1, 3, 2, 7, 4, 5]`?
+ нет, но свойство кучи выполнено
- да
- это не куча

? Как получить кучу максимумов в любой версии Python?
+ класть в `heapq` числа с минусом
- `heapq.heappush(h, x, reverse=True)`
- отсортировать список по убыванию после каждой вставки
> С Python 3.14 есть и готовые `heappush_max`/`heappop_max`; приём с минусом работает везде.
```

## Практика

````task
id: alg-ex-3-kth-largest
title: k-й по величине в потоке
---
Числа приходят по одному. Напишите функцию `running_kth(values, k)`: после каждого числа (начиная с момента, когда их стало не меньше `k`) — `k`-е по величине среди пришедших. Держите кучу минимумов ровно из `k` наибольших: её вершина и есть ответ. Сложность — `O(n log k)`.
---starter
import heapq


def running_kth(values, k):
    pass


print(running_kth([4, 5, 8, 2, 3, 5, 10, 9, 4], 3))
print(running_kth([7, 7, 7], 2))
print(running_kth([1, 2], 3))
---solution
import heapq


def running_kth(values, k):
    heap = []
    result = []
    for x in values:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif x > heap[0]:
            heapq.heapreplace(heap, x)
        if len(heap) == k:
            result.append(heap[0])
    return result


print(running_kth([4, 5, 8, 2, 3, 5, 10, 9, 4], 3))
print(running_kth([7, 7, 7], 2))
print(running_kth([1, 2], 3))
---tests
stdout:
[4, 4, 4, 5, 5, 8, 8]
[7, 7]
[]
---rules
require /heapq/ Use heapq.
forbid /sorted\(|\.sort\(/ Keep the k largest in a heap instead of sorting.
---hint
В куче лежат `k` наибольших; самое маленькое из них — `heap[0]`. Новое число, которое меньше `heap[0]`, в «лучшие `k`» не попадает.
````

````task
id: alg-ex-3-merge-k
title: Слить k списков
---
Напишите функцию `merge_k(lists)`: слить несколько отсортированных списков в один отсортированный **без** `heapq.merge` и без сортировки всего сразу. Положите в кучу первый элемент каждого непустого списка как кортеж `(значение, номер списка, индекс в списке)`; снимайте наименьший и кладите следующий элемент из того же списка. Сложность — `O(N log k)`.
---starter
import heapq


def merge_k(lists):
    pass


print(merge_k([[1, 4, 9], [2, 3, 10], [0, 5], []]))
print(merge_k([[5, 5], [5]]))
print(merge_k([]))
---solution
import heapq


def merge_k(lists):
    heap = []
    for i, lst in enumerate(lists):
        if lst:
            heap.append((lst[0], i, 0))
    heapq.heapify(heap)
    result = []
    while heap:
        value, i, j = heapq.heappop(heap)
        result.append(value)
        if j + 1 < len(lists[i]):
            heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
    return result


print(merge_k([[1, 4, 9], [2, 3, 10], [0, 5], []]))
print(merge_k([[5, 5], [5]]))
print(merge_k([]))
---tests
stdout:
[0, 1, 2, 3, 4, 5, 9, 10]
[5, 5, 5]
[]
---rules
forbid /heapq\.merge|sorted\(|\.sort\(/ Merge with your own heap of current elements.
---hint
В куче одновременно не больше `k` элементов — по одному от каждого списка; поэтому каждое снятие и добавление стоит `O(log k)`.
````
