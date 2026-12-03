---
id: alg-graphs
title: Графы и их представление
summary: Вершины и рёбра; неориентированные, ориентированные, взвешенные графы; список рёбер, список смежности (словарь множеств) и матрица смежности — память и скорость операций; степень вершины; построение графа из списка рёбер; граф дорог, зависимостей и клеточного поля.
---

## Вершины и рёбра

**Граф** — набор **вершин** и **рёбер**, соединяющих пары вершин. Графом описывается почти всё, где есть связи: города и дороги, люди и знакомства, страницы и ссылки, задачи и зависимости между ними, клетки поля и проходы. Дерево (часть 4) — частный случай графа: связный и без циклов.

- **Неориентированный** граф: ребро `A — B` можно пройти в обе стороны (дорога с двусторонним движением, дружба).
- **Ориентированный**: ребро `A → B` идёт в одну сторону (ссылка на страницу, «задача A нужна для B»).
- **Взвешенный**: у ребра есть число — длина, цена, время.

```text
   A ─── 4 ─── B          неориентированный взвешенный граф:
   │ \         │          вершины A, B, C, D,
   2   7       1          рёбра с весами
   │     \     │
   C ─── 3 ─── D
```

## Три представления

**Список рёбер** — просто перечень пар. Его удобно читать из файла, но чтобы узнать соседей вершины, придётся просмотреть все рёбра.

**Список смежности** — для каждой вершины набор её соседей. В Python — словарь «вершина → множество соседей» (урок 5.4, 5.5); для взвешенного графа — «вершина → словарь сосед: вес». Это основное представление: память `O(V + E)`, соседи — сразу.

**Матрица смежности** — таблица `V × V`, где на пересечении строки `u` и столбца `v` стоит 1 (или вес), если ребро есть. Проверка «есть ли ребро» — `O(1)`, но память `O(V²)`: для миллиона вершин это триллион клеток.

```python
from collections import defaultdict

edges = [("A", "B"), ("A", "C"), ("B", "C"), ("C", "D"), ("E", "F")]

graph = defaultdict(set)
for u, v in edges:
    graph[u].add(v)
    graph[v].add(u)                      # undirected: add both directions
graph["G"]                               # an isolated vertex: touching it creates an empty set

for vertex in sorted(graph):
    print(vertex, sorted(graph[vertex]))

names = sorted(graph)
index = {name: i for i, name in enumerate(names)}
matrix = [[0] * len(names) for _ in names]
for u, v in edges:
    matrix[index[u]][index[v]] = matrix[index[v]][index[u]] = 1
print("  " + " ".join(names))
for name, row in zip(names, matrix):
    print(name, " ".join(map(str, row)))
```

`defaultdict(set)` (урок 8.3) создаёт пустое множество для новой вершины; соседей печатаем `sorted`, потому что порядок множества строк меняется от запуска к запуску. Матрица неориентированного графа симметрична, а в разреженном графе почти вся из нулей.

| Операция | список рёбер | список смежности | матрица |
|---|---|---|---|
| память | `O(E)` | `O(V + E)` | `O(V²)` |
| соседи вершины `v` | `O(E)` | `O(степень v)` | `O(V)` |
| есть ли ребро `u — v` | `O(E)` | `O(1)` (множество) | `O(1)` |

## Степень

**Степень** вершины — число её рёбер. В ориентированном графе различают **полустепень исхода** (сколько рёбер выходит) и **захода** (сколько входит). Сумма степеней всех вершин неориентированного графа — удвоенное число рёбер: каждое ребро считается у двух концов.

```python
from collections import defaultdict

follows = [("ann", "ben"), ("ann", "cid"), ("ben", "cid"), ("cid", "ann"), ("dan", "cid")]
out_edges = defaultdict(set)
in_degree = defaultdict(int)
for who, whom in follows:
    out_edges[who].add(whom)
    in_degree[whom] += 1
people = sorted({p for edge in follows for p in edge})
for p in people:
    print(f"{p}: follows {len(out_edges[p])}, followers {in_degree[p]}")
print("most followed:", max(people, key=lambda p: in_degree[p]))
```

## Взвешенный граф

Для дорог с длинами — словарь словарей: `roads["Riga"]["Tartu"]` — длина дороги.

```python
from collections import defaultdict

data = """Riga Tallinn 310
Riga Vilnius 290
Riga Tartu 245
Tartu Tallinn 185
Vilnius Kaunas 105
Kaunas Riga 265"""

roads = defaultdict(dict)
for line in data.splitlines():
    a, b, km = line.split()
    roads[a][b] = roads[b][a] = int(km)

print(sorted(roads["Riga"].items()))
print("Riga-Tartu:", roads["Riga"].get("Tartu"), "| Tallinn-Kaunas:", roads["Tallinn"].get("Kaunas"))
print("edges:", sum(len(n) for n in roads.values()) // 2)
```

