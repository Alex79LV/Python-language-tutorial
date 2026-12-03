---
id: ai-mini-gpt
title: Мини-GPT
summary: Языковая модель-трансформер целиком — эмбеддинги, позиции, блоки с маской будущего, выходной слой; прямой проход на NumPy и начальная потеря ln V; цикл генерации с окном контекста; обучение на PyTorch на баснях — локально; переобучение на маленьком тексте и ранняя остановка; семейство трансформеров — кодировщики (BERT), декодировщики (GPT), кодировщик-декодировщик (T5), зрение (ViT).
---

## Модель целиком на NumPy

Соберём из уроков AI 15.1–15.4 всю модель-«писатель» и прогоним через неё фразу из басен. Веса пока случайные, поэтому модель ничего не знает, — но устройство уже настоящее, как у GPT:

```python
import numpy as np

with open("tales.txt", encoding="utf-8") as f:
    text = f.read().lower()
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
V, T, d, h, L = len(chars), 32, 32, 4, 2
rng = np.random.default_rng(0)


def init(*shape):
    return rng.normal(0, 0.02, shape)


P = {"tok": init(V, d), "pos": init(T, d),
     "blocks": [{"q": init(d, d), "k": init(d, d), "v": init(d, d), "o": init(d, d),
                 "fc": init(d, 4 * d), "proj": init(4 * d, d)} for _ in range(L)]}


def layer_norm(x):
    return (x - x.mean(axis=-1, keepdims=True)) / np.sqrt(x.var(axis=-1, keepdims=True) + 1e-5)


def gelu(x):
    return 0.5 * x * (1 + np.tanh(np.sqrt(2 / np.pi) * (x + 0.044715 * x ** 3)))


def attention(x, W):
    n, dk = x.shape[0], d // h

    def split(M):
        return M.reshape(n, h, dk).transpose(1, 0, 2)

    Q, K, Vv = split(x @ W["q"]), split(x @ W["k"]), split(x @ W["v"])
    s = Q @ K.transpose(0, 2, 1) / np.sqrt(dk)
    s = np.where(np.tril(np.ones((n, n), dtype=bool)), s, -np.inf)
    a = np.exp(s - s.max(axis=-1, keepdims=True))
    a /= a.sum(axis=-1, keepdims=True)
    return (a @ Vv).transpose(1, 0, 2).reshape(n, d) @ W["o"]


def forward(ids):
    x = P["tok"][ids] + P["pos"][:len(ids)]
    for W in P["blocks"]:
        x = x + attention(layer_norm(x), W)
        x = x + gelu(layer_norm(x) @ W["fc"]) @ W["proj"]
    return layer_norm(x) @ P["tok"].T                  # tied output matrix: (n, V) logits


ids = np.array([stoi[c] for c in text[:T + 1]], dtype=np.int64)
logits = forward(ids[:-1])
z = logits - logits.max(axis=1, keepdims=True)
logp = z - np.log(np.exp(z).sum(axis=1, keepdims=True))
loss = -logp[np.arange(T), ids[1:]].mean()
print("logits:", logits.shape)
print(f"loss {loss:.3f}, ln V = {np.log(V):.3f}")
n_params = P["tok"].size + P["pos"].size + sum(w.size for W in P["blocks"] for w in W.values())
print("weights:", n_params)
```

Одна фраза из 32 символов даёт сразу 32 предсказания — для каждой позиции «какой символ следующий», и маска не даёт подсмотреть ответ. Начальная потеря почти точно равна `ln V`: со случайными маленькими весами модель угадывает равномерно из `V` символов (урок AI 13.6). Обучение должно опустить её ниже.

## Генерация

Генерация — цикл из урока AI 13.6, только вероятности даёт трансформер: подать контекст, взять логиты **последней** позиции, выбрать токен, дописать, повторить. Контекст длиннее `T` обрезают слева — модель знает только `T` позиций:

