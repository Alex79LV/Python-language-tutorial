---
id: ai-probability
title: Вероятность и softmax
summary: Вероятность как доля исходов, среднее и разброс, нормальное распределение; softmax превращает оценки сети в вероятности; кросс-энтропия измеряет ошибку классификатора.
---

## Вероятность — доля исходов

**Вероятность** события — доля случаев, в которых оно происходит, если повторять опыт очень много раз. Проверим на броске двух кубиков: сумма 7 выпадает чаще всего, с вероятностью 6/36 ≈ 0,167.

```python
import numpy as np

rng = np.random.default_rng(1)
rolls = rng.integers(1, 7, size=(100_000, 2))     # 100 000 throws of two dice
sums = rolls.sum(axis=1)
values, counts = np.unique(sums, return_counts=True)
for v, c in zip(values, counts):
    print(f"{v:2}: {c / len(sums):.3f}  {'#' * int(c / len(sums) * 200)}")
print("exact P(7) =", round(6 / 36, 3))
```

Классификатор тоже отвечает вероятностями: «на картинке кошка с вероятностью 0,92». Вероятности всех вариантов неотрицательны и в сумме дают 1.

## Среднее и разброс

**Среднее** (математическое ожидание) — центр данных. **Дисперсия** — средний квадрат отклонения от среднего, а корень из неё — **стандартное отклонение** — показывает типичный разброс в тех же единицах, что и данные.

```python
import numpy as np

heights = np.array([165.0, 172.0, 180.0, 168.0, 175.0, 190.0, 158.0])
mean = heights.mean()
var = np.mean((heights - mean) ** 2)
print(round(float(mean), 2), round(float(var), 2), round(float(np.sqrt(var)), 2))
print(round(float(heights.std()), 2))        # the same with NumPy
```

## Нормальное распределение

Многие величины — рост людей, ошибки измерений, начальные веса нейросети — распределены **нормально**: значения собираются около среднего, а далёкие от него встречаются всё реже. График частот — «колокол». Около 68 % значений лежит в пределах одного стандартного отклонения от среднего, около 95 % — в пределах двух.

```python
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(2)
samples = rng.normal(loc=170, scale=8, size=20_000)      # mean 170, std 8
inside1 = np.mean(np.abs(samples - 170) < 8)
inside2 = np.mean(np.abs(samples - 170) < 16)
print(f"within 1 std: {inside1:.3f}, within 2 std: {inside2:.3f}")

plt.hist(samples, bins=60, density=True, alpha=0.6)
xs = np.linspace(130, 210, 200)
plt.plot(xs, np.exp(-(xs - 170) ** 2 / (2 * 8 ** 2)) / (8 * np.sqrt(2 * np.pi)), color="red")
plt.title("normal distribution: mean 170, std 8")
plt.show()
```

## Softmax: из оценок — вероятности

Последний слой классификатора выдаёт по числу на каждый класс — **оценки** (*logits*), которые могут быть любыми: `[2.0, 1.0, 0.1]`. Функция **softmax** превращает их в вероятности: возводит `e` в степень каждой оценки и делит на сумму.

`softmax(z)ᵢ = e^zᵢ / Σⱼ e^zⱼ`

```python
import numpy as np

def softmax(z):
    e = np.exp(z - z.max())     # subtracting the max does not change the result but avoids overflow
    return e / e.sum()

logits = np.array([2.0, 1.0, 0.1])
p = softmax(logits)
print(p.round(3), round(float(p.sum()), 6))
print(softmax(np.array([1000.0, 999.0])).round(3))   # works thanks to subtracting the max
```

Большая оценка — большая вероятность, порядок сохраняется. Ответ классификатора — класс с наибольшей вероятностью, `argmax`.

> [!NOTE]
> Без вычитания максимума `np.exp(1000)` даёт бесконечность (`inf`), и результат становится `nan`. Вычитание одного и того же числа из всех оценок softmax не меняет — сокращается в дроби, — а числа становятся безопасными.

## Кросс-энтропия: насколько ошибся классификатор

Ошибку классификатора измеряют **кросс-энтропией**: `L = −log(p_правильного)`. Если сеть дала правильному классу вероятность 1, ошибка 0; если 0,5 — около 0,69; если 0,01 — 4,6. Уверенная ошибка наказывается сильно.

