---
id: ai-text-ngram
title: Языковая модель на n-граммах
summary: Языковая модель — вероятность следующего токена по предыдущим; модель на счётчиках n-грамм символов; генерация текста выбором по вероятностям; температура; качество — кросс-энтропия в битах на символ и перплексия на отложенном тексте; сглаживание; почему длинный контекст счётчиками не взять — переход к нейросетям.
---

## Что такое языковая модель

**Языковая модель** отвечает на один вопрос: какой токен вероятнее всего следующий? «The fox took the ch…» — скорее `e` (`cheese`), чем `x`. Умея это, модель может **писать** текст: выбрать следующий токен, дописать его, снова спросить. Так работают и огромные модели вроде GPT — только вместо простой таблицы у них нейросеть.

Простейшая модель — на **n-граммах**: смотрим на последние `n − 1` символов (*контекст*) и считаем, какие символы после такого контекста встречались в обучающем тексте и сколько раз:

```python
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()

N = 3                                  # trigrams: 2 characters of context
counts = defaultdict(Counter)
for i in range(len(text) - N + 1):
    context, nxt = text[i:i + N - 1], text[i + N - 1]
    counts[context][nxt] += 1

print(len(counts), "different contexts")
for ctx in ("th", "ch", "q", "fo"):
    c = counts.get(ctx)
    if c is None:
        print(repr(ctx), "never seen")
        continue
    total = sum(c.values())
    print(repr(ctx), [(ch, round(k / total, 2)) for ch, k in c.most_common(4)])
```

После `th` почти всегда идёт `e` (`the`), а после `ch` чаще пробел (`much`, `each`), чем `e` (`cheese`). Контекст `q` в баснях не встретился ни разу.

## Генерация

Чтобы писать, следующий символ выбирают **случайно** с вероятностями модели. Всегда брать самый вероятный — плохо: текст быстро зацикливается. `random.Random(seed).choices(..., weights=...)` выбирает по весам и с зерном даёт одинаковый результат везде:

```python
import random
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()


def train(text, n):
    counts = defaultdict(Counter)
    for i in range(len(text) - n + 1):
        counts[text[i:i + n - 1]][text[i + n - 1]] += 1
    return counts


def generate(counts, n, start, length, seed):
    rng = random.Random(seed)
    out = start
    for _ in range(length):
        c = counts.get(out[len(out) - (n - 1):])
        if not c:
            break                       # a context never seen in training
        chars, weights = zip(*c.items())
        out += rng.choices(chars, weights=weights)[0]
    return out


for n in (2, 4, 7):
    model = train(text, n)
    print(f"n={n}:", repr(generate(model, n, "The fox", 70, seed=3)))
```

С двумя символами (`n = 2`) получается набор букв, похожий на английский только частотами. С тремя символами контекста появляются настоящие короткие слова. С шестью — целые куски басен: модель уже не обобщает, а **цитирует** обучающий текст.

## Температура

Распределение можно «подогреть» или «остудить»: вероятности возводят в степень `1/T` и снова нормируют. При **температуре** `T < 1` частое становится ещё частее — текст осторожнее и однообразнее; при `T > 1` распределение выравнивается — больше неожиданных выборов и ошибок. Тот же параметр `temperature` есть у больших языковых моделей:

```python
import numpy as np

counts = np.array([60, 25, 10, 5], dtype=np.float64)       # after "th": e, a, i, o
for T in (0.3, 0.7, 1.0, 2.0):
    p = counts ** (1 / T)
    p /= p.sum()
    print(f"T={T}:", p.round(3))
```

При `T → 0` остаётся только самый вероятный вариант, при `T → ∞` — все равновероятны. То же самое делает деление логитов на `T` перед softmax (урок AI 2.6).

## Качество модели

Как сравнить модели числом? Дать им **отложенный** текст, которого они не видели, и посчитать среднюю «неожиданность» каждого настоящего символа — **кросс-энтропию** (урок AI 7.3): `−log₂ p(символ)`, в **битах на символ**. Чем меньше, тем лучше модель предсказывает. `2` в степени кросс-энтропии — **перплексия**: из скольких равновероятных вариантов модель «как будто выбирает» на каждом шаге.

