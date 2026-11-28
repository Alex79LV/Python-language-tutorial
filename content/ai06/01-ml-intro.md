---
id: ai-ml-intro
title: Что такое машинное обучение
summary: Правила из примеров вместо правил от программиста; признаки и ответы; обучающая и тестовая выборки; fit, predict, score; базовая модель для сравнения.
---

## Правила из примеров

В части 4 форму фигуры определяло правило, которое написал человек: «3 вершины — треугольник». Для многих задач правило написать не получается: как по анализам отличить опасную опухоль, по письму — спам, по снимку — кошку? **Машинное обучение** переворачивает подход: программе дают много **примеров с ответами**, и она сама подбирает правило.

| Слово | Что это | В коде |
|---|---|---|
| **объект** (*sample*) | один пример: цветок, пациент, письмо | строка таблицы |
| **признаки** (*features*) | числа, описывающие объект | `X`, массив `(n, d)` |
| **ответ**, **метка** (*target, label*) | что нужно предсказать | `y`, массив `(n,)` |
| **модель** | правило с настраиваемыми числами | объект scikit-learn |
| **обучение** | подбор чисел модели по примерам | `model.fit(X, y)` |

Задачи бывают двух главных видов: **классификация** — ответ из нескольких вариантов (вид цветка, «спам / не спам»), и **регрессия** — ответ-число (цена, температура).

## Первый набор данных

В scikit-learn есть небольшие встроенные наборы. Классический — **ирисы Фишера** (1936): 150 цветков трёх видов, у каждого 4 признака — длина и ширина чашелистика и лепестка в сантиметрах.

```python
import numpy as np
from sklearn.datasets import load_iris

iris = load_iris()
X, y = iris.data, iris.target
print("X:", X.shape, " y:", y.shape)
print("features:", iris.feature_names)
print("classes:", iris.target_names.tolist())
print("first flower:", X[0], "->", iris.target_names[y[0]])
print("flowers of each class:", np.bincount(y).tolist())
```

## Обучение и проверка

Модель нельзя проверять на тех же примерах, на которых она училась: можно просто запомнить ответы и получить «100 %», ничего не поняв. Поэтому данные делят на **обучающую** (*train*) и **тестовую** (*test*) выборки. На тестовой модель проверяют один раз, в самом конце — как экзамен с незнакомыми задачами.

У всех моделей scikit-learn одинаковый интерфейс:

- `model.fit(X_train, y_train)` — обучить;
- `model.predict(X_test)` — предсказать ответы;
- `model.score(X_test, y_test)` — доля правильных ответов (*accuracy*) для классификации.

```python
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

X, y = load_iris(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
print("train:", X_train.shape, " test:", X_test.shape)

model = KNeighborsClassifier(n_neighbors=5)
model.fit(X_train, y_train)
predicted = model.predict(X_test)
print("predicted:", predicted[:10])
print("true     :", y_test[:10])
print("accuracy :", round(model.score(X_test, y_test), 3))
```

`train_test_split` перемешивает данные перед делением (`random_state` фиксирует перемешивание, чтобы результат повторялся), а `stratify=y` сохраняет в обеих выборках ту же долю каждого класса. Что делает `KNeighborsClassifier` — в следующем уроке; здесь важно, что любую другую модель можно подставить, не меняя остального кода.

## С чем сравнивать

95 % правильных — это хорошо? Зависит от задачи. Если 95 % писем — не спам, то «модель», которая всегда отвечает «не спам», тоже даст 95 %. Поэтому любую модель сравнивают с **базовой** (*baseline*) — простейшим правилом. `DummyClassifier` отвечает самым частым классом:

```python
from sklearn.datasets import load_breast_cancer
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
for model in (DummyClassifier(strategy="most_frequent"), KNeighborsClassifier()):
    model.fit(X_train, y_train)
    print(f"{type(model).__name__:20}: {model.score(X_test, y_test):.3f}")
```

Набор `breast_cancer` — 569 опухолей, 30 признаков по снимкам клеток; 0 — злокачественная, 1 — доброкачественная. «Всегда доброкачественная» угадывает 63 %, модель — заметно больше. Модель полезна, только если она обыгрывает базовую.

```quiz
? Чем машинное обучение отличается от обычной программы?
+ правило подбирается по примерам с ответами, а не пишется человеком
- оно не использует чисел
- оно всегда точнее
> Человек выбирает модель и данные, а числа модели подбирает обучение.

? Почему модель проверяют на тестовой выборке, а не на обучающей?
+ на обучающей модель могла запомнить ответы, а нужна проверка на незнакомых примерах
- обучающая выборка меньше
- так быстрее
> Это как экзамен: задачи должны быть новыми.

? Что предсказывают в задаче регрессии?
+ число
- один из нескольких классов
- признаки
> Классификация — класс, регрессия — число.

? Что делает `stratify=y` в `train_test_split`?
+ сохраняет доли классов в обеих выборках
- сортирует данные по классу
- убирает редкие классы
> Иначе в маленькой тестовой выборке какой-то класс может почти не попасть.
```

## Практика

````task
id: ai-ex-6-split
title: Деление вручную
---
Разделите данные на обучающую и тестовую выборки сами. В первой строке ввода — `n`, доля теста `p` и зерно `seed`. Номера объектов `0 … n − 1` перемешайте генератором `np.random.default_rng(seed).permutation(n)`; первые `round(n · p)` номеров перемешанного порядка — тест, остальные — обучение. Напечатайте `test:` и номера теста по возрастанию, затем `train size N`.
---starter
import numpy as np

n, p, seed = input().split()
n, p, seed = int(n), float(p), int(seed)
---solution
import numpy as np

n, p, seed = input().split()
n, p, seed = int(n), float(p), int(seed)
order = np.random.default_rng(seed).permutation(n)
k = round(n * p)
test = sorted(int(i) for i in order[:k])
print("test:", *test)
print("train size", n - k)
---tests
stdin: 10 0.3 1
stdout:
test: 4 7 8
train size 7
===
stdin: 20 0.25 7
stdout:
test: 3 8 12 13 14
train size 15
---hint
`permutation(n)` — перемешанные числа `0 … n − 1`; первые `k` — срез `order[:k]`.
````

````task
id: ai-ex-6-baseline
title: Базовая точность
---
В первой строке ввода — метки обучающей выборки через пробел, во второй — метки тестовой. Базовая модель всегда отвечает самым частым классом **обучающей** выборки (при равенстве — меньшим номером). Напечатайте этот класс и её точность на тесте с 3 знаками: `class C accuracy A`.
---starter
import numpy as np

train = np.array(input().split(), dtype=np.int64)
test = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

train = np.array(input().split(), dtype=np.int64)
test = np.array(input().split(), dtype=np.int64)
majority = int(np.bincount(train).argmax())
print("class", majority, "accuracy", round(float((test == majority).mean()), 3))
---tests
stdin: 0 1 1 1 2 1 0\n1 0 1 2
stdout:
class 1 accuracy 0.5
===
stdin: 2 2 0 0\n0 0 0 2 1
stdout:
class 0 accuracy 0.6
---hint
`np.bincount` считает, сколько раз встречается каждое число, `argmax` — номер наибольшего (первый при равенстве).
````
