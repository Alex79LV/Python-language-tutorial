---
id: ai-text-bpe
title: Подслова и BPE
summary: Компромисс между символами и словами; алгоритм BPE — начать с символов и раз за разом сливать самую частую соседнюю пару; таблица слияний; кодирование нового слова теми же слияниями в том же порядке; как растёт словарь и сокращается текст; маркер конца слова; что делают токенизаторы больших моделей.
---

## Между буквами и словами

Символов мало, но тексты из них длинные; слов слишком много, и новые слова неизвестны. Современные языковые модели берут середину — **подслова**: частые слова становятся одним токеном (`the`, `and`), редкие складываются из частей (`grass` + `hopper`). Самый распространённый способ построить такой словарь — **BPE** (*byte pair encoding*): алгоритм сжатия 1994 года, который в 2016 году приспособили для токенизации текста.

## Алгоритм

1. Разбить каждое слово на символы и пометить конец слова символом `_` — чтобы `s` в конце слова отличалось от `s` в середине.
2. Посчитать, какая **пара соседних токенов** встречается чаще всего (с учётом того, сколько раз встречается само слово).
3. Слить эту пару в новый токен во всех словах и записать слияние в таблицу.
4. Повторять, пока словарь не достигнет нужного размера.

```python
from collections import Counter

word_counts = {"low": 5, "lower": 2, "newest": 6, "widest": 3}


def pair_counts(words):
    pairs = Counter()
    for tokens, freq in words.items():
        for a, b in zip(tokens, tokens[1:]):
            pairs[a, b] += freq
    return pairs


def merge(words, pair):
    a, b = pair
    result = {}
    for tokens, freq in words.items():
        out, i = [], 0
        while i < len(tokens):
            if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
                out.append(a + b)
                i += 2
            else:
                out.append(tokens[i])
                i += 1
        result[tuple(out)] = freq
    return result


words = {tuple(w) + ("_",): c for w, c in word_counts.items()}
for step in range(1, 7):
    pairs = pair_counts(words)
    best = max(pairs, key=lambda p: (pairs[p], p))      # the most frequent pair; ties - the larger pair
    words = merge(words, best)
    print(step, best, pairs[best], " ".join("|".join(t) for t in words))
```

Слова хранятся кортежами токенов — так их можно использовать как ключи словаря. Первые три шага — пары, встретившиеся по 9 раз (в `newest` и `widest`): `t` с концом слова, потом `s` с `t_`, потом `e` с `st_`, — получился токен `est_`, суффикс превосходной степени. Потом настала очередь `low` (7 раз). Алгоритм ничего не знает о грамматике: он нашёл суффикс, просто считая пары.

## Словарь на баснях

Обучим BPE на всех словах басен и посмотрим, какие слияния он выбрал первыми и как сокращается текст:

```python
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    word_counts = Counter(re.findall(r"[a-z']+", f.read().lower()))


def pair_counts(words):
    pairs = Counter()
    for tokens, freq in words.items():
        for a, b in zip(tokens, tokens[1:]):
            pairs[a, b] += freq
    return pairs


def merge(words, pair):
    a, b = pair
    result = {}
    for tokens, freq in words.items():
        out, i = [], 0
        while i < len(tokens):
            if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
                out.append(a + b)
                i += 2
            else:
                out.append(tokens[i])
                i += 1
        result[tuple(out)] = freq
    return result


def train_bpe(word_counts, n_merges):
    words = {tuple(w) + ("_",): c for w, c in word_counts.items()}
    merges = []
    for _ in range(n_merges):
        pairs = pair_counts(words)
        if not pairs:
            break
        best = max(pairs, key=lambda p: (pairs[p], p))
        merges.append(best)
        words = merge(words, best)
    return merges, words


merges, words = train_bpe(word_counts, 300)
print("first merges:", ["".join(m) for m in merges[:12]])
total_words = sum(word_counts.values())
for n in (0, 50, 100, 200, 300):
    _, w = train_bpe(word_counts, n)
    tokens = sum(len(t) * c for t, c in w.items())
    vocab = {tok for t in w for tok in t}
    print(f"{n:3} merges: {len(vocab):3} tokens in use, {tokens / total_words:.2f} tokens per word")
```

