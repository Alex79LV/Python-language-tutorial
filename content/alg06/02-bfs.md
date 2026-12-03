---
id: alg-bfs
title: Обход в ширину
summary: BFS — волна от стартовой вершины уровнями; очередь deque и множество посещённых; кратчайший путь по числу рёбер и его восстановление через словарь родителей; расстояния до всех вершин; лабиринт на клеточном поле; компоненты связности; почему BFS находит кратчайший путь; сложность O(V + E).
---

## Волна

**Обход в ширину** (*breadth-first search*, BFS) расходится от стартовой вершины волной: сначала все соседи старта (расстояние 1), потом их соседи (расстояние 2) и так далее. Порядок задаёт **очередь** (урок A 3.2): вершины обрабатываются в том порядке, в каком их нашли. Множество `seen` не даёт обработать вершину дважды — в графе, в отличие от дерева (урок A 4.1), бывают циклы.

```python
from collections import deque

graph = {
    "A": ["B", "C"],
    "B": ["A", "D", "E"],
    "C": ["A", "F"],
    "D": ["B"],
    "E": ["B", "F"],
    "F": ["C", "E", "G"],
    "G": ["F"],
}


def bfs(graph, start):
    dist = {start: 0}
    order = []
    queue = deque([start])
    while queue:
        v = queue.popleft()
        order.append(v)
        for w in graph[v]:
            if w not in dist:                    # dist also serves as the "seen" set
                dist[w] = dist[v] + 1
                queue.append(w)
    return order, dist


order, dist = bfs(graph, "A")
print(order)
print(dist)
```

Каждая вершина попадает в очередь один раз, каждое ребро просматривается один-два раза — время `O(V + E)`.

## Кратчайший путь

BFS находит **кратчайший по числу рёбер** путь: вершина на расстоянии `k` открывается только после всех вершин на расстоянии `k − 1`, поэтому первая найденная дорога к ней — самая короткая. Чтобы восстановить сам путь, для каждой вершины запоминают, **откуда** в неё пришли, и идут по этим ссылкам назад:

```python
from collections import deque

graph = {
    "A": ["B", "C"], "B": ["A", "D", "E"], "C": ["A", "F"], "D": ["B"],
    "E": ["B", "F"], "F": ["C", "E", "G"], "G": ["F"], "H": [],
}


def shortest_path(graph, start, goal):
    parent = {start: None}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        if v == goal:
            path = []
            while v is not None:
                path.append(v)
                v = parent[v]
            return path[::-1]
        for w in graph[v]:
            if w not in parent:
                parent[w] = v
                queue.append(w)
    return None


print(shortest_path(graph, "A", "G"))
print(shortest_path(graph, "D", "C"))
print(shortest_path(graph, "A", "H"), shortest_path(graph, "B", "B"))
```

Словарь `parent` делает и работу множества посещённых. Поиск останавливается, как только цель снята с очереди, — дальше идти незачем.

## Лабиринт

На клеточном поле (урок A 6.1) BFS находит кратчайший путь по клеткам. Отметим путь на карте:

```python
from collections import deque

maze = ["S...#....",
        ".##.#.##.",
        ".#..#..#.",
        ".#.###.#.",
        ".#.....#E"]


def solve(maze):
    h, w = len(maze), len(maze[0])
    start = next((r, c) for r in range(h) for c in range(w) if maze[r][c] == "S")
    parent = {start: None}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        if maze[r][c] == "E":
            grid = [list(row) for row in maze]
            cell = parent[(r, c)]
            steps = 1
            while parent[cell] is not None:
                grid[cell[0]][cell[1]] = "*"
                cell = parent[cell]
                steps += 1
            return steps, ["".join(row) for row in grid]
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < h and 0 <= nc < w and maze[nr][nc] != "#" and (nr, nc) not in parent:
                parent[(nr, nc)] = (r, c)
                queue.append((nr, nc))
    return None, maze


steps, picture = solve(maze)
print("steps:", steps)
print("\n".join(picture))
```

## Компоненты связности

Запустив BFS из каждой ещё не посещённой вершины, разобьём граф на **компоненты связности** — группы вершин, достижимых друг из друга. Это то же, что делала система непересекающихся множеств (урок A 4.4), только для готового графа:

```python
from collections import deque

friends = {
    "ann": ["ben"], "ben": ["ann", "cid"], "cid": ["ben"],
    "dan": ["eve"], "eve": ["dan"], "fay": [],
}

seen = set()
groups = []
for person in sorted(friends):
    if person in seen:
        continue
    group = []
    queue = deque([person])
    seen.add(person)
    while queue:
        v = queue.popleft()
        group.append(v)
        for w in friends[v]:
            if w not in seen:
                seen.add(w)
                queue.append(w)
    groups.append(sorted(group))
print(len(groups), groups)
```

