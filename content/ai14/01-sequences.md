---
id: ai-seq
title: Последовательности
summary: Данные, где важен порядок, — текст, звук, показания датчика; виды задач — один ответ на последовательность, ответ на каждый шаг, последовательность в последовательность; окно фиксированной длины и обычная модель; прогноз ряда по окну, шаг за шагом; почему окна мало — фиксированная длина, веса на каждую позицию, нет памяти.
---

## Порядок важен

Мешок слов (урок AI 13.3) выбрасывал порядок, и «not good» превращалось в «good». Но у многих данных порядок — главное: текст, речь, музыка, показания датчика температуры, курс валют, движение руки на сенсорном экране. Такие данные называют **последовательностями**: `x₁, x₂, …, x_T`, и `x_t` — это вектор признаков в момент `t`.

Задачи с последовательностями бывают разных видов:

| Вид | На входе | На выходе | Пример |
|---|---|---|---|
| много → один | последовательность | один ответ | тональность отзыва, распознать жест |
| много → много (синхронно) | последовательность | ответ на каждом шаге | следующий символ, разметка частей речи |
| последовательность → последовательность | последовательность | другая, другой длины | перевод, пересказ |
| один → много | один вход | последовательность | подпись к картинке |

Языковая модель из урока AI 13.6 — синхронный случай «много → много»: на каждом шаге — вероятности следующего символа.

## Окно и обычная модель

Самый простой способ работать с последовательностью — **окно**: брать последние `k` значений как признаки обычной модели и предсказывать следующее. Для числового ряда окна удобно нарезать `sliding_window_view` (урок AI 3.4). Возьмём ряд «температура за сутки» — синусоида с шумом — и предскажем следующее значение линейной регрессией (урок AI 6.3) по 6 предыдущим:

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.linear_model import LinearRegression

rng = np.random.default_rng(0)
t = np.arange(300)
temp = 15 + 8 * np.sin(2 * np.pi * t / 24) + rng.normal(0, 0.5, t.size)   # 24 hours period

K = 6
windows = sliding_window_view(temp, K + 1)        # every row: K values and the next one
X, y = windows[:, :K], windows[:, K]
print("windows:", X.shape, " targets:", y.shape)

split = 240
model = LinearRegression().fit(X[:split], y[:split])
pred = model.predict(X[split:])
mae = np.abs(pred - y[split:]).mean()
naive = np.abs(X[split:, -1] - y[split:]).mean()        # "the same as the last value"
print(f"window model MAE: {mae:.2f}  naive MAE: {naive:.2f}")
print("weights:", model.coef_.round(2))
```

Модель по окну заметно лучше, чем «завтра как сегодня»: она увидела, куда идёт кривая. Веса — у каждой позиции окна свой: последнее значение важнее всего.

## Прогноз на много шагов

Чтобы заглянуть дальше, предсказанное значение добавляют в окно и предсказывают снова — **авторегрессия**, как при генерации текста (урок AI 13.6):

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.linear_model import LinearRegression

rng = np.random.default_rng(0)
t = np.arange(300)
temp = 15 + 8 * np.sin(2 * np.pi * t / 24) + rng.normal(0, 0.5, t.size)
K = 6
windows = sliding_window_view(temp, K + 1)
model = LinearRegression().fit(windows[:240, :K], windows[:240, K])

window = list(temp[240:240 + K])
forecast = []
for _ in range(24):
    nxt = float(model.predict(np.array([window[-K:]]))[0])
    forecast.append(nxt)
    window.append(nxt)                       # the forecast becomes an input
truth = temp[240 + K:240 + K + 24]
err = np.abs(np.array(forecast) - truth)
for h in (1, 6, 12, 24):
    print(f"{h:2} hours ahead: forecast {forecast[h - 1]:5.1f}  true {truth[h - 1]:5.1f}  error {err[h - 1]:.1f}")
```

На гладкой синусоиде ошибка остаётся маленькой даже на сутки вперёд: модель выучила форму волны. На настоящих данных ошибки обычно копятся — каждый следующий шаг опирается на неточный предыдущий.

## Чего не хватает окну

У окна три ограничения, и все они видны на тексте:

1. **Фиксированная длина.** Смысл фразы может зависеть от слова, сказанного 50 токенов назад, — в окно из 6 оно не попадёт. А окно на 50 токенов — это 50 · словарь признаков.
2. **Свои веса для каждой позиции.** Модель окна учит отдельно, что значит слово «not» на позиции 1, на позиции 2, … Одно и то же знание повторяется `k` раз, и число весов растёт с окном.
3. **Нет памяти.** Всё, что вышло из окна, забыто навсегда.

Посчитаем, сколько весов у простого слоя на окне из one-hot векторов символов (словарь — 54 символа басен, урок AI 13.1, слой на 64 нейрона):

```python
V, H = 54, 64
for k in (3, 10, 50, 200):
    window_layer = k * V * H + H
    print(f"window {k:3}: {window_layer:9,} weights")
rnn = V * H + H * H + H
print(f"recurrent layer: {rnn:,} weights for any length")
```

