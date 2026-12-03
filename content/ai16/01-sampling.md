---
id: ai-llm-sampling
title: Как модель выбирает слово
summary: Модель выдаёт распределение, а текст получается выбором; жадный выбор и его повторы; температура; top-k — только k лучших; top-p (ядро) — наименьший набор с суммой вероятностей p; штраф за повтор; порядок шагов в настоящих моделях; что значат настройки temperature и top_p у языковых моделей.
---

## Распределение и выбор

Языковая модель (уроки AI 13.6, 15.5) на каждом шаге выдаёт не слово, а **распределение** вероятностей по всему словарю. Текст получается, когда из распределения **выбирают** один токен — это делает уже не нейросеть, а небольшой алгоритм вокруг неё (*decoding*, *sampling*). От него сильно зависит, каким будет текст: скучным и повторяющимся или живым, но с ошибками.

Возьмём распределение после слов «The fox saw a …» (числа придуманы, но похожи на настоящие):

```python
import numpy as np

words = ["crow", "bird", "tree", "grape", "mouse", "cloud", "piano", "sock"]
probs = np.array([0.40, 0.20, 0.15, 0.10, 0.08, 0.04, 0.02, 0.01])
probs /= probs.sum()
for w, p in zip(words, probs):
    print(f"{w:6} {p:.3f} " + "#" * int(p * 60))
```

## Жадный выбор

Самое простое — всегда брать самый вероятный токен (`argmax`). Ответ получается одинаковым при каждом запуске, но текст быстро **зацикливается**: стоит модели один раз написать фразу, и самым вероятным продолжением становится её же повтор. Проверим на модели из урока AI 13.6 — словах басен:

```python
import re
from collections import Counter, defaultdict

with open("tales.txt", encoding="utf-8") as f:
    tokens = re.findall(r"[a-z']+|[.,]", f.read().lower())
counts = defaultdict(Counter)
for a, b in zip(tokens, tokens[1:]):
    counts[a][b] += 1

word, out = "the", ["the"]
for _ in range(24):
    word = counts[word].most_common(1)[0][0]          # greedy: always the most likely
    out.append(word)
print(" ".join(out))
```

## Температура, top-k, top-p

**Температура** (урок AI 13.6) делит логиты на `T` перед softmax: меньше 1 — распределение острее, больше 1 — площе. Но даже при умеренной температуре иногда выпадает совсем неуместный токен из «хвоста»: `piano` с вероятностью 2 % на длинном тексте выпадет много раз. Хвост обрезают:

- **top-k**: оставить только `k` самых вероятных токенов и перенормировать;
- **top-p** (*nucleus sampling*, «ядро»; Хольцман и др., 2019): оставить **наименьший** набор лучших токенов, сумма вероятностей которых не меньше `p`. Если модель уверена, в ядро попадут один-два токена, если сомневается — много: размер набора подстраивается сам.

```python
import numpy as np

words = ["crow", "bird", "tree", "grape", "mouse", "cloud", "piano", "sock"]
probs = np.array([0.40, 0.20, 0.15, 0.10, 0.08, 0.04, 0.02, 0.01])
probs /= probs.sum()


def with_temperature(p, t):
    logits = np.log(p) / t
    e = np.exp(logits - logits.max())
    return e / e.sum()


def top_k(p, k):
    keep = np.argsort(-p, kind="stable")[:k]
    out = np.zeros_like(p)
    out[keep] = p[keep]
    return out / out.sum()


def top_p(p, threshold):
    order = np.argsort(-p, kind="stable")
    cumulative = np.cumsum(p[order])
    n = int(np.searchsorted(cumulative, threshold) + 1)     # the smallest prefix with sum >= threshold
    out = np.zeros_like(p)
    out[order[:n]] = p[order[:n]]
    return out / out.sum()


for name, q in (("T=0.5", with_temperature(probs, 0.5)), ("T=1.5", with_temperature(probs, 1.5)),
                ("top-k 3", top_k(probs, 3)), ("top-p 0.8", top_p(probs, 0.8))):
    kept = [w for w, x in zip(words, q) if x > 0.001]
    print(f"{name:9} {q.round(2)}  {len(kept)} words")
```