Первые слияния — окончания слов (`e_`, `d_`, `s_`) и самые частые слова (`the_`, `and_`). Без слияний слово — это почти пять токенов (буквы и `_`), после трёхсот — меньше полутора: частые слова стали одним токеном, редкие собираются из кусков. Продолжая, BPE на маленьком тексте в конце концов запомнил бы все слова целиком. У больших моделей текстов миллиарды, а словарь ограничен — 30–200 тысяч токенов: частые слова получают свой токен, редкие режутся на куски.

## Кодирование нового слова

Чтобы закодировать новое слово, к нему применяют **те же слияния в том же порядке**, в каком они были выучены. Слово, которого не было в обучении, всё равно закодируется — в худшем случае по буквам; `<unk>` не нужен:

```python
from collections import Counter

word_counts = {"low": 5, "lower": 2, "newest": 6, "widest": 3}


def pair_counts(words):
    pairs = Counter()
    for tokens, freq in words.items():
        for a, b in zip(tokens, tokens[1:]):
            pairs[a, b] += freq
    return pairs


def merge_tokens(tokens, pair):
    a, b = pair
    out, i = [], 0
    while i < len(tokens):
        if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
            out.append(a + b)
            i += 2
        else:
            out.append(tokens[i])
            i += 1
    return tuple(out)


words = {tuple(w) + ("_",): c for w, c in word_counts.items()}
merges = []
for _ in range(10):
    pairs = pair_counts(words)
    best = max(pairs, key=lambda p: (pairs[p], p))
    merges.append(best)
    words = {merge_tokens(t, best): c for t, c in words.items()}
print("merges:", ["".join(m) for m in merges])


def encode_word(word):
    tokens = tuple(word) + ("_",)
    for pair in merges:                    # the learned order matters
        tokens = merge_tokens(tokens, pair)
    return tokens


for w in ("lowest", "newer", "slow", "zip"):
    print(w, "->", encode_word(w))
```

`lowest` — новое слово, но оно собралось из выученных `low` и `est_`. А `zip` распалось на буквы: таких пар в обучении не было.

## Токенизаторы больших моделей

- GPT-2 и многие следующие модели работают с BPE по **байтам** UTF-8, а не по символам: любой текст на любом языке и даже эмодзи кодируются без `<unk>`, ведь байтов всего 256. Русская буква в UTF-8 — два байта (урок 9.3), поэтому русский текст обычно дробится на большее число токенов, чем английский той же длины.
- BERT использует похожий алгоритм WordPiece, а многие другие модели — SentencePiece, который считает пробел обычным символом и умеет работать с языками без пробелов.
- Цена запроса к языковой модели и предел её «памяти» (*контекст*) измеряются именно в **токенах**, а не в словах.

```quiz
? С чего начинается обучение BPE?
+ каждое слово разбито на отдельные символы
- каждое слово — отдельный токен
- словарь из самых частых слогов

? Какую пару BPE сливает на каждом шаге?
+ ту, что чаще всего встречается рядом во всех словах с учётом их частоты
- самую длинную
- первую пару первого слова

? Как кодируется новое слово, которого не было при обучении?
+ к его буквам применяют выученные слияния в том же порядке
- оно заменяется на <unk>
- оно добавляется в словарь целиком

? Почему BPE по байтам никогда не встречает неизвестный символ?
+ любой текст в UTF-8 состоит из 256 возможных байтов, и все они есть в начальном словаре
- он пропускает незнакомые символы
- он переводит текст в латиницу
```

## Практика

````task
id: ai-ex-13-bpe-merges
title: Своя таблица слияний
---
Напишите `train_bpe(word_counts, n_merges)` — список из `n_merges` слияний (пар строк). Начало: каждое слово — кортеж символов плюс `"_"`. На каждом шаге сливается самая частая пара; при равенстве — наибольшая пара в сравнении кортежей. Если пар не осталось, остановиться раньше. Напечатайте слияния для маленького словаря и число слияний, после которого словарь закончился.
---starter
from collections import Counter


