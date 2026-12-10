---
id: alg-lca
title: Наименьший общий предок
summary: Дерево с корнем, родитель и глубина из обхода в ширину; общий предок двух вершин подъёмом по одному шагу за O(h); двоичные подъёмы — таблица предков на 1, 2, 4, … шагов, k-й предок и общий предок за O(log n); расстояние между вершинами дерева через глубины.
---

## Общий начальник

Оргструктура, дерево каталогов, схема трубопровода от одной насосной станции — всё это **деревья с корнем**. Частый вопрос: кто **наименьший общий предок** (lowest common ancestor, LCA) двух вершин — самая глубокая вершина, от которой обе происходят? Для двух сотрудников это их ближайший общий начальник, для двух файлов — самая глубокая общая папка.

Через общего предка считают и **расстояние** в дереве: путь из `u` в `v` поднимается до `lca(u, v)` и спускается обратно, поэтому `dist(u, v) = depth[u] + depth[v] − 2 · depth[lca]`.

## Подъём по одному шагу

Родителя и глубину каждой вершины даёт обход в ширину от корня (урок A 6.2). Простейший поиск общего предка: сначала поднять более глубокую вершину до глубины другой, а потом поднимать обе одновременно, пока они не совпадут:

```python
from collections import deque

edges = [("CEO", "CTO"), ("CEO", "CFO"), ("CTO", "dev lead"), ("CTO", "QA lead"),
         ("dev lead", "Ann"), ("dev lead", "Bob"), ("QA lead", "Cid"),
         ("CFO", "accountant"), ("accountant", "Dan")]
children = {}
for boss, worker in edges:
    children.setdefault(boss, []).append(worker)

parent, depth = {"CEO": None}, {"CEO": 0}
queue = deque(["CEO"])
while queue:                               # BFS from the root
    v = queue.popleft()
    for w in children.get(v, []):
        parent[w], depth[w] = v, depth[v] + 1
        queue.append(w)


def lca_slow(u, v):
    while depth[u] > depth[v]:
        u = parent[u]
    while depth[v] > depth[u]:
        v = parent[v]
    while u != v:                          # same depth: climb together
        u, v = parent[u], parent[v]
    return u


for a, b in [("Ann", "Bob"), ("Ann", "Cid"), ("Bob", "Dan"), ("CTO", "Bob"), ("Cid", "Cid")]:
    top = lca_slow(a, b)
    print(f"{a:4} {b:4} -> {top:8} distance {depth[a] + depth[b] - 2 * depth[top]}")
```

Если одна вершина — предок другой (`CTO` и `Bob`), ответом будет она сама. Это `O(h)` на вопрос, где `h` — высота дерева. У «бамбука» — цепочки из `n` вершин — `h = n`, и `q` вопросов стоят `O(n · q)`.

## Двоичные подъёмы

Ускорение — прыгать не на одну ступень, а на 1, 2, 4, 8, … Таблица `up[k][v]` — предок вершины `v` на `2ᵏ` шагов выше (или корень, если выше подняться нельзя). Строится она одной формулой: подняться на `2ᵏ` — это дважды подняться на `2ᵏ⁻¹`: `up[k][v] = up[k−1][up[k−1][v]]`. Таблица занимает `O(n log n)`.

**`k`-й предок** — разложить `k` по степеням двойки (урок A 7.4) и сделать прыжок для каждой единицы в двоичной записи: не больше `log₂ n` прыжков.

**Общий предок** — сначала выровнять глубины `k`-м предком. Затем прыгать **от длинных прыжков к коротким**: если предки на `2ᵏ` шагов у `u` и `v` разные, общий предок выше их, и обе вершины прыгают. После всех прыжков `u` и `v` — разные дети общего предка, и ответ — их родитель:

```python
from collections import deque


class Tree:
    """Rooted tree on vertices 0..n-1 with k-th ancestor and LCA in O(log n)."""

    def __init__(self, n, edges, root=0):
        adj = [[] for _ in range(n)]
        for u, v in edges:
            adj[u].append(v)
            adj[v].append(u)
        self.depth = [0] * n
        parent = [root] * n                # the root is its own parent
        seen = [False] * n
        seen[root] = True
        queue = deque([root])
        while queue:
            v = queue.popleft()
            for w in adj[v]:
                if not seen[w]:
                    seen[w] = True
                    parent[w], self.depth[w] = v, self.depth[v] + 1
                    queue.append(w)
        self.up = [parent]                 # up[k][v]: 2**k steps above v
        while (1 << len(self.up)) < n:
            prev = self.up[-1]
            self.up.append([prev[prev[v]] for v in range(n)])

    def ancestor(self, v, k):
        """The vertex k steps above v (the root if k is too big)."""
        j = 0
        while k and j < len(self.up):
            if k & 1:
                v = self.up[j][v]
            k >>= 1
            j += 1
        return v

    def lca(self, u, v):
        if self.depth[u] < self.depth[v]:
            u, v = v, u
        u = self.ancestor(u, self.depth[u] - self.depth[v])
        if u == v:
            return u
        for level in reversed(self.up):    # long jumps first
            if level[u] != level[v]:
                u, v = level[u], level[v]
        return self.up[0][u]

    def dist(self, u, v):
        return self.depth[u] + self.depth[v] - 2 * self.depth[self.lca(u, v)]


#        0
#      /   \
#     1     2
#    / \     \
#   3   4     5
#  /   / \
# 6   7   8
t = Tree(9, [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (3, 6), (4, 7), (4, 8)])
print("levels:", len(t.up))
print(t.lca(6, 8), t.lca(7, 8), t.lca(6, 5), t.lca(4, 7))
print(t.dist(6, 8), t.dist(7, 5), t.ancestor(8, 2), t.ancestor(8, 10))

n = 100_000                                # a bamboo: 0 - 1 - 2 - ... - 99999
chain = Tree(n, [(i, i + 1) for i in range(n - 1)])
print("levels:", len(chain.up))
print(chain.lca(99_999, 54_321), chain.ancestor(99_999, 65_536), chain.dist(3, 99_998))
```

На цепочке из ста тысяч вершин медленный подъём сделал бы до 10⁵ шагов на вопрос, а здесь — не больше 17 прыжков на каждом этапе: в таблице `len(chain.up)` уровней, по одному на каждую степень двойки до `n`. Обход в ширину тоже без рекурсии, поэтому глубина дерева не важна.

Корень — собственный родитель: тогда прыжок «выше корня» остаётся в корне, и `ancestor(8, 10)` вернул 0 вместо ошибки.

```quiz
? Как получить расстояние между u и v в дереве через общего предка?
+ depth[u] + depth[v] − 2 · depth[lca(u, v)]
- depth[u] − depth[v]
- depth[lca(u, v)] − 1

? Что хранит up[k][v] в двоичных подъёмах?
+ предка вершины v на 2ᵏ шагов выше
- k-го ребёнка вершины v
- глубину вершины v, умноженную на k

? Почему в lca прыжки идут от длинных к коротким?
+ так шаги складываются в двоичную запись нужного подъёма: каждый длинный прыжок делается, только если не перепрыгивает общего предка
- короткие прыжки нельзя делать после длинных
- так таблица занимает меньше памяти

? Что делает lca сразу после выравнивания глубин, если u == v?
+ возвращает u — одна вершина была предком другой
- поднимает обе вершины на один шаг
- возвращает корень
```

## Практика

````task
id: alg-ex-9-distance
title: Длина трубы между кранами
---
Трубопровод — дерево: `n` узлов (с 1), узел 1 — насосная, `n − 1` труб единичной длины. Первая строка — `n`, затем `n − 1` строк «`u v`» — трубы, затем число вопросов `q` и `q` строк «`a b`». На каждый вопрос напечатайте отдельной строкой, сколько труб на пути от узла `a` до узла `b`. Каждый ответ — за `O(log n)`: двоичные подъёмы и глубины.
---starter
import sys
from collections import deque


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys
from collections import deque


class Tree:
    def __init__(self, n, edges, root=0):
        adj = [[] for _ in range(n)]
        for u, v in edges:
            adj[u].append(v)
            adj[v].append(u)
        self.depth = [0] * n
        parent = [root] * n
        seen = [False] * n
        seen[root] = True
        queue = deque([root])
        while queue:
            v = queue.popleft()
            for w in adj[v]:
                if not seen[w]:
                    seen[w] = True
                    parent[w], self.depth[w] = v, self.depth[v] + 1
                    queue.append(w)
        self.up = [parent]
        while (1 << len(self.up)) < n:
            prev = self.up[-1]
            self.up.append([prev[prev[v]] for v in range(n)])

    def ancestor(self, v, k):
        j = 0
        while k and j < len(self.up):
            if k & 1:
                v = self.up[j][v]
            k >>= 1
            j += 1
        return v

    def lca(self, u, v):
        if self.depth[u] < self.depth[v]:
            u, v = v, u
        u = self.ancestor(u, self.depth[u] - self.depth[v])
        if u == v:
            return u
        for level in reversed(self.up):
            if level[u] != level[v]:
                u, v = level[u], level[v]
        return self.up[0][u]

    def dist(self, u, v):
        return self.depth[u] + self.depth[v] - 2 * self.depth[self.lca(u, v)]


