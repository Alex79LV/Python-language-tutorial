---
id: alg-trees
title: Деревья и обходы
summary: Дерево — узлы и связи «родитель — дети», корень, листья, высота; двоичное дерево на узлах; рекурсивные функции по дереву — размер, высота, листья; обходы в глубину — прямой, симметричный, обратный; обход в ширину очередью; дерево выражения и его вычисление.
---

## Иерархия

Список и связный список (урок A 3.3) — **линейные** структуры: у каждого элемента не больше одного следующего. **Дерево** — иерархия: у узла может быть несколько **детей**. Так устроены папки на диске, структура книги (части — главы — разделы), страница HTML, родословная.

```text
              A            ← корень (root), глубина 0
            / | \
           B  C  D         ← дети A, глубина 1
          / \     \
         E   F     G       ← E, F, G — листья (leaf): у них нет детей
```

Термины:

- **корень** — единственный узел без родителя;
- **лист** — узел без детей;
- **глубина** узла — число рёбер от корня до него; **высота** дерева — наибольшая глубина (здесь 2);
- **поддерево** — узел вместе со всеми его потомками: само по себе тоже дерево.

Последнее свойство — главное: дерево **рекурсивно**, поэтому почти все алгоритмы на нём — рекурсивные функции (урок 6.6).

## Двоичное дерево

В **двоичном** дереве у каждого узла не больше двух детей — левый и правый. Узел — небольшой класс (урок 10.1), как узел связного списка, только ссылок две:

```python
class Node:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


#        8
#       / \
#      3   10
#     / \    \
#    1   6    14
#       / \   /
#      4   7 13
root = Node(8,
            Node(3, Node(1), Node(6, Node(4), Node(7))),
            Node(10, None, Node(14, Node(13))))


def size(node):
    if node is None:
        return 0
    return 1 + size(node.left) + size(node.right)


def height(node):
    if node is None:
        return -1                      # an empty tree; a single node has height 0
    return 1 + max(height(node.left), height(node.right))


def leaves(node):
    if node is None:
        return []
    if node.left is None and node.right is None:
        return [node.value]
    return leaves(node.left) + leaves(node.right)


print(size(root), height(root), leaves(root))
```

У всех трёх функций одна схема: базовый случай — пустое дерево (`None`), шаг — объединить ответы для левого и правого поддеревьев. Каждый узел посещается один раз — `O(n)`.

## Обходы в глубину

**Обход** — посещение всех узлов в определённом порядке. Три классических обхода в глубину различаются тем, когда обрабатывается сам узел — до, между или после поддеревьев:

| Обход | Порядок | Для чего |
|---|---|---|
| прямой (*preorder*) | узел, левое, правое | копирование дерева, печать иерархии |
| симметричный (*inorder*) | левое, узел, правое | в дереве поиска — значения по возрастанию (урок A 4.2) |
| обратный (*postorder*) | левое, правое, узел | удаление, вычисление выражений, размер папок |

```python
class Node:
    def __init__(self, value, left=None, right=None):
        self.value, self.left, self.right = value, left, right


root = Node(8,
            Node(3, Node(1), Node(6, Node(4), Node(7))),
            Node(10, None, Node(14, Node(13))))


def preorder(node):
    if node:
        yield node.value
        yield from preorder(node.left)
        yield from preorder(node.right)


def inorder(node):
    if node:
        yield from inorder(node.left)
        yield node.value
        yield from inorder(node.right)


def postorder(node):
    if node:
        yield from postorder(node.left)
        yield from postorder(node.right)
        yield node.value


print("pre: ", list(preorder(root)))
print("in:  ", list(inorder(root)))
print("post:", list(postorder(root)))
```

Обходы написаны генераторами (урок 11.2): они выдают значения по одному, и их можно остановить на середине. Симметричный обход этого дерева дал значения по возрастанию — это не случайно, а свойство дерева поиска, о котором следующий урок.

## Обход в ширину

Обход **в ширину** (по уровням) идёт от корня вниз уровень за уровнем. Он использует **очередь** (урок A 3.2): взять узел из начала, положить его детей в конец.

```python
from collections import deque


class Node:
    def __init__(self, value, left=None, right=None):
        self.value, self.left, self.right = value, left, right


root = Node(8,
            Node(3, Node(1), Node(6, Node(4), Node(7))),
            Node(10, None, Node(14, Node(13))))


def levels(root):
    result = []
    queue = deque([(root, 0)])
    while queue:
        node, depth = queue.popleft()
        if node is None:
            continue
        if depth == len(result):
            result.append([])
        result[depth].append(node.value)
        queue.append((node.left, depth + 1))
        queue.append((node.right, depth + 1))
    return result


for depth, values in enumerate(levels(root)):
    print(depth, values)
```

Тот же обход в ширину на графах находит кратчайшие пути (часть 6 «Алгоритмов»).

## Дерево выражения

