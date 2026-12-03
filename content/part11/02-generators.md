---
id: generators
title: Генераторы
summary: Функция с yield возвращает генератор — итератор, который выполняется по шагам; где останавливается и продолжается; бесконечные генераторы; генераторные выражения; yield from; конвейер из генераторов для обработки данных; return в генераторе; генератор одноразовый.
---

## yield

Писать класс-итератор (урок 11.1) долго. **Генератор** даёт то же короче: это функция, в которой вместо `return` стоит `yield`. Вызов такой функции не выполняет её тело, а возвращает итератор; каждый `next` выполняет тело до следующего `yield`, отдаёт значение и **замирает** — до следующего `next`.

```python
def countdown(n):
    print("start")
    while n > 0:
        yield n
        n -= 1
    print("done")


gen = countdown(3)
print(type(gen).__name__)
print(next(gen))
print(next(gen))
print(list(gen))
```

`start` напечаталось только при первом `next`: до него функция не начинала работать. После последнего `yield` функция дошла до конца — это и есть `StopIteration`, и `list` его поймал. Схема — [generator with yield](#/flow/generator).

Генератор помнит все свои локальные переменные между шагами — именно поэтому он короче класса с атрибутами:

```python
def fibonacci(limit):
    a, b = 0, 1
    while a < limit:
        yield a
        a, b = b, a + b


print(list(fibonacci(100)))
print(sum(fibonacci(4_000_000)))
```

## Бесконечные генераторы

Генератор вычисляет значения по требованию, поэтому может быть бесконечным — останавливает его тот, кто берёт значения (`break`, `islice`, `zip`):

```python
from itertools import islice


def primes():
    found = []
    n = 2
    while True:
        if all(n % p for p in found if p * p <= n):
            found.append(n)
            yield n
        n += 1


print(list(islice(primes(), 10)))
for p in primes():
    if p > 50:
        print("first prime over 50:", p)
        break
```

## Генераторные выражения

Включение в **круглых** скобках — генераторное выражение: тот же синтаксис, что у включения списка (урок 5.6), но значения выдаются по одному, без построения списка в памяти:

```python
squares = (x * x for x in range(10))
print(squares.__class__.__name__)
print(sum(squares))
print(sum(squares))
print(max(len(w) for w in ["kiwi", "banana", "fig"]))
```

Генератор одноразовый: второй `sum` получил пустой генератор. Внутри вызова функции лишние скобки не нужны: `sum(x * x for x in ...)`.

## yield from

`yield from итерируемое` отдаёт по очереди все его значения — короче, чем цикл с `yield`. Удобно для рекурсивных генераторов, например обхода вложенных списков (урок 6.6):

```python
def flatten(item):
    if isinstance(item, list):
        for x in item:
            yield from flatten(x)
    else:
        yield item


print(list(flatten([1, [2, [3, 4]], [], [[5]]])))


def chain_all(*iterables):
    for it in iterables:
        yield from it


print(list(chain_all("ab", [1, 2], range(3))))
```

## Конвейер

Генераторы хорошо соединяются в **конвейер**: каждый берёт значения у предыдущего, обрабатывает и отдаёт дальше. Данные идут по одному — даже большой файл не загружается целиком:

```file access.log
GET /index.html 200 512
GET /about.html 200 1024
POST /login 302 0
GET /missing 404 128
GET /index.html 200 512
GET /img/logo.png 200 20480
GET /secret 403 64
```

```python
def read_lines(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n")


def parse(lines):
    for line in lines:
        method, url, status, size = line.split()
        yield {"method": method, "url": url, "status": int(status), "size": int(size)}


def only_ok(records):
    return (r for r in records if r["status"] == 200)


records = only_ok(parse(read_lines("access.log")))
total = 0
for r in records:
    total += r["size"]
    print(r["url"], r["size"])
print("bytes served:", total)
```

Каждая ступень — маленькая функция с одной задачей; соединить их по-другому легко.

## return в генераторе

`return` внутри генератора заканчивает его (как конец функции); значение после `return` нельзя получить через `for` — оно уходит в исключение `StopIteration`. Обычно в генераторе пишут просто `return` без значения, чтобы закончить раньше:

```python
def until_blank(lines):
    for line in lines:
        if not line.strip():
            return
        yield line


print(list(until_blank(["a", "b", "", "c"])))
```

```quiz
? Что вернёт вызов функции с `yield`?
+ генератор — итератор, тело ещё не выполнялось
- первое значение yield
- список всех значений

? Чем `(x * x for x in data)` отличается от `[x * x for x in data]`?
+ генераторное выражение выдаёт значения по одному и не строит список
- ничем
- генераторное выражение быстрее всегда

? Что делает `yield from it`?
+ отдаёт по очереди все значения it
- возвращает it целиком
- отдаёт только первое значение

? Сколько значений даст `list(gen)` второй раз для того же генератора?
= 0
```

## Практика

````task
id: py11-chunks
title: Пачки
---
Напишите генератор `chunks(iterable, size)`: отдаёт списки по `size` элементов подряд, последний — сколько осталось. Он должен работать с любым итерируемым, в том числе с бесконечным генератором (не используйте `len` и срезы исходного объекта) и без `itertools.batched`.
---starter
from itertools import count, islice


def chunks(iterable, size):
    pass


print(list(chunks(range(7), 3)))
print(list(chunks("abcd", 2)))
print(list(chunks([], 5)))
print(list(islice(chunks(count(1), 4), 2)))
---solution
from itertools import count, islice


def chunks(iterable, size):
    batch = []
    for item in iterable:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


print(list(chunks(range(7), 3)))
print(list(chunks("abcd", 2)))
print(list(chunks([], 5)))
print(list(islice(chunks(count(1), 4), 2)))
---tests
stdout:
[[0, 1, 2], [3, 4, 5], [6]]
[['a', 'b'], ['c', 'd']]
[]
[[1, 2, 3, 4], [5, 6, 7, 8]]
---rules
require /yield/ Write a generator.
forbid /batched/ Do it without itertools.batched.
---hint
Копите элементы в списке; как только набралось `size`, отдайте список через `yield` и начните новый. После цикла отдайте остаток, если он не пуст.
````

````task
id: py11-log-pipeline
title: Конвейер по журналу
---
По файлу `access.log` из урока (он есть и здесь) постройте конвейер генераторов и напечатайте для каждого кода ответа (по возрастанию) число запросов и сумму байтов: `200: 4 requests, 22528 bytes`. Ступени: `read_lines(path)` → `parse(lines)` (кортежи `(status, size)`) → подсчёт в словаре.
---file access.log
GET /index.html 200 512
GET /about.html 200 1024
POST /login 302 0
GET /missing 404 128
GET /index.html 200 512
GET /img/logo.png 200 20480
GET /secret 403 64
---starter
def read_lines(path):
    pass


def parse(lines):
    pass
---solution
def read_lines(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n")


def parse(lines):
    for line in lines:
        _, _, status, size = line.split()
        yield int(status), int(size)


stats = {}
for status, size in parse(read_lines("access.log")):
    count, total = stats.get(status, (0, 0))
    stats[status] = (count + 1, total + size)
for status in sorted(stats):
    count, total = stats[status]
    print(f"{status}: {count} requests, {total} bytes")
---tests
stdout:
200: 4 requests, 22528 bytes
302: 1 requests, 0 bytes
403: 1 requests, 64 bytes
404: 1 requests, 128 bytes
---rules
require /yield/ Build the stages as generators.
---hint
Каждая ступень — генератор с `yield`; подсчёт — словарь «код → (количество, сумма)».
````
