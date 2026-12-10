---
id: alg-scc
title: Сильно связные компоненты и 2-SAT
summary: Ориентированный граф и группы вершин, где из каждой можно дойти до каждой; алгоритм Косарайю — два обхода в глубину без рекурсии, по графу и по обращённому; граф компонент без циклов и его порядок; задача 2-SAT — условия «a или b» над флажками, граф следствий и проверка «x и не x в одной компоненте».
---

## Кто до кого может дойти

В неориентированном графе компоненты связности находит обход (урок A 6.2). В **ориентированном** всё тоньше: из `a` можно дойти до `b`, а обратно — нет. **Сильно связная компонента** — наибольшая группа вершин, в которой из любой вершины есть путь в любую другую. Внутри компоненты рёбра образуют циклы, а между компонентами циклов нет.

Пример — модули программы и их импорты. Компонента из нескольких модулей — это **циклическая зависимость**: их нельзя собрать или проверить по отдельности. Если каждую компоненту сжать в одну вершину, получится граф без циклов — его можно упорядочить топологической сортировкой (урок A 6.3).

## Алгоритм Косарайю

Два обхода в глубину, оба за `O(V + E)`:

1. Обойти граф и записать вершины в порядке **окончания** обработки — вершина попадает в список, когда обход ушёл из неё навсегда.
2. Обратить все рёбра и обходить вершины в порядке, **обратном** списку из шага 1. Каждый новый обход по обращённому графу собирает ровно одну компоненту.

Почему это работает: вершина, которая закончилась последней, лежит в компоненте-«источнике» — в неё нет рёбер из других компонент. В обращённом графе из неё нельзя выйти в другие компоненты, поэтому второй обход соберёт ровно её. Дальше то же повторяется для оставшихся.

Рекурсивный обход на большом графе упрётся в предел глубины рекурсии, поэтому оба обхода — со своим стеком. В первом обходе в стеке пара «вершина, сколько её соседей уже просмотрено»: так видно, когда вершина закончена:

```python
def strong_components(n, edges):
    """Return (count, comp): comp[v] is the component number of vertex v."""
    graph = [[] for _ in range(n)]
    back = [[] for _ in range(n)]          # the same edges, reversed
    for u, v in edges:
        graph[u].append(v)
        back[v].append(u)

    order, seen = [], [False] * n          # pass 1: finishing order
    for start in range(n):
        if seen[start]:
            continue
        seen[start] = True
        stack = [(start, 0)]
        while stack:
            v, i = stack[-1]
            if i < len(graph[v]):
                stack[-1] = (v, i + 1)     # next time look at the next neighbour
                w = graph[v][i]
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, 0))
            else:
                stack.pop()
                order.append(v)            # v is finished

    comp, count = [-1] * n, 0              # pass 2: reversed graph, reversed order
    for start in reversed(order):
        if comp[start] != -1:
            continue
        comp[start] = count
        stack = [start]
        while stack:
            v = stack.pop()
            for w in back[v]:
                if comp[w] == -1:
                    comp[w] = count
                    stack.append(w)
        count += 1
    return count, comp


modules = ["ui", "core", "db", "log", "net", "auth", "cache", "report"]
imports = [
    ("ui", "core"), ("ui", "net"), ("core", "db"), ("db", "core"),
    ("core", "log"), ("net", "auth"), ("auth", "net"), ("auth", "cache"),
    ("report", "db"), ("report", "ui"), ("cache", "log"),
]
index = {name: i for i, name in enumerate(modules)}
count, comp = strong_components(len(modules), [(index[a], index[b]) for a, b in imports])

print(count, "components")
for c in range(count):
    group = sorted(m for m in modules if comp[index[m]] == c)
    print(c, group, "<- cycle" if len(group) > 1 else "")
```

Номера компонент выходят в **топологическом порядке** графа компонент: если есть ребро из компоненты `a` в компоненту `b`, то номер `a` меньше. Модуль `report` ни от кого не зависим снаружи и получил номер 0, а `log`, от которого зависят все, — последний. Два цикла видны сразу: `core ↔ db` и `net ↔ auth`.

