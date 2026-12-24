---
id: ai-ind-codes
title: Метки и коды
summary: Метки ArUco — номер и четыре точных угла; как устроена метка и почему она терпит ошибку чтения; QR-код — данные с запасом прочности; штрихкод EAN-13 и контрольная цифра; что выбрать для станка и почему прочитанному коду нельзя верить вслепую.
---

## Подсказки для камеры

Узнавать деталь по виду трудно, а прочитать на ней номер — легко, если номер **нарисован для машины**. Три самых ходовых рисунка:

| Рисунок | Что хранит | Где нужен |
|---|---|---|
| **Метка ArUco** | маленький номер, зато точное положение углов | «где это?» — паллета, приспособление, робот |
| **QR-код**, DataMatrix | текст: номер детали, партия, ссылка | «что это?» — маркировка изделия |
| **Штрихкод** (EAN-13, Code 128) | номер | товары, склад |

## ArUco: номер и четыре угла

На `part.png` деталь лежит в приспособлении, по углам которого наклеены четыре метки. Найдём их:

```python
import cv2

img = cv2.imread("part.png", cv2.IMREAD_GRAYSCALE)
dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
corners, ids, rejected = cv2.aruco.ArucoDetector(dictionary).detectMarkers(img)

for number, quad in sorted(zip(ids.ravel().tolist(), corners), key=lambda pair: pair[0]):
    x, y = quad[0].mean(axis=0)                     # quad: (1, 4, 2) - four corners, clockwise from top left
    print(f"marker {number}: centre ({x:.0f}, {y:.0f}), top left corner {quad[0, 0].round().astype(int).tolist()}")
```

`DICT_4X4_50` — **словарь**: 50 меток с рисунком 4 × 4 клетки. Печатать и искать надо метки одного словаря. Первый угол — всегда левый верхний угол **самой метки**, как бы её ни повернули: поэтому метка сообщает не только место, но и поворот.

## Как прочитать метку

Метка — это чёрная рамка и внутри 16 белых или чёрных клеток. Номеров всего 50, а рисунков из 16 клеток — 65 536: метки словаря подобраны так, чтобы сильно отличаться друг от друга во всех поворотах. Поэтому одну испорченную клетку можно простить: ближайшая метка всё равно одна. «Сколько клеток не совпало» — расстояние Хэмминга из урока [ORB](#/l/ai-orb):

```python
import numpy as np
import cv2

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)


def cells(number):
    """The 4 x 4 pattern of a marker: 1 is white, 0 is black."""
    return (cv2.aruco.generateImageMarker(dictionary, number, 6)[1:5, 1:5] > 0).astype(int)


seen = np.rot90(cells(17)).copy()                  # the marker is turned...
seen[2, 1] ^= 1                                    # ...and one cell is dirty
print(seen)

matches = []
for number in range(50):
    for turn in range(4):
        matches.append((int((np.rot90(cells(number), turn) != seen).sum()), number, turn))
matches.sort()
print("best:  wrong cells {}, marker {}, quarter turns {}".format(*matches[0]))
print("second: wrong cells {}, marker {}, quarter turns {}".format(*matches[1]))
```

Лучшая и вторая догадки далеко друг от друга — ответу можно верить. Детектор OpenCV делает то же самое, а до этого находит чёрные четырёхугольники порогом и контурами.

## QR-код

QR-код хранит текст и **избыточные** данные для исправления ошибок: часть рисунка может быть заляпана, а код всё равно прочтётся. OpenCV умеет и рисовать, и читать такие коды:

```python
import numpy as np
import cv2

code = cv2.QRCodeEncoder.create().encode("PART-0042;BATCH 7")
code = cv2.resize(code, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST)
code = cv2.copyMakeBorder(code, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)   # the quiet zone
size = code.shape[0]
detector = cv2.QRCodeDetector()


def read(image):
    text, points, _ = detector.detectAndDecode(image)
    return repr(text) if text else "not read"


turn = cv2.getRotationMatrix2D((size / 2, size / 2), 25, 0.8)
turned = cv2.warpAffine(code, turn, (size, size), borderValue=255)
print("clean:         ", read(code))
print("turned by 25:  ", read(turned))

for spot in (12, 60):
    dirty = code.copy()
    middle = size // 2 + 10
    cv2.rectangle(dirty, (middle, middle), (middle + spot, middle + spot), 0, -1)
    print(f"spot {spot:2} px:    ", read(dirty))
```

Маленькое пятно код пережил, большое — нет. И в этом его главное достоинство: испорченный код **не читается**, а не читается неправильно. Белое поле вокруг (*quiet zone*) — часть кода: без него детектор не найдёт границу.

## Штрихкод и контрольная цифра

В EAN-13 исправления ошибок нет, зато есть **контрольная цифра** — последняя. Цифры складывают с весами 1, 3, 1, 3…, и сумма вместе с контрольной должна делиться на 10:

```python
def check_digit(first12):
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return (10 - total % 10) % 10


code = "460123456789"
print("full code:", code + str(check_digit(code)))

correct = code + str(check_digit(code))
caught = 0
for position in range(13):                       # spoil every digit in every possible way
    for digit in "0123456789":
        if digit != correct[position]:
            spoiled = correct[:position] + digit + correct[position + 1:]
            caught += check_digit(spoiled[:12]) != int(spoiled[12])
print("single digit mistakes caught:", caught, "of", 13 * 9)
```

Ошибку в одной цифре контрольная сумма ловит всегда, а вот перестановку соседних цифр — не всегда: если они отличаются на 5, сумма не изменится по модулю 10 (проверьте в задаче).

> [!WARNING]
> Код — это **ввод извне**, как строка от пользователя. Прочитанный текст сверяют со списком допустимых номеров, прежде чем станок что-то сделает: наклейку могли перепутать, а в QR-код можно записать что угодно.

Бывает, что кода нет, а есть только текст на шильдике. Тогда нужно распознавание текста (**OCR**): готовые программы (Tesseract) или нейросеть. Для своей маркировки оно хуже кода: ошибается чаще и не знает, что ошиблось.

```quiz
? Нужно узнать, где лежит паллета и как она повёрнута. Что наклеить?
+ метку ArUco
- штрихкод EAN-13
- табличку с номером
> Метка даёт точные углы и поворот; штрихкод — только номер.

? Почему метку ArUco можно прочитать с одной испорченной клеткой?
+ метки словаря сильно отличаются друг от друга, и ближайшая остаётся одна
- в метке есть контрольная цифра
- детектор перерисовывает клетку по соседям
> Это расстояние Хэмминга: до своей метки 1, до любой другой — заметно больше.

? Что случится с QR-кодом, если пятно слишком большое?
+ он не прочитается
- прочитается с ошибкой в одной букве
- прочитается наполовину
> Коды исправления ошибок либо восстанавливают данные, либо сообщают о неудаче.

? Какая контрольная цифра у EAN-13 с суммой 97?
= 3
> До ближайшего десятка (100) не хватает 3.
```

## Практика

````task
id: ai-ex-19-ean
title: Проверить штрихкоды
---
В первой строке ввода — число кодов `n`, дальше `n` строк. Для каждой напечатайте:

- `ok`, если это 13 цифр и контрольная цифра верна;
- `swap` — цифр 13, сумма не сошлась, но сойдётся, если поменять местами **одну** пару соседних разных цифр; допишите код после обмена (берите самую левую подходящую пару): `swap 4601234567893`;
- `bad` — во всех остальных случаях.
---starter
n = int(input())
---solution
def valid(code):
    return sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(code)) % 10 == 0