```python
import numpy as np


def generate(forward, ids, n_new, T, temperature, seed):
    rng = np.random.default_rng(seed)
    ids = list(ids)
    for _ in range(n_new):
        logits = forward(np.array(ids[-T:], dtype=np.int64))[-1] / temperature
        p = np.exp(logits - logits.max())
        ids.append(int(rng.choice(len(p), p=p / p.sum())))
    return ids


# a toy "model": always prefers the next letter of the alphabet
def toy_forward(ids):
    logits = np.full((len(ids), 26), -5.0)
    logits[np.arange(len(ids)), (ids + 1) % 26] = 5.0
    return logits


out = generate(toy_forward, [0], 30, T=8, temperature=1.0, seed=0)
print("".join(chr(97 + i) for i in out))
out = generate(toy_forward, [0], 30, T=8, temperature=3.0, seed=0)
print("".join(chr(97 + i) for i in out))
```

При температуре 1 игрушечная модель почти всегда пишет алфавит по порядку, при 3 — то и дело ошибается. Настоящие модели ускоряют этот цикл **кэшем ключей и значений** (урок AI 15.2): у старых токенов `K` и `V` не меняются, и на каждом шаге считают только новый токен.

## Обучение на PyTorch

Обучать удобнее в PyTorch (часть 10): там есть `nn.MultiheadAttention`, `nn.LayerNorm`, `nn.GELU`, а градиенты считаются сами. Модель — 2 блока, `d = 64`, 4 головы, контекст 64 символа, около 108 тысяч весов. Учим на 90 % басен, остальное — проверка. Только на компьютере с PyTorch, около 20 секунд:

```python local
import torch
from torch import nn

torch.manual_seed(0)
with open("tales.txt", encoding="utf-8") as f:
    text = f.read().lower()
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
data = torch.tensor([stoi[c] for c in text])
cut = int(len(data) * 0.9)
train, val = data[:cut], data[cut:]
V, T, B, D, H, L = len(chars), 64, 32, 64, 4, 2


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(D), nn.LayerNorm(D)
        self.attn = nn.MultiheadAttention(D, H, batch_first=True)
        self.ffn = nn.Sequential(nn.Linear(D, 4 * D), nn.GELU(), nn.Linear(4 * D, D))

    def forward(self, x, mask):
        h = self.ln1(x)
        x = x + self.attn(h, h, h, attn_mask=mask, need_weights=False)[0]
        return x + self.ffn(self.ln2(x))


class MiniGPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok, self.pos = nn.Embedding(V, D), nn.Embedding(T, D)
        self.blocks = nn.ModuleList(Block() for _ in range(L))
        self.ln = nn.LayerNorm(D)
        self.head = nn.Linear(D, V, bias=False)

    def forward(self, idx):
        n = idx.shape[1]
        x = self.tok(idx) + self.pos(torch.arange(n))
        mask = torch.triu(torch.ones(n, n, dtype=torch.bool), 1)     # True = may NOT look
        for block in self.blocks:
            x = block(x, mask)
        return self.head(self.ln(x))


def batch(src):
    starts = torch.randint(0, len(src) - T - 1, (B,))
    return (torch.stack([src[s:s + T] for s in starts]),
            torch.stack([src[s + 1:s + T + 1] for s in starts]))


model = MiniGPT()
print("weights:", sum(p.numel() for p in model.parameters()))
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
for step in range(1, 601):
    x, y = batch(train)
    loss = nn.functional.cross_entropy(model(x).reshape(-1, V), y.reshape(-1))
    opt.zero_grad()
    loss.backward()
    opt.step()
    if step % 150 == 0:
        model.eval()
        with torch.no_grad():
            xv, yv = batch(val)
            val_loss = nn.functional.cross_entropy(model(xv).reshape(-1, V), yv.reshape(-1))
        model.train()
        print(f"step {step}: train {loss.item():.2f}  validation {val_loss.item():.2f}")

model.eval()
with torch.no_grad():
    idx = torch.tensor([[stoi[c] for c in "the fox "]])
    for _ in range(160):
        p = torch.softmax(model(idx[:, -T:])[0, -1] / 0.7, dim=0)
        idx = torch.cat([idx, torch.multinomial(p, 1)[None]], dim=1)
print("".join(chars[i] for i in idx[0].tolist()))
```

В PyTorch маска `attn_mask` устроена наоборот: `True` значит «смотреть **нельзя**», поэтому верхний треугольник — `torch.triu(..., 1)`.

