---
id: alg-trie
title: Префиксное дерево
summary: Trie — дерево, где путь от корня — префикс слова; узел — словарь детей и флаг конца слова; вставка и поиск за O(длины слова); все слова с префиксом и автодополнение; подсчёт слов через узел; удаление; сравнение со словарём и множеством; самый длинный общий префикс.
---

## Слова по буквам

Множество слов (урок 5.5) мгновенно отвечает «есть ли слово», но не умеет быстро найти все слова, **начинающиеся** с `pre`. Для подсказок при вводе, проверки орфографии, маршрутизации адресов нужна другая структура — **префиксное дерево** (*trie*, от *retrieval*).

В нём каждое ребро помечено буквой, а путь от корня до узла — префикс. Слова с общим началом делят общий путь:

```text
(root)
 ├─ c ─ a ─ r*        car
 │       └─ t*        cat
 │          └─ s*     cats
 └─ d ─ o ─ g*        dog
          └─ t*       dot
```

`*` отмечает узлы, где заканчивается слово: `cat` — слово, а `ca` — только префикс.

## Реализация

Узел — словарь «буква → дочерний узел» и флаг конца слова. Вставка идёт по буквам, создавая недостающие узлы; поиск — по тем же буквам:

```python
class TrieNode:
    def __init__(self):
        self.children = {}
        self.is_word = False


class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word):
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.is_word = True

    def _find(self, prefix):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def contains(self, word):
        node = self._find(word)
        return node is not None and node.is_word

    def has_prefix(self, prefix):
        return self._find(prefix) is not None


t = Trie()
for w in ["car", "cat", "cats", "dog", "dot"]:
    t.insert(w)
print(t.contains("cat"), t.contains("ca"), t.has_prefix("ca"), t.contains("cow"))
```

Каждая операция проходит столько узлов, сколько букв в слове: `O(L)` — не зависит от того, сколько слов в дереве.

## Автодополнение

Все слова с префиксом — это все слова в поддереве узла префикса. Обходим его в глубину (урок A 4.1), собирая буквы пути; буквы перебираем по алфавиту — тогда и слова получаются по алфавиту:

```python
class TrieNode:
    def __init__(self):
        self.children = {}
        self.is_word = False


class Trie:
    def __init__(self, words=()):
        self.root = TrieNode()
        for w in words:
            self.insert(w)

    def insert(self, word):
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.is_word = True

    def complete(self, prefix, limit=10):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return []
        result = []

        def walk(node, path):
            if len(result) >= limit:
                return
            if node.is_word:
                result.append(prefix + path)
            for ch in sorted(node.children):
                walk(node.children[ch], path + ch)

        walk(node, "")
        return result


words = ["print", "private", "prism", "probe", "process", "program", "progress", "project", "python", "pytest"]
t = Trie(words)
print(t.complete("pr"))
print(t.complete("pro", limit=3))
print(t.complete("py"), t.complete("java"))
```

`limit` останавливает обход, как только найдено достаточно подсказок: для подсказок при вводе больше пяти–десяти и не нужно.

## Счётчик в узле

Если в каждом узле хранить, сколько слов проходит через него, на вопрос «сколько слов начинается с префикса» дерево отвечает за `O(L)`, без обхода поддерева:

```python
class Node:
    def __init__(self):
        self.children = {}
        self.count = 0          # how many inserted words pass through this node
        self.ends = 0           # how many inserted words end here


def insert(root, word):
    node = root
    node.count += 1
    for ch in word:
        node = node.children.setdefault(ch, Node())
        node.count += 1
    node.ends += 1


def count_prefix(root, prefix):
    node = root
    for ch in prefix:
        node = node.children.get(ch)
        if node is None:
            return 0
    return node.count


root = Node()
for w in "apple app apply apt banana band app".split():
    insert(root, w)
print(count_prefix(root, "ap"), count_prefix(root, "app"), count_prefix(root, "ban"), count_prefix(root, ""))
```

Слово `app` вставлено дважды и посчитано дважды — так считают частоты.

## Trie или множество

| | `set` | trie |
|---|---|---|
| есть ли слово | `O(L)` (хеш строки) | `O(L)` |
| все слова с префиксом | перебор всех слов, `O(n · L)` | `O(L + размер ответа)` |
| память | одна строка на слово | узел на каждую букву; общие префиксы — общие |

Trie выигрывает там, где важны **префиксы**: подсказки, словари, IP-маршрутизация, поиск слов на игровом поле. Если нужна только проверка «есть ли слово», множество проще и быстрее.

## Общий префикс

Ещё одна задача: самый длинный общий префикс набора слов. В trie это путь от корня, пока у узла ровно один ребёнок и он не конец слова. Но для одного запроса проще сравнить отсортированные крайние слова — у них общий префикс наименьший:

