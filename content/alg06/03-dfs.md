---
id: alg-dfs
title: Обход в глубину и топологическая сортировка
summary: DFS — идти вглубь, пока можно, потом возвращаться; рекурсивный и со стеком; время входа и выхода; поиск цикла в ориентированном графе тремя цветами; топологическая сортировка — по времени выхода и алгоритмом Кана; graphlib.TopologicalSorter; порядок сборки и расписание задач.
---

## Вглубь

**Обход в глубину** (*depth-first search*, DFS) идёт из вершины к первому непосещённому соседу, от него — дальше, пока не упрётся в тупик, и только тогда возвращается и пробует другие пути. Это тот же перебор с возвратом (урок A 5.1), только по графу. Проще всего — рекурсией:

```python
graph = {
    "A": ["B", "C"], "B": ["D", "E"], "C": ["F"],
    "D": [], "E": ["F"], "F": [], "G": ["A"],
}


def dfs(graph, start):
    seen = set()
    order = []

    def visit(v):
        seen.add(v)
        order.append(v)
        for w in graph[v]:
            if w not in seen:
                visit(w)

    visit(start)
    return order


print(dfs(graph, "A"))
print(dfs(graph, "G"))
```

Сравните с BFS (урок A 6.2): BFS из `A` дал бы `A B C D E F` — по уровням; DFS ушёл в ветку `B` до конца, прежде чем перейти к `C`.

В глубоком графе рекурсия упрётся в предел глубины (урок 6.6). Тогда вместо рекурсии используют явный **стек** (урок A 3.1) — структура та же, что у BFS, только `pop()` вместо `popleft()`:

```python
graph = {
    "A": ["B", "C"], "B": ["D", "E"], "C": ["F"],
    "D": [], "E": ["F"], "F": [], "G": ["A"],
}


def dfs_stack(graph, start):
    seen = set()
    order = []
    stack = [start]
    while stack:
        v = stack.pop()
        if v in seen:
            continue
        seen.add(v)
        order.append(v)
        for w in reversed(graph[v]):     # reversed: the first neighbour is visited first
            if w not in seen:
                stack.append(w)
    return order


print(dfs_stack(graph, "A"))
chain = {i: [i + 1] for i in range(100_000)}
chain[100_000] = []
print(len(dfs_stack(chain, 0)))
```

Цепочка из 100 000 вершин рекурсивному обходу не по силам, а со стеком — без проблем.

## Цикл в ориентированном графе

DFS умеет находить **циклы**. Раскрасим вершины: белая — не посещена, серая — обход вошёл в неё и ещё не вышел (она на текущем пути), чёрная — обработана полностью. Ребро в **серую** вершину ведёт назад по текущему пути — это цикл:

```python
WHITE, GRAY, BLACK = 0, 1, 2


def find_cycle(graph):
    color = {v: WHITE for v in graph}
    path = []

    def visit(v):
        color[v] = GRAY
        path.append(v)
        for w in graph[v]:
            if color[w] == GRAY:
                return path[path.index(w):] + [w]     # the cycle w -> ... -> v -> w
            if color[w] == WHITE:
                cycle = visit(w)
                if cycle:
                    return cycle
        color[v] = BLACK
        path.pop()
        return None

    for v in graph:
        if color[v] == WHITE:
            cycle = visit(v)
            if cycle:
                return cycle
    return None


tasks = {"design": ["code"], "code": ["test"], "test": ["release"], "release": []}
print(find_cycle(tasks))
tasks["test"].append("design")
print(find_cycle(tasks))
```

Чёрная вершина в цикле участвовать не может — из неё уже всё просмотрено.

## Топологическая сортировка

Задачи с зависимостями: «чтобы собрать программу, нужно сначала скомпилировать модули», «чтобы пройти курс 3, нужен курс 1». **Топологический порядок** — порядок вершин ориентированного графа без циклов, в котором каждое ребро `u → v` идёт слева направо: всё, от чего вершина зависит, стоит раньше неё.