Температура только меняет форму распределения — хвост остаётся. top-k и top-p его **отрезают**: `piano` и `sock` больше не выпадут никогда.

## Всё вместе

В настоящих моделях шаги идут друг за другом: логиты → **штраф за повтор** (уменьшить логиты уже встречавшихся токенов) → температура → top-k / top-p → случайный выбор. Попробуем на модели басен:

```python
import re
from collections import Counter, defaultdict
import numpy as np

with open("tales.txt", encoding="utf-8") as f:
    tokens = re.findall(r"[a-z']+|[.,]", f.read().lower())
vocab = sorted(set(tokens))
idx = {w: i for i, w in enumerate(vocab)}
counts = defaultdict(Counter)
for a, b in zip(tokens, tokens[1:]):
    counts[a][b] += 1


def next_probs(word):
    p = np.full(len(vocab), 1e-6)                     # a tiny chance for any word
    for w, c in counts[word].items():
        p[idx[w]] += c
    return p / p.sum()


def sample(start, n, temperature=1.0, top_p=1.0, repeat_penalty=1.0, seed=0):
    rng = np.random.default_rng(seed)
    out = [start]
    for _ in range(n):
        logits = np.log(next_probs(out[-1]))
        for w in set(out[-8:]):                       # penalise words of the last 8 steps
            logits[idx[w]] -= np.log(repeat_penalty)
        logits /= temperature
        p = np.exp(logits - logits.max())
        p /= p.sum()
        order = np.argsort(-p, kind="stable")
        n_keep = int(np.searchsorted(np.cumsum(p[order]), top_p) + 1)
        keep = order[:n_keep]
        q = p[keep] / p[keep].sum()
        out.append(vocab[int(rng.choice(keep, p=q))])
    return " ".join(out)


print("cold   :", sample("the", 20, temperature=0.3))
print("hot    :", sample("the", 20, temperature=2.0))
print("top-p  :", sample("the", 20, temperature=1.0, top_p=0.7))
print("penalty:", sample("the", 20, temperature=0.3, repeat_penalty=5.0))
```

Холодный выбор держится за самые частые пары и повторяет обороты («the town mouse» — дважды), горячий чаще сворачивает в неожиданные места («the golden grew warm coat»), а штраф за повтор не даёт словам из последних восьми шагов вернуться. Умнее модель от этого не становится: она по-прежнему знает только пары слов, — выбор лишь меняет, как она распоряжается своими вероятностями.

У чат-моделей эти ручки так и называются: `temperature` (обычно 0,2–1), `top_p` (0,9–0,95), `top_k`, `repeat_penalty`, `seed` — зерно случайности. Для кода и фактов берут низкую температуру, для придумывания историй — повыше. Температура 0 — это жадный выбор.

```quiz
? Чем плох жадный выбор самого вероятного токена?
+ текст однообразен и часто зацикливается
- он работает слишком медленно
- он даёт разный ответ при каждом запуске

? Что делает top-p (nucleus sampling)?
+ оставляет наименьший набор лучших токенов с суммой вероятностей не меньше p
- оставляет ровно p токенов
- умножает вероятности на p

? Чем top-k и top-p отличаются от температуры?
+ они отрезают маловероятный хвост, а температура только меняет форму распределения
- они делают выбор детерминированным
- ничем, это синонимы

? Какую температуру лучше взять для ответа на вопрос о фактах?
+ низкую
- высокую
- больше 2
```

## Практика