## Неявный граф: поле

Иногда граф не хранят вовсе: соседи вычисляются на ходу. Клетки лабиринта — вершины, соседние свободные клетки — рёбра:

```python
maze = ["S.#.",
        "..#.",
        ".#..",
        "...E"]


def neighbours(r, c):
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(maze) and 0 <= nc < len(maze[0]) and maze[nr][nc] != "#":
            yield nr, nc


print(list(neighbours(0, 0)))
print(list(neighbours(2, 2)))
```

Функция-генератор (урок 11.2) заменяет список смежности. Обходить такие поля будем в следующих уроках.

```quiz
? Сколько памяти занимает матрица смежности графа с V вершинами?
+ O(V²)
- O(V + E)
- O(E)

? Какое представление обычно выбирают для разреженного графа?
+ список смежности
- матрицу смежности
- список рёбер

? Чему равна сумма степеней вершин неориентированного графа с 7 рёбрами?
= 14

? Чем ориентированный граф отличается от неориентированного?
+ рёбра имеют направление: A → B не значит B → A
- в нём есть веса
- в нём нет циклов
```

## Практика

````task
id: alg-ex-6-adjacency
title: Граф из строк
---
Рёбра ориентированного графа записаны строками `A -> B, C` (у вершины может не быть исходящих рёбер, тогда строка `D ->`). Постройте список смежности и напечатайте: для каждой вершины по алфавиту — `вершина: out K, in M`; затем вершины-«источники» (без входящих) и «стоки» (без исходящих); затем число рёбер.
---starter
from collections import defaultdict

text = """A -> B, C
B -> C, D
C -> D
D ->
E -> A"""
---solution
from collections import defaultdict

text = """A -> B, C
B -> C, D
C -> D
D ->
E -> A"""

out_edges = defaultdict(set)
in_degree = defaultdict(int)
vertices = set()
for line in text.splitlines():
    src, _, targets = line.partition("->")
    src = src.strip()
    vertices.add(src)
    for t in targets.split(","):
        t = t.strip()
        if t:
            out_edges[src].add(t)
            in_degree[t] += 1
            vertices.add(t)
for v in sorted(vertices):
    print(f"{v}: out {len(out_edges[v])}, in {in_degree[v]}")
print("sources:", sorted(v for v in vertices if in_degree[v] == 0))
print("sinks:", sorted(v for v in vertices if not out_edges[v]))
print("edges:", sum(len(s) for s in out_edges.values()))
---tests
stdout:
A: out 2, in 1
B: out 2, in 1
C: out 1, in 2
D: out 0, in 2
E: out 1, in 0
sources: ['E']
sinks: ['D']
edges: 6
---hint
`partition("->")` (урок 4.5) делит строку на вершину и список целей. Пустая строка после `D ->` даёт один пустой кусок — его пропустите.
````

````task
id: alg-ex-6-complement
title: Матрица и обратно
---
Дан неориентированный граф списком рёбер на вершинах `0..n−1`. Постройте матрицу смежности, напечатайте её строками из `0`/`1`, затем — **дополнение** графа (ребро есть там, где его не было, петли `i — i` не добавляются) в виде отсортированного списка рёбер `(u, v)` с `u < v`, и для исходного графа — проверку «полный ли он» (все пары соединены).
---starter
def show(n, edges):
    pass


show(4, [(0, 1), (1, 2), (2, 3), (3, 0)])
show(3, [(0, 1), (0, 2), (1, 2)])
---solution
def show(n, edges):
    m = [[0] * n for _ in range(n)]
    for u, v in edges:
        m[u][v] = m[v][u] = 1
    for row in m:
        print("".join(map(str, row)))
    comp = [(u, v) for u in range(n) for v in range(u + 1, n) if not m[u][v]]
    print("complement:", comp)
    print("complete:", not comp)


show(4, [(0, 1), (1, 2), (2, 3), (3, 0)])
show(3, [(0, 1), (0, 2), (1, 2)])
---tests
stdout:
0101
1010
0101
1010
complement: [(0, 2), (1, 3)]
complete: False
011
101
110
complement: []
complete: True
---hint
В неориентированном графе ставьте единицу в обе клетки `m[u][v]` и `m[v][u]`. Рёбра дополнения — пары `u < v` с нулём в матрице.
````
