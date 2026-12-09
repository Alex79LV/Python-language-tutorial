---
id: alg-flow
title: Паросочетания и потоки
summary: Двудольный граф и паросочетание — кто какую работу берёт; увеличивающий путь и алгоритм Куна; сеть с пропускными способностями, остаточная сеть и максимальный поток Эдмондса — Карпа (поиск в ширину); минимальный разрез равен максимальному потоку и показывает узкое место; паросочетание как поток.
---

## Кто какую работу берёт

У цеха четыре оператора и четыре станка; каждый оператор допущен только к некоторым станкам. Сколько станков можно запустить одновременно, если один оператор работает на одном станке?

Это задача о **паросочетании** в **двудольном графе**: вершины делятся на две доли (операторы и станки), рёбра идут только между долями, а паросочетание — набор рёбер без общих концов. Нужно паросочетание наибольшего размера.

Жадность (урок A 5.4) тут подводит: если первый оператор займёт станок, который был единственным для второго, второй останется без работы. Выход — **увеличивающий путь**: цепочка «свободный оператор → станок → его нынешний оператор → другой станок → …», которая кончается свободным станком. Если пересадить всех вдоль цепочки, занятых станков станет на один больше.

## Алгоритм Куна

Алгоритм Куна по очереди берёт каждого оператора и поиском в глубину (урок A 6.3) ищет для него увеличивающий путь: пробует допустимые станки, и если станок занят — пытается пересадить его оператора на другой станок, рекурсивно:

```python
allowed = {
    "Anna": ["lathe", "mill"],
    "Boris": ["lathe"],
    "Vera": ["mill", "press", "drill"],
    "Gleb": ["press"],
}


def max_matching(allowed):
    owner = {}                                      # machine -> operator

    def try_assign(person, visited):
        for machine in allowed[person]:
            if machine in visited:
                continue
            visited.add(machine)
            # the machine is free, or its operator can move to another machine
            if machine not in owner or try_assign(owner[machine], visited):
                owner[machine] = person
                return True
        return False

    for person in allowed:
        try_assign(person, set())
    return owner


owner = max_matching(allowed)
print(len(owner), "machines running")
for machine in sorted(owner):
    print(f"{machine:6} <- {owner[machine]}")
```

Анна сначала заняла токарный станок (`lathe`), но Борису он нужен больше всех — других у него нет. Когда очередь дошла до Бориса, поиск пересадил Анну на фрезерный (`mill`). Множество `visited` не даёт ходить по кругу внутри одного поиска. Каждый поиск — `O(E)`, всего `O(V · E)`.

## Сеть и поток

Обобщение паросочетания — **поток в сети**. Сеть — ориентированный граф, у каждого ребра **пропускная способность** (сколько литров в секунду пропускает труба). Из истока `s` в сток `t` надо пропустить как можно больше, соблюдая два правила: по ребру идёт не больше его пропускной способности, и в каждую промежуточную вершину втекает столько же, сколько вытекает.

Идея Форда — Фалкерсона: пока есть путь из `s` в `t`, по которому ещё можно что-то пустить, пускаем по нему столько, сколько пропускает самое узкое ребро пути. Тонкость в том, что иногда выгодно **отменить** уже пущенный поток. Поэтому путь ищут в **остаточной сети**: у ребра `u → v` остаток — `c − f`, а пущенный поток `f` даёт обратное ребро `v → u` с остатком `f` — по нему поток можно «развернуть».

**Алгоритм Эдмондса — Карпа** ищет путь поиском в ширину (урок A 6.2) — кратчайший по числу рёбер. С ним число шагов не больше `O(V · E)`, а всё время — `O(V · E²)`, какими бы ни были числа на рёбрах:

```python
from collections import deque, defaultdict

pipes = [                                  # (from, to, litres per second)
    ("pump", "A", 10), ("pump", "B", 8),
    ("A", "B", 5), ("A", "C", 7), ("B", "D", 10),
    ("C", "D", 3), ("C", "tank", 6), ("D", "tank", 9),
]


def max_flow(edges, s, t, verbose=False):
    cap = defaultdict(lambda: defaultdict(int))     # residual capacity cap[u][v]
    for u, v, c in edges:
        cap[u][v] += c                     # parallel pipes add up
        cap[v][u] += 0                     # make sure the reverse edge exists
    total = 0
    while True:
        parent = {s: None}                 # BFS in the residual network
        queue = deque([s])
        while queue and t not in parent:
            u = queue.popleft()
            for v, c in cap[u].items():
                if c > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if t not in parent:
            return total, cap              # no augmenting path left
        path = [t]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]])
        path.reverse()
        push = min(cap[u][v] for u, v in zip(path, path[1:]))
        for u, v in zip(path, path[1:]):
            cap[u][v] -= push              # use the pipe
            cap[v][u] += push              # allow undoing it later
        total += push
        if verbose:
            print(f"+{push:2}  {' -> '.join(path)}")


flow, residual = max_flow(pipes, "pump", "tank", verbose=True)
print("max flow:", flow)
```