## Задача 2-SAT

У линии четыре флажка настройки — нагрев, вентилятор, насос, клапан, — и список требований вида «**a или b**», где `a` и `b` — флажок или его отрицание: «нагрев или вентилятор», «не нагрев или не насос» и так далее. Можно ли выставить флажки так, чтобы выполнились все требования? Перебор — `2ⁿ` вариантов; при `n = 50` это уже 10¹⁵.

Каждое требование «`a` или `b`» равносильно двум **следствиям**: «если не `a`, то `b`» и «если не `b`, то `a`». Строим граф следствий: по вершине на каждый флажок и на его отрицание (вершины `2i` и `2i + 1`), по два ребра на требование. Если из `x` по следствиям можно дойти до `не x`, а из `не x` — до `x`, то есть они в **одной компоненте**, решения нет. Иначе оно есть, и найти его просто: флажок `x` включают, если компонента `x` идёт **позже** компоненты `не x` в топологическом порядке:

```python
from itertools import product


def strong_components(n, edges):
    graph = [[] for _ in range(n)]
    back = [[] for _ in range(n)]
    for u, v in edges:
        graph[u].append(v)
        back[v].append(u)
    order, seen = [], [False] * n
    for start in range(n):
        if seen[start]:
            continue
        seen[start] = True
        stack = [(start, 0)]
        while stack:
            v, i = stack[-1]
            if i < len(graph[v]):
                stack[-1] = (v, i + 1)
                w = graph[v][i]
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, 0))
            else:
                stack.pop()
                order.append(v)
    comp, count = [-1] * n, 0
    for start in reversed(order):
        if comp[start] != -1:
            continue
        comp[start] = count
        stack = [start]
        while stack:
            v = stack.pop()
            for w in back[v]:
                if comp[w] == -1:
                    comp[w] = count
                    stack.append(w)
        count += 1
    return count, comp


def two_sat(names, clauses):
    """clauses: pairs of literals (name, wanted value). Return a dict or None."""
    idx = {name: i for i, name in enumerate(names)}

    def node(lit):                         # x -> 2i, not x -> 2i + 1
        name, value = lit
        return 2 * idx[name] + (0 if value else 1)

    edges = []
    for a, b in clauses:
        edges.append((node(a) ^ 1, node(b)))   # not a  =>  b
        edges.append((node(b) ^ 1, node(a)))   # not b  =>  a
    _, comp = strong_components(2 * len(names), edges)
    result = {}
    for name in names:
        x, not_x = comp[2 * idx[name]], comp[2 * idx[name] + 1]
        if x == not_x:
            return None                    # x and not x imply each other
        result[name] = x > not_x
    return result


def satisfied(assign, clauses):
    return all(assign[a[0]] == a[1] or assign[b[0]] == b[1] for a, b in clauses)


names = ["heater", "fan", "pump", "valve"]
rules = [
    (("heater", True), ("fan", True)),     # heater or fan
    (("heater", False), ("pump", False)),  # not heater or not pump
    (("pump", True), ("valve", True)),     # pump or valve
    (("fan", False), ("valve", False)),    # not fan or not valve
    (("valve", True), ("heater", True)),   # valve or heater
]
answer = two_sat(names, rules)
print(answer, satisfied(answer, rules))
total = sum(satisfied(dict(zip(names, bits)), rules) for bits in product([False, True], repeat=4))
print("solutions by brute force:", total)

rules.append((("heater", False), ("heater", False)))   # heater must be off
rules.append((("fan", False), ("fan", False)))         # fan must be off
print(two_sat(names, rules))
```

`node(lit) ^ 1` — вершина противоположного литерала: исключающее «или» с 1 меняет младший бит, то есть превращает `2i` в `2i + 1` и обратно. Требование «`x` обязательно выключен» записывается как «не `x` или не `x`». После двух таких требований нагрев и вентилятор оба выключены, а первое правило «нагрев или вентилятор» нарушается — `two_sat` вернул `None`.

