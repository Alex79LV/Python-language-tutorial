---
id: ai-text-tokens
title: Текст как числа
summary: Нейросеть принимает числа, а не буквы; токены — символы или слова; словарь, кодирование и декодирование, неизвестный токен; очистка текста регулярными выражениями; частоты слов и закон Ципфа; длина последовательности против размера словаря.
---

## Числа вместо букв

Все модели из прошлых частей принимали **числа**: пиксели, признаки цветка, координаты. Текст тоже придётся превратить в числа. Первый шаг — разрезать его на **токены** (*tokens*): кусочки, каждому из которых присвоен номер. Набор всех токенов с номерами — **словарь** (*vocabulary*). Превратить текст в номера — **закодировать**, номера обратно в текст — **декодировать**.

Учиться будем на файле `tales.txt` — тринадцати коротких баснях Эзопа, пересказанных для учебника по-английски (около 7 тысяч символов):

```python
with open("tales.txt", encoding="utf-8") as f:
    text = f.read()

print(len(text), "characters,", len(text.split()), "words,", text.count("\n"), "lines")
print(text[:120])
```

## Токены-символы

Проще всего — токен на каждый символ. Словарь маленький, и закодировать можно **любой** текст из этих букв:

```python
with open("tales.txt", encoding="utf-8") as f:
    text = f.read()

chars = sorted(set(text))
print(len(chars), "different characters")
print("".join(chars).replace("\n", "\\n"))

stoi = {ch: i for i, ch in enumerate(chars)}     # string -> integer
itos = {i: ch for ch, i in stoi.items()}         # integer -> string


def encode(s):
    return [stoi[ch] for ch in s]


def decode(ids):
    return "".join(itos[i] for i in ids)


ids = encode("The fox")
print(ids)
print(decode(ids))
```

Минус — последовательности получаются **длинными**: одно слово — пять-шесть токенов, и модели приходится самой «собирать» из букв слова.

## Токены-слова

Можно резать на слова. Но сначала текст **чистят**: приводят к нижнему регистру и отделяют знаки препинания — иначе `crow`, `Crow` и `crow,` станут тремя разными токенами. Регулярное выражение (урок 12.4) `[a-z']+` выбирает слова из латинских букв и апострофа:

```python
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()

words = re.findall(r"[a-z']+", text.lower())
print(len(words), "words")
print(words[:12])

counts = Counter(words)
print(len(counts), "different words")
print(counts.most_common(8))
```

Словарь из слов тоже нумеруем, но добавляем два служебных токена: `<pad>` (заполнитель — понадобится, когда фразы разной длины нужно сложить в один массив) и `<unk>` — «неизвестное слово», которого не было при построении словаря:

```python
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    words = re.findall(r"[a-z']+", f.read().lower())

counts = Counter(words)
vocab = ["<pad>", "<unk>"] + [w for w, c in counts.most_common() if c >= 2]
stoi = {w: i for i, w in enumerate(vocab)}
print(len(vocab), "tokens in the vocabulary")


def encode(sentence):
    return [stoi.get(w, stoi["<unk>"]) for w in re.findall(r"[a-z']+", sentence.lower())]


def decode(ids):
    return " ".join(vocab[i] for i in ids)


ids = encode("The clever fox ran to the river.")
print(ids)
print(decode(ids))
```

Слова, встретившиеся один раз, в словарь не попали (`c >= 2`) — как и `clever`, которого в баснях нет. Это частая настройка: редкие слова модель всё равно не выучит, а словарь они раздувают.

## Закон Ципфа

Отсортируем слова по частоте. Самое частое встречается примерно вдвое чаще второго, втрое чаще третьего… — произведение **ранга на частоту** остаётся примерно постоянным. Эту закономерность заметил лингвист Джордж Ципф, и она верна почти для любого языка и любого большого текста:

```python
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    words = re.findall(r"[a-z']+", f.read().lower())

ranked = Counter(words).most_common()
for rank in (1, 2, 3, 5, 10, 20, 40):
    word, freq = ranked[rank - 1]
    print(f"{rank:3} {word:8} {freq:4}  rank*freq = {rank * freq}")
once = sum(1 for w, c in ranked if c == 1)
print(f"{once} of {len(ranked)} words occur only once")
```

Отсюда главная трудность словаря из слов: несколько десятков слов покрывают половину текста, а **длинный хвост** редких слов огромен — в настоящих языках их сотни тысяч, и почти каждый новый текст приносит незнакомые. Даже в наших коротких баснях больше трети различных слов встречается всего один раз.

