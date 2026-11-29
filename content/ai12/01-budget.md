---
id: ai-budget
title: Сеть на маленьком устройстве
summary: Где работает встраиваемый ИИ; бюджет памяти и вычислений; параметры, байты и умножения со сложением (MAC) полносвязного и свёрточного слоя; свёртка по глубине; уместится ли сеть в микроконтроллер.
---

## ИИ не только в облаке

Распознавание ключевого слова в умной колонке, лица в телефоне, брака на конвейере, жеста на часах — всё это работает **на самом устройстве**, без сервера: быстрее, без интернета и без отправки данных наружу. Устройства очень разные:

| Устройство | Память для данных (RAM) | Память для программы | Вычисления |
|---|---|---|---|
| микроконтроллер (Cortex-M4, ESP32) | сотни килобайт | 1–4 МБ флэш | сотни МГц, без видеокарты |
| Raspberry Pi 4/5 | 1–8 ГБ | карта памяти | 4 ядра ARM, 1,5–2,4 ГГц |
| телефон | несколько ГБ | десятки ГБ | процессор, видеокарта, ускоритель нейросетей |

Для микроконтроллера сеть из части 11 (MobileNetV3, 2,5 миллиона параметров, 10 МБ) слишком велика. Поэтому первый шаг любого встраиваемого проекта — **посчитать бюджет**: сколько памяти занимают веса, сколько — промежуточные результаты, сколько операций нужно на один ответ.

## Что считать

- **Параметры** → память для весов (флэш): число параметров × байт на число (`float32` — 4 байта, `int8` — 1).
- **Активации** → оперативная память: самые большие промежуточные карты, которые нужно держать одновременно.
- **MAC** (*multiply–accumulate*, «умножить и прибавить») — основная операция сети. Полносвязный слой `n → m`: `n·m` MAC. Свёрточный слой: `H'·W'·F·C·k·k` — для каждого места выхода, каждого фильтра — окно `C·k·k`.

```python
def dense(n_in, n_out):
    return {"params": n_in * n_out + n_out, "macs": n_in * n_out, "out": n_out}


def conv(c, f, k, h, w):                       # padding keeps h x w
    return {"params": f * c * k * k + f, "macs": h * w * f * c * k * k, "out": f * h * w}


nets = {
    "dense 64-32-10 (part 7)": [dense(64, 32), dense(32, 10)],
    "CNN 16 filters (part 9)": [conv(1, 16, 3, 8, 8), dense(256, 10)],
    "deeper CNN (part 10)": [conv(1, 32, 3, 8, 8), conv(32, 32, 3, 8, 8), conv(32, 64, 3, 4, 4), dense(256, 10)],
}
for name, layers in nets.items():
    params = sum(l["params"] for l in layers)
    macs = sum(l["macs"] for l in layers)
    largest = max(l["out"] for l in layers)
    print(f"{name:24}: {params:6} params = {params * 4 / 1024:6.1f} KB float32 / {params / 1024:5.1f} KB int8,"
          f" {macs:7} MAC, largest activation {largest} numbers")
```

Все наши сети для цифр легко помещаются даже в микроконтроллер: веса — килобайты, операций — сотни тысяч, а микроконтроллер на 100 МГц делает десятки миллионов MAC в секунду. Глубокая CNN самая точная (урок 10.5), но по вычислениям в сотни раз дороже полносвязной: на батарейке это заметно.

## Свёртка по глубине

Обычная свёртка `C → F` с ядром `k × k` смешивает **все** каналы в каждом окне. В MobileNet (2017) её заменяют двумя дешёвыми шагами — **разделимой по глубине свёрткой** (*depthwise separable*):

1. **по глубине** (*depthwise*): у каждого канала своё ядро `k × k`, каналы не смешиваются — `C·k·k` весов;
2. **точечная** свёртка 1 × 1 (урок 9.2): смешивает каналы — `C·F` весов.

```python
def standard(c, f, k, h, w):
    return f * c * k * k, h * w * f * c * k * k                      # params, MACs (without biases)


def separable(c, f, k, h, w):
    params = c * k * k + c * f
    return params, h * w * c * k * k + h * w * c * f


for c, f, h in ((32, 64, 56), (128, 128, 28), (512, 512, 14)):
    p1, m1 = standard(c, f, 3, h, h)
    p2, m2 = separable(c, f, 3, h, h)
    print(f"{c:3} -> {f:3} channels, {h}x{h}: standard {m1 / 1e6:6.1f} M MAC, separable {m2 / 1e6:5.1f} M MAC,"
          f" {m1 / m2:4.1f} times cheaper")
```