С тремя литералами в требовании («`a` или `b` или `c`», 3-SAT) задача NP-трудная, и быстрого алгоритма для неё не известно — 2-SAT особенный.

```quiz
? Что такое сильно связная компонента?
+ наибольшая группа вершин ориентированного графа, где из любой вершины есть путь в любую другую
- вершины, соединённые хотя бы одним ребром
- вершины без входящих рёбер

? Что делает второй проход алгоритма Косарайю?
+ обходит обращённый граф в порядке, обратном порядку окончания из первого прохода; каждый обход — одна компонента
- обходит тот же граф ещё раз в том же порядке
- сортирует вершины по числу соседей

? Какие рёбра даёт требование «a или b» в графе следствий?
+ не a → b и не b → a
- a → b и b → a
- a → не b и b → не a

? Когда у задачи 2-SAT нет решения?
+ когда какой-то флажок x и его отрицание не x оказались в одной сильно связной компоненте
- когда требований больше, чем флажков
- когда граф следствий содержит цикл
```

## Практика

````task
id: alg-ex-9-one-way
title: Улицы с односторонним движением
---
Первая строка — число перекрёстков `n` и число улиц `m`. Затем `m` строк «`u v`»: по улице можно проехать от перекрёстка `u` к перекрёстку `v` (перекрёстки с 1). Напечатайте через пробел два числа: сколько получилось сильно связных компонент — «районов», внутри которых можно доехать откуда угодно куда угодно, — и сколько перекрёстков в самом большом районе. Обходы — без рекурсии.
---starter
import sys


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys


def strong_components(n, edges):
    graph = [[] for _ in range(n)]
    back = [[] for _ in range(n)]
    for u, v in edges:
        graph[u].append(v)
        back[v].append(u)
    order, seen = [], [False] * n
    for start in range(n):
        if seen[start]:
            continue
        seen[start] = True
        stack = [(start, 0)]
        while stack:
            v, i = stack[-1]
            if i < len(graph[v]):
                stack[-1] = (v, i + 1)
                w = graph[v][i]
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, 0))
            else:
                stack.pop()
                order.append(v)
    comp, count = [-1] * n, 0
    for start in reversed(order):
        if comp[start] != -1:
            continue
        comp[start] = count
        stack = [start]
        while stack:
            v = stack.pop()
            for w in back[v]:
                if comp[w] == -1:
                    comp[w] = count
                    stack.append(w)
        count += 1
    return count, comp


def main():
    data = list(map(int, sys.stdin.read().split()))
    n, m = data[0], data[1]
    edges = [(data[2 + 2 * k] - 1, data[3 + 2 * k] - 1) for k in range(m)]
    count, comp = strong_components(n, edges)
    sizes = [0] * count
    for c in comp:
        sizes[c] += 1
    print(count, max(sizes))


main()
---tests
stdin: 6 7\n1 2\n2 3\n3 1\n3 4\n4 5\n5 4\n6 5
stdout:
3 3
===
stdin: 3 0
stdout:
3 1
===
stdin: 4 4\n1 2\n2 3\n3 4\n4 1
stdout:
1 4
===
stdin: 5 4\n1 2\n2 3\n3 4\n4 5
stdout:
5 1
---hint
Номера перекрёстков с 1 переведите в индексы с 0. После `strong_components` посчитайте, сколько вершин в каждой компоненте: `sizes[comp[v]] += 1`.
````

````task
id: alg-ex-9-two-sat
title: Совместимые настройки
---
Флажки нумеруются от 1 до `n`; литерал `k` означает «флажок `k` включён», `-k` — «выключен». Напишите `two_sat(n, clauses)`: `clauses` — список пар литералов, каждая пара — требование «первый или второй». Верните список `n` значений `True`/`False` (элемент `k − 1` — флажок `k`), при котором все требования выполнены, или `None`, если такого нет. Решите через граф следствий и сильно связные компоненты, не перебором.
---starter
def two_sat(n, clauses):
    pass