У n-граммной модели проблема — контекст, которого не было в обучении: вероятность 0, логарифм — минус бесконечность. Поэтому вероятности **сглаживают**: к каждому счётчику добавляют маленькое `k` (сглаживание Лапласа при `k = 1`), чтобы ни один символ алфавита не имел нулевой вероятности:

```python
import math
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()
cut = int(len(text) * 0.9)
train_text, test_text = text[:cut], text[cut:]
alphabet = sorted(set(text))
V = len(alphabet)


def train(text, n):
    counts = defaultdict(Counter)
    for i in range(len(text) - n + 1):
        counts[text[i:i + n - 1]][text[i + n - 1]] += 1
    return counts


def bits_per_char(counts, n, text, k=0.1):
    total = 0.0
    steps = 0
    for i in range(n - 1, len(text)):
        c = counts.get(text[i - n + 1:i], Counter())
        p = (c[text[i]] + k) / (sum(c.values()) + k * V)
        total += -math.log2(p)
        steps += 1
    return total / steps


print(f"uniform: {math.log2(V):.2f} bits per char")
for n in (1, 2, 3, 4, 5, 6):
    model = train(train_text, n)
    tr = bits_per_char(model, n, train_text)
    te = bits_per_char(model, n, test_text)
    print(f"n={n}: train {tr:.2f}  test {te:.2f}  perplexity {2 ** te:5.1f}")
```

На обучающем тексте ошибка с ростом `n` падает — с 4,5 до 2 бит на символ (до нуля не дойти: сглаживание отдаёт часть вероятности невиданным символам). На отложенном тексте она лучше всего при `n = 3`, а потом **растёт**: длинные контексты в новом тексте почти не встречались в обучении, и модели не на что опереться. Это то же переобучение, что в уроке AI 6.6.

## Почему нужны нейросети

Чтобы предсказывать хорошо, нужен длинный контекст: смысл фразы зависит от слов, сказанных много токенов назад. Но число возможных контекстов из `n` символов растёт как `Vⁿ`, и счётчиков на них не хватит никакого текста. Нейросеть решает это иначе: она не хранит каждый контекст, а **сжимает** его в вектор и обобщает — похожие контексты дают похожие предсказания, даже если такой точной строки она никогда не видела. Рекуррентные сети читают текст по токену, храня память в векторе (часть 14), трансформеры смотрят сразу на весь контекст через внимание (часть 15).

```quiz
? Что предсказывает языковая модель?
+ вероятности следующего токена по предыдущим
- тональность текста
- перевод текста на другой язык

? Что делает температура T < 1 при генерации?
+ усиливает самые вероятные варианты: текст осторожнее и однообразнее
- делает все варианты равновероятными
- удлиняет контекст модели

? Зачем сглаживание в n-граммной модели?
+ чтобы символ, не встречавшийся после контекста в обучении, не получил вероятность 0
- чтобы ускорить обучение
- чтобы текст при генерации был разнообразнее

? Почему с ростом n ошибка на отложенном тексте в какой-то момент растёт?
+ длинные контексты почти не повторяются, и модель запоминает обучающий текст, а не обобщает
- длинные n-граммы считаются с ошибкой округления
- отложенный текст короче обучающего
```

## Практика

````task
id: ai-ex-13-word-bigram
title: Модель на словах
---
Постройте биграммную модель **слов** по басням: слова — `[a-z']+` и знак `.` как отдельный «слово-токен» (используйте `re.findall(r"[a-z']+|\.", text.lower())`). Напишите `next_words(word, k)` — `k` самых частых следующих слов с вероятностями до 2 знаков, и `generate(start, length, seed)` — фразу, где каждое следующее слово выбирается `random.Random(seed).choices` по счётчикам; остановиться на точке или если у слова нет продолжений.
---starter
import random
import re
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    tokens = re.findall(r"[a-z']+|\.", f.read().lower())

counts = defaultdict(Counter)


def next_words(word, k):
    pass


def generate(start, length, seed):
    pass


