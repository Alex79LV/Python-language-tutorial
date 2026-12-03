---
id: alg-linked-list
title: Связный список
summary: Узел — значение и ссылка на следующий; обход; вставка в начало за O(1) и в конец; вставка и удаление после узла; поиск; разворот списка на месте; два указателя — середина и цикл; когда связный список лучше list.
---

## Узлы и ссылки

Список Python (`list`) хранит элементы в одном сплошном куске памяти — поэтому индекс работает мгновенно, а вставка в начало сдвигает всё остальное. **Связный список** устроен иначе: каждый элемент — отдельный **узел**, в котором лежат значение и ссылка на следующий узел. Последний узел ссылается на `None`.

```text
head
 │
 ▼
┌───┬───┐   ┌───┬───┐   ┌───┬──────┐
│ 3 │ ●─┼──►│ 7 │ ●─┼──►│ 1 │ None │
└───┴───┘   └───┴───┘   └───┴──────┘
```

Узел — маленький класс с двумя полями (классы — в части 10 основного курса; здесь достаточно знать, что `Node(3)` создаёт объект с полями `value` и `next`):

```python
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


head = Node(3, Node(7, Node(1)))
node = head
while node is not None:
    print(node.value, end=" -> ")
    node = node.next
print("None")
```

Обход — цикл по ссылкам: переходим к `node.next`, пока не дойдём до `None`. Чтобы добраться до `k`-го элемента, нужно пройти `k` ссылок — доступ по номеру стоит `O(n)`.

## Вставка и удаление

Зато вставка в начало не трогает остальные узлы: новый узел ссылается на старую голову и сам становится головой — `O(1)`, сколько бы элементов ни было.

```python
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def to_list(head):
    """Values of a linked list as a Python list (for printing)."""
    out = []
    while head:
        out.append(head.value)
        head = head.next
    return out


head = None
for x in [1, 7, 3]:
    head = Node(x, head)           # push to the front
print(to_list(head))

second = head.next
second.next = Node(5, second.next)       # insert 5 after the second node
print(to_list(head))

second.next = second.next.next           # delete the node after the second
print(to_list(head))
```

Вставка после известного узла — две ссылки, удаление — одна. Никаких сдвигов: в этом главное достоинство связного списка.

Добавить в конец дороже: сначала надо дойти до последнего узла, `O(n)`. Поэтому реализации часто хранят ещё и ссылку на хвост (`tail`), тогда и вставка в конец стоит `O(1)`.

## Поиск и удаление по значению

Удаляя узел, нужно поменять ссылку у **предыдущего** узла. Поэтому при поиске держат сразу два указателя: текущий и предыдущий. Удаление головы — отдельный случай: у неё нет предыдущего.

```python
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def from_list(values):
    head = None
    for x in reversed(values):
        head = Node(x, head)
    return head


def to_list(head):
    out = []
    while head:
        out.append(head.value)
        head = head.next
    return out


def remove(head, value):
    """Removes the first node with this value; returns the (possibly new) head."""
    prev, node = None, head
    while node is not None and node.value != value:
        prev, node = node, node.next
    if node is None:
        return head                 # not found
    if prev is None:
        return node.next            # removing the head
    prev.next = node.next
    return head


head = from_list([4, 8, 15, 16, 23])
for v in [15, 4, 42, 23]:
    head = remove(head, v)
    print(f"remove {v}: {to_list(head)}")
```

Функция возвращает голову: после удаления первого узла голова другая, и вызывающий должен об этом узнать.

## Разворот на месте

Классическая задача: развернуть список, не создавая новых узлов, — просто перевернуть все ссылки. Идём по списку, держа три указателя: предыдущий (уже развёрнутая часть), текущий и следующий.

```python
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def from_list(values):
    head = None
    for x in reversed(values):
        head = Node(x, head)
    return head


def to_list(head):
    out = []
    while head:
        out.append(head.value)
        head = head.next
    return out


def reverse(head):
    prev = None
    node = head
    while node is not None:
        nxt = node.next        # remember the rest of the list
        node.next = prev       # turn the link around
        prev = node
        node = nxt
    return prev                # the old tail is the new head


print(to_list(reverse(from_list([1, 2, 3, 4, 5]))))
print(to_list(reverse(from_list([42]))))
print(to_list(reverse(None)))
```

Каждый узел посещается один раз: `O(n)` времени и `O(1)` дополнительной памяти.

## Два указателя

Многие задачи о связных списках решаются двумя указателями, которые идут с разной скоростью. «Медленный» делает шаг, «быстрый» — два. Когда быстрый дойдёт до конца, медленный окажется **посередине**:

```python
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def from_list(values):
    head = None
    for x in reversed(values):
        head = Node(x, head)
    return head


def middle(head):
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
    return slow.value


print(middle(from_list([1, 2, 3, 4, 5])), middle(from_list([1, 2, 3, 4])))
```