Каждая строка — один увеличивающий путь и сколько по нему пущено. Порядок путей зависит от порядка рёбер в словаре, а **величина** максимального потока — нет.

## Минимальный разрез

Где узкое место сети? **Разрез** — деление вершин на две части: с истоком и со стоком. Его величина — сумма пропускных способностей рёбер, идущих из первой части во вторую. Любой поток проходит через любой разрез, поэтому поток не больше самого маленького разреза. **Теорема о максимальном потоке и минимальном разрезе**: они равны.

Разрез находится сам после работы алгоритма: вершины, достижимые из истока в остаточной сети, — первая часть, остальные — вторая. Рёбра между частями заполнены до предела — это и есть узкое место:

```python
from collections import deque, defaultdict

pipes = [
    ("pump", "A", 10), ("pump", "B", 8),
    ("A", "B", 5), ("A", "C", 7), ("B", "D", 10),
    ("C", "D", 3), ("C", "tank", 6), ("D", "tank", 9),
]


def max_flow(edges, s, t):
    cap = defaultdict(lambda: defaultdict(int))
    for u, v, c in edges:
        cap[u][v] += c
        cap[v][u] += 0
    total = 0
    while True:
        parent = {s: None}
        queue = deque([s])
        while queue and t not in parent:
            u = queue.popleft()
            for v, c in cap[u].items():
                if c > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if t not in parent:
            return total, cap
        path = [t]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]])
        path.reverse()
        push = min(cap[u][v] for u, v in zip(path, path[1:]))
        for u, v in zip(path, path[1:]):
            cap[u][v] -= push
            cap[v][u] += push
        total += push


flow, cap = max_flow(pipes, "pump", "tank")
side = {"pump"}                            # reachable from the source in the residual network
queue = deque(["pump"])
while queue:
    u = queue.popleft()
    for v, c in cap[u].items():
        if c > 0 and v not in side:
            side.add(v)
            queue.append(v)

cut = [(u, v, c) for u, v, c in pipes if u in side and v not in side]
print("source side:", sorted(side))
print("bottleneck:", cut)
print("cut capacity:", sum(c for _, _, c in cut), "= max flow:", flow)
```

Узкое место показывает, какие трубы менять: расширение любой другой трубы поток не увеличит.

## Паросочетание как поток

Задача об операторах — частный случай потока. Добавим исток, соединим его с каждым оператором ребром ёмкости 1, каждого оператора — с допустимыми станками (ёмкость 1), каждый станок — со стоком (ёмкость 1). Максимальный поток равен наибольшему паросочетанию, а рёбра «оператор → станок» с потоком 1 и есть назначения:

```python
from collections import deque, defaultdict

allowed = {
    "Anna": ["lathe", "mill"],
    "Boris": ["lathe"],
    "Vera": ["mill", "press", "drill"],
    "Gleb": ["press"],
}


def max_flow(edges, s, t):
    cap = defaultdict(lambda: defaultdict(int))
    for u, v, c in edges:
        cap[u][v] += c
        cap[v][u] += 0
    total = 0
    while True:
        parent = {s: None}
        queue = deque([s])
        while queue and t not in parent:
            u = queue.popleft()
            for v, c in cap[u].items():
                if c > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if t not in parent:
            return total, cap
        path = [t]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]])
        path.reverse()
        push = min(cap[u][v] for u, v in zip(path, path[1:]))
        for u, v in zip(path, path[1:]):
            cap[u][v] -= push
            cap[v][u] += push
        total += push


machines = sorted({m for ms in allowed.values() for m in ms})
edges = [("S", p, 1) for p in allowed]
edges += [(p, m, 1) for p, ms in allowed.items() for m in ms]
edges += [(m, "T", 1) for m in machines]
flow, cap = max_flow(edges, "S", "T")
print("pairs:", flow)
print(sorted((m, p) for p, ms in allowed.items() for m in ms if cap[p][m] == 0))
```

Ребро `p → m` ёмкости 1 с остатком 0 — значит, по нему пущен поток. Так же сводятся к потоку задачи «у оператора до двух станков» (ёмкость `S → p` равна 2), «станок принимает до трёх деталей» и многие другие: меняются только ёмкости.

```quiz
? Что такое увеличивающий путь в паросочетании?
+ цепочка от свободной вершины к свободной, по которой пересадка всех увеличивает паросочетание на одно ребро
- самый длинный путь в графе
- путь, который проходит через все вершины

? Зачем в остаточной сети обратные рёбра?
+ чтобы позже можно было отменить или развернуть уже пущенный поток
- чтобы граф стал неориентированным
- чтобы поиск в ширину работал быстрее

? Чем алгоритм Эдмондса — Карпа отличается от общего Форда — Фалкерсона?
+ увеличивающий путь ищется поиском в ширину — кратчайший по числу рёбер, и время не зависит от чисел на рёбрах
- он ищет самый широкий путь
- он не использует остаточную сеть

? Как найти минимальный разрез после максимального потока?
+ взять вершины, достижимые из истока по рёбрам с положительным остатком; рёбра из них в остальные — разрез
- взять рёбра с самой маленькой пропускной способностью
- взять все рёбра, по которым пущен поток
```

