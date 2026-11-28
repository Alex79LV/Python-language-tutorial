---
id: ai-dot
title: Скалярное произведение и нейрон
summary: Сумма попарных произведений, угол между векторами и косинусное сходство; нейрон как взвешенная сумма входов плюс сдвиг.
---

## Сумма попарных произведений

**Скалярное произведение** двух векторов одной длины — сумма произведений их элементов: `a·b = a₁b₁ + a₂b₂ + … + aₙbₙ`. Результат — одно число. В NumPy его считают `np.dot(a, b)` или оператором `@`:

```python
import numpy as np

a = np.array([1.0, 2.0, 3.0])
b = np.array([4.0, -5.0, 6.0])
print(np.sum(a * b))     # by the definition
print(np.dot(a, b))
print(a @ b)             # the operator used in this course
```

Скалярное произведение вектора с самим собой — квадрат его длины: `a @ a = ‖a‖²`.

## Угол и сходство

У скалярного произведения есть геометрический смысл: `a·b = ‖a‖·‖b‖·cos θ`, где `θ` — угол между векторами. Отсюда **косинусное сходство** — косинус угла:

`cos θ = a·b / (‖a‖·‖b‖)`

| cos θ | Что значит |
|---|---|
| 1 | векторы смотрят в одну сторону |
| 0 | перпендикулярны — «ничего общего» |
| −1 | смотрят в противоположные стороны |

```python
import numpy as np

def cosine(a, b):
    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))

x = np.array([1.0, 0.0])
print(round(cosine(x, np.array([2.0, 0.0])), 3))   # same direction
print(round(cosine(x, np.array([0.0, 5.0])), 3))   # perpendicular
print(round(cosine(x, np.array([-1.0, 0.0])), 3))  # opposite
print(round(cosine(x, np.array([1.0, 1.0])), 3))   # 45 degrees
```

Косинусное сходство не зависит от длины векторов. Им сравнивают тексты (вектор — сколько раз встречается каждое слово), «эмбеддинги» слов и картинок в больших моделях.

```python
import numpy as np

# how often each word occurs: "cat", "dog", "food", "engine"
texts = {
    "pets": np.array([3.0, 2.0, 1.0, 0.0]),
    "cat food": np.array([2.0, 0.0, 3.0, 0.0]),
    "cars": np.array([0.0, 0.0, 0.0, 4.0]),
}
query = np.array([1.0, 1.0, 0.0, 0.0])      # "cat and dog"
for name, v in texts.items():
    print(f"{name:9} {query @ v / (np.linalg.norm(query) * np.linalg.norm(v)):.3f}")
```

## Нейрон — это скалярное произведение

Искусственный **нейрон** получает входы `x₁ … xₙ`, у каждого входа есть **вес** `wᵢ` — насколько вход важен и с каким знаком. Нейрон считает взвешенную сумму и прибавляет **сдвиг** (*bias*) `b`:

`z = w·x + b = w₁x₁ + … + wₙxₙ + b`

Затем к `z` применяется **функция активации** (часть 7), например «пропустить, если больше нуля» — ReLU. Всё вычисление — одно скалярное произведение:

```python
import numpy as np

# Should I take an umbrella? inputs: cloudiness 0..1, humidity 0..1, wind 0..1
x = np.array([0.9, 0.8, 0.3])
w = np.array([2.0, 1.5, -0.5])     # clouds and humidity push "yes", wind pushes "no"
b = -2.0                           # bias: by default the answer is "no"

z = w @ x + b
print("z =", round(float(z), 3))
print("decision:", "take it" if z > 0 else "leave it")
```

Обучение нейрона — подбор весов `w` и сдвига `b` по примерам так, чтобы ответы совпадали с правильными. Как это делается, покажут уроки о производной и градиенте.

Если у нас много примеров — строки таблицы `X` — нейрон считает ответ для всех сразу: `X @ w + b` (матрица на вектор, следующий урок).