````task
id: ai-ex-16-top-p
title: Ядро распределения
---
Напишите `nucleus(probs, p)` — индексы токенов, попавших в ядро (наименьший набор самых вероятных, сумма вероятностей которых не меньше `p`), в порядке убывания вероятности; при равных вероятностях раньше идёт меньший индекс. Числа сравнивайте с допуском: сумма считается достигшей `p`, если она не меньше `p − 1e-9`. Напечатайте ядра для нескольких распределений.
---starter
import numpy as np


def nucleus(probs, p):
    pass


a = np.array([0.1, 0.5, 0.2, 0.15, 0.05])
for p in (0.3, 0.5, 0.7, 0.85, 0.9, 1.0):
    print(p, nucleus(a, p))
print(nucleus(np.full(4, 0.25), 0.5))
print(nucleus(np.array([1.0, 0.0, 0.0]), 0.99))
---solution
import numpy as np


def nucleus(probs, p):
    order = sorted(range(len(probs)), key=lambda i: (-probs[i], i))
    total = 0.0
    kept = []
    for i in order:
        kept.append(i)
        total += probs[i]
        if total >= p - 1e-9:
            break
    return kept


a = np.array([0.1, 0.5, 0.2, 0.15, 0.05])
for p in (0.3, 0.5, 0.7, 0.85, 0.9, 1.0):
    print(p, nucleus(a, p))
print(nucleus(np.full(4, 0.25), 0.5))
print(nucleus(np.array([1.0, 0.0, 0.0]), 0.99))
---tests
stdout:
0.3 [1]
0.5 [1]
0.7 [1, 2]
0.85 [1, 2, 3]
0.9 [1, 2, 3, 0]
1.0 [1, 2, 3, 0, 4]
[0, 1]
[0]
---hint
Отсортируйте индексы по ключу `(−вероятность, индекс)` и набирайте их по одному, пока сумма не достигнет `p`. Допуск нужен, потому что `0.5 + 0.2` в дробных числах может оказаться чуть меньше `0.7`.
````

````task
id: ai-ex-16-penalty
title: Штраф за повтор
---
Напишите `apply_penalty(logits, history, penalty)` — копию логитов, где у каждого токена, который есть в `history`, логит уменьшен: положительный делится на `penalty`, отрицательный — умножается на `penalty` (так делает, например, библиотека Hugging Face transformers; иначе отрицательный логит от деления стал бы ближе к нулю, то есть вероятнее). Каждый токен штрафуется один раз, сколько бы раз он ни встречался. Напечатайте результаты и вероятности softmax до и после.
---starter
import numpy as np


def apply_penalty(logits, history, penalty):
    pass


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


logits = np.array([2.0, 1.0, -1.0, 0.5])
out = apply_penalty(logits, [0, 0, 2], 2.0)
print(out.tolist(), logits.tolist())
print(softmax(logits).round(3), softmax(out).round(3))
print(apply_penalty(logits, [], 3.0).tolist())
print(apply_penalty(np.array([0.0, -2.0]), [0, 1], 1.5).tolist())
---solution
import numpy as np


def apply_penalty(logits, history, penalty):
    out = logits.copy()
    for t in set(history):
        out[t] = out[t] / penalty if out[t] > 0 else out[t] * penalty
    return out


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


logits = np.array([2.0, 1.0, -1.0, 0.5])
out = apply_penalty(logits, [0, 0, 2], 2.0)
print(out.tolist(), logits.tolist())
print(softmax(logits).round(3), softmax(out).round(3))
print(apply_penalty(logits, [], 3.0).tolist())
print(apply_penalty(np.array([0.0, -2.0]), [0, 1], 1.5).tolist())
---tests
stdout:
[1.0, 1.0, -2.0, 0.5] [2.0, 1.0, -1.0, 0.5]
[0.609 0.224 0.03  0.136] [0.376 0.376 0.019 0.228]
[2.0, 1.0, -1.0, 0.5]
[0.0, -3.0]
---hint
`set(history)` — каждый токен один раз. Не меняйте исходный массив: работайте с `logits.copy()`. Логит 0 при умножении остаётся 0.
````