Обратите внимание на две потери. На обучающих кусках потеря быстро падает, а на проверочных — сначала падает, а потом **растёт**: в 7 тысячах символов модель уже к нескольким сотням шагов запоминает басни дословно (урок AI 8.4). Здесь помогла бы ранняя остановка, а по-настоящему — данные: GPT-2 учили примерно на 40 ГБ текста, современные модели — на триллионах токенов. Архитектура та же, что у нас; разница — в масштабе.

## Семейство трансформеров

| Вид | Маска | Чему учат | Примеры | Для чего |
|---|---|---|---|---|
| декодировщик | будущего | предсказывать следующий токен | GPT, Llama, Qwen | генерация текста, чат |
| кодировщик | нет — видит всю фразу | угадывать закрытые слова (`[MASK]`) | BERT | классификация, поиск по смыслу |
| кодировщик-декодировщик | у декодировщика | переводить вход в выход | T5, первый трансформер 2017 года | перевод, пересказ |
| для зрения | нет | классифицировать картинку | ViT | изображения |

**ViT** (*vision transformer*, 2020) режет картинку на квадратики 16 × 16 пикселей, вытягивает каждый в вектор и обращается с ними как с токенами фразы. Нарежем цифру `8 × 8` из `load_digits` (урок AI 7.6) на «токены» 4 × 4:

```python
import numpy as np
from sklearn.datasets import load_digits

img = load_digits().images[0]                      # 8 x 8, the digit 0
patches = img.reshape(2, 4, 2, 4).transpose(0, 2, 1, 3).reshape(4, 16)
print("image:", img.shape, "-> tokens:", patches.shape)
print("token 0 (top left):", patches[0].astype(np.int64).tolist())
back = patches.reshape(2, 2, 4, 4).transpose(0, 2, 1, 3).reshape(8, 8)
print("back to the image:", np.array_equal(back, img))
```

Дальше — линейный слой «16 чисел → `d`», позиции и те же блоки трансформера. Один и тот же механизм работает с текстом, картинками, звуком и кодом: всё, что можно разрезать на токены.

```quiz
? Чему равна начальная потеря языковой модели со случайными маленькими весами?
+ примерно ln V: модель угадывает равномерно из V токенов
- нулю
- единице

? Логиты какой позиции берут на каждом шаге генерации?
+ последней
- первой
- среднее по всем позициям

? Почему проверочная потеря мини-GPT на баснях начала расти?
+ текст крошечный, и модель запоминает обучающие басни дословно
- скорость обучения слишком мала
- маска будущего мешает учиться

? Чем модель-кодировщик вроде BERT отличается от GPT?
+ видит всю фразу без маски будущего и учится угадывать закрытые слова
- у неё нет внимания
- она обрабатывает только картинки
```

## Практика

````task
id: ai-ex-15-patches
title: Картинка на токены
---
Напишите `to_patches(img, p)` — разрезать картинку `(H, W)` на квадратики `p × p` (построчно: слева направо, сверху вниз) и вытянуть каждый в строку; результат — `(H/p · W/p, p·p)`. И обратную `from_patches(patches, H, W, p)`. Если размеры не делятся на `p` — `ValueError` с сообщением `size must be divisible by p`. Проверьте на маленькой матрице и на цифре из `load_digits`.
---starter
import numpy as np
from sklearn.datasets import load_digits


def to_patches(img, p):
    pass


def from_patches(patches, H, W, p):
    pass


img = np.arange(16, dtype=np.int64).reshape(4, 4)
pt = to_patches(img, 2)
print(pt.tolist())
print(np.array_equal(from_patches(pt, 4, 4, 2), img))
digit = load_digits().images[5]
pt = to_patches(digit, 2)
print(pt.shape, np.array_equal(from_patches(pt, 8, 8, 2), digit))
print(to_patches(np.arange(9).reshape(3, 3), 3).tolist())
try:
    to_patches(np.zeros((5, 4)), 2)
except ValueError as e:
    print("ValueError:", e)
---solution
import numpy as np
from sklearn.datasets import load_digits


