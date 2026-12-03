---
id: alg-hash-table
title: Хеш-таблица
summary: Как dict ищет за O(1); хеш-функция и номер корзины; коллизии и цепочки; своя таблица put/get/delete; коэффициент заполнения и расширение; плохая хеш-функция превращает O(1) в O(n); hash() в Python — случайная соль для строк, неизменяемые ключи.
---

## Идея: индекс из ключа

Список находит элемент по **номеру** мгновенно: адрес вычисляется из индекса. Словарь находит значение по **ключу** почти так же быстро (урок A 1.3) — потому что превращает ключ в номер. Функция, которая делает из ключа целое число, называется **хеш-функцией**, а само число — **хешем**.

Хеш-таблица — список из `m` **корзин**. Ключ кладётся в корзину номер `хеш % m`. Чтобы найти ключ, вычисляют тот же номер и смотрят только в одну корзину, а не во весь список.

Для строк напишем свою хеш-функцию — каждая буква меняет результат, и её место тоже:

```python
def string_hash(s):
    """Polynomial hash: s[0]*31^(n-1) + s[1]*31^(n-2) + ... (as in Java's String.hashCode)."""
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 2**32
    return h


for word in ["cat", "act", "dog", "cats"]:
    h = string_hash(word)
    print(f"{word:5} hash {h:>10}  bucket {h % 8}")
```

`cat` и `act` состоят из тех же букв, но хеши разные: множитель 31 учитывает порядок. Остаток `% 2**32` держит число в 32 битах.

## Коллизии

Корзин меньше, чем возможных ключей, поэтому два разных ключа могут попасть в одну корзину — это **коллизия**. Её не избежать, но можно обработать. Самый понятный способ — **цепочки**: в каждой корзине лежит маленький список пар `(ключ, значение)`, и внутри корзины ищут перебором.

```python
def string_hash(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 2**32
    return h


class HashTable:
    """A dict-like table of string keys with separate chaining."""

    def __init__(self, buckets=8):
        self.buckets = [[] for _ in range(buckets)]
        self.size = 0

    def _bucket(self, key):
        return self.buckets[string_hash(key) % len(self.buckets)]

    def put(self, key, value):
        bucket = self._bucket(key)
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)     # the key is already here: replace
                return
        bucket.append((key, value))
        self.size += 1

    def get(self, key, default=None):
        for k, v in self._bucket(key):
            if k == key:
                return v
        return default

    def delete(self, key):
        bucket = self._bucket(key)
        for i, (k, _) in enumerate(bucket):
            if k == key:
                del bucket[i]
                self.size -= 1
                return True
        return False


table = HashTable()
for word, n in [("apple", 3), ("pear", 5), ("plum", 1), ("fig", 7), ("lime", 2)]:
    table.put(word, n)
table.put("pear", 6)
print(table.get("pear"), table.get("kiwi", 0), table.size)
print(table.delete("plum"), table.delete("plum"), table.size)
for i, bucket in enumerate(table.buckets):
    print(i, bucket)
```

Каждая операция — вычислить хеш (`O(длины ключа)`) и просмотреть одну корзину. Если корзины короткие, это `O(1)` в среднем.

## Заполнение и расширение

Средняя длина корзины — **коэффициент заполнения** `α = n / m` (элементов на корзину). Пока `α` небольшой, корзины короткие. Когда элементов становится много, таблицу **расширяют**: создают вдвое больше корзин и перекладывают все ключи — у каждого меняется номер корзины.

```python
def string_hash(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 2**32
    return h


def build(words, m):
    buckets = [[] for _ in range(m)]
    for w in words:
        buckets[string_hash(w) % m].append(w)
    return buckets


words = [f"key{i}" for i in range(40)]
for m in [4, 8, 16, 32, 64]:
    lengths = [len(b) for b in build(words, m)]
    print(f"m = {m:2}  load = {len(words) / m:5.2f}  longest bucket = {max(lengths)}")
```

Расширение стоит `O(n)`, но случается редко — каждый раз, когда размер удваивается. Если разделить его стоимость на все вставки, на одну приходится `O(1)` (такая оценка называется *амортизированной*; так же растёт и `list` при `append`). Словари Python расширяются, когда заполнены примерно на две трети.

## Плохая хеш-функция

Всё держится на том, что хеш-функция **разбрасывает** ключи по корзинам равномерно. Если она плохая, ключи собираются в нескольких корзинах, и поиск превращается в перебор — `O(n)`.

```python
def bad_hash(s):
    return len(s)                  # many words share the same length


def good_hash(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 2**32
    return h


words = [f"user{i:03}" for i in range(100)]
for name, f in [("bad", bad_hash), ("good", good_hash)]:
    buckets = [0] * 64
    for w in words:
        buckets[f(w) % 64] += 1
    print(f"{name:5} longest bucket: {max(buckets):3}, empty buckets: {buckets.count(0)}")
```

У всех ста имён длина 7 — все они попали в одну корзину, и таблица выродилась в список.

## hash() в Python