**Алгоритм Кана**: посчитать для каждой вершины, сколько рёбер в неё входит; вершины без входящих рёбер можно делать сразу — в очередь; сделав вершину, «убрать» её рёбра, и соседи, у которых не осталось входящих, тоже попадают в очередь. Если какие-то вершины так и не попали в очередь — в графе цикл.

```python
from collections import deque

# course -> courses that need it
needs = {
    "python basics": ["algorithms", "web"],
    "math": ["algorithms", "ml"],
    "algorithms": ["ml"],
    "web": [],
    "ml": [],
}


def kahn(graph):
    indeg = {v: 0 for v in graph}
    for v in graph:
        for w in graph[v]:
            indeg[w] += 1
    queue = deque(sorted(v for v in graph if indeg[v] == 0))
    order = []
    while queue:
        v = queue.popleft()
        order.append(v)
        for w in sorted(graph[v]):
            indeg[w] -= 1
            if indeg[w] == 0:
                queue.append(w)
    return order if len(order) == len(graph) else None


print(kahn(needs))
needs["ml"].append("math")
print(kahn(needs))
```

Второй вариант — через DFS: вершина **заканчивается** только после всех вершин, которые от неё достижимы; значит, порядок «по убыванию времени выхода» — топологический:

```python
needs = {
    "python basics": ["algorithms", "web"],
    "math": ["algorithms", "ml"],
    "algorithms": ["ml"],
    "web": [],
    "ml": [],
}


def topo_dfs(graph):
    seen = set()
    finished = []

    def visit(v):
        seen.add(v)
        for w in graph[v]:
            if w not in seen:
                visit(w)
        finished.append(v)                 # v is done: everything after it is already here

    for v in sorted(graph):
        if v not in seen:
            visit(v)
    return finished[::-1]


print(topo_dfs(needs))
```

Топологических порядков обычно несколько; оба ответа правильные, хотя разные.

## graphlib

В стандартной библиотеке есть готовый `graphlib.TopologicalSorter` (Python 3.9). Ему передают **зависимости** — «вершина: от чего она зависит»; при цикле он вызывает `CycleError`:

```python
from graphlib import TopologicalSorter, CycleError

build = {
    "app": {"ui", "core"},
    "ui": {"core", "assets"},
    "core": {"utils"},
    "assets": set(),
    "utils": set(),
}
ts = TopologicalSorter(build)
order = list(ts.static_order())
print(order.index("utils") < order.index("core") < order.index("ui") < order.index("app"))

ts = TopologicalSorter(build)
ts.prepare()
step = 1
while ts.is_active():
    ready = sorted(ts.get_ready())
    print(f"step {step}: build {ready} in parallel")
    ts.done(*ready)
    step += 1

try:
    list(TopologicalSorter({"a": {"b"}, "b": {"a"}}).static_order())
except CycleError as e:
    print("cycle:", e.args[1])
```

`get_ready` выдаёт все задачи, которые уже можно делать **параллельно**, — так системы сборки решают, что запускать одновременно. Порядок внутри одного шага не задан, поэтому печатаем его `sorted`, а для `static_order` проверяем только нужные соотношения.

```quiz
? Какая структура данных используется в DFS без рекурсии?
+ стек
- очередь
- куча

? Что означает ребро в «серую» вершину при DFS ориентированного графа?
+ найден цикл
- вершина уже обработана
- граф несвязный

? Что такое топологический порядок?
+ порядок, в котором каждое ребро u → v идёт от более ранней вершины к более поздней
- порядок по возрастанию степеней
- порядок обхода в ширину

? Как алгоритм Кана обнаруживает цикл?
+ в порядок попадает меньше вершин, чем есть в графе
- очередь становится бесконечной
- вершина попадает в очередь дважды
```

## Практика