def train_bpe(word_counts, n_merges):
    pass


merges = train_bpe({"hug": 10, "pug": 5, "pun": 12, "bun": 4, "hugs": 5}, 5)
print(["".join(p) for p in merges])
print(len(train_bpe({"aaa": 1}, 10)))
print(train_bpe({"ab": 3, "ba": 3}, 1))
---solution
from collections import Counter


def train_bpe(word_counts, n_merges):
    words = {tuple(w) + ("_",): c for w, c in word_counts.items()}
    merges = []
    for _ in range(n_merges):
        pairs = Counter()
        for tokens, freq in words.items():
            for a, b in zip(tokens, tokens[1:]):
                pairs[a, b] += freq
        if not pairs:
            break
        best = max(pairs, key=lambda p: (pairs[p], p))
        merges.append(best)
        new_words = {}
        for tokens, freq in words.items():
            out, i = [], 0
            while i < len(tokens):
                if i + 1 < len(tokens) and (tokens[i], tokens[i + 1]) == best:
                    out.append(tokens[i] + tokens[i + 1])
                    i += 2
                else:
                    out.append(tokens[i])
                    i += 1
            new_words[tuple(out)] = freq
        words = new_words
    return merges


merges = train_bpe({"hug": 10, "pug": 5, "pun": 12, "bun": 4, "hugs": 5}, 5)
print(["".join(p) for p in merges])
print(len(train_bpe({"aaa": 1}, 10)))
print(train_bpe({"ab": 3, "ba": 3}, 1))
---tests
stdout:
['ug', 'un', 'un_', 'ug_', 'pun_']
3
[('b', 'a')]
---hint
Пары считаются с весом — частотой слова. Слияние идёт слева направо: в `a a a _` пара `(a, a)` сливается один раз — получается `aa a _`. Слово «закончилось», когда стало одним токеном: пар в нём нет.
````

````task
id: ai-ex-13-bpe-encode
title: Кодировщик по таблице
---
Дана таблица слияний `merges` (в порядке обучения). Напишите `encode(text)`: слова — `[a-z']+` после `lower()`, каждое кодируется применением слияний по порядку к его символам с `"_"` в конце; результат — список токенов всех слов подряд. И `decode(tokens)` — склеить токены и заменить `"_"` на пробел (без пробела в конце). Проверьте, что `decode(encode(...))` возвращает очищенный текст.
---starter
merges = [("e", "s"), ("es", "t"), ("est", "_"), ("l", "o"), ("lo", "w"), ("n", "e"), ("ne", "w"), ("low", "_"), ("w", "i"), ("new", "est_")]


def encode(text):
    pass


def decode(tokens):
    pass


tokens = encode("The newest, the lowest!")
print(tokens)
print(len(tokens), decode(tokens))
print(encode("widest wins"))
print(decode(encode("")) == "")
---solution
import re

merges = [("e", "s"), ("es", "t"), ("est", "_"), ("l", "o"), ("lo", "w"), ("n", "e"), ("ne", "w"), ("low", "_"), ("w", "i"), ("new", "est_")]


def encode_word(word):
    tokens = list(word) + ["_"]
    for a, b in merges:
        out, i = [], 0
        while i < len(tokens):
            if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
                out.append(a + b)
                i += 2
            else:
                out.append(tokens[i])
                i += 1
        tokens = out
    return tokens


def encode(text):
    result = []
    for word in re.findall(r"[a-z']+", text.lower()):
        result.extend(encode_word(word))
    return result


def decode(tokens):
    return "".join(tokens).replace("_", " ").rstrip()


tokens = encode("The newest, the lowest!")
print(tokens)
print(len(tokens), decode(tokens))
print(encode("widest wins"))
print(decode(encode("")) == "")
---tests
stdout:
['t', 'h', 'e', '_', 'newest_', 't', 'h', 'e', '_', 'low', 'est_']
11 the newest the lowest
['wi', 'd', 'est_', 'wi', 'n', 's', '_']
True
---hint
Слияния применяются к слову по очереди, каждое — проходом слева направо. `"_"` в конце слова превращается при декодировании в пробел, последний пробел убирает `rstrip()`.
````
