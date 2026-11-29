---
id: ai-capstone
title: Итоговый проект: цифры на микроконтроллере
summary: Весь путь модели до устройства — обучение, квантование, проверка целочисленной версии, бюджет памяти, экспорт весов в заголовочный файл Си и код вывода на чистых целых; инструменты для настоящих устройств; что дальше.
---

## План

Соберём всё из ветки в один проект: сеть для цифр, которую можно перенести на микроконтроллер без дробной арифметики.

1. обучить сеть 64 → 32 → 10 (часть 7);
2. квантовать веса в int8, сдвиги в int32, подобрать множитель пересчёта (уроки 12.2–12.3);
3. проверить, что целочисленная версия отвечает так же, и посчитать бюджет памяти (урок 12.1);
4. записать веса в **заголовочный файл Си** — массивы констант, которые компилятор положит во флэш;
5. проверить сам алгоритм вывода «как на устройстве»: на чистых целых числах Python, без NumPy, цикл за циклом — так, как он будет написан на Си.

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)
# 1. training (float, inputs 0..1)
rng = np.random.default_rng(0)
W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, 32)), np.zeros(32)
W2, b2 = rng.normal(0, np.sqrt(2 / 32), (32, 10)), np.zeros(10)
for epoch in range(30):
    order = rng.permutation(len(X_train))
    for start in range(0, len(order), 32):
        idx = order[start:start + 32]
        X = X_train[idx] / 16
        h_pre = X @ W1 + b1
        h = np.maximum(0, h_pre)
        z = h @ W2 + b2
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        dz = (p - np.eye(10)[y_train[idx]]) / len(idx)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= 0.1 * h.T @ dz; b2 -= 0.1 * dz.sum(axis=0)
        W1 -= 0.1 * X.T @ dh; b1 -= 0.1 * dh.sum(axis=0)

# 2. quantization
s_w1, s_w2 = np.abs(W1).max() / 127, np.abs(W2).max() / 127
s_h = np.maximum(0, X_train / 16 @ W1 + b1).max() / 255
W1_q, W2_q = np.round(W1 / s_w1).astype(np.int64), np.round(W2 / s_w2).astype(np.int64)
b1_q = np.round(b1 / (s_w1 / 16)).astype(np.int64)
b2_q = np.round(b2 / (s_h * s_w2)).astype(np.int64)
SHIFT = 24
MULT = round(s_w1 / 16 / s_h * 2 ** SHIFT)

# 3. check and budget
acc1 = X_test.astype(np.int64) @ W1_q + b1_q
h_q = np.clip((np.maximum(0, acc1) * MULT + (1 << (SHIFT - 1))) >> SHIFT, 0, 255)
int_pred = (h_q @ W2_q + b2_q).argmax(axis=1)
float_pred = (np.maximum(0, X_test / 16 @ W1 + b1) @ W2 + b2).argmax(axis=1)
print(f"accuracy: float {(float_pred == y_test).mean():.3f}, integer {(int_pred == y_test).mean():.3f}")
flash = W1_q.size + W2_q.size + 4 * (b1_q.size + b2_q.size) + 4
ram = 64 + 4 * 32 + 32 + 4 * 10
print(f"flash: {flash} bytes of constants; RAM: about {ram} bytes of buffers")

# 4. a C header with the weights
def c_array(name, ctype, values, per_line=16):
    values = [str(int(v)) for v in values]
    lines = [", ".join(values[i:i + per_line]) for i in range(0, len(values), per_line)]
    return f"static const {ctype} {name}[{len(values)}] = {{\n    " + ",\n    ".join(lines) + "\n};"


header = "\n".join([
    "/* digits_net.h: 64-32-10 network, int8 weights (generated). */",
    "#include <stdint.h>",
    f"#define REQUANT_MULT {MULT}",
    f"#define REQUANT_SHIFT {SHIFT}",
    c_array("W1", "int8_t", W1_q.T.ravel()),          # row = one hidden neuron: 64 weights in a row
    c_array("B1", "int32_t", b1_q),
    c_array("W2", "int8_t", W2_q.T.ravel()),
    c_array("B2", "int32_t", b2_q),
])
with open("digits_net.h", "w", encoding="utf-8") as f:
    f.write(header + "\n")