```python
def common_prefix(words):
    if not words:
        return ""
    first, last = min(words), max(words)
    i = 0
    while i < len(first) and first[i] == last[i]:
        i += 1
    return first[:i]


names = ["interstellar", "internet", "interval", "internal"]
print(common_prefix(names), repr(common_prefix(["dog", "cat"])))
```

Почему хватает двух слов: после сортировки самое «далёкое» от первого слово — последнее, и всё, что общее у них, общее и у слов между ними. В стандартной библиотеке была функция `os.path.commonprefix`, но в Python 3.15 она объявлена устаревшей — свой вариант надёжнее.

```quiz
? Сколько узлов проходит поиск слова длины L в trie?
+ L (плюс корень)
- log n
- n

? Почему после вставки «cat» поиск «ca» должен вернуть False?
+ узел «ca» существует, но не отмечен как конец слова
- такого узла нет
- trie не хранит короткие слова

? Как получить слова с префиксом в алфавитном порядке?
+ обходить поддерево префикса в глубину, перебирая буквы-детей по алфавиту
- обходить в ширину
- отсортировать все слова дерева

? Когда множество лучше trie?
+ когда нужна только проверка «есть ли слово»
- когда нужны подсказки по префиксу
- когда слов много с общими началами
```

## Практика

````task
id: alg-ex-4-autocomplete
title: Подсказки по частоте
---
Напишите `Suggest`: `add(word)` вставляет слово (повторы увеличивают его частоту), `top(prefix, k)` возвращает до `k` слов с этим префиксом по убыванию частоты, при равенстве — по алфавиту. Храните в узле trie словарь детей и частоту слова, оканчивающегося в узле.
---starter
class Suggest:
    pass


s = Suggest()
for w in "the then there they them the the then their this that the they".split():
    s.add(w)
print(s.top("th", 3))
print(s.top("the", 10))
print(s.top("x", 3), s.top("this", 1))
---solution
class Node:
    def __init__(self):
        self.children = {}
        self.freq = 0


class Suggest:
    def __init__(self):
        self.root = Node()

    def add(self, word):
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, Node())
        node.freq += 1

    def top(self, prefix, k):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return []
        found = []
        stack = [(node, prefix)]
        while stack:
            node, word = stack.pop()
            if node.freq:
                found.append((word, node.freq))
            for ch, child in node.children.items():
                stack.append((child, word + ch))
        found.sort(key=lambda p: (-p[1], p[0]))
        return [w for w, _ in found[:k]]


s = Suggest()
for w in "the then there they them the the then their this that the they".split():
    s.add(w)
print(s.top("th", 3))
print(s.top("the", 10))
print(s.top("x", 3), s.top("this", 1))
---tests
stdout:
['the', 'then', 'they']
['the', 'then', 'they', 'their', 'them', 'there']
[] ['this']
---hint
Соберите все слова поддерева префикса с частотами (обход стеком или рекурсией), затем отсортируйте по ключу `(-частота, слово)`.
````

````task
id: alg-ex-4-word-break
title: Разбить строку на слова
---
Дан словарь слов и строка без пробелов. Найдите **все** способы разбить строку на слова словаря и напечатайте их через пробел в алфавитном порядке (или `no way`). Используйте trie: от каждой позиции идите по дереву вперёд, пока путь существует, и на каждом конце слова продолжайте рекурсивно с новой позиции.
---starter
def word_breaks(text, words):
    pass


for text, words in [("catsanddog", ["cat", "cats", "and", "sand", "dog"]),
                    ("pineapplepen", ["apple", "pen", "applepen", "pine", "pineapple"]),
                    ("catsandog", ["cats", "dog", "sand", "and", "cat"])]:
    result = word_breaks(text, words)
    print(text, "->", result if result else "no way")
---solution
from functools import cache


def word_breaks(text, words):
    root = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node["$"] = True                   # end-of-word mark

    @cache
    def from_pos(i):
        if i == len(text):
            return [[]]
        result = []
        node = root
        for j in range(i, len(text)):
            node = node.get(text[j])
            if node is None:
                break
            if "$" in node:
                for rest in from_pos(j + 1):
                    result.append([text[i:j + 1]] + rest)
        return result

    return sorted(" ".join(parts) for parts in from_pos(0))


for text, words in [("catsanddog", ["cat", "cats", "and", "sand", "dog"]),
                    ("pineapplepen", ["apple", "pen", "applepen", "pine", "pineapple"]),
                    ("catsandog", ["cats", "dog", "sand", "and", "cat"])]:
    result = word_breaks(text, words)
    print(text, "->", result if result else "no way")
---tests
stdout:
catsanddog -> ['cat sand dog', 'cats and dog']
pineapplepen -> ['pine apple pen', 'pine applepen', 'pineapple pen']
catsandog -> no way
---hint
Узел trie можно хранить просто вложенными словарями, а конец слова — особым ключом `"$"`. `functools.cache` (урок 11.3) не даст пересчитывать один и тот же хвост строки.
````