```quiz
? Чему равно скалярное произведение `(1, 2, 3)` и `(4, 5, 6)`?
= 32
> 1·4 + 2·5 + 3·6 = 4 + 10 + 18 = 32.

? Какое косинусное сходство у перпендикулярных векторов?
- 1
+ 0
- −1
> cos 90° = 0.

? Что считает один нейрон до функции активации?
+ взвешенную сумму входов плюс сдвиг: w·x + b
- среднее входов
- наибольший вход
> Это скалярное произведение весов и входов, к которому прибавлен сдвиг.

? Зависит ли косинусное сходство от длины векторов?
- да, чем длиннее, тем больше
+ нет, только от угла между ними
> Длины сокращаются при делении.
```

## Практика

````task
id: ai-ex-2-neuron
title: Нейрон
---
Нейрон с весами `w` и сдвигом `b` получает несколько примеров. В первой строке ввода — веса через пробел, во второй — сдвиг `b`, в третьей — число примеров `n`, далее `n` строк с входами (по одному числу на каждый вес).

Для каждого примера напечатайте `z` (взвешенная сумма плюс сдвиг), округлённое до 3 знаков, и решение: `1`, если `z > 0`, иначе `0`. Формат строки: `z decision`. Посчитайте все `z` одной операцией над матрицей примеров.
---starter
import numpy as np

w = np.array(input().split(), dtype=np.float64)
b = float(input())
n = int(input())
X = np.array([input().split() for _ in range(n)], dtype=np.float64)
---solution
import numpy as np

w = np.array(input().split(), dtype=np.float64)
b = float(input())
n = int(input())
X = np.array([input().split() for _ in range(n)], dtype=np.float64)
z = X @ w + b
for value in z:
    print(round(float(value), 3), 1 if value > 0 else 0)
---tests
stdin: 2 1.5 -0.5\n-2\n3\n0.9 0.8 0.3\n0.1 0.2 0.0\n0.5 0.5 1.0
stdout:
0.85 1
-1.5 0
-0.75 0
===
stdin: 1 1\n-1.5\n4\n0 0\n0 1\n1 0\n1 1
stdout:
-1.5 0
-0.5 0
-0.5 0
0.5 1
---rules
require /@|np\.dot|\.dot\(/ Compute z with a matrix-vector product.
---hint
`X @ w` — по скалярному произведению на каждую строку `X`; к результату прибавьте `b`. Во втором тесте нейрон работает как логическое «И».
````

````task
id: ai-ex-2-cosine
title: Самый похожий текст
---
В первой строке ввода — слова словаря через пробел. Во второй — число текстов `n`, далее `n` строк: название текста и сколько раз в нём встречается каждое слово словаря. Последняя строка — числа для запроса. Напечатайте для каждого текста `name similarity` (косинусное сходство с запросом, 3 знака), а последней строкой — `best: name` (если таких несколько — первый по порядку).
---starter
import numpy as np

vocabulary = input().split()
n = int(input())
names = []
rows = []
for _ in range(n):
    name, *counts = input().split()
    names.append(name)
    rows.append(counts)
texts = np.array(rows, dtype=np.float64)
query = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

vocabulary = input().split()
n = int(input())
names = []
rows = []
for _ in range(n):
    name, *counts = input().split()
    names.append(name)
    rows.append(counts)
texts = np.array(rows, dtype=np.float64)
query = np.array(input().split(), dtype=np.float64)
similarity = texts @ query / (np.linalg.norm(texts, axis=1) * np.linalg.norm(query))
for name, s in zip(names, similarity):
    print(name, round(float(s), 3))
print("best:", names[similarity.argmax()])
---tests
stdin: cat dog food engine\n3\npets 3 2 1 0\ncatfood 2 0 3 0\ncars 0 0 0 4\n1 1 0 0
stdout:
pets 0.945
catfood 0.392
cars 0.0
best: pets
===
stdin: a b\n2\nx 1 0\ny 0 1\n0 2
stdout:
x 0.0
y 1.0
best: y
---hint
`texts @ query` — скалярные произведения со всеми текстами сразу; `np.linalg.norm(texts, axis=1)` — длины всех текстов.
````