Вершину отмечают посещённой **в момент добавления в очередь**, а не при извлечении — иначе одна вершина может попасть в очередь несколько раз.

```quiz
? Какая структура задаёт порядок обхода в ширину?
+ очередь
- стек
- куча

? Что находит BFS в невзвешенном графе?
+ кратчайшие по числу рёбер пути от старта
- самые дешёвые пути во взвешенном графе
- самый длинный путь

? Зачем словарь parent?
+ восстановить путь, идя от цели назад к старту
- хранить веса рёбер
- сортировать вершины

? Какова сложность BFS?
+ O(V + E)
- O(V²) всегда
- O(log V)
```

## Практика

````task
id: alg-ex-6-knight
title: Ход коня
---
За сколько ходов шахматный конь доберётся с одной клетки доски 8 × 8 на другую? Клетки записаны как `a1`…`h8`. Напишите `knight_moves(src, dst)`, возвращающую число ходов и сам кратчайший путь (при нескольких — любой, который найдёт BFS с перебором ходов в порядке, данном в заготовке).
---starter
from collections import deque

MOVES = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]


def knight_moves(src, dst):
    pass


for a, b in [("a1", "b3"), ("a1", "h8"), ("e4", "e4"), ("a1", "b2")]:
    print(a, b, knight_moves(a, b))
---solution
from collections import deque

MOVES = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]


def knight_moves(src, dst):
    def cell(name):
        return ord(name[0]) - ord("a"), int(name[1]) - 1

    def name(c):
        return chr(ord("a") + c[0]) + str(c[1] + 1)

    start, goal = cell(src), cell(dst)
    parent = {start: None}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        if v == goal:
            path = []
            while v is not None:
                path.append(name(v))
                v = parent[v]
            return len(path) - 1, path[::-1]
        for dx, dy in MOVES:
            w = (v[0] + dx, v[1] + dy)
            if 0 <= w[0] < 8 and 0 <= w[1] < 8 and w not in parent:
                parent[w] = v
                queue.append(w)


for a, b in [("a1", "b3"), ("a1", "h8"), ("e4", "e4"), ("a1", "b2")]:
    print(a, b, knight_moves(a, b))
---tests
stdout:
a1 b3 (1, ['a1', 'b3'])
a1 h8 (6, ['a1', 'b3', 'c5', 'd7', 'f8', 'g6', 'h8'])
e4 e4 (0, ['e4'])
a1 b2 (4, ['a1', 'b3', 'c5', 'd3', 'b2'])
---hint
Клетки — вершины, ходы коня — рёбра (неявный граф). Переведите `"e4"` в координаты `(4, 3)` и обратно.
````

````task
id: alg-ex-6-word-ladder
title: Лестница слов
---
Превратите одно слово в другое, меняя по одной букве так, чтобы каждое промежуточное слово было в словаре. Напишите `ladder(start, goal, words)`: кратчайшая цепочка слов (список) или `None`. Соседи слова — слова словаря, отличающиеся ровно одной буквой; перебирайте замены букв `a`–`z` по алфавиту в каждой позиции слева направо.
---starter
from collections import deque


def ladder(start, goal, words):
    pass


words = ["hot", "dot", "dog", "lot", "log", "cog", "hit", "cot"]
print(ladder("hit", "cog", words))
print(ladder("hit", "hot", words))
print(ladder("hit", "xyz", words))
---solution
from collections import deque


def ladder(start, goal, words):
    dictionary = set(words)
    parent = {start: None}
    queue = deque([start])
    while queue:
        w = queue.popleft()
        if w == goal:
            path = []
            while w is not None:
                path.append(w)
                w = parent[w]
            return path[::-1]
        for i in range(len(w)):
            for ch in "abcdefghijklmnopqrstuvwxyz":
                nxt = w[:i] + ch + w[i + 1:]
                if nxt in dictionary and nxt not in parent:
                    parent[nxt] = w
                    queue.append(nxt)
    return None


words = ["hot", "dot", "dog", "lot", "log", "cog", "hit", "cot"]
print(ladder("hit", "cog", words))
print(ladder("hit", "hot", words))
print(ladder("hit", "xyz", words))
---tests
stdout:
['hit', 'hot', 'cot', 'cog']
['hit', 'hot']
None
---hint
Не строите граф заранее: соседей слова получайте на ходу, заменяя каждую букву на `a`–`z` и проверяя слово по множеству словаря.
````
