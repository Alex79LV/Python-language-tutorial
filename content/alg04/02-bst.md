---
id: alg-bst
title: Двоичное дерево поиска
summary: Правило дерева поиска — слева меньше, справа больше; поиск и вставка за O(h); минимум и максимум; симметричный обход даёт сортировку; запросы по диапазону и ближайшее меньшее; удаление — три случая; вырожденное дерево и O(n); сбалансированные деревья (AVL, красно-чёрные) и что использовать в Python.
---

## Правило

**Двоичное дерево поиска** (*binary search tree*, BST) — двоичное дерево, в котором для каждого узла все значения в **левом** поддереве меньше его, а в **правом** — больше. Тогда поиск идёт как двоичный поиск в отсортированном списке (урок A 2.1): сравнили с узлом — ушли налево или направо, отбросив целое поддерево.

```python
class Node:
    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None


def insert(node, key):
    """Insert key into the subtree and return its (possibly new) root."""
    if node is None:
        return Node(key)
    if key < node.key:
        node.left = insert(node.left, key)
    elif key > node.key:
        node.right = insert(node.right, key)
    return node                            # an equal key is already there


def contains(node, key):
    steps = 0
    while node is not None:
        steps += 1
        if key == node.key:
            return True, steps
        node = node.left if key < node.key else node.right
    return False, steps


root = None
for k in [8, 3, 10, 1, 6, 14, 4, 7, 13]:
    root = insert(root, k)
print(contains(root, 7), contains(root, 5), contains(root, 8))
```

Вставка ищет место так же, как поиск, и вешает новый лист туда, где поиск «упал» в `None`. Обе операции проходят один путь от корня вниз — их время `O(h)`, где `h` — высота дерева.

## Минимум, максимум, сортировка

Наименьшее значение — в самом левом узле, наибольшее — в самом правом. А симметричный обход (урок A 4.1) выдаёт все ключи **по возрастанию**: сначала всё меньшее (левое поддерево), потом узел, потом большее.

```python
class Node:
    def __init__(self, key):
        self.key, self.left, self.right = key, None, None


def insert(node, key):
    if node is None:
        return Node(key)
    if key < node.key:
        node.left = insert(node.left, key)
    elif key > node.key:
        node.right = insert(node.right, key)
    return node


def minimum(node):
    while node.left:
        node = node.left
    return node.key


def maximum(node):
    while node.right:
        node = node.right
    return node.key


def inorder(node):
    if node:
        yield from inorder(node.left)
        yield node.key
        yield from inorder(node.right)


root = None
for k in [50, 30, 70, 20, 40, 60, 80, 35]:
    root = insert(root, k)
print(minimum(root), maximum(root))
print(list(inorder(root)))
```

Вставить `n` ключей и обойти дерево — это сортировка (*tree sort*): `O(n log n)`, если дерево сбалансировано.

## Запросы, которых нет у словаря

Словарь (урок A 3.4) находит ключ за `O(1)`, но ничего не знает о **порядке**. Дерево поиска отвечает и на вопросы о порядке, тоже за `O(h)`: ключи в диапазоне, ближайший меньший или равный (`floor`), следующий больший.

```python
class Node:
    def __init__(self, key):
        self.key, self.left, self.right = key, None, None


def insert(node, key):
    if node is None:
        return Node(key)
    if key < node.key:
        node.left = insert(node.left, key)
    elif key > node.key:
        node.right = insert(node.right, key)
    return node


def floor(node, key):
    """The largest stored key <= key, or None."""
    best = None
    while node:
        if node.key == key:
            return key
        if node.key < key:
            best = node.key                # a candidate; something closer may be to the right
            node = node.right
        else:
            node = node.left
    return best


def in_range(node, lo, hi):
    """Keys lo <= k <= hi in ascending order; skips subtrees that cannot contain them."""
    if node is None:
        return []
    result = []
    if lo < node.key:
        result += in_range(node.left, lo, hi)
    if lo <= node.key <= hi:
        result.append(node.key)
    if node.key < hi:
        result += in_range(node.right, lo, hi)
    return result


root = None
for k in [50, 30, 70, 20, 40, 60, 80, 35]:
    root = insert(root, k)
print(floor(root, 45), floor(root, 35), floor(root, 10))
print(in_range(root, 33, 65))
```

## Удаление