**Рекуррентная сеть** (урок AI 14.2) решает все три задачи сразу: читает последовательность по одному элементу, применяет на каждом шаге **одни и те же** веса и хранит всё прочитанное в векторе **состояния** — своей памяти. Число её весов не зависит от длины текста.

```quiz
? Какой вид задачи — определить тональность отзыва?
+ много → один
- много → много
- один → много

? Что такое авторегрессия при прогнозе?
+ предсказанное значение добавляется во вход для следующего предсказания
- модель учится на собственных ошибках
- модель предсказывает сразу все шаги вперёд

? Почему число весов модели на окне растёт с длиной окна?
+ у каждой позиции окна свои веса
- окна приходится хранить в памяти
- длинные окна требуют больше слоёв

? Что хранит рекуррентная сеть между шагами?
+ вектор состояния — сжатую память о прочитанном
- всё окно целиком
- только последний входной элемент
```

## Практика

````task
id: ai-ex-14-windows
title: Окна вручную
---
Напишите `make_windows(series, k, horizon=1)` без `sliding_window_view`: `X` — массив всех окон из `k` подряд идущих значений, `y` — значение через `horizon` шагов после конца окна (при `horizon=1` — следующее). Вернуть `(X, y)` как массивы NumPy. Проверьте на коротком ряде и на краевых случаях.
---starter
import numpy as np


def make_windows(series, k, horizon=1):
    pass


s = np.arange(10, 17, dtype=np.int64)
X, y = make_windows(s, 3)
print(X.tolist(), y.tolist())
X, y = make_windows(s, 2, horizon=3)
print(X.tolist(), y.tolist())
X, y = make_windows(s, 6)
print(X.shape, y.tolist())
X, y = make_windows(s, 7)
print(X.shape, y.shape)
---solution
import numpy as np


def make_windows(series, k, horizon=1):
    n = len(series) - k - horizon + 1
    if n <= 0:
        return np.empty((0, k), dtype=series.dtype), np.empty(0, dtype=series.dtype)
    X = np.array([series[i:i + k] for i in range(n)])
    y = np.array([series[i + k + horizon - 1] for i in range(n)])
    return X, y


s = np.arange(10, 17, dtype=np.int64)
X, y = make_windows(s, 3)
print(X.tolist(), y.tolist())
X, y = make_windows(s, 2, horizon=3)
print(X.tolist(), y.tolist())
X, y = make_windows(s, 6)
print(X.shape, y.tolist())
X, y = make_windows(s, 7)
print(X.shape, y.shape)
---tests
stdout:
[[10, 11, 12], [11, 12, 13], [12, 13, 14], [13, 14, 15]] [13, 14, 15, 16]
[[10, 11], [11, 12], [12, 13]] [14, 15, 16]
(1, 6) [16]
(0, 7) (0,)
---rules
forbid /sliding_window_view/ Build the windows yourself.
---hint
Окон всего `len(series) − k − horizon + 1`; окно `i` — `series[i:i + k]`, его ответ — `series[i + k + horizon − 1]`. Если окон нет, верните пустые массивы формы `(0, k)` и `(0,)`.
````

````task
id: ai-ex-14-best-window
title: Длина окна
---
Для ряда из урока (тот же генератор с зерном 0) подберите длину окна `k` из `[1, 2, 3, 6, 12, 24]`: обучите `LinearRegression` на первых 240 окнах ряда (`make_windows` можно взять через `sliding_window_view`) и посчитайте MAE на оставшихся. Напечатайте MAE для каждого `k` (2 знака) и лучшее `k`.
---starter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.linear_model import LinearRegression

rng = np.random.default_rng(0)
t = np.arange(300)
temp = 15 + 8 * np.sin(2 * np.pi * t / 24) + rng.normal(0, 0.5, t.size)


def window_mae(series, k, split=240):
    pass


results = []
for k in [1, 2, 3, 6, 12, 24]:
    mae = window_mae(temp, k)
    results.append((mae, k))
    print(k, f"{mae:.2f}")
print("best k:", min(results)[1])
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.linear_model import LinearRegression

rng = np.random.default_rng(0)
t = np.arange(300)
temp = 15 + 8 * np.sin(2 * np.pi * t / 24) + rng.normal(0, 0.5, t.size)


def window_mae(series, k, split=240):
    w = sliding_window_view(series, k + 1)
    X, y = w[:, :k], w[:, k]
    model = LinearRegression().fit(X[:split], y[:split])
    return float(np.abs(model.predict(X[split:]) - y[split:]).mean())


results = []
for k in [1, 2, 3, 6, 12, 24]:
    mae = window_mae(temp, k)
    results.append((mae, k))
    print(k, f"{mae:.2f}")
print("best k:", min(results)[1])
---tests
stdout:
1 1.47
2 1.00
3 0.78
6 0.58
12 0.45
24 0.45
best k: 12
---hint
Окна длины `k + 1`: первые `k` столбцов — признаки, последний — ответ. Обучение — на первых `split` окнах, проверка — на остальных.
````
