---
id: alg-dijkstra
title: Кратчайшие пути — алгоритм Дейкстры
summary: Взвешенные рёбра и почему BFS не подходит; алгоритм Дейкстры — жадно фиксировать ближайшую вершину; куча heapq и ленивое удаление устаревших записей; восстановление маршрута; сложность O((V + E) log V); отрицательные веса и алгоритм Беллмана — Форда; кратчайшие пути на поле с разной стоимостью клеток.
---

## Когда рёбра разные

BFS (урок A 6.2) считает рёбра, но не их длину. Если у рёбер есть **веса** (километры, минуты, деньги), путь из двух коротких рёбер может быть лучше пути из одного длинного — и BFS ошибётся:

```text
   A ──── 10 ──── C          BFS: A → C (1 ребро, 10 км)
    \            /           на самом деле короче:
     2          3            A → B → C (2 ребра, 5 км)
      \        /
         B
```

## Алгоритм Дейкстры

Идея — жадная (урок A 5.4): среди ещё не зафиксированных вершин всегда есть **ближайшая** к старту, и её расстояние уже окончательное — любой другой путь к ней шёл бы через вершины, которые дальше. Фиксируем её и пробуем улучшить расстояния её соседей («релаксация ребра»). Ближайшую вершину каждый раз достаёт **куча** (урок A 3.5):

```python
import heapq

roads = {
    "A": {"B": 2, "C": 10},
    "B": {"A": 2, "C": 3, "D": 7},
    "C": {"A": 10, "B": 3, "D": 1, "E": 6},
    "D": {"B": 7, "C": 1, "E": 2},
    "E": {"C": 6, "D": 2},
}


def dijkstra(graph, start):
    dist = {start: 0}
    parent = {start: None}
    heap = [(0, start)]
    done = set()
    while heap:
        d, v = heapq.heappop(heap)
        if v in done:
            continue                        # a stale entry: v was already fixed with a smaller distance
        done.add(v)
        for w, weight in graph[v].items():
            nd = d + weight
            if nd < dist.get(w, float("inf")):
                dist[w] = nd
                parent[w] = v
                heapq.heappush(heap, (nd, w))
    return dist, parent


def path_to(parent, goal):
    path = []
    while goal is not None:
        path.append(goal)
        goal = parent[goal]
    return path[::-1]


dist, parent = dijkstra(roads, "A")
for v in sorted(dist):
    print(v, dist[v], " -> ".join(path_to(parent, v)))
```

`heapq` не умеет уменьшать приоритет элемента, лежащего в куче. Поэтому при улучшении расстояния кладут **новую** запись, а старые, «устаревшие», пропускают при извлечении (`if v in done`). Это стандартный приём в Python.

Каждое ребро может положить в кучу одну запись — всего `O(E)` операций с кучей по `O(log V)`: итого `O((V + E) log V)`.

## Маршрут между городами

```python
import heapq
from collections import defaultdict

data = """Riga Tallinn 310
Riga Vilnius 290
Riga Tartu 245
Tartu Tallinn 185
Vilnius Kaunas 105
Kaunas Riga 265
Riga Liepaja 215
Liepaja Klaipeda 105
Klaipeda Kaunas 215"""

roads = defaultdict(dict)
for line in data.splitlines():
    a, b, km = line.split()
    roads[a][b] = roads[b][a] = int(km)


def route(graph, start, goal):
    heap = [(0, start, [start])]
    done = set()
    while heap:
        d, v, path = heapq.heappop(heap)
        if v == goal:
            return d, path
        if v in done:
            continue
        done.add(v)
        for w, km in graph[v].items():
            if w not in done:
                heapq.heappush(heap, (d + km, w, path + [w]))
    return None


print(route(roads, "Tallinn", "Klaipeda"))
print(route(roads, "Liepaja", "Vilnius"))
```

Здесь путь хранится прямо в записи кучи — так короче, но копирование списков дороже; для больших графов лучше словарь `parent`. Поиск останавливается, как только цель снята с кучи: её расстояние уже окончательное.

## Отрицательные веса