Удаление — самая сложная операция. Три случая:

1. у узла **нет детей** — просто убрать его;
2. **один** ребёнок — поставить ребёнка на место узла;
3. **два** ребёнка — заменить ключ узла на **следующий по порядку** (минимум правого поддерева) и удалить тот узел из правого поддерева: у него нет левого ребёнка, так что это случай 1 или 2.

```python
class Node:
    def __init__(self, key):
        self.key, self.left, self.right = key, None, None


def insert(node, key):
    if node is None:
        return Node(key)
    if key < node.key:
        node.left = insert(node.left, key)
    elif key > node.key:
        node.right = insert(node.right, key)
    return node


def inorder(node):
    return inorder(node.left) + [node.key] + inorder(node.right) if node else []


def delete(node, key):
    if node is None:
        return None
    if key < node.key:
        node.left = delete(node.left, key)
    elif key > node.key:
        node.right = delete(node.right, key)
    else:
        if node.left is None:
            return node.right              # cases 1 and 2
        if node.right is None:
            return node.left
        successor = node.right             # case 3: the smallest key of the right subtree
        while successor.left:
            successor = successor.left
        node.key = successor.key
        node.right = delete(node.right, successor.key)
    return node


root = None
for k in [50, 30, 70, 20, 40, 60, 80, 35]:
    root = insert(root, k)
for k in [20, 40, 50, 99]:
    root = delete(root, k)
    print(f"delete {k}: {inorder(root)}, root {root.key}")
```

## Вырожденное дерево

Всё сказанное про `O(log n)` верно, только если дерево **сбалансировано** — высота около `log₂ n`. Форма дерева зависит от порядка вставки: если вставлять уже отсортированные ключи, каждый новый уходит вправо, и дерево вырождается в «палку» — связный список с поиском за `O(n)`:

```python
import random


class Node:
    def __init__(self, key):
        self.key, self.left, self.right = key, None, None


def insert(root, key):
    if root is None:
        return Node(key)
    node = root
    while True:                            # an iterative insert: a degenerate tree is too deep for recursion
        side = "left" if key < node.key else "right"
        child = getattr(node, side)
        if child is None:
            setattr(node, side, Node(key))
            return root
        node = child


def height(node):
    h, level = -1, [node] if node else []
    while level:
        h += 1
        level = [c for n in level for c in (n.left, n.right) if c]
    return h


n = 1000
keys = list(range(n))
sorted_root = None
for k in keys:
    sorted_root = insert(sorted_root, k)
random.seed(1)
random.shuffle(keys)
random_root = None
for k in keys:
    random_root = insert(random_root, k)
print("sorted insert height:", height(sorted_root))
print("random insert height:", height(random_root))
```

При случайном порядке высота лишь в два-три раза больше наименьшей возможной `log₂ n ≈ 10`, а при отсортированном — `n − 1`.

**Сбалансированные** деревья поиска — AVL и красно-чёрные — после каждой вставки и удаления делают **повороты**, сохраняя высоту `O(log n)` при любом порядке. Их код длиннее; на них построены словари с порядком в C++ (`std::map`), Java (`TreeMap`), базы данных (B-деревья — родственники).

В стандартной библиотеке Python дерева поиска нет. На практике хватает:

- `dict` и `set` — когда порядок не нужен;
- отсортированный список с `bisect` (урок A 2.1) — поиск `O(log n)`, вставка `O(n)`, но с очень маленькой константой; до сотен тысяч элементов это быстро;
- сторонний пакет `sortedcontainers` — когда нужно и то и другое.

```quiz
? Где в дереве поиска наименьший ключ?
+ в самом левом узле
- в корне
- в самом левом листе последнего уровня

? Что даёт симметричный обход дерева поиска?
+ ключи по возрастанию
- ключи в порядке вставки
- ключи по уровням

? Какой будет высота дерева поиска после вставки ключей 1, 2, …, n по порядку?
+ n − 1
- log₂ n
- 1

? Каким ключом заменяют удаляемый узел с двумя детьми?
+ наименьшим ключом правого поддерева (или наибольшим левого)
- ключом левого ребёнка
- ключом корня
```

## Практика

