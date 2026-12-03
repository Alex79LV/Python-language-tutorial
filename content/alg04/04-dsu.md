---
id: alg-dsu
title: Система непересекающихся множеств
summary: Задача о связности — объединять группы и спрашивать «в одной ли группе»; лес деревьев с указателем на родителя; find и union; сжатие путей и объединение по размеру — почти O(1); число и размеры компонент; поиск цикла; применение — алгоритм Краскала.
---

## Задача

Есть `n` объектов (компьютеры, люди, клетки поля). Время от времени приходит сообщение «`a` и `b` связаны», и нужно быстро отвечать на вопрос «связаны ли `x` и `y` — напрямую или через цепочку?». Связанные объекты образуют **группы** (компоненты), которые только сливаются и никогда не делятся.

**Система непересекающихся множеств** (*disjoint set union*, DSU, или *union-find*) делает обе операции почти мгновенно:

- `find(x)` — «представитель» группы `x`; два объекта в одной группе тогда и только тогда, когда у них один представитель;
- `union(a, b)` — слить группы `a` и `b`.

## Лес с указателем на родителя

Каждая группа — дерево, но хранится оно наоборот: каждый узел знает только **родителя**. Корень — представитель группы, его родитель — он сам. Всё хранится в одном списке `parent`:

```python
parent = list(range(6))           # every element is its own group


def find(x):
    while parent[x] != x:
        x = parent[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra           # hang one root under the other


union(0, 1)
union(2, 3)
union(1, 3)
print(parent)
print(find(3) == find(0), find(4) == find(0))
```

`union` не перебирает элементы групп — он просто подвешивает один корень под другой.

## Два ускорения

Без улучшений деревья могут вытянуться в длинную цепочку, и `find` станет `O(n)`. Два приёма это исправляют:

- **объединение по размеру**: меньшее дерево подвешивают под большее — так высота растёт медленно (не больше `log₂ n`);
- **сжатие путей**: после `find` все узлы на пройденном пути подвешивают прямо к корню — следующий `find` для них займёт один шаг.

Вместе они дают время операции, которое для любых реальных `n` не больше 4–5 шагов (обратная функция Аккермана — растёт невероятно медленно). Оформим DSU классом:

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n
        self.groups = n

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:          # path compression
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False                       # already in one group
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra                    # union by size: the bigger root stays
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.groups -= 1
        return True


d = DSU(8)
for a, b in [(0, 1), (2, 3), (4, 5), (1, 3), (6, 7), (3, 0)]:
    print(f"union({a}, {b}) -> {d.union(a, b)}")
print("groups:", d.groups)
print("sizes:", sorted({d.find(x): d.size[d.find(x)] for x in range(8)}.values(), reverse=True))
print(d.find(2) == d.find(1), d.find(5) == d.find(6))
```

`union` возвращает `False`, если объекты уже были в одной группе: `(3, 0)` ничего не добавил — `3` уже связан с `0` через `1`.

## Группы и цикл

Счётчик `groups` сразу отвечает «сколько компонент». А `False` от `union` значит, что новое ребро соединяет уже связанные вершины — то есть замыкает **цикл**. Так проверяют, остаётся ли сеть деревом:

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]   # path halving: a simpler variant of compression
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.parent[rb] = ra
        return True


cables = [("A", "B"), ("B", "C"), ("D", "E"), ("C", "A"), ("E", "F")]
names = sorted({x for edge in cables for x in edge})
index = {name: i for i, name in enumerate(names)}
d = DSU(len(names))
for a, b in cables:
    if not d.union(index[a], index[b]):
        print("cycle closed by cable", a, "-", b)
groups = {}
for name in names:
    groups.setdefault(d.find(index[name]), []).append(name)
print(sorted(groups.values()))
```

`find` здесь с **делением пути пополам** — каждый пройденный узел перевешивается на «дедушку». Это проще полного сжатия и почти так же быстро.

## Алгоритм Краскала

Классическое применение DSU — **минимальное остовное дерево**: соединить все города дорогами наименьшей общей длины. Алгоритм Краскала: перебирать дороги от коротких к длинным и брать дорогу, если она соединяет **разные** группы (не замыкает цикл):

```python
class DSU:
    def __init__(self, items):
        self.parent = {x: x for x in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.parent[rb] = ra
        return True


roads = [(7, "Riga", "Tartu"), (4, "Riga", "Jelgava"), (9, "Tartu", "Tallinn"), (3, "Jelgava", "Siauliai"),
         (6, "Riga", "Siauliai"), (12, "Riga", "Tallinn"), (5, "Siauliai", "Kaunas"), (8, "Jelgava", "Kaunas")]
cities = {c for _, a, b in roads for c in (a, b)}
d = DSU(cities)
chosen = [(w, a, b) for w, a, b in sorted(roads) if d.union(a, b)]
for w, a, b in chosen:
    print(f"{a} - {b}: {w}")
print("total:", sum(w for w, _, _ in chosen), "roads:", len(chosen), "of", len(roads))
```