def main():
    data = list(map(int, sys.stdin.read().split()))
    n = data[0]
    edges = [(data[1 + 2 * k] - 1, data[2 + 2 * k] - 1) for k in range(n - 1)]
    tree = Tree(n, edges)
    pos = 1 + 2 * (n - 1)
    q = data[pos]
    out = []
    for k in range(q):
        a, b = data[pos + 1 + 2 * k] - 1, data[pos + 2 + 2 * k] - 1
        out.append(tree.dist(a, b))
    print("\n".join(map(str, out)))


main()
---tests
stdin: 7\n1 2\n1 3\n2 4\n2 5\n5 6\n3 7\n4\n4 6\n6 7\n1 6\n5 5
stdout:
3
5
3
0
===
stdin: 2\n2 1\n2\n1 2\n2 2
stdout:
1
0
===
stdin: 6\n1 2\n2 3\n3 4\n4 5\n5 6\n3\n1 6\n6 2\n4 3
stdout:
5
4
1
---hint
Трубы даны без направления: заведите список соседей и обойдите дерево в ширину от узла 1 (индекс 0), запоминая родителя и глубину. Ответ — `depth[a] + depth[b] − 2 · depth[lca(a, b)]`.
````

````task
id: alg-ex-9-kth-ancestor
title: Начальник через k ступеней
---
`boss` — список: `boss[i]` — непосредственный начальник сотрудника `i`, у директора (сотрудник 0) `boss[0] = -1`. Напишите класс `Chain` с методом `above(v, k)` — кто стоит на `k` ступеней выше сотрудника `v`; если так высоко никого нет, верните `-1`. Конструктор — `O(n log n)`, каждый вопрос — `O(log n)`: таблица двоичных подъёмов. Начальник всегда имеет меньший номер, чем подчинённый.
---starter
class Chain:
    def __init__(self, boss):
        pass

    def above(self, v, k):
        pass


c = Chain([-1, 0, 0, 1, 1, 3, 5, 6])
print(c.above(7, 1), c.above(7, 3), c.above(7, 5), c.above(7, 6), c.above(7, 0))
print(c.above(4, 2), c.above(0, 1), c.above(2, 1))
big = Chain([-1] + list(range(50_000 - 1)))
print(big.above(49_999, 49_999), big.above(49_999, 50_000), big.above(30_000, 12_345))
---solution
class Chain:
    def __init__(self, boss):
        n = len(boss)
        self.depth = [0] * n
        for v in range(1, n):              # a boss always has a smaller number
            self.depth[v] = self.depth[boss[v]] + 1
        parent = [b if b >= 0 else 0 for b in boss]
        self.up = [parent]
        while (1 << len(self.up)) < n:
            prev = self.up[-1]
            self.up.append([prev[prev[v]] for v in range(n)])

    def above(self, v, k):
        if k > self.depth[v]:
            return -1
        j = 0
        while k:
            if k & 1:
                v = self.up[j][v]
            k >>= 1
            j += 1
        return v


c = Chain([-1, 0, 0, 1, 1, 3, 5, 6])
print(c.above(7, 1), c.above(7, 3), c.above(7, 5), c.above(7, 6), c.above(7, 0))
print(c.above(4, 2), c.above(0, 1), c.above(2, 1))
big = Chain([-1] + list(range(50_000 - 1)))
print(big.above(49_999, 49_999), big.above(49_999, 50_000), big.above(30_000, 12_345))
---tests
stdout:
6 3 0 -1 7
0 -1 0
0 -1 17655
---hint
Глубину считайте по порядку номеров: `depth[v] = depth[boss[v]] + 1`. Если `k > depth[v]`, ответ `-1`. Иначе прыгайте по единицам двоичной записи `k`: при единице в разряде `j` — `v = up[j][v]`.
````