print(len(tokens), tokens[:8])
print(next_words("the", 5))
print(next_words("fox", 3))
for seed in (1, 2, 3):
    print(generate("the", 20, seed))
---solution
import random
import re
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    tokens = re.findall(r"[a-z']+|\.", f.read().lower())

counts = defaultdict(Counter)
for a, b in zip(tokens, tokens[1:]):
    counts[a][b] += 1


def next_words(word, k):
    c = counts[word]
    total = sum(c.values())
    return [(w, round(n / total, 2)) for w, n in c.most_common(k)]


def generate(start, length, seed):
    rng = random.Random(seed)
    words = [start]
    for _ in range(length):
        c = counts.get(words[-1])
        if not c:
            break
        choices, weights = zip(*c.items())
        nxt = rng.choices(choices, weights=weights)[0]
        words.append(nxt)
        if nxt == ".":
            break
    return " ".join(words)


print(len(tokens), tokens[:8])
print(next_words("the", 5))
print(next_words("fox", 3))
for seed in (1, 2, 3):
    print(generate("the", 20, seed))
---tests
stdout:
1591 ['the', 'fox', 'and', 'the', 'crow', 'a', 'crow', 'found']
[('ant', 0.04), ('grasshopper', 0.04), ('lion', 0.04), ('mouse', 0.04), ('tortoise', 0.04)]
[('and', 0.29), ('saw', 0.29), ('.', 0.14)]
the ant .
the ox .
the fields were always too heavy .
---hint
Счётчики пар — `zip(tokens, tokens[1:])`. В `generate` список слов растёт по одному; `rng = random.Random(seed)` создаётся один раз на фразу, иначе все выборы будут одинаковыми.
````

````task
id: ai-ex-13-perplexity
title: Лучшее сглаживание
---
Для символьной модели с `n = 4` на баснях (первые 90 % текста — обучение, остальное — проверка) найдите, при каком `k` из списка `[0.001, 0.01, 0.1, 0.5, 1, 2]` кросс-энтропия на проверке в битах на символ наименьшая. Напечатайте `k`, биты и перплексию для каждого значения (до 3 и 1 знака), затем лучшее `k`.
---starter
import math
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()
cut = int(len(text) * 0.9)
train_text, test_text = text[:cut], text[cut:]
V = len(set(text))
N = 4


def train(text, n):
    pass


def bits_per_char(counts, n, text, k):
    pass


model = train(train_text, N)
results = []
for k in [0.001, 0.01, 0.1, 0.5, 1, 2]:
    b = bits_per_char(model, N, test_text, k)
    results.append((b, k))
    print(k, f"{b:.3f}", f"{2 ** b:.1f}")
print("best k:", min(results)[1])
---solution
import math
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    text = f.read()
cut = int(len(text) * 0.9)
train_text, test_text = text[:cut], text[cut:]
V = len(set(text))
N = 4


def train(text, n):
    counts = defaultdict(Counter)
    for i in range(len(text) - n + 1):
        counts[text[i:i + n - 1]][text[i + n - 1]] += 1
    return counts


def bits_per_char(counts, n, text, k):
    total = 0.0
    for i in range(n - 1, len(text)):
        c = counts.get(text[i - n + 1:i], Counter())
        total += -math.log2((c[text[i]] + k) / (sum(c.values()) + k * V))
    return total / (len(text) - n + 1)


model = train(train_text, N)
results = []
for k in [0.001, 0.01, 0.1, 0.5, 1, 2]:
    b = bits_per_char(model, N, test_text, k)
    results.append((b, k))
    print(k, f"{b:.3f}", f"{2 ** b:.1f}")
print("best k:", min(results)[1])
---tests
stdout:
0.001 3.760 13.5
0.01 3.270 9.6
0.1 3.319 10.0
0.5 3.926 15.2
1 4.280 19.4
2 4.635 24.8
best k: 0.01
---hint
Вероятность символа — `(счётчик + k) / (сумма счётчиков контекста + k · V)`. Маленькое `k` слишком уверено в увиденном, большое — размывает всё к равномерному распределению; лучшее — посередине.
````