Если в списке есть **цикл** (последний узел по ошибке ссылается на один из прежних), обход никогда не кончится. Те же два указателя его находят: в цикле быстрый догонит медленного (алгоритм Флойда, «черепаха и заяц»).

## Когда связный список

| Операция | `list` | связный список |
|---|---|---|
| доступ по номеру | `O(1)` | `O(n)` |
| вставка/удаление в начале | `O(n)` | `O(1)` |
| вставка/удаление после известного узла | `O(n)` | `O(1)` |
| память на элемент | значение | значение + ссылка (+ объект узла) |

В Python связный список своими руками нужен редко: для очереди есть `deque` (внутри — связный список блоков), для остального хватает `list`. Но сама идея — узлы и ссылки — лежит в основе деревьев и графов (части 4 и 6), а на Си (см. учебник Си) связные списки пишут постоянно.

```quiz
? Сколько стоит вставка в начало связного списка из n элементов?
+ O(1)
- O(n)
- O(log n)

? Почему при удалении узла нужен указатель на предыдущий?
+ меняется ссылка `next` именно у предыдущего узла
- чтобы освободить память
- иначе не найти значение

? Где окажется медленный указатель, когда быстрый (по два шага) дойдёт до конца списка из 7 узлов?
= 4
> На 4-м узле — в середине.

? Почему функция удаления возвращает голову?
+ удалить могли саму голову, и тогда она другая
- так быстрее
- голова всегда меняется
```

## Практика

````task
id: alg-ex-3-merge-linked
title: Слияние связных списков
---
Даны два **упорядоченных** связных списка. Напишите функцию `merge(a, b)`, которая сливает их в один упорядоченный, **переставляя ссылки** существующих узлов (новые узлы `Node` создавать нельзя, кроме одного вспомогательного «заглавного» узла). Верните голову результата.
---starter
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def from_list(values):
    head = None
    for x in reversed(values):
        head = Node(x, head)
    return head


def to_list(head):
    out = []
    while head:
        out.append(head.value)
        head = head.next
    return out


def merge(a, b):
    pass


print(to_list(merge(from_list([1, 4, 9]), from_list([2, 3, 10, 11]))))
print(to_list(merge(from_list([]), from_list([5, 6]))))
print(to_list(merge(from_list([1, 1]), from_list([1]))))
---solution
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def from_list(values):
    head = None
    for x in reversed(values):
        head = Node(x, head)
    return head


def to_list(head):
    out = []
    while head:
        out.append(head.value)
        head = head.next
    return out


def merge(a, b):
    dummy = Node(None)          # a fake head: no special case for the first node
    tail = dummy
    while a is not None and b is not None:
        if a.value <= b.value:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a if a is not None else b
    return dummy.next


print(to_list(merge(from_list([1, 4, 9]), from_list([2, 3, 10, 11]))))
print(to_list(merge(from_list([]), from_list([5, 6]))))
print(to_list(merge(from_list([1, 1]), from_list([1]))))
---tests
stdout:
[1, 2, 3, 4, 9, 10, 11]
[5, 6]
[1, 1, 1]
---hint
Заглавный узел `dummy` избавляет от особого случая «первый узел результата»: к хвосту `tail` всегда приклеивают меньший из двух текущих узлов. Когда один список кончился, остаток другого приклеивается целиком.
````

````task
id: alg-ex-3-has-cycle
title: Есть ли цикл
---
Напишите функцию `cycle_length(head)`: если в связном списке есть цикл, вернуть его длину (число узлов в цикле), иначе — `0`. Используйте два указателя (медленный и быстрый): дополнительная память — `O(1)`, множество посещённых узлов не заводите.
---starter
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def cycle_length(head):
    pass


nodes = [Node(i) for i in range(6)]
for i in range(5):
    nodes[i].next = nodes[i + 1]
print(cycle_length(nodes[0]))
nodes[5].next = nodes[2]           # 5 -> 2: the cycle 2, 3, 4, 5
print(cycle_length(nodes[0]))
single = Node(1)
single.next = single
print(cycle_length(single))
print(cycle_length(None))
---solution
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


def cycle_length(head):
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:               # they met inside the cycle
            length = 1
            node = slow.next
            while node is not slow:
                node = node.next
                length += 1
            return length
    return 0


nodes = [Node(i) for i in range(6)]
for i in range(5):
    nodes[i].next = nodes[i + 1]
print(cycle_length(nodes[0]))
nodes[5].next = nodes[2]           # 5 -> 2: the cycle 2, 3, 4, 5
print(cycle_length(nodes[0]))
single = Node(1)
single.next = single
print(cycle_length(single))
print(cycle_length(None))
---tests
stdout:
0
4
1
0
---rules
forbid /set\(|\{\}/ Use two pointers instead of remembering visited nodes.
---hint
Если быстрый указатель догнал медленный (`slow is fast` — один и тот же узел), они внутри цикла. Длина цикла — сколько шагов нужно сделать от точки встречи, чтобы вернуться в неё.
````