Арифметическое выражение — тоже дерево: во внутренних узлах операции, в листьях числа. `(3 + 4) * (10 - 2 * 3)`:

```text
          *
        /   \
       +     -
      / \   / \
     3   4 10  *
              / \
             2   3
```

Чтобы вычислить узел, нужно сначала вычислить его поддеревья — это обратный обход. Запись выражения со скобками получается симметричным обходом:

```python
import operator

OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


class Node:
    def __init__(self, value, left=None, right=None):
        self.value, self.left, self.right = value, left, right


def evaluate(node):
    if node.left is None:                  # a leaf is a number
        return node.value
    return OPS[node.value](evaluate(node.left), evaluate(node.right))


def to_text(node):
    if node.left is None:
        return str(node.value)
    return f"({to_text(node.left)} {node.value} {to_text(node.right)})"


expr = Node("*", Node("+", Node(3), Node(4)), Node("-", Node(10), Node("*", Node(2), Node(3))))
print(to_text(expr), "=", evaluate(expr))
```

Так устроены калькуляторы и сами интерпретаторы языков: Python тоже превращает текст программы в дерево (модуль `ast`) и уже его выполняет.

```quiz
? Какова высота дерева из одного узла (по определению урока)?
= 0

? В каком обходе узел обрабатывается после обоих поддеревьев?
+ обратном (postorder)
- прямом (preorder)
- симметричном (inorder)

? Какая структура нужна для обхода в ширину?
+ очередь
- стек
- куча

? Сколько времени занимает подсчёт узлов дерева из n узлов?
+ O(n)
- O(log n)
- O(n²)
```

## Практика

````task
id: alg-ex-4-tree-stats
title: Статистика дерева
---
Дерево задано вложенными кортежами: `(значение, левое, правое)`, пустое поддерево — `None`. Напишите функции: `total(t)` — сумма всех значений, `max_path(t)` — наибольшая сумма значений на пути от корня до какого-либо листа, `width(t)` — наибольшее число узлов на одном уровне.
---starter
from collections import deque


def total(t):
    pass


def max_path(t):
    pass


def width(t):
    pass


tree = (5, (4, (11, (7, None, None), (2, None, None)), None), (8, (13, None, None), (4, None, (1, None, None))))
print(total(tree), max_path(tree), width(tree))
print(total(None), width(None))
print(max_path((1, None, (2, None, None))))
---solution
from collections import deque


def total(t):
    if t is None:
        return 0
    value, left, right = t
    return value + total(left) + total(right)


def max_path(t):
    value, left, right = t
    children = [c for c in (left, right) if c is not None]
    if not children:
        return value
    return value + max(max_path(c) for c in children)


def width(t):
    if t is None:
        return 0
    best = 0
    level = [t]
    while level:
        best = max(best, len(level))
        level = [c for node in level for c in node[1:] if c is not None]
    return best


tree = (5, (4, (11, (7, None, None), (2, None, None)), None), (8, (13, None, None), (4, None, (1, None, None))))
print(total(tree), max_path(tree), width(tree))
print(total(None), width(None))
print(max_path((1, None, (2, None, None))))
---tests
stdout:
55 27 3
0 0
3
---hint
Путь должен заканчиваться в **листе**: если у узла один ребёнок, путь идёт только через него. Ширину удобно считать по уровням: список узлов уровня → список их детей.
````

````task
id: alg-ex-4-rebuild
title: Восстановить дерево по обходам
---
Значения в дереве различны. По прямому обходу (`pre`) и симметричному (`ino`) восстановите дерево и напечатайте его обратный обход. Первое значение прямого обхода — корень; в симметричном обходе всё левее корня — левое поддерево, правее — правое.
---starter
def postorder_from(pre, ino):
    pass


print(postorder_from([8, 3, 1, 6, 4, 7, 10, 14, 13], [1, 3, 4, 6, 7, 8, 10, 13, 14]))
print(postorder_from([1], [1]))
print(postorder_from([1, 2, 3], [3, 2, 1]))
---solution
def postorder_from(pre, ino):
    if not pre:
        return []
    root = pre[0]
    k = ino.index(root)                    # the left subtree has k nodes
    left = postorder_from(pre[1:k + 1], ino[:k])
    right = postorder_from(pre[k + 1:], ino[k + 1:])
    return left + right + [root]


print(postorder_from([8, 3, 1, 6, 4, 7, 10, 14, 13], [1, 3, 4, 6, 7, 8, 10, 13, 14]))
print(postorder_from([1], [1]))
print(postorder_from([1, 2, 3], [3, 2, 1]))
---tests
stdout:
[1, 4, 7, 6, 3, 13, 14, 10, 8]
[1]
[3, 2, 1]
---hint
Если корень стоит в симметричном обходе на позиции `k`, в левом поддереве `k` узлов: в прямом обходе это `pre[1:k + 1]`. Строить узлы не обязательно — можно сразу собирать обратный обход.
````