lines = header.splitlines()
print(f"digits_net.h: {len(lines)} lines, {len(header)} characters; the beginning:")
print("\n".join(lines[:6]))


# 5. the inference loop as it will be written in C: plain integers, no NumPy
def mcu_predict(pixels):
    w1, bb1 = [int(v) for v in W1_q.T.ravel()], [int(v) for v in b1_q]
    w2, bb2 = [int(v) for v in W2_q.T.ravel()], [int(v) for v in b2_q]
    hidden = []
    for j in range(32):
        acc = bb1[j]
        for i in range(64):
            acc += pixels[i] * w1[j * 64 + i]
        acc = max(acc, 0)                                         # ReLU
        hidden.append(min((acc * MULT + (1 << (SHIFT - 1))) >> SHIFT, 255))
    best, best_value = 0, None
    for k in range(10):
        acc = bb2[k]
        for j in range(32):
            acc += hidden[j] * w2[k * 32 + j]
        if best_value is None or acc > best_value:
            best, best_value = k, acc
    return best


same = all(mcu_predict([int(v) for v in X_test[i]]) == int_pred[i] for i in range(20))
print("plain-integer loop agrees with NumPy on 20 digits:", same)
```

Программа записала `digits_net.h` и проверила главное: цикл на чистых целых числах — тот самый, что останется написать на Си, — отвечает так же, как целочисленная версия на NumPy, а та почти не отличается от дробной сети. Весь «интеллект» занимает около 2,5 КБ констант во флэш и пару сотен байт оперативной памяти: такую сеть потянет почти любой микроконтроллер. Функция `mcu_predict` почти дословно переводится на Си: `int32_t acc`, два вложенных цикла `for`, `if (acc < 0) acc = 0;` и сдвиг `>>`.

## Настоящие инструменты

Мы прошли путь руками, чтобы понимать каждый шаг. В реальных проектах его делают инструменты:

| Инструмент | Для чего |
|---|---|
| **TensorFlow Lite** / **LiteRT**, **TFLite Micro** | конвертирует модель в int8 и выполняет на телефонах и микроконтроллерах |
| **ONNX** и **ONNX Runtime** | общий формат моделей: экспорт из PyTorch, запуск на разных устройствах |
| **CMSIS-NN** | быстрые int8-ядра свёрток и полносвязных слоёв для Cortex-M |
| **PyTorch: `torch.export`, ExecuTorch** | подготовка моделей PyTorch для мобильных и встраиваемых устройств |
| **OpenCV DNN** на Raspberry Pi | запуск готовых сетей рядом с камерой (часть 4) |

Типичный путь: обучить в PyTorch на компьютере → дистиллировать или проредить → квантовать (с калибровкой на настоящих данных) → экспортировать → **проверить точность уже квантованной модели** на устройстве → измерить скорость, память и энергию.

## Что дальше

Ветка AI пройдена: от массивов NumPy и производных до свёрточных сетей, PyTorch и сети на микроконтроллере. Куда двигаться:

- **язык и трансформеры**: механизм внимания, токены, языковые модели — та же математика (матрицы, softmax, градиенты) в другом устройстве сети;
- **свои данные**: собрать и разметить свой набор — часто это самая трудная и самая полезная часть проекта;
- **железо**: Raspberry Pi с камерой и OpenCV, микроконтроллер с `digits_net.h` — и учебник Си (соседний проект `c-tutorial`) для кода на устройстве.

```quiz
? Что хранится во флэш-памяти микроконтроллера для нашей сети?
+ константы: int8-веса, int32-сдвиги, множитель и сдвиг пересчёта
- обучающие картинки
- код PyTorch
> Около 2,5 КБ.

? Зачем проверять квантованную модель на устройстве, если на компьютере она уже проверена?
+ на устройстве другие данные, арифметика и ограничения; точность и скорость надо подтвердить там, где модель работает
- на компьютере проверка невозможна
- так требует ONNX
> Калибровку тоже делают на данных из реальных условий.

? Что такое ONNX?
+ общий формат моделей, который понимают разные инструменты и устройства
- язык программирования
- оптимизатор
> Экспорт из PyTorch и запуск через ONNX Runtime.