Дейкстра верен, только если все веса **неотрицательны**: иначе «зафиксированная» вершина может позже получить путь короче — через отрицательное ребро. Для таких графов есть алгоритм **Беллмана — Форда**: `V − 1` раз пройти по всем рёбрам, улучшая расстояния. Он медленнее — `O(V · E)`, — но умеет и обнаружить **отрицательный цикл** (по которому можно ходить, уменьшая стоимость без конца): если на `V`-м проходе что-то ещё улучшилось, цикл есть.

```python
def bellman_ford(n, edges, start):
    INF = float("inf")
    dist = [INF] * n
    dist[start] = 0
    for _ in range(n - 1):
        for u, v, w in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    has_negative_cycle = any(dist[u] + w < dist[v] for u, v, w in edges)
    return dist, has_negative_cycle


edges = [(0, 1, 4), (0, 2, 5), (1, 2, -3), (2, 3, 2), (3, 1, 1)]
print(bellman_ford(4, edges, 0))
print(bellman_ford(3, [(0, 1, 1), (1, 2, -2), (2, 1, 1)], 0)[1])
```

Отрицательные веса встречаются, например, при обмене валют (логарифмы курсов) — отрицательный цикл там означает возможность заработать на кругу обменов.

## Поле с разной стоимостью

На карте с разными типами местности (дорога, лес, болото) шаг в клетку стоит по-разному — это взвешенный неявный граф, и снова работает Дейкстра:

```python
import heapq

COST = {".": 1, "f": 3, "~": 8}
terrain = ["S..f~~",
           ".ff.~.",
           ".~~.f.",
           "....fE"]


def cheapest(grid):
    h, w = len(grid), len(grid[0])
    start = next((r, c) for r in range(h) for c in range(w) if grid[r][c] == "S")
    goal = next((r, c) for r in range(h) for c in range(w) if grid[r][c] == "E")
    dist = {start: 0}
    heap = [(0, start)]
    while heap:
        d, (r, c) = heapq.heappop(heap)
        if (r, c) == goal:
            return d
        if d > dist[(r, c)]:
            continue                        # stale entry
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < h and 0 <= nc < w:
                nd = d + COST.get(grid[nr][nc], 1)
                if nd < dist.get((nr, nc), float("inf")):
                    dist[(nr, nc)] = nd
                    heapq.heappush(heap, (nd, (nr, nc)))


print(cheapest(terrain))
```

Устаревшие записи здесь отбрасываются сравнением с лучшим известным расстоянием — без отдельного множества. Если к оценке добавить «сколько ещё осталось по прямой», получится алгоритм **A\*** — так ищут пути в играх и навигаторах.

```quiz
? Почему BFS не подходит для взвешенного графа?
+ он минимизирует число рёбер, а не сумму весов
- он не работает с циклами
- он слишком медленный

? Какую вершину фиксирует Дейкстра на каждом шаге?
+ ближайшую к старту среди ещё не зафиксированных
- первую в списке смежности
- с наибольшим числом соседей

? Зачем проверка `if v in done: continue` после heappop?
+ пропустить устаревшие записи, оставшиеся в куче после улучшения расстояния
- чтобы не зациклиться в графе без циклов
- для отрицательных весов

? Когда нужен Беллман — Форд вместо Дейкстры?
+ когда есть рёбра с отрицательным весом
- когда граф неориентированный
- когда вершин больше миллиона
```

## Практика

````task
id: alg-ex-6-network-delay
title: Время распространения сигнала
---
Сигнал отправлен из узла `k` сети; `times` — список `(откуда, куда, время)` ориентированных связей. Через сколько сигнал дойдёт до **всех** узлов `1..n` и какой узел получит его последним (при равенстве — с меньшим номером)? Если какой-то узел недостижим — `(-1, недостижимые узлы)`. Используйте Дейкстру с `heapq`.
---starter
import heapq
from collections import defaultdict


def network_delay(times, n, k):
    pass


