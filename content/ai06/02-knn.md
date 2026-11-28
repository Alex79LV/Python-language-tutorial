---
id: ai-knn
title: Метод k ближайших соседей
summary: kNN своими руками; голосование соседей; выбор k; почему признаки нужно приводить к одному масштабу; StandardScaler и конвейер.
---

## Спросить соседей

**Метод k ближайших соседей** (*k-nearest neighbors, kNN*) — самая простая модель: чтобы узнать класс нового объекта, найди `k` самых похожих объектов обучающей выборки и выбери класс, который среди них встречается чаще всего. «Похожесть» — расстояние между векторами признаков, обычно евклидово (урок 2.1).

Обучения как такового нет: `fit` просто запоминает выборку. Вся работа — при предсказании. Напишем kNN сами на двух признаках ирисов — длине и ширине лепестка:

```python
import numpy as np
from sklearn.datasets import load_iris

iris = load_iris()
X = iris.data[:, 2:4]                 # petal length and width, cm
y = iris.target


def knn_predict(X_train, y_train, point, k):
    distances = np.linalg.norm(X_train - point, axis=1)
    nearest = np.argsort(distances, kind="stable")[:k]
    votes = np.bincount(y_train[nearest], minlength=3)
    return int(votes.argmax()), nearest


for point in ([1.5, 0.3], [4.8, 1.6], [5.0, 1.7]):
    label, nearest = knn_predict(X, y, np.array(point), k=5)
    print(point, "->", iris.target_names[label], " neighbours' classes:", y[nearest].tolist())
```

Первый цветок с маленьким лепестком — однозначно *setosa*. Третий лежит на границе *versicolor* и *virginica*: соседи разделились, и решило большинство.

## Какое k выбрать

- **k = 1**: ответ — класс одного ближайшего соседа. Модель повторяет каждую случайность выборки, граница между классами рваная.
- **большое k**: граница гладкая, но мелкие группы «тонут» в большинстве; при `k` = размеру выборки всегда побеждает самый частый класс.

Нарисуем, как kNN делит плоскость признаков при разных `k`:

```python
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import load_iris
from sklearn.neighbors import KNeighborsClassifier

iris = load_iris()
X, y = iris.data[:, 2:4], iris.target
xx, yy = np.meshgrid(np.linspace(0.8, 7.2, 200), np.linspace(0, 2.7, 200))
grid = np.column_stack([xx.ravel(), yy.ravel()])

fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
for ax, k in zip(axes, (1, 15, 100)):
    model = KNeighborsClassifier(n_neighbors=k).fit(X, y)
    ax.contourf(xx, yy, model.predict(grid).reshape(xx.shape), alpha=0.3, cmap="viridis")
    ax.scatter(X[:, 0], X[:, 1], c=y, s=12, cmap="viridis", edgecolors="black", linewidths=0.3)
    ax.set_title(f"k = {k}")
    ax.set_xlabel("petal length, cm")
axes[0].set_ylabel("petal width, cm")
plt.show()
```

`k` — **гиперпараметр**: его не подбирает `fit`, его выбирает человек. Как выбирать честно, а не «на глаз», — в уроке 6.6.

## Масштаб признаков

У набора `wine` 13 признаков химического анализа вина: одни — доли единицы (кислотность), другие — сотни и тысячи (содержание пролина). В евклидовом расстоянии большие числа **заглушают** маленькие: соседей фактически выбирает один признак.

Лечение — **стандартизация**: из каждого признака вычесть его среднее и разделить на стандартное отклонение. Тогда все признаки в среднем 0 с разбросом 1. Это делает `StandardScaler`; среднее и разброс он запоминает на **обучающей** выборке (`fit`) и применяет те же числа к тестовой (`transform`). `make_pipeline` склеивает масштабирование и модель в одну модель:

```python
import numpy as np
from sklearn.datasets import load_wine
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
print("nonflavanoid phenols:", X[:, 7].min(), "...", X[:, 7].max())
print("proline:             ", X[:, 12].min(), "...", X[:, 12].max())
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)

raw = KNeighborsClassifier(n_neighbors=5).fit(X_train, y_train)
scaled = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5)).fit(X_train, y_train)
print("without scaling:", round(raw.score(X_test, y_test), 3))
print("with scaling   :", round(scaled.score(X_test, y_test), 3))
```