У Python есть встроенная `hash()`. Для целых чисел хеш — само число (кроме очень больших), а для строк в каждом запуске программы подмешивается **случайная соль**: один и тот же `hash("cat")` при каждом запуске разный. Так защищаются от атаки, когда злоумышленник подбирает ключи с одинаковым хешем, чтобы замедлить сервер. Поэтому хеш строки нельзя сохранять в файл или печатать как результат, а порядок элементов `set` из строк меняется от запуска к запуску.

```python
print(hash(42), hash(-7), hash(True))
print(hash("cat") == hash("cat"))     # equal within one run
```

Ключом словаря может быть только **неизменяемое** значение: строка, число, кортеж из неизменяемых. Если бы ключ изменился после вставки, его хеш стал бы другим, и словарь искал бы его не в той корзине. Поэтому список ключом быть не может:

```python error="TypeError"
d = {}
d[[1, 2]] = "pair"
```

```quiz
? Как хеш-таблица находит корзину для ключа?
+ хеш ключа по модулю числа корзин
- перебирает все корзины
- двоичным поиском по ключам

? Что такое коллизия?
+ два разных ключа попали в одну корзину
- один ключ добавлен дважды
- хеш оказался отрицательным

? Что станет со временем поиска, если хеш-функция кладёт все ключи в одну корзину?
+ O(n): поиск перебором
- O(1), как обычно
- O(log n)

? Почему `hash("cat")` в разных запусках программы разный?
+ для строк подмешивается случайная соль (защита от атак)
- зависит от адреса строки в памяти
- это ошибка Python
```

## Практика

````task
id: alg-ex-3-hashset
title: Своё множество
---
Напишите класс `HashSet` для строк с цепочками и функцией `string_hash` из урока. Методы: `add(x)` (повторное добавление ничего не меняет), `contains(x)` (`True`/`False`), `__len__` — число элементов. Когда после добавления элементов становится больше, чем `2 * число корзин`, удвойте число корзин и переложите элементы. Начальное число корзин — 2. Метод `stats()` возвращает пару `(число корзин, длина самой длинной корзины)`.
---starter
def string_hash(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 2**32
    return h


class HashSet:
    def __init__(self):
        self.buckets = [[], []]
        self.size = 0

    def add(self, x):
        pass

    def contains(self, x):
        pass

    def __len__(self):
        return self.size

    def stats(self):
        return len(self.buckets), max(len(b) for b in self.buckets)


s = HashSet()
for i in range(1, 21):
    s.add(f"item{i}")
    if i in (2, 4, 5, 9, 20):
        print(i, len(s), s.stats())
s.add("item7")
print(len(s), s.contains("item7"), s.contains("item21"))
---solution
def string_hash(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 2**32
    return h


class HashSet:
    def __init__(self):
        self.buckets = [[], []]
        self.size = 0

    def add(self, x):
        bucket = self.buckets[string_hash(x) % len(self.buckets)]
        if x in bucket:
            return
        bucket.append(x)
        self.size += 1
        if self.size > 2 * len(self.buckets):
            old = self.buckets
            self.buckets = [[] for _ in range(2 * len(old))]
            for b in old:
                for y in b:
                    self.buckets[string_hash(y) % len(self.buckets)].append(y)

    def contains(self, x):
        return x in self.buckets[string_hash(x) % len(self.buckets)]

    def __len__(self):
        return self.size

    def stats(self):
        return len(self.buckets), max(len(b) for b in self.buckets)


s = HashSet()
for i in range(1, 21):
    s.add(f"item{i}")
    if i in (2, 4, 5, 9, 20):
        print(i, len(s), s.stats())
s.add("item7")
print(len(s), s.contains("item7"), s.contains("item21"))
---tests
stdout:
2 2 (2, 1)
4 4 (2, 2)
5 5 (4, 2)
9 9 (8, 2)
20 20 (16, 2)
20 True False
---rules
forbid /\bset\(|\bdict\(|\{\s*\}/ Build the set from buckets, not from set or dict.
---hint
При расширении номер корзины каждого элемента считается заново — по новому числу корзин.
````

````task
id: alg-ex-3-anagram-groups
title: Группы анаграмм
---
Напишите функцию `anagram_groups(words)`: сгруппировать слова, составленные из одних и тех же букв (`listen`, `silent`, `enlist`). Верните список групп; в группе слова идут в порядке появления, группы — в порядке появления их первого слова; группы из одного слова не включать. Решение должно быть `O(n · k log k)`, где `k` — длина слова: ключ словаря — отсортированные буквы.
---starter
def anagram_groups(words):
    pass


print(anagram_groups(["listen", "google", "silent", "enlist", "banana", "gogole", "cat", "act", "tac"]))
print(anagram_groups(["one", "two"]))
---solution
def anagram_groups(words):
    groups = {}
    for w in words:
        key = "".join(sorted(w))
        groups.setdefault(key, []).append(w)
    return [g for g in groups.values() if len(g) > 1]


print(anagram_groups(["listen", "google", "silent", "enlist", "banana", "gogole", "cat", "act", "tac"]))
print(anagram_groups(["one", "two"]))
---tests
stdout:
[['listen', 'silent', 'enlist'], ['google', 'gogole'], ['cat', 'act', 'tac']]
[]
---hint
У анаграмм одинаковый «отпечаток» — буквы в алфавитном порядке: `"".join(sorted("silent")) == "eilnst"`. Словари в Python помнят порядок вставки ключей.
````