Для `n` городов берётся ровно `n − 1` дорога; сортировка `O(m log m)` здесь дороже всех операций DSU вместе. DSU можно строить и на словаре — тогда элементами служат любые неизменяемые значения. Графы подробно — часть 6 «Алгоритмов».

```quiz
? Что хранит DSU для каждого элемента?
+ ссылку на родителя в дереве своей группы
- список всех элементов группы
- номер группы, который обновляется при каждом слиянии

? Что делает сжатие путей?
+ после find подвешивает узлы пути прямо к корню
- удаляет лишние элементы
- сортирует группы по размеру

? Что значит `union(a, b) == False`?
+ a и b уже были в одной группе — ребро замыкает цикл
- объединение не удалось из-за ошибки
- a и b равны

? Сколько рёбер в минимальном остовном дереве для n вершин связного графа?
= n - 1
```

## Практика

````task
id: alg-ex-4-islands
title: Острова
---
Карта — список строк из `#` (суша) и `.` (вода). Островом считается группа клеток суши, соседних по стороне. С помощью DSU посчитайте число островов и напечатайте размеры островов по убыванию. Клетку `(r, c)` превратите в номер `r * ширина + c`.
---starter
class DSU:
    pass


def islands(grid):
    pass


print(islands(["##..#", "#...#", "..#..", ".....", "##.##"]))
print(islands(["....", "...."]))
print(islands(["###", "#.#", "###"]))
---solution
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]


def islands(grid):
    h, w = len(grid), len(grid[0])
    d = DSU(h * w)
    land = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "#"]
    for r, c in land:
        for dr, dc in ((0, 1), (1, 0)):
            nr, nc = r + dr, c + dc
            if nr < h and nc < w and grid[nr][nc] == "#":
                d.union(r * w + c, nr * w + nc)
    roots = {d.find(r * w + c) for r, c in land}
    sizes = sorted((d.size[x] for x in roots), reverse=True)
    return len(sizes), sizes


print(islands(["##..#", "#...#", "..#..", ".....", "##.##"]))
print(islands(["....", "...."]))
print(islands(["###", "#.#", "###"]))
---tests
stdout:
(5, [3, 2, 2, 2, 1])
(0, [])
(1, [8])
---rules
forbid /deque|while\s+stack/ Use the DSU, not a search.
---hint
Достаточно объединять каждую клетку суши с правым и нижним соседом — левого и верхнего она встретит, когда до неё дойдут они.
````

````task
id: alg-ex-4-accounts
title: Объединить учётные записи
---
Каждая запись — имя и список адресов почты. Две записи принадлежат одному человеку, если у них есть хотя бы один общий адрес (связь транзитивна). Объедините записи: для каждого человека напечатайте имя и отсортированные адреса через запятую; людей — в порядке первого появления. Используйте DSU по номерам записей.
---starter
accounts = [
    ("Ann", ["ann@a.lv", "ann.b@mail.com"]),
    ("Ben", ["ben@b.ee"]),
    ("Ann", ["anna@work.lt", "ann@a.lv"]),
    ("Ann", ["ann.k@x.com"]),
    ("Ann", ["anna@work.lt", "a@z.org"]),
    ("Ben", ["ben@b.ee", "benny@c.com"]),
]
---solution
accounts = [
    ("Ann", ["ann@a.lv", "ann.b@mail.com"]),
    ("Ben", ["ben@b.ee"]),
    ("Ann", ["anna@work.lt", "ann@a.lv"]),
    ("Ann", ["ann.k@x.com"]),
    ("Ann", ["anna@work.lt", "a@z.org"]),
    ("Ben", ["ben@b.ee", "benny@c.com"]),
]

parent = list(range(len(accounts)))


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


owner = {}
for i, (_, emails) in enumerate(accounts):
    for e in emails:
        if e in owner:
            ra, rb = find(owner[e]), find(i)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)    # the earlier record stays the root
        else:
            owner[e] = i

merged = {}
for i, (name, emails) in enumerate(accounts):
    merged.setdefault(find(i), set()).update(emails)
for root in sorted(merged):
    print(accounts[root][0] + ":", ", ".join(sorted(merged[root])))
---tests
stdout:
Ann: a@z.org, ann.b@mail.com, ann@a.lv, anna@work.lt
Ben: ben@b.ee, benny@c.com
Ann: ann.k@x.com
---hint
Запомните для каждого адреса первую запись, где он встретился (`owner`). Встретив адрес снова, объедините текущую запись с той. Корнем оставляйте запись с меньшим номером — тогда порядок людей совпадёт с порядком появления.
````