```python
import numpy as np

for p_true in (0.99, 0.9, 0.5, 0.1, 0.01):
    print(f"p = {p_true:<5} loss = {-np.log(p_true):.3f}")
```

Обучение классификатора — градиентный спуск по кросс-энтропии: веса меняются так, чтобы вероятность правильного класса росла. Этим мы займёмся в части 7.

```quiz
? Чему равна сумма вероятностей, которые выдаёт softmax?
= 1
> Каждая оценка делится на общую сумму.

? Какая доля нормально распределённых значений лежит в пределах одного стандартного отклонения от среднего?
- около 50 %
+ около 68 %
- около 95 %
> 95 % — в пределах двух стандартных отклонений.

? Зачем в softmax вычитают максимум из оценок?
+ чтобы не было переполнения при больших числах; результат не меняется
- чтобы вероятности стали меньше
- чтобы наибольшая оценка стала нулём в ответе
> e^(z−m) / Σ e^(z−m) = e^z / Σ e^z.

? Сеть дала правильному классу вероятность 0,9, а в другой раз — 0,1. Когда кросс-энтропия больше?
- при 0,9
+ при 0,1
> −log 0,1 ≈ 2,3, а −log 0,9 ≈ 0,1.
```

## Практика

````task
id: ai-ex-2-softmax
title: Softmax и ответ классификатора
---
В первой строке ввода — названия классов, во второй — оценки сети (logits). Напечатайте вероятности softmax, округлённые до 3 знаков (`.round(3)`), а второй строкой — `answer: name p`, где `name` — класс с наибольшей вероятностью, а `p` — его вероятность (3 знака). Не забудьте вычесть максимум перед экспонентой.
---starter
import numpy as np

names = input().split()
z = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

names = input().split()
z = np.array(input().split(), dtype=np.float64)
e = np.exp(z - z.max())
p = e / e.sum()
print(p.round(3))
best = p.argmax()
print("answer:", names[best], round(float(p[best]), 3))
---tests
stdin: cat dog bird\n2.0 1.0 0.1
stdout:
[0.659 0.242 0.099]
answer: cat 0.659
===
stdin: zero one two three\n1000 1003 999 1001
stdout:
[0.041 0.831 0.015 0.112]
answer: one 0.831
---rules
require /\.max\(\)|np\.max\(|max\(z\)/ Subtract the maximum before the exponent.
---hint
`e = np.exp(z - z.max())`, вероятности — `e / e.sum()`; номер наибольшей — `argmax()`.
````

````task
id: ai-ex-2-cross-entropy
title: Средняя ошибка классификатора
---
Классификатор ответил на несколько примеров. В первой строке ввода — число примеров `n`, далее `n` строк: номер правильного класса и вероятности всех классов. Напечатайте:

1. `loss L` — среднюю кросс-энтропию `−log(p_правильного)` по примерам, 4 знака;
2. `accuracy A` — долю примеров, где наибольшая вероятность у правильного класса, 3 знака.
---starter
import numpy as np

n = int(input())
labels = []
rows = []
for _ in range(n):
    label, *probs = input().split()
    labels.append(int(label))
    rows.append(probs)
labels = np.array(labels, dtype=np.int64)
P = np.array(rows, dtype=np.float64)
---solution
import numpy as np

n = int(input())
labels = []
rows = []
for _ in range(n):
    label, *probs = input().split()
    labels.append(int(label))
    rows.append(probs)
labels = np.array(labels, dtype=np.int64)
P = np.array(rows, dtype=np.float64)
p_true = P[np.arange(n), labels]
print("loss", round(float(np.mean(-np.log(p_true))), 4))
print("accuracy", round(float(np.mean(P.argmax(axis=1) == labels)), 3))
---tests
stdin: 3\n0 0.7 0.2 0.1\n2 0.1 0.3 0.6\n1 0.5 0.4 0.1
stdout:
loss 0.5946
accuracy 0.667
===
stdin: 2\n1 0.01 0.99\n0 0.5 0.5
stdout:
loss 0.3516
accuracy 1.0
---hint
`P[np.arange(n), labels]` выбирает из каждой строки вероятность правильного класса (fancy indexing из части 1). Совпадения ответов — `P.argmax(axis=1) == labels`.
````
