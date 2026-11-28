---
id: ai-noise
title: Шум и сглаживающие фильтры
summary: Гауссов шум и шум «соль и перец», сравнение изображений по MSE и PSNR, фильтр среднего, гауссов и медианный — какой против какого шума.
---

## Откуда шум

Датчик камеры при плохом освещении, сжатие, передача по каналу связи — всё это добавляет к снимку **шум**: случайные отклонения яркости. Два типичных вида:

- **гауссов шум** — каждый пиксель немного сдвинут на случайную величину с нормальным распределением (часть 2);
- **«соль и перец»** — отдельные пиксели целиком выбиты в белый или чёрный (битые пиксели, ошибки передачи).

Смоделируем оба на снимке. Генератор с зерном даёт одинаковый шум при каждом запуске:

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

rng = np.random.default_rng(7)
gray = np.asarray(Image.open("flower.png").convert("L")).astype(np.float64)[100:300, 200:450]

gaussian = np.clip(gray + rng.normal(0, 20, gray.shape), 0, 255)

salt_pepper = gray.copy()
r = rng.random(gray.shape)
salt_pepper[r < 0.05] = 0          # 5 % pepper
salt_pepper[r > 0.95] = 255        # 5 % salt

fig, axes = plt.subplots(1, 3, figsize=(10, 2.8))
for ax, image, title in zip(axes, (gray, gaussian, salt_pepper), ("clean", "gaussian noise", "salt and pepper")):
    ax.imshow(image, cmap="gray", vmin=0, vmax=255)
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

## Насколько изображения похожи: MSE и PSNR

Чтобы сравнивать фильтры, нужна мера отличия от чистого снимка. **MSE** — средний квадрат разности пикселей (та же формула, что у ошибки модели в части 2). Для изображений её часто переводят в **PSNR** — отношение пикового сигнала к шуму в децибелах: `PSNR = 10·log10(255² / MSE)`. Чем PSNR больше, тем ближе к оригиналу; 20 дБ — заметный шум, 30–40 дБ — почти незаметный.

```python
import numpy as np

def mse(a, b):
    return np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)

def psnr(a, b):
    return 10 * np.log10(255 ** 2 / mse(a, b))

clean = np.array([[100, 100], [100, 100]])
noisy = np.array([[110, 90], [100, 100]])
print(round(float(mse(clean, noisy)), 2), round(float(psnr(clean, noisy)), 2))
```

## Среднее, Гаусс, медиана

Фильтр среднего и гауссов фильтр из прошлого урока усредняют окрестность — шум гасится, но вместе с ним размываются границы. **Медианный** фильтр устроен иначе: новый пиксель — **медиана** значений окна (середина отсортированного списка). Один выбитый пиксель среди восьми нормальных на медиану почти не влияет, поэтому «соль и перец» медиана убирает почти полностью, не размывая края.

```python
import numpy as np

window = np.array([100, 102, 98, 101, 255, 99, 100, 103, 97])   # one "salt" pixel
print("mean:", round(float(window.mean()), 1), " median:", np.median(window))
```

Сравним три фильтра на двух видах шума:

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

def windows(img, size):
    p = size // 2
    return sliding_window_view(np.pad(img, p, mode="edge"), (size, size))

def mean_filter(img, size=3):
    return windows(img, size).mean(axis=(2, 3))

def gauss_filter(img, size=3, sigma=1.0):
    ax = np.arange(size) - size // 2
    g = np.exp(-ax ** 2 / (2 * sigma ** 2))
    k = np.outer(g, g) / np.outer(g, g).sum()
    return np.einsum("ijkl,kl->ij", windows(img, size), k)

def median_filter(img, size=3):
    return np.median(windows(img, size), axis=(2, 3))

def psnr(a, b):
    return 10 * np.log10(255 ** 2 / np.mean((a - b) ** 2))

rng = np.random.default_rng(7)
clean = np.asarray(Image.open("flower.png").convert("L")).astype(np.float64)[100:300, 200:450]
noisy = {"gaussian": np.clip(clean + rng.normal(0, 20, clean.shape), 0, 255)}
sp = clean.copy()
r = rng.random(clean.shape)
sp[r < 0.05], sp[r > 0.95] = 0, 255
noisy["salt-pepper"] = sp