````task
id: alg-ex-6-courses
title: План обучения
---
Курсы и их требования заданы словарём «курс → список курсов, которые нужно пройти раньше». Напишите `plan(prereq)`: разбейте курсы на семестры — в каждом семестре все курсы, у которых пройдены все требования (как `get_ready`, но своим алгоритмом Кана по уровням), курсы в семестре по алфавиту. Если план невозможен из-за цикла, верните `None`.
---starter
def plan(prereq):
    pass


courses = {
    "algorithms": ["python", "math"],
    "python": [],
    "math": [],
    "ml": ["algorithms", "statistics"],
    "statistics": ["math"],
    "thesis": ["ml"],
}
for i, semester in enumerate(plan(courses), 1):
    print(i, semester)
print(plan({"a": ["b"], "b": ["c"], "c": ["a"]}))
---solution
def plan(prereq):
    indeg = {c: len(set(reqs)) for c, reqs in prereq.items()}
    unlocks = {c: [] for c in prereq}
    for c, reqs in prereq.items():
        for r in set(reqs):
            unlocks[r].append(c)
    level = sorted(c for c in prereq if indeg[c] == 0)
    semesters = []
    done = 0
    while level:
        semesters.append(level)
        done += len(level)
        nxt = []
        for c in level:
            for d in unlocks[c]:
                indeg[d] -= 1
                if indeg[d] == 0:
                    nxt.append(d)
        level = sorted(nxt)
    return semesters if done == len(prereq) else None


courses = {
    "algorithms": ["python", "math"],
    "python": [],
    "math": [],
    "ml": ["algorithms", "statistics"],
    "statistics": ["math"],
    "thesis": ["ml"],
}
for i, semester in enumerate(plan(courses), 1):
    print(i, semester)
print(plan({"a": ["b"], "b": ["c"], "c": ["a"]}))
---tests
stdout:
1 ['math', 'python']
2 ['algorithms', 'statistics']
3 ['ml']
4 ['thesis']
None
---rules
forbid /graphlib/ Write Kahn's algorithm yourself.
---hint
Обрабатывайте курсы целыми уровнями: текущий уровень — все курсы без оставшихся требований; следующий — те, у кого после этого семестра требований не осталось.
````

````task
id: alg-ex-6-bridges
title: Мосты сети
---
**Мост** — ребро неориентированного графа, при удалении которого граф распадается. Найдите все мосты простым способом: для каждого ребра удалите его и проверьте обходом (DFS со стеком), осталась ли связь между его концами. Напечатайте мосты отсортированными парами `(u, v)` с `u < v`.
---starter
def bridges(n, edges):
    pass


print(bridges(5, [(0, 1), (1, 2), (2, 0), (1, 3), (3, 4)]))
print(bridges(4, [(0, 1), (1, 2), (2, 3), (3, 0)]))
print(bridges(2, [(0, 1)]))
---solution
def bridges(n, edges):
    def connected(a, b, skip):
        graph = {v: [] for v in range(n)}
        for i, (u, v) in enumerate(edges):
            if i != skip:
                graph[u].append(v)
                graph[v].append(u)
        seen = {a}
        stack = [a]
        while stack:
            v = stack.pop()
            if v == b:
                return True
            for w in graph[v]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        return False

    result = []
    for i, (u, v) in enumerate(edges):
        if not connected(u, v, i):
            result.append((min(u, v), max(u, v)))
    return sorted(result)


print(bridges(5, [(0, 1), (1, 2), (2, 0), (1, 3), (3, 4)]))
print(bridges(4, [(0, 1), (1, 2), (2, 3), (3, 0)]))
print(bridges(2, [(0, 1)]))
---tests
stdout:
[(1, 3), (3, 4)]
[]
[(0, 1)]
---hint
Это `O(E · (V + E))` — медленно для больших сетей (есть алгоритм Тарьяна за `O(V + E)`), но просто и верно. Ребро — мост, если без него из одного его конца нельзя добраться до другого.
````