def check(n, clauses):
    result = two_sat(n, clauses)
    if result is None:
        return "impossible"
    ok = all((result[abs(a) - 1] == (a > 0)) or (result[abs(b) - 1] == (b > 0)) for a, b in clauses)
    return "valid" if ok else "WRONG"


print(check(2, [(1, 2), (-1, 2), (1, -2)]))
print(check(2, [(1, 2), (-1, 2), (1, -2), (-1, -2)]))
print(check(1, [(1, 1)]))
print(check(1, [(1, 1), (-1, -1)]))
print(check(3, [(1, -2), (2, -3), (3, -1), (-1, -2)]))
print(check(4, [(1, 2), (-1, 3), (-3, 4), (-4, -2), (-2, -1)]))
n = 40
chain = [(-k, k + 1) for k in range(1, n)] + [(1, 1)]
print(check(n, chain))
print(check(n, chain + [(-n, -n)]))
---solution
def strong_components(n, edges):
    graph = [[] for _ in range(n)]
    back = [[] for _ in range(n)]
    for u, v in edges:
        graph[u].append(v)
        back[v].append(u)
    order, seen = [], [False] * n
    for start in range(n):
        if seen[start]:
            continue
        seen[start] = True
        stack = [(start, 0)]
        while stack:
            v, i = stack[-1]
            if i < len(graph[v]):
                stack[-1] = (v, i + 1)
                w = graph[v][i]
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, 0))
            else:
                stack.pop()
                order.append(v)
    comp, count = [-1] * n, 0
    for start in reversed(order):
        if comp[start] != -1:
            continue
        comp[start] = count
        stack = [start]
        while stack:
            v = stack.pop()
            for w in back[v]:
                if comp[w] == -1:
                    comp[w] = count
                    stack.append(w)
        count += 1
    return count, comp


def two_sat(n, clauses):
    def node(lit):
        return 2 * (abs(lit) - 1) + (0 if lit > 0 else 1)

    edges = []
    for a, b in clauses:
        edges.append((node(a) ^ 1, node(b)))
        edges.append((node(b) ^ 1, node(a)))
    _, comp = strong_components(2 * n, edges)
    result = []
    for k in range(n):
        if comp[2 * k] == comp[2 * k + 1]:
            return None
        result.append(comp[2 * k] > comp[2 * k + 1])
    return result


def check(n, clauses):
    result = two_sat(n, clauses)
    if result is None:
        return "impossible"
    ok = all((result[abs(a) - 1] == (a > 0)) or (result[abs(b) - 1] == (b > 0)) for a, b in clauses)
    return "valid" if ok else "WRONG"


print(check(2, [(1, 2), (-1, 2), (1, -2)]))
print(check(2, [(1, 2), (-1, 2), (1, -2), (-1, -2)]))
print(check(1, [(1, 1)]))
print(check(1, [(1, 1), (-1, -1)]))
print(check(3, [(1, -2), (2, -3), (3, -1), (-1, -2)]))
print(check(4, [(1, 2), (-1, 3), (-3, 4), (-4, -2), (-2, -1)]))
n = 40
chain = [(-k, k + 1) for k in range(1, n)] + [(1, 1)]
print(check(n, chain))
print(check(n, chain + [(-n, -n)]))
---tests
stdout:
valid
impossible
valid
impossible
valid
valid
valid
impossible
---rules
forbid /\bproduct\(/ Use the implication graph, not brute force over all assignments.
---hint
Литерал `k` — вершина `2(k − 1)`, литерал `−k` — вершина `2(k − 1) + 1`; противоположный литерал — `вершина ^ 1`. Требование `(a, b)` даёт рёбра `не a → b` и `не b → a`. Флажок `k` включён, если `comp[2(k − 1)] > comp[2(k − 1) + 1]`.
````