def judge(code):
    if len(code) != 13 or not code.isdecimal():
        return "bad"
    if valid(code):
        return "ok"
    for i in range(12):
        if code[i] != code[i + 1]:
            fixed = code[:i] + code[i + 1] + code[i] + code[i + 2:]
            if valid(fixed):
                return "swap " + fixed
    return "bad"


n = int(input())
for _ in range(n):
    print(judge(input().strip()))
---tests
stdin: 6\n4601234567893\n4006381333931\n4601234567839\n460123456789\n46012345678AB\n4061234567893
stdout:
ok
ok
swap 4602134567839
bad
bad
swap 4601234567893
===
stdin: 3\n1600000000000\n0000000000000\n0000000000001
stdout:
bad
ok
bad
---hint
Вся сумма с весами 1, 3, 1, 3… вместе с контрольной цифрой должна делиться на 10. Обмен соседей: `code[:i] + code[i + 1] + code[i] + code[i + 2:]`. Заметьте в первом тесте: подходящих обменов бывает несколько, и самый левый — не обязательно настоящий. Такой код можно предложить оператору, но нельзя исправить молча.
````

````task
id: ai-ex-19-marker
title: Прочитать метку вручную
---
Четыре строки ввода по 4 символа — клетки метки словаря `DICT_4X4_50`, как их увидела камера: `1` — белая, `0` — чёрная. Метка может быть повёрнута и испорчена. Сравните её со всеми 50 метками во всех 4 поворотах (`np.rot90(cells(number), turn)`, `turn` от 0 до 3) и найдите наименьшее число несовпавших клеток (при равенстве — меньший номер, затем меньший поворот).

Если несовпавших клеток 0 или 1 — напечатайте `marker N turn T wrong W`, иначе — `not a marker`.
---starter
import numpy as np
import cv2

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
seen = np.array([[int(ch) for ch in input()] for _ in range(4)], dtype=np.int64)
---solution
import numpy as np
import cv2

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
seen = np.array([[int(ch) for ch in input()] for _ in range(4)], dtype=np.int64)


def cells(number):
    return (cv2.aruco.generateImageMarker(dictionary, number, 6)[1:5, 1:5] > 0).astype(np.int64)


wrong, number, turn = min((int((np.rot90(cells(n), t) != seen).sum()), n, t)
                          for n in range(50) for t in range(4))
if wrong <= 1:
    print("marker", number, "turn", turn, "wrong", wrong)
else:
    print("not a marker")
---tests
stdin: 1001\n1001\n0100\n0110
stdout:
marker 3 turn 0 wrong 0
===
stdin: 0010\n0000\n1101\n1010
stdout:
marker 28 turn 3 wrong 1
===
stdin: 0000\n0000\n0000\n0101
stdout:
not a marker
===
stdin: 0000\n0000\n0000\n0000
stdout:
not a marker
---hint
`min` по кортежам `(ошибок, номер, поворот)` сам разберёт равенство: сначала сравнит ошибки, потом номер, потом поворот.
````