def to_patches(img, p):
    H, W = img.shape
    if H % p or W % p:
        raise ValueError("size must be divisible by p")
    return img.reshape(H // p, p, W // p, p).transpose(0, 2, 1, 3).reshape(-1, p * p)


def from_patches(patches, H, W, p):
    return patches.reshape(H // p, W // p, p, p).transpose(0, 2, 1, 3).reshape(H, W)


img = np.arange(16, dtype=np.int64).reshape(4, 4)
pt = to_patches(img, 2)
print(pt.tolist())
print(np.array_equal(from_patches(pt, 4, 4, 2), img))
digit = load_digits().images[5]
pt = to_patches(digit, 2)
print(pt.shape, np.array_equal(from_patches(pt, 8, 8, 2), digit))
print(to_patches(np.arange(9).reshape(3, 3), 3).tolist())
try:
    to_patches(np.zeros((5, 4)), 2)
except ValueError as e:
    print("ValueError:", e)
---tests
stdout:
[[0, 1, 4, 5], [2, 3, 6, 7], [8, 9, 12, 13], [10, 11, 14, 15]]
True
(16, 4) True
[[0, 1, 2, 3, 4, 5, 6, 7, 8]]
ValueError: size must be divisible by p
---hint
`reshape(H/p, p, W/p, p)` выделяет номер квадратика по строкам и столбцам и позицию внутри; `transpose(0, 2, 1, 3)` ставит рядом номера квадратиков, затем всё вытягивается. Обратно — те же шаги в обратном порядке.
````

````task
id: ai-ex-15-next-token
title: Потеря на всех позициях
---
Дано: логиты модели формы `(T, V)` для фразы и сама фраза из `T + 1` токенов. Напишите `lm_loss(logits, ids)` — средняя кросс-энтропия «позиция `t` предсказывает токен `t + 1`» (устойчивый log-softmax) и `accuracy(logits, ids)` — доля позиций, где самый большой логит у правильного токена. Проверьте на логитах, которые знают ответ, на равномерных (потеря `ln V`) и на «уверенно неправильных».
---starter
import numpy as np


def lm_loss(logits, ids):
    pass


def accuracy(logits, ids):
    pass


ids = np.array([2, 0, 3, 1, 1], dtype=np.int64)
T, V = 4, 5
perfect = np.full((T, V), -10.0)
perfect[np.arange(T), ids[1:]] = 10.0
uniform = np.zeros((T, V))
wrong = np.full((T, V), 0.0)
wrong[np.arange(T), (ids[1:] + 1) % V] = 8.0
for name, lg in (("perfect", perfect), ("uniform", uniform), ("wrong", wrong)):
    print(f"{name:8} loss {lm_loss(lg, ids):.4f}  accuracy {accuracy(lg, ids):.2f}")
print(round(float(np.log(V)), 4))
---solution
import numpy as np


def lm_loss(logits, ids):
    z = logits - logits.max(axis=1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(axis=1, keepdims=True))
    T = logits.shape[0]
    return float(-logp[np.arange(T), ids[1:T + 1]].mean())


def accuracy(logits, ids):
    T = logits.shape[0]
    return float((logits.argmax(axis=1) == ids[1:T + 1]).mean())


ids = np.array([2, 0, 3, 1, 1], dtype=np.int64)
T, V = 4, 5
perfect = np.full((T, V), -10.0)
perfect[np.arange(T), ids[1:]] = 10.0
uniform = np.zeros((T, V))
wrong = np.full((T, V), 0.0)
wrong[np.arange(T), (ids[1:] + 1) % V] = 8.0
for name, lg in (("perfect", perfect), ("uniform", uniform), ("wrong", wrong)):
    print(f"{name:8} loss {lm_loss(lg, ids):.4f}  accuracy {accuracy(lg, ids):.2f}")
print(round(float(np.log(V)), 4))
---tests
stdout:
perfect  loss 0.0000  accuracy 1.00
uniform  loss 1.6094  accuracy 0.25
wrong    loss 8.0013  accuracy 0.00
1.6094
---hint
Цели — `ids[1:]`: позиция `t` отвечает за токен `t + 1`. Log-softmax: вычесть максимум строки, затем логарифм суммы экспонент. При равномерных логитах `argmax` берёт индекс 0 — совпадение возможно случайно.
````