При ядре 3 × 3 выигрыш — почти в 9 раз при той же форме выхода. Точность немного ниже, чем у обычной свёртки, но для телефонов и микроконтроллеров это очень выгодный обмен. Кроме устройства сети, размер можно уменьшить ещё тремя способами — им посвящены следующие уроки: **квантование** (меньше бит на число), **прореживание** (меньше ненулевых весов) и **дистилляция** (маленькая сеть учится у большой).

```quiz
? Сколько байт займут 10 000 весов во float32?
= 40000
> 4 байта на число.

? Что такое MAC?
+ умножение с прибавлением к сумме — основная операция слоя
- число параметров
- размер памяти
> Полносвязный слой n → m — n·m MAC.

? Сколько MAC у полносвязного слоя 256 → 10?
= 2560
> n·m.

? Почему разделимая по глубине свёртка дешевле обычной?
+ пространственная свёртка делается по каждому каналу отдельно, а каналы смешивает дешёвая свёртка 1 × 1
- у неё нет весов
- она работает только с чёрно-белыми картинками
> Выигрыш при ядре 3 × 3 — почти в 9 раз.
```

## Практика

````task
id: ai-ex-12-budget
title: Посчитать бюджет сети
---
В первой строке ввода — бюджет устройства: память для весов в КБ (флэш) и число MAC в секунду; во второй — число слоёв `m`; далее `m` строк: `dense n m` или `conv C F k H W` (отступ сохраняет размер). Напечатайте для каждого слоя `params P macs M`, затем `total params P macs M`, `weights float32 X KB int8 Y KB` (1 КБ = 1024 байта, 1 знак), `fits float32 yes/no`, `fits int8 yes/no` и `inferences per second N` (сколько ответов в секунду при данном числе MAC, целым вниз).
---starter
flash_kb, macs_per_second = map(float, input().split())
m = int(input())
---solution
flash_kb, macs_per_second = map(float, input().split())
m = int(input())
total_p = total_m = 0
for _ in range(m):
    parts = input().split()
    if parts[0] == "dense":
        n, k = map(int, parts[1:])
        p, macs = n * k + k, n * k
    else:
        c, f, k, h, w = map(int, parts[1:])
        p, macs = f * c * k * k + f, h * w * f * c * k * k
    print("params", p, "macs", macs)
    total_p += p
    total_m += macs
print("total params", total_p, "macs", total_m)
f32, i8 = total_p * 4 / 1024, total_p / 1024
print(f"weights float32 {f32:.1f} KB int8 {i8:.1f} KB")
print("fits float32", "yes" if f32 <= flash_kb else "no")
print("fits int8", "yes" if i8 <= flash_kb else "no")
print("inferences per second", int(macs_per_second // total_m))
---tests
stdin: 256 50000000\n2\ndense 64 32\ndense 32 10
stdout:
params 2080 macs 2048
params 330 macs 320
total params 2410 macs 2368
weights float32 9.4 KB int8 2.4 KB
fits float32 yes
fits int8 yes
inferences per second 21114
===
stdin: 100 20000000\n3\nconv 1 32 3 28 28\nconv 32 32 3 28 28\ndense 25088 10
stdout:
params 320 macs 225792
params 9248 macs 7225344
params 250890 macs 250880
total params 260458 macs 7702016
weights float32 1017.4 KB int8 254.4 KB
fits float32 no
fits int8 no
inferences per second 2
---hint
Свёрточный слой: `params = F·C·k·k + F`, `MAC = H·W·F·C·k·k`. Полносвязный: `n·m + m` и `n·m`.
````

````task
id: ai-ex-12-separable
title: Обычная или разделимая
---
В строке ввода — `C F k H W`. Посчитайте параметры (без сдвигов) и MAC обычной свёртки `C → F` с ядром `k × k` на карте `H × W` (отступ сохраняет размер) и разделимой по глубине (по каналу `k × k`, затем 1 × 1). Напечатайте `standard params P macs M`, `separable params P macs M` и `ratio R` — во сколько раз меньше MAC у разделимой (2 знака).
---starter
c, f, k, h, w = map(int, input().split())
---solution
c, f, k, h, w = map(int, input().split())
p1, m1 = f * c * k * k, h * w * f * c * k * k
p2, m2 = c * k * k + c * f, h * w * c * k * k + h * w * c * f
print("standard params", p1, "macs", m1)
print("separable params", p2, "macs", m2)
print("ratio", round(m1 / m2, 2))
---tests
stdin: 32 64 3 56 56
stdout:
standard params 18432 macs 57802752
separable params 2336 macs 7325696
ratio 7.89
===
stdin: 3 16 5 32 32
stdout:
standard params 1200 macs 1228800
separable params 123 macs 125952
ratio 9.76
---hint
Отношение MAC равно `F·k² / (k² + F)` — при большом `F` оно стремится к `k²`.
````