? Почему цикл `mcu_predict` написан без NumPy?
+ чтобы проверить алгоритм в том виде, в каком он будет на Си: только целые числа и простые циклы
- NumPy медленнее
- NumPy не умеет целые числа
> Его почти дословно переносят на Си.
```

## Практика

````task
id: ai-ex-12-c-array
title: Массив для Си
---
В первой строке ввода — имя массива, тип Си (`int8_t`, `int32_t`…) и число значений в строке `k`; во второй — целые значения. Напечатайте объявление в стиле урока: `static const ТИП ИМЯ[N] = {`, затем строки по `k` значений через `, ` с отступом 4 пробела (после строки, кроме последней, — запятая), затем `};`. Последней строкой — `bytes B` (сколько байт займёт массив: 1 байт на `int8_t`/`uint8_t`, 2 — на 16-битные, 4 — на 32-битные).
---starter
name, ctype, k = input().split()
k = int(k)
values = input().split()
---solution
name, ctype, k = input().split()
k = int(k)
values = input().split()
lines = [", ".join(values[i:i + k]) for i in range(0, len(values), k)]
print(f"static const {ctype} {name}[{len(values)}] = {{")
print("    " + ",\n    ".join(lines))
print("};")
width = {"int8_t": 1, "uint8_t": 1, "int16_t": 2, "uint16_t": 2, "int32_t": 4, "uint32_t": 4}[ctype]
print("bytes", width * len(values))
---tests
stdin: W1 int8_t 4\n12 -7 0 127 -127 3 5
stdout:
static const int8_t W1[7] = {
    12, -7, 0, 127,
    -127, 3, 5
};
bytes 7
===
stdin: B1 int32_t 3\n-100 250 7
stdout:
static const int32_t B1[3] = {
    -100, 250, 7
};
bytes 12
---hint
`",\n    ".join(lines)` ставит запятую в конце каждой строки, кроме последней, и отступ перед следующей.
````

````task
id: ai-ex-12-int-net
title: Целочисленный вывод вручную
---
Крошечная сеть 3 → 2 → 2 в целых числах. В первой строке ввода — 6 весов первого слоя (нейрон 0: три веса, затем нейрон 1), во второй — 2 сдвига, в третьей — 4 веса второго слоя (выход 0: два веса, затем выход 1) и 2 сдвига, в четвёртой — множитель `MULT` и сдвиг `SHIFT`, в пятой — вход (3 целых). Посчитайте без NumPy, как `mcu_predict` в уроке: накопитель первого слоя, ReLU, пересчёт `min((acc · MULT + 2^(SHIFT−1)) >> SHIFT, 255)`, второй слой, ответ — номер наибольшего выхода (при равенстве — меньший). Напечатайте `hidden h0 h1`, `outputs o0 o1`, `class C`.
---starter
w1 = [int(v) for v in input().split()]
b1 = [int(v) for v in input().split()]
*w2, c0, c1 = [int(v) for v in input().split()]
mult, shift = map(int, input().split())
x = [int(v) for v in input().split()]
---solution
w1 = [int(v) for v in input().split()]
b1 = [int(v) for v in input().split()]
*w2, c0, c1 = [int(v) for v in input().split()]
mult, shift = map(int, input().split())
x = [int(v) for v in input().split()]
hidden = []
for j in range(2):
    acc = b1[j]
    for i in range(3):
        acc += x[i] * w1[j * 3 + i]
    acc = max(acc, 0)
    hidden.append(min((acc * mult + (1 << (shift - 1))) >> shift, 255))
outputs = []
for k, bias in enumerate((c0, c1)):
    acc = bias
    for j in range(2):
        acc += hidden[j] * w2[k * 2 + j]
    outputs.append(acc)
print("hidden", *hidden)
print("outputs", *outputs)
print("class", 0 if outputs[0] >= outputs[1] else 1)
---tests
stdin: 10 -5 3 -8 6 2\n4 0\n2 -1 -3 5 1 0\n32 8\n12 7 3
stdout:
hidden 12 0
outputs 25 -36
class 0
===
stdin: 1 1 1 -1 -1 -1\n0 0\n1 0 0 1 0 0\n256 8\n5 5 5
stdout:
hidden 15 0
outputs 15 0
class 0
---hint
`(acc · MULT + 2^(SHIFT−1)) >> SHIFT` — умножить на `MULT / 2^SHIFT` с округлением к ближайшему; ReLU — до пересчёта.
````
