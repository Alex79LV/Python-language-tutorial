---
id: ai-tf-block
title: Блок трансформера
summary: Блок — внимание и двухслойная сеть на каждом токене, обе с остаточной связью и нормализацией по слою; LayerNorm на NumPy и чем она отличается от нормализации по пачке; GELU; остаточный поток; стопка блоков, эмбеддинги на входе и выходной слой; подсчёт весов GPT-2 small — 124 миллиона.
---

## Два шага блока

Трансформер — это стопка одинаковых **блоков**. В каждом блоке два шага:

1. **Внимание** (урок AI 15.2) — токены обмениваются информацией: каждый собирает нужное у других.
2. **Сеть прямого распространения** (*feed-forward*, FFN) — двухслойная сеть (урок AI 7.2), применяемая к **каждому токену отдельно** и одинаково: «обдумать» то, что собрано. Скрытый слой обычно вчетверо шире: `d → 4d → d`.

Каждый шаг обёрнут двумя приёмами из сетей для зрения (часть 9):

- **остаточная связь** (*residual*, как в ResNet): `x = x + шаг(x)` — шаг не заменяет вектор токена, а **добавляет** к нему поправку. Градиент идёт по прямому пути сложений сквозь все блоки без затухания (урок AI 14.4);
- **нормализация по слою** (*layer normalization*) перед шагом — держит числа в разумном масштабе.

```text
x = x + Attention(LayerNorm(x))
x = x + FFN(LayerNorm(x))
```

Так устроены GPT-2 и большинство современных моделей (нормализация **перед** шагом, *pre-norm*; в статье 2017 года она стояла после).

## LayerNorm

Нормализация по пачке (урок AI 8.6) нормирует каждый признак по **всем примерам пачки**. Для последовательностей это неудобно: длины разные, а при генерации пример один. **LayerNorm** нормирует каждый вектор токена по **его собственным** координатам: вычесть среднее, разделить на стандартное отклонение, затем умножить на обучаемый `γ` и прибавить `β`:

```python
import numpy as np


def layer_norm(x, gamma, beta, eps=1e-5):
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mean) / np.sqrt(var + eps) * gamma + beta


X = np.array([[1.0, 2.0, 3.0, 6.0],
              [100.0, 100.0, 104.0, 96.0]])
d = X.shape[1]
Y = layer_norm(X, np.ones(d), np.zeros(d))
print(Y.round(3))
print("means:", Y.mean(axis=1).round(6), " stds:", Y.std(axis=1).round(3))
```

Каждая строка теперь со средним 0 и разбросом 1, независимо от того, были в ней единицы или сотни. Токены друг на друга не влияют — пачка не нужна.

## Блок целиком

В FFN трансформеров вместо ReLU обычно **GELU** — гладкая похожая функция: при больших `x` почти `x`, при больших отрицательных почти 0, а около нуля плавно изгибается. Соберём блок на NumPy:

```python
import numpy as np

rng = np.random.default_rng(0)
T, d = 6, 16


def layer_norm(x, eps=1e-5):
    return (x - x.mean(axis=-1, keepdims=True)) / np.sqrt(x.var(axis=-1, keepdims=True) + eps)


def gelu(x):
    return 0.5 * x * (1 + np.tanh(np.sqrt(2 / np.pi) * (x + 0.044715 * x ** 3)))


def init(*shape):
    return rng.normal(0, 0.02, shape)


W = {"q": init(d, d), "k": init(d, d), "v": init(d, d), "o": init(d, d),
     "fc": init(d, 4 * d), "proj": init(4 * d, d)}
causal = np.tril(np.ones((T, T), dtype=bool))


def attention(x, h=2):
    dk = d // h

    def split(M):
        return M.reshape(T, h, dk).transpose(1, 0, 2)

    Q, K, V = split(x @ W["q"]), split(x @ W["k"]), split(x @ W["v"])
    s = np.where(causal, Q @ K.transpose(0, 2, 1) / np.sqrt(dk), -np.inf)
    a = np.exp(s - s.max(axis=-1, keepdims=True))
    a /= a.sum(axis=-1, keepdims=True)
    return (a @ V).transpose(1, 0, 2).reshape(T, d) @ W["o"]


def block(x):
    x = x + attention(layer_norm(x))                     # tokens talk to each other
    x = x + gelu(layer_norm(x) @ W["fc"]) @ W["proj"]    # every token thinks alone
    return x


X = rng.normal(size=(T, d))
Y = block(X)
print("in:", X.shape, " out:", Y.shape)
print("change made by the block:", np.abs(Y - X).mean().round(4), " size of x:", np.abs(X).mean().round(4))
print("gelu:", gelu(np.array([-3.0, -1.0, 0.0, 1.0, 3.0])).round(3))
```