## Практика

````task
id: alg-ex-8-assign
title: Сколько станков запустить
---
Напишите `max_pairs(allowed)`: `allowed` — словарь «оператор → список станков, к которым он допущен». Каждый оператор работает не больше чем на одном станке, на станке — не больше одного оператора. Верните наибольшее число станков, которые можно запустить одновременно. Используйте алгоритм Куна (или поток).
---starter
def max_pairs(allowed):
    pass


print(max_pairs({"Anna": ["lathe", "mill"], "Boris": ["lathe"], "Vera": ["mill", "press"]}))
print(max_pairs({"Anna": ["lathe"], "Boris": ["lathe"], "Vera": ["lathe"]}))
print(max_pairs({}))
print(max_pairs({"Anna": [], "Boris": ["mill"]}))
print(max_pairs({"a": ["1", "2"], "b": ["1"], "c": ["2", "3"], "d": ["3", "4"], "e": ["4"]}))
---solution
def max_pairs(allowed):
    owner = {}

    def try_assign(person, visited):
        for machine in allowed[person]:
            if machine in visited:
                continue
            visited.add(machine)
            if machine not in owner or try_assign(owner[machine], visited):
                owner[machine] = person
                return True
        return False

    for person in allowed:
        try_assign(person, set())
    return len(owner)


print(max_pairs({"Anna": ["lathe", "mill"], "Boris": ["lathe"], "Vera": ["mill", "press"]}))
print(max_pairs({"Anna": ["lathe"], "Boris": ["lathe"], "Vera": ["lathe"]}))
print(max_pairs({}))
print(max_pairs({"Anna": [], "Boris": ["mill"]}))
print(max_pairs({"a": ["1", "2"], "b": ["1"], "c": ["2", "3"], "d": ["3", "4"], "e": ["4"]}))
---tests
stdout:
3
1
0
1
4
---hint
Словарь `owner` — «станок → оператор». Для каждого оператора ищите путь функцией `try_assign(person, visited)`: станок подходит, если он свободен или его нынешнего оператора удаётся пересадить (`try_assign(owner[machine], visited)`). Новое множество `visited` — на каждого оператора.
````

````task
id: alg-ex-8-pipes
title: Пропускная способность трубопровода
---
Первая строка — число узлов `n` и число труб `m`. Затем `m` строк «`u v c`»: труба из узла `u` в узел `v` пропускает `c` литров в секунду (только в эту сторону; между одной парой узлов труб может быть несколько). Узлы нумеруются с 1; насос — узел 1, бак — узел `n`. Напечатайте, сколько литров в секунду можно подать из насоса в бак. Используйте алгоритм Эдмондса — Карпа.
---starter
import sys
from collections import deque, defaultdict


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys
from collections import deque, defaultdict


def max_flow(edges, s, t):
    cap = defaultdict(lambda: defaultdict(int))
    for u, v, c in edges:
        cap[u][v] += c
        cap[v][u] += 0
    total = 0
    while True:
        parent = {s: None}
        queue = deque([s])
        while queue and t not in parent:
            u = queue.popleft()
            for v, c in cap[u].items():
                if c > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if t not in parent:
            return total
        path = [t]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]])
        path.reverse()
        push = min(cap[u][v] for u, v in zip(path, path[1:]))
        for u, v in zip(path, path[1:]):
            cap[u][v] -= push
            cap[v][u] += push
        total += push


def main():
    data = list(map(int, sys.stdin.read().split()))
    n, m = data[0], data[1]
    edges = [(data[2 + 3 * k], data[3 + 3 * k], data[4 + 3 * k]) for k in range(m)]
    print(max_flow(edges, 1, n))


main()
---tests
stdin: 4 5\n1 2 3\n1 3 2\n2 3 5\n2 4 2\n3 4 3
stdout:
5
===
stdin: 3 1\n1 2 7
stdout:
0
===
stdin: 2 3\n1 2 4\n1 2 6\n2 1 100
stdout:
10
===
stdin: 4 4\n1 2 10\n2 3 1\n3 4 10\n1 3 10
stdout:
10
---hint
Храните остаток `cap[u][v]` и для каждой трубы заведите обратное ребро `cap[v][u]` с нулём. Пока поиск в ширину по рёбрам с `cap > 0` доходит от 1 до `n`, пускайте по найденному пути минимум остатков и уменьшайте `cap[u][v]`, увеличивая `cap[v][u]`.
````