print(f"{'noise':12} {'noisy':>7} {'mean':>7} {'gauss':>7} {'median':>7}   (PSNR, dB)")
for name, img in noisy.items():
    scores = [psnr(clean, f(img)) for f in (lambda x: x, mean_filter, gauss_filter, median_filter)]
    print(f"{name:12} " + " ".join(f"{s:7.2f}" for s in scores))
```

Медиана выигрывает у «соли и перца», а на гауссовом шуме все три фильтра близки. Цена медианы — скорость: сортировка окна дороже суммы.

```quiz
? Какой фильтр лучше всего убирает шум «соль и перец»?
- фильтр среднего
- гауссов
+ медианный
> Одиночные выбросы почти не влияют на медиану окна.

? Как изменится PSNR, если изображение стало ближе к оригиналу?
+ вырастет
- уменьшится
- не изменится
> PSNR = 10·log10(255²/MSE): меньше MSE — больше PSNR.

? Чему равна медиана чисел 3, 100, 5, 4, 2?
= 4
> Отсортируем: 2, 3, 4, 5, 100 — середина 4.

? Почему фильтры среднего размывают границы?
+ на границе окно захватывает пиксели обеих сторон и усредняет их
- они уменьшают размер снимка
- они меняют цвет
> Резкий перепад превращается в плавный переход.
```

## Практика

````task
id: ai-ex-3-median
title: Медианный фильтр
---
В первой строке ввода — размеры картинки `h w`, далее `h` строк по `w` целых чисел. Примените медианный фильтр 3 × 3 с дополнением повторением краёв (`np.pad(…, 1, mode="edge")`). Напечатайте результат как целые числа (`astype(np.int64)`).
---starter
import numpy as np

h, w = map(int, input().split())
image = np.array([input().split() for _ in range(h)], dtype=np.int64)
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

h, w = map(int, input().split())
image = np.array([input().split() for _ in range(h)], dtype=np.int64)
windows = sliding_window_view(np.pad(image, 1, mode="edge"), (3, 3))
print(np.median(windows, axis=(2, 3)).astype(np.int64))
---tests
stdin: 3 3\n10 10 10\n10 255 10\n10 10 10
stdout:
[[10 10 10]
 [10 10 10]
 [10 10 10]]
===
stdin: 4 5\n0 0 0 9 9\n0 0 0 9 9\n0 255 0 9 9\n0 0 0 9 0
stdout:
[[0 0 0 9 9]
 [0 0 0 9 9]
 [0 0 0 9 9]
 [0 0 0 0 9]]
---hint
Окна 3 × 3 всех пикселей — `sliding_window_view` по дополненной картинке; медиана по осям `(2, 3)`.
````

````task
id: ai-ex-3-psnr
title: Сравнение изображений
---
Сравните зашумлённый снимок с оригиналом. В первой строке ввода — размеры `h w`, далее `h` строк оригинала и `h` строк зашумлённой версии. Напечатайте `mse M psnr P` (по 3 знака). Если изображения одинаковые, вместо PSNR напечатайте `inf`.
---starter
import numpy as np

h, w = map(int, input().split())
clean = np.array([input().split() for _ in range(h)], dtype=np.float64)
noisy = np.array([input().split() for _ in range(h)], dtype=np.float64)
---solution
import numpy as np

h, w = map(int, input().split())
clean = np.array([input().split() for _ in range(h)], dtype=np.float64)
noisy = np.array([input().split() for _ in range(h)], dtype=np.float64)
m = float(np.mean((clean - noisy) ** 2))
p = "inf" if m == 0 else round(10 * np.log10(255 ** 2 / m), 3)
print("mse", round(m, 3), "psnr", p)
---tests
stdin: 2 2\n100 100\n100 100\n110 90\n100 100
stdout:
mse 50.0 psnr 31.141
===
stdin: 1 3\n0 128 255\n0 128 255
stdout:
mse 0.0 psnr inf
===
stdin: 2 3\n10 20 30\n40 50 60\n12 18 30\n40 55 61
stdout:
mse 5.667 psnr 40.598
---hint
MSE — `np.mean((a - b) ** 2)`; PSNR — `10 * np.log10(255 ** 2 / mse)`. Деление на ноль при одинаковых картинках нужно обойти условием.
````