С маленькими начальными весами блок почти ничего не меняет: `x + малая поправка`. Сеть из десятков таких блоков в начале обучения — почти тождественное преобразование, и учится она «добавлять полезное» к этому **остаточному потоку** (*residual stream*). Об этом удобно думать так: вектор токена — общая доска, на которую каждый блок дописывает свои заметки.

## Вся модель

Модель-«писатель» (GPT) целиком:

1. **Вход**: номера токенов → эмбеддинги `E[ids]` + позиции `P[0..T−1]` (уроки AI 13.5, 15.3).
2. **Стопка** из `L` блоков.
3. **Выход**: последний LayerNorm и умножение на матрицу `d × словарь` — логиты следующего токена на **каждой** позиции; часто это та же матрица `E`, транспонированная (*weight tying*) — одна таблица и на входе, и на выходе.

Посчитаем веса GPT-2 small — 12 блоков, `d = 768`, словарь 50 257 токенов, контекст 1024 — и сверим с известным числом 124 миллиона:

```python
def gpt2_params(L=12, d=768, vocab=50257, ctx=1024):
    emb = vocab * d + ctx * d                          # tokens + learned positions
    attn = 4 * d * d + 4 * d                           # Wq, Wk, Wv, Wo with biases
    ffn = d * 4 * d + 4 * d + 4 * d * d + d            # d -> 4d -> d with biases
    norms = 2 * 2 * d                                  # two LayerNorms: gamma and beta
    block = attn + ffn + norms
    final_norm = 2 * d
    return emb + L * block + final_norm, block, emb   # the output matrix is tied to emb


total, block, emb = gpt2_params()
print(f"one block: {block:,}  embeddings: {emb:,}")
print(f"GPT-2 small: {total:,}")
print(f"share of the FFN in a block: {(8 * 768 * 768 + 5 * 768) / block:.0%}")
for L, d in ((24, 1024), (36, 1280), (48, 1600)):
    print(f"L={L}, d={d}: {gpt2_params(L, d)[0] / 1e6:.0f} million")
```

Последние три строки — размеры GPT-2 medium, large и XL: 355 и 774 миллиона и 1,56 миллиарда весов. Две трети весов блока — в FFN, а не во внимании.

```quiz
? Что делает остаточная связь x = x + шаг(x)?
+ шаг добавляет поправку к вектору, а градиент проходит по прямому пути сложений
- заменяет вектор токена результатом шага
- удваивает число весов

? Чем LayerNorm отличается от нормализации по пачке?
+ нормирует каждый вектор токена по его собственным координатам, без пачки
- нормирует по всем примерам пачки
- не имеет обучаемых параметров

? Как применяется сеть прямого распространения в блоке?
+ к каждому токену отдельно и одинаково
- ко всей фразе как к одному вектору
- только к последнему токену

? Где больше весов в блоке GPT-2?
+ в двухслойной сети d → 4d → d
- во внимании
- в нормализации
```

## Практика

````task
id: ai-ex-15-layernorm
title: LayerNorm с параметрами
---
Напишите `layer_norm(x, gamma, beta, eps=1e-5)` для массива любой формы (нормировка по последней оси). Проверьте: после нормализации с `γ = 1, β = 0` средние строк равны 0, а разброс близок к 1; строка из одинаковых чисел даёт нули (а не деление на ноль — для этого `eps`); `γ` и `β` растягивают и сдвигают результат; для массива `(2, 3, 4)` каждая из 6 строк нормирована отдельно.
---starter
import numpy as np


def layer_norm(x, gamma, beta, eps=1e-5):
    pass