````task
id: alg-ex-4-is-bst
title: Это дерево поиска?
---
Напишите функцию `is_bst(node)`: проверить, что двоичное дерево — дерево поиска со строго различными ключами. Проверять только «левый ребёнок меньше, правый больше» **недостаточно**: ключ `6` в правом поддереве корня `5` — ошибка, даже если он больше своего непосредственного родителя. Передавайте в рекурсию допустимый диапазон `(lo, hi)`.
---starter
class Node:
    def __init__(self, key, left=None, right=None):
        self.key, self.left, self.right = key, left, right


def is_bst(node, lo=None, hi=None):
    pass


good = Node(8, Node(3, Node(1), Node(6, Node(4), Node(7))), Node(10, None, Node(14, Node(13))))
tricky = Node(5, Node(1), Node(7, Node(4), Node(9)))
dup = Node(5, Node(5))
print(is_bst(good), is_bst(tricky), is_bst(dup), is_bst(None), is_bst(Node(1)))
---solution
class Node:
    def __init__(self, key, left=None, right=None):
        self.key, self.left, self.right = key, left, right


def is_bst(node, lo=None, hi=None):
    if node is None:
        return True
    if (lo is not None and node.key <= lo) or (hi is not None and node.key >= hi):
        return False
    return is_bst(node.left, lo, node.key) and is_bst(node.right, node.key, hi)


good = Node(8, Node(3, Node(1), Node(6, Node(4), Node(7))), Node(10, None, Node(14, Node(13))))
tricky = Node(5, Node(1), Node(7, Node(4), Node(9)))
dup = Node(5, Node(5))
print(is_bst(good), is_bst(tricky), is_bst(dup), is_bst(None), is_bst(Node(1)))
---tests
stdout:
True False False True True
---hint
Уходя налево, верхняя граница становится ключом узла; направо — нижняя. `4` в правом поддереве `5` нарушает нижнюю границу 5.
````

````task
id: alg-ex-4-kth
title: k-й по величине и ранг
---
Напишите класс `OrderedSet` на дереве поиска, где каждый узел хранит ещё и `size` — число узлов в своём поддереве. Методы: `add(key)` (повторы не добавляются), `kth(k)` — `k`-й наименьший ключ (с 1) за `O(h)`, `rank(key)` — сколько ключей строго меньше `key`, и `len(s)`.
---starter
class Node:
    def __init__(self, key):
        self.key, self.left, self.right, self.size = key, None, None, 1


class OrderedSet:
    pass


s = OrderedSet()
for k in [50, 30, 70, 20, 40, 60, 80, 35, 40]:
    s.add(k)
print(len(s), [s.kth(i) for i in range(1, len(s) + 1)])
print(s.rank(20), s.rank(45), s.rank(100), s.kth(4))
---solution
class Node:
    def __init__(self, key):
        self.key, self.left, self.right, self.size = key, None, None, 1


def size(node):
    return node.size if node else 0


class OrderedSet:
    def __init__(self):
        self.root = None

    def __len__(self):
        return size(self.root)

    def add(self, key):
        self.root = self._add(self.root, key)

    def _add(self, node, key):
        if node is None:
            return Node(key)
        if key < node.key:
            node.left = self._add(node.left, key)
        elif key > node.key:
            node.right = self._add(node.right, key)
        node.size = 1 + size(node.left) + size(node.right)
        return node

    def kth(self, k):
        node = self.root
        while node:
            left = size(node.left)
            if k <= left:
                node = node.left
            elif k == left + 1:
                return node.key
            else:
                k -= left + 1
                node = node.right
        raise IndexError("k out of range")

    def rank(self, key):
        node, result = self.root, 0
        while node:
            if key <= node.key:
                node = node.left
            else:
                result += size(node.left) + 1
                node = node.right
        return result


s = OrderedSet()
for k in [50, 30, 70, 20, 40, 60, 80, 35, 40]:
    s.add(k)
print(len(s), [s.kth(i) for i in range(1, len(s) + 1)])
print(s.rank(20), s.rank(45), s.rank(100), s.kth(4))
---tests
stdout:
8 [20, 30, 35, 40, 50, 60, 70, 80]
0 4 8 40
---rules
forbid /sorted\(|\.sort\(/ Use the subtree sizes instead of sorting.
---hint
Если в левом поддереве `L` узлов, то при `k ≤ L` ответ слева, при `k = L + 1` — сам узел, иначе ищем `k − L − 1`-й справа. Размер узла пересчитывается на обратном пути вставки.
````