print(network_delay([(2, 1, 1), (2, 3, 1), (3, 4, 1)], 4, 2))
print(network_delay([(1, 2, 5), (1, 3, 2), (3, 2, 1), (2, 4, 4), (3, 4, 9)], 4, 1))
print(network_delay([(1, 2, 1)], 3, 1))
---solution
import heapq
from collections import defaultdict


def network_delay(times, n, k):
    graph = defaultdict(list)
    for u, v, w in times:
        graph[u].append((v, w))
    dist = {k: 0}
    heap = [(0, k)]
    while heap:
        d, v = heapq.heappop(heap)
        if d > dist[v]:
            continue
        for w, t in graph[v]:
            if d + t < dist.get(w, float("inf")):
                dist[w] = d + t
                heapq.heappush(heap, (d + t, w))
    missing = [v for v in range(1, n + 1) if v not in dist]
    if missing:
        return -1, missing
    last = max(range(1, n + 1), key=lambda v: (dist[v], -v))
    return dist[last], last


print(network_delay([(2, 1, 1), (2, 3, 1), (3, 4, 1)], 4, 2))
print(network_delay([(1, 2, 5), (1, 3, 2), (3, 2, 1), (2, 4, 4), (3, 4, 9)], 4, 1))
print(network_delay([(1, 2, 1)], 3, 1))
---tests
stdout:
(2, 4)
(7, 4)
(-1, [3])
---rules
require /heapq/ Use a heap for Dijkstra.
---hint
Время доставки до всех — наибольшее из кратчайших расстояний. Ключ `(расстояние, −номер)` для `max` выбирает при равенстве меньший номер.
````

````task
id: alg-ex-6-cheap-flights
title: Перелёты с пересадками
---
Есть рейсы `(откуда, куда, цена)`. Найдите самый дешёвый маршрут из `src` в `dst`, в котором **не больше `k` пересадок**, и напечатайте цену и маршрут (или `None`). Обычный Дейкстра здесь не подходит: дешёвый путь может потратить все пересадки. Храните в куче состояние `(цена, город, число рейсов, маршрут)` и не продолжайте маршруты, где рейсов уже `k + 1`.
---starter
import heapq


def cheapest(flights, src, dst, k):
    pass


flights = [("RIX", "TLL", 50), ("TLL", "HEL", 40), ("RIX", "HEL", 120), ("HEL", "OSL", 60),
           ("RIX", "VNO", 30), ("VNO", "OSL", 150), ("TLL", "OSL", 110)]
print(cheapest(flights, "RIX", "OSL", 2))
print(cheapest(flights, "RIX", "OSL", 1))
print(cheapest(flights, "RIX", "OSL", 0))
print(cheapest(flights, "OSL", "RIX", 3))
---solution
import heapq


def cheapest(flights, src, dst, k):
    graph = {}
    for a, b, price in flights:
        graph.setdefault(a, []).append((b, price))
    heap = [(0, src, 0, [src])]
    best_stops = {}                         # the fewest flights with which a city was taken from the heap
    while heap:
        cost, city, used, route = heapq.heappop(heap)
        if city == dst:
            return cost, route
        if used == k + 1 or best_stops.get(city, k + 2) <= used:
            continue
        best_stops[city] = used
        for nxt, price in graph.get(city, []):
            heapq.heappush(heap, (cost + price, nxt, used + 1, route + [nxt]))
    return None


flights = [("RIX", "TLL", 50), ("TLL", "HEL", 40), ("RIX", "HEL", 120), ("HEL", "OSL", 60),
           ("RIX", "VNO", 30), ("VNO", "OSL", 150), ("TLL", "OSL", 110)]
print(cheapest(flights, "RIX", "OSL", 2))
print(cheapest(flights, "RIX", "OSL", 1))
print(cheapest(flights, "RIX", "OSL", 0))
print(cheapest(flights, "OSL", "RIX", 3))
---tests
stdout:
(150, ['RIX', 'TLL', 'HEL', 'OSL'])
(160, ['RIX', 'TLL', 'OSL'])
None
None
---hint
Город можно снова взять из кучи, если до него добрались за **меньшее** число рейсов, чем раньше: дороже, зато с запасом пересадок. `k` пересадок — это `k + 1` рейс.
````