x = np.array([[2.0, 4.0, 6.0, 8.0], [5.0, 5.0, 5.0, 5.0]])
y = layer_norm(x, np.ones(4), np.zeros(4))
print(y.round(3))
print(layer_norm(x, np.full(4, 2.0), np.array([0.0, 0.0, 10.0, 10.0]))[0].round(3))
z = np.arange(24, dtype=np.float64).reshape(2, 3, 4) ** 2
out = layer_norm(z, np.ones(4), np.zeros(4))
print(out.shape, np.allclose(out.mean(axis=-1), 0), np.allclose(out.std(axis=-1), 1, atol=1e-3))
---solution
import numpy as np


def layer_norm(x, gamma, beta, eps=1e-5):
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mean) / np.sqrt(var + eps) * gamma + beta


x = np.array([[2.0, 4.0, 6.0, 8.0], [5.0, 5.0, 5.0, 5.0]])
y = layer_norm(x, np.ones(4), np.zeros(4))
print(y.round(3))
print(layer_norm(x, np.full(4, 2.0), np.array([0.0, 0.0, 10.0, 10.0]))[0].round(3))
z = np.arange(24, dtype=np.float64).reshape(2, 3, 4) ** 2
out = layer_norm(z, np.ones(4), np.zeros(4))
print(out.shape, np.allclose(out.mean(axis=-1), 0), np.allclose(out.std(axis=-1), 1, atol=1e-3))
---tests
stdout:
[[-1.342 -0.447  0.447  1.342]
 [ 0.     0.     0.     0.   ]]
[-2.683 -0.894 10.894 12.683]
(2, 3, 4) True True
---hint
Среднее и дисперсия — по `axis=-1` с `keepdims=True`, тогда вычитание и деление сработают для любой формы. Для строки из одинаковых чисел дисперсия 0, и `eps` спасает от деления на ноль.
````

````task
id: ai-ex-15-model-size
title: Модель под бюджет
---
Используя формулу числа весов из урока (`gpt2_params`), найдите для словаря 50 257 и контекста 1024 наибольшее число блоков `L` (от 1 до 100) при `d = 512`, при котором модель помещается в 100 миллионов весов. Затем — сколько это мегабайт в `float32` и в `int8` (урок AI 12.2). Напечатайте также, какую долю весов такой модели занимают эмбеддинги.
---starter
def gpt2_params(L=12, d=768, vocab=50257, ctx=1024):
    emb = vocab * d + ctx * d
    attn = 4 * d * d + 4 * d
    ffn = d * 4 * d + 4 * d + 4 * d * d + d
    norms = 2 * 2 * d
    return emb + L * (attn + ffn + norms) + 2 * d


def max_layers(d, budget):
    pass


L = max_layers(512, 100_000_000)
total = gpt2_params(L, 512)
print(L, f"{total:,}")
print(f"{total * 4 / 2**20:.0f} MB float32, {total / 2**20:.0f} MB int8")
print(f"embeddings: {(50257 * 512 + 1024 * 512) / total:.0%}")
print(max_layers(512, 10_000_000), max_layers(64, 10_000_000))
---solution
def gpt2_params(L=12, d=768, vocab=50257, ctx=1024):
    emb = vocab * d + ctx * d
    attn = 4 * d * d + 4 * d
    ffn = d * 4 * d + 4 * d + 4 * d * d + d
    norms = 2 * 2 * d
    return emb + L * (attn + ffn + norms) + 2 * d


def max_layers(d, budget):
    best = 0
    for L in range(1, 101):
        if gpt2_params(L, d) <= budget:
            best = L
    return best


L = max_layers(512, 100_000_000)
total = gpt2_params(L, 512)
print(L, f"{total:,}")
print(f"{total * 4 / 2**20:.0f} MB float32, {total / 2**20:.0f} MB int8")
print(f"embeddings: {(50257 * 512 + 1024 * 512) / total:.0%}")
print(max_layers(512, 10_000_000), max_layers(64, 10_000_000))
---tests
stdout:
23 98,761,728
377 MB float32, 94 MB int8
embeddings: 27%
0 100
---hint
Перебирайте `L` от 1 до 100 и запоминайте последнее, при котором веса не больше бюджета; если не помещается даже один блок — ответ 0. Эмбеддинги словаря в 50 тысяч токенов сами по себе — десятки миллионов весов.
````
