---
id: dicts
title: Словари
summary: Словарь — пары «ключ — значение»; доступ по ключу и KeyError; get со значением по умолчанию; добавление, изменение, del и pop; in проверяет ключи; перебор keys, values, items; порядок вставки; подсчёт частот; словарь списков и setdefault; ключи — только неизменяемые.
---

## Ключ и значение

Список находит значение по **номеру**. **Словарь** (`dict`) — по **ключу**: строке, числу, кортежу. Его пишут в фигурных скобках парами `ключ: значение`:

```python
ages = {"Ann": 25, "Ben": 31, "Cid": 19}
print(ages["Ben"])
print(len(ages))
ages["Dan"] = 40
ages["Ann"] = 26
print(ages)
```

Присваивание по ключу добавляет пару, если ключа нет, и заменяет значение, если есть. Ключи в словаре не повторяются.

Словарь ищет ключ за `O(1)` — не перебирая все пары (как это устроено — урок A 3.4). Поэтому словарь — главный инструмент для «найти по имени», «посчитать», «сгруппировать».

## Ключа нет

Обращение к отсутствующему ключу — ошибка `KeyError`:

```python error="KeyError"
ages = {"Ann": 25}
print(ages["Zoe"])
```

Есть два безопасных способа. Проверить `in` (он проверяет **ключи**, не значения) или взять `get`, который возвращает `None` либо указанное значение по умолчанию:

```python
ages = {"Ann": 25, "Ben": 31}
print("Zoe" in ages, 25 in ages)
print(ages.get("Ann"), ages.get("Zoe"), ages.get("Zoe", 0))
```

## Удаление

```python
stock = {"apple": 5, "pear": 0, "plum": 12}
del stock["pear"]
taken = stock.pop("plum")
print(taken, stock)
print(stock.pop("kiwi", "no kiwi"))
```

`pop(key)` удаляет пару и возвращает значение; со вторым аргументом не падает, если ключа нет.

## Перебор

Перебор словаря в `for` даёт **ключи**. Методы `values()` и `items()` дают значения и пары `(ключ, значение)`, которые удобно распаковывать (урок 5.3):

```python
prices = {"coffee": 2.5, "tea": 1.8, "cake": 3.2}
for item in prices:
    print(item)
print(list(prices.values()), sum(prices.values()))
for item, price in prices.items():
    print(f"{item:8}{price:6.2f}")
```

Словарь помнит **порядок вставки**: ключи перебираются в том порядке, в котором их добавляли.

## Подсчёт частот

Классика: сколько раз встречается каждое слово. Ключ — слово, значение — счётчик.

```python
text = "the cat and the dog and the bird"
counts = {}
for word in text.split():
    counts[word] = counts.get(word, 0) + 1
print(counts)
for word, n in counts.items():
    if n > 1:
        print(word, n)
```

`counts.get(word, 0)` — текущий счётчик или 0 для нового слова. В [уроке 8.3](#/l/collections-module) то же самое одной строкой сделает `collections.Counter`.

## Словарь списков

Значением может быть что угодно — например, список. Так группируют: ключ — признак группы, значение — список её элементов.

```python
words = ["apple", "avocado", "banana", "blueberry", "cherry", "apricot"]
by_letter = {}
for w in words:
    first = w[0]
    if first not in by_letter:
        by_letter[first] = []
    by_letter[first].append(w)
print(by_letter)
```

Проверку «нет ключа — создать пустой список» сокращает метод `setdefault`: он возвращает значение по ключу, а если ключа нет — сначала записывает значение по умолчанию.

```python
words = ["apple", "avocado", "banana", "blueberry", "cherry", "apricot"]
by_letter = {}
for w in words:
    by_letter.setdefault(w[0], []).append(w)
print(by_letter["a"])
```

## Какие бывают ключи

Ключом может быть только **неизменяемое** значение: строка, число, кортеж. Список ключом быть не может — ошибка `TypeError`. Кортеж в роли ключа удобен для координат:

```python
board = {}
board[(0, 0)] = "X"
board[(1, 1)] = "O"
print(board.get((0, 0)), board.get((2, 2), "."))
```

```quiz
? Что напечатает `d = {"a": 1}; d["a"] = 5; print(d)`?
= {'a': 5}

? Что проверяет `x in d` для словаря?
+ есть ли ключ x
- есть ли значение x
- есть ли пара x

? Что вернёт `{"a": 1}.get("b", 0)`?
= 0

? Что даёт перебор `for x in d:`?
+ ключи
- значения
- пары
```

## Практика

````task
id: py5-word-count
title: Частые слова
---
В строке ввода — текст. Посчитайте слова без учёта регистра и знаков `.,!?` по краям слов. Напечатайте слова, встретившиеся больше одного раза, в порядке первого появления: `слово N`. Если таких нет — `no repeats`.
---starter
text = input()
---solution
text = input()
counts = {}
for raw in text.split():
    word = raw.strip(".,!?").lower()
    if word:
        counts[word] = counts.get(word, 0) + 1
found = False
for word, n in counts.items():
    if n > 1:
        print(word, n)
        found = True
if not found:
    print("no repeats")
---tests
stdin: The cat saw the other cat. The end!
stdout:
the 3
cat 2
===
stdin: All different words here
stdout:
no repeats
---hint
`strip(".,!?")` снимает знаки с краёв слова (урок 4.3); `counts.get(word, 0) + 1` — новый счётчик.
````

````task
id: py5-phonebook
title: Телефонная книга
---
В первой строке ввода — число записей `n`, дальше `n` строк `имя номер` (имя может повторяться — тогда у человека несколько номеров), потом строка с именами для поиска через пробел. Для каждого имени напечатайте `имя: номер1, номер2` в порядке добавления или `имя: not found`.
---starter
n = int(input())
---solution
n = int(input())
book = {}
for _ in range(n):
    name, number = input().split()
    book.setdefault(name, []).append(number)
for name in input().split():
    if name in book:
        print(f"{name}: {', '.join(book[name])}")
    else:
        print(f"{name}: not found")
---tests
stdin: 4\nAnn 555-01\nBen 555-02\nAnn 555-03\nCid 555-04\nAnn Zoe Ben
stdout:
Ann: 555-01, 555-03
Zoe: not found
Ben: 555-02
===
stdin: 1\nX 1\nY
stdout:
Y: not found
---hint
Значение — список номеров: `book.setdefault(name, []).append(number)`.
````

````task
id: py5-invert
title: Обратный словарь
---
В строке ввода — пары `слово=перевод` через пробел. Постройте словарь «перевод → список слов» (у одного перевода может быть несколько слов) и напечатайте его пары в порядке первого появления перевода: `перевод: слово1 слово2`.
---starter
pairs = input().split()
---solution
pairs = input().split()
inverse = {}
for pair in pairs:
    word, translation = pair.split("=")
    inverse.setdefault(translation, []).append(word)
for translation, words in inverse.items():
    print(f"{translation}: {' '.join(words)}")
---tests
stdin: cat=kot dog=suns kitty=kot puppy=suns fish=zivs
stdout:
kot: cat kitty
suns: dog puppy
zivs: fish
===
stdin: a=b
stdout:
b: a
---hint
`pair.split("=")` даёт два куска — распакуйте их в две переменные.
````