Та же модель, те же данные — а точность выросла с двух третей до 93 %. Масштаб нужен всем моделям, которые считают расстояния или складывают признаки с весами (kNN, линейные модели, нейросети); деревьям (урок 6.5) — нет.

```quiz
? Что делает `fit` у kNN?
+ запоминает обучающую выборку
- подбирает веса признаков
- строит дерево вопросов
> Вся работа kNN — при предсказании: поиск соседей.

? Чем опасно k = 1?
+ модель повторяет каждую случайность и выброс выборки
- модель всегда отвечает одним классом
- модель не обучится
> Граница между классами получается рваной.

? Зачем стандартизировать признаки для kNN?
+ иначе признаки с большими числами заглушают остальные в расстоянии
- чтобы признаки стали целыми
- чтобы ускорить сортировку
> После стандартизации все признаки вносят сравнимый вклад.

? На какой выборке `StandardScaler` вычисляет среднее и разброс?
+ на обучающей; к тестовой применяются те же числа
- на тестовой
- на каждой своё
> Тест — «будущие» данные: подглядывать в них при обучении нельзя.
```

## Практика

````task
id: ai-ex-6-knn-hand
title: Соседи голосуют
---
В первой строке ввода — `n k`, далее `n` строк обучающей выборки `x y label` (два признака и класс — целое). Последняя строка — точка `x y`, класс которой нужно предсказать. Найдите `k` ближайших по евклидову расстоянию (при равных расстояниях — раньше идущие во вводе), напечатайте их номера строк (с нуля) через пробел в порядке удаления, затем `predicted C` — самый частый класс среди них (при равенстве голосов — меньший номер класса).
---starter
import numpy as np

n, k = map(int, input().split())
rows = [input().split() for _ in range(n)]
X = np.array([r[:2] for r in rows], dtype=np.float64)
y = np.array([r[2] for r in rows], dtype=np.int64)
point = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

n, k = map(int, input().split())
rows = [input().split() for _ in range(n)]
X = np.array([r[:2] for r in rows], dtype=np.float64)
y = np.array([r[2] for r in rows], dtype=np.int64)
point = np.array(input().split(), dtype=np.float64)
distances = np.linalg.norm(X - point, axis=1)
nearest = np.argsort(distances, kind="stable")[:k]
print(*nearest.tolist())
print("predicted", int(np.bincount(y[nearest]).argmax()))
---tests
stdin: 6 3\n0 0 0\n1 0 0\n5 5 1\n6 5 1\n5 6 1\n2 1 0\n4 4
stdout:
2 3 4
predicted 1
===
stdin: 4 4\n0 0 2\n1 1 1\n2 2 1\n3 3 2\n1.5 1.5
stdout:
1 2 0 3
predicted 1
---hint
`np.argsort(…, kind="stable")` сохраняет порядок равных расстояний. Голосование — `np.bincount(y[nearest]).argmax()`.
````

````task
id: ai-ex-6-knn-k
title: Подобрать k
---
Разделите набор `wine` (`load_wine(return_X_y=True)`) так же, как в уроке: `train_test_split(X, y, random_state=0, stratify=y)`. В строке ввода — несколько значений `k`. Для каждого обучите конвейер `make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=k))` и напечатайте `k train test` — точность на обучающей и тестовой выборках с 3 знаками.
---starter
from sklearn.datasets import load_wine
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
ks = [int(v) for v in input().split()]
---solution
from sklearn.datasets import load_wine
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
ks = [int(v) for v in input().split()]
for k in ks:
    model = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=k)).fit(X_train, y_train)
    print(k, round(model.score(X_train, y_train), 3), round(model.score(X_test, y_test), 3))
---tests
stdin: 1 5 15 51
stdout:
1 1.0 1.0
5 0.977 0.933
15 0.962 0.978
51 0.962 0.956
===
stdin: 3
stdout:
3 0.947 1.0
---hint
При `k = 1` точность на обучающей выборке всегда 1: ближайший сосед точки — она сама.
````