| Токены | Размер словаря | Длина текста в токенах | Неизвестные слова |
|---|---|---|---|
| символы | десятки | большая | не бывает |
| слова | сотни тысяч | маленькая | часто, `<unk>` |
| подслова (урок AI 13.2) | десятки тысяч | средняя | почти не бывает |

```quiz
? Зачем нужен токен <unk>?
+ им кодируют слова, которых нет в словаре
- он отмечает конец предложения
- им дополняют короткие фразы до нужной длины

? Почему перед разбиением на слова текст приводят к нижнему регистру и убирают знаки препинания?
+ иначе «Crow», «crow» и «crow,» станут разными токенами
- нейросети не понимают заглавных букв
- так текст становится короче в символах

? Что утверждает закон Ципфа?
+ частота слова примерно обратно пропорциональна его рангу в списке по частоте
- все слова встречаются примерно одинаково часто
- длинные слова встречаются чаще коротких

? Главный минус токенов-символов?
+ длинные последовательности: модели нужно самой собирать слова из букв
- огромный словарь
- многие слова становятся неизвестными
```

## Практика

````task
id: ai-ex-13-vocab
title: Словарь с ограничением
---
Напишите `build_vocab(words, max_size)`: словарь — список, в начале `<pad>` и `<unk>`, дальше самые частые слова, всего не больше `max_size` токенов; при равной частоте — по алфавиту. И `encode(sentence, vocab)` — номера слов фразы (слова — `[a-z']+` после `lower()`), неизвестные — номер `<unk>`. Напечатайте размер словаря, первые токены и долю `<unk>` в кодировке всего текста басен.
---starter
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()


def build_vocab(words, max_size):
    pass


def encode(sentence, vocab):
    pass


words = re.findall(r"[a-z']+", text.lower())
for size in (10, 50, 200):
    vocab = build_vocab(words, size)
    ids = encode(text, vocab)
    print(size, len(vocab), vocab[:6], f"unk {ids.count(1) / len(ids):.1%}")
print(encode("The fox and the wolf!", build_vocab(words, 50)))
---solution
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()


def build_vocab(words, max_size):
    counts = Counter(words)
    ranked = sorted(counts, key=lambda w: (-counts[w], w))
    return ["<pad>", "<unk>"] + ranked[:max_size - 2]


def encode(sentence, vocab):
    stoi = {w: i for i, w in enumerate(vocab)}
    return [stoi.get(w, 1) for w in re.findall(r"[a-z']+", sentence.lower())]


words = re.findall(r"[a-z']+", text.lower())
for size in (10, 50, 200):
    vocab = build_vocab(words, size)
    ids = encode(text, vocab)
    print(size, len(vocab), vocab[:6], f"unk {ids.count(1) / len(ids):.1%}")
print(encode("The fox and the wolf!", build_vocab(words, 50)))
---tests
stdout:
10 10 ['<pad>', '<unk>', 'the', 'and', 'a', 'he'] unk 73.1%
50 50 ['<pad>', '<unk>', 'the', 'and', 'a', 'he'] unk 47.5%
200 200 ['<pad>', '<unk>', 'the', 'and', 'a', 'he'] unk 14.5%
[2, 38, 3, 2, 35]
---hint
Сортировка по ключу `(-частота, слово)` ставит частые вперёд, а при равенстве — по алфавиту. В `encode` словарь «слово → номер» строится из списка, неизвестное — `stoi.get(w, 1)`.
````

````task
id: ai-ex-13-zipf
title: Покрытие текста
---
Сколько самых частых слов басен нужно взять, чтобы покрыть 50 %, 80 % и 95 % всех словоупотреблений текста? Напишите `coverage(words, share)` — наименьшее такое число слов, и напечатайте ответы для трёх долей и размер всего словаря.
---starter
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    words = re.findall(r"[a-z']+", f.read().lower())


def coverage(words, share):
    pass


for share in (0.5, 0.8, 0.95):
    print(share, coverage(words, share))
print("vocabulary:", len(set(words)))
---solution
import re
from collections import Counter

with open("tales.txt", encoding="utf-8") as f:
    words = re.findall(r"[a-z']+", f.read().lower())


def coverage(words, share):
    total = 0
    for k, (word, freq) in enumerate(Counter(words).most_common(), 1):
        total += freq
        if total >= share * len(words):
            return k
    return len(set(words))


for share in (0.5, 0.8, 0.95):
    print(share, coverage(words, share))
print("vocabulary:", len(set(words)))
---tests
stdout:
0.5 42
0.8 158
0.95 313
vocabulary: 386
---hint
Идите по `most_common()` и накапливайте частоты, пока сумма не достигнет `share * len(words)`. Номер шага — ответ.
````
