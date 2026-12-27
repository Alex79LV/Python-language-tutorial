---
id: sk-data
title: Модель, данные, разделение
branch: ml
group: scikit-learn
track: ai
summary: Общий порядок работы fit — predict — score, готовые наборы данных, отложенный тест и разбиения для кросс-валидации.
---

Все модели scikit-learn устроены одинаково. `X` — таблица: строка — объект, столбец — признак; `y` — ответы, по одному на строку. Сначала данные **делят**, потом обучают, потом проверяют на том, чего модель не видела.

Имена, оканчивающиеся на подчёркивание (`coef_`, `classes_`), появляются только после `fit`: это то, что модель узнала из данных.

## model.fit, model.predict, model.score — обучить, предсказать, оценить {#fit}

```python norun
model.fit(X, y)          # returns the model itself
model.predict(X)         # one answer per row
model.score(X, y)        # accuracy for classifiers, R2 for regressors
```

`fit` каждый раз учит **заново**, прежнее обучение забывается. `X` всегда двумерный: одну строку подают как `X[:1]` или `row.reshape(1, -1)`. Обращение к модели до обучения — `NotFittedError`.

```python
from sklearn.datasets import load_iris
from sklearn.neighbors import KNeighborsClassifier

X, y = load_iris(return_X_y=True)
model = KNeighborsClassifier(n_neighbors=5).fit(X, y)
print(model.predict(X[:1]), model.classes_)
try:
    model.predict(X[0])                     # one row without the second axis
except ValueError as error:
    print("ValueError:", str(error)[:39])
```

## predict_proba, decision_function — уверенность вместо ответа {#proba}

```python norun
model.predict_proba(X)       # shape (rows, classes), each row sums to 1
model.decision_function(X)   # a signed score, not a probability
```

Столбцы идут в порядке `model.classes_`; для двух классов вероятность «да» — `[:, 1]`. `predict` берёт класс с наибольшей вероятностью, то есть для двух классов порог 0,5. Свой порог задают сами: `proba[:, 1] >= 0.2`. У `LinearSVC` вероятностей нет, есть только `decision_function`.

```python
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression

X, y = load_iris(return_X_y=True)
model = LogisticRegression(max_iter=1000).fit(X, y)
proba = model.predict_proba(X[[0, 70, 140]])
print(proba.round(2))
print(proba.argmax(axis=1), model.predict(X[[0, 70, 140]]))
```

## load_iris, load_wine, load_breast_cancer, load_digits, load_diabetes — готовые наборы {#load}

```python norun
data = load_wine()                       # data.data, data.target, data.feature_names, data.DESCR
X, y = load_wine(return_X_y=True)
```

Маленькие наборы, которые лежат внутри пакета: сеть не нужна. `load_diabetes` — задача регрессии, остальные — классификация. Функции `fetch_…` скачивают данные из интернета и в браузере не работают.

```python
from sklearn.datasets import load_breast_cancer, load_diabetes, load_digits, load_iris, load_wine

for load in (load_iris, load_wine, load_breast_cancer, load_digits, load_diabetes):
    X, y = load(return_X_y=True)
    print(f"{load.__name__:20} {X.shape}")
data = load_breast_cancer()
print(data.target_names, data.feature_names[:2])
```

В `load_breast_cancer` класс 0 — злокачественная опухоль, а 1 — доброкачественная: «положительный» класс здесь не болезнь.

## make_classification, make_regression, make_blobs, make_moons — придуманные данные {#make}

```python norun
make_classification(n_samples=100, n_features=20, n_informative=2, weights=None, random_state=None)
make_regression(n_samples=100, n_features=100, noise=0.0, random_state=None)
make_blobs(n_samples=100, centers=None, cluster_std=1.0, random_state=None)
make_moons(n_samples=100, noise=None, random_state=None)
```

Нужны, чтобы проверить метод там, где ответ известен. `weights=[0.95]` даёт редкий второй класс, `make_moons` — классы, которые прямой не разделить. Без `random_state` данные каждый раз новые.

```python
import numpy as np
from sklearn.datasets import make_blobs, make_classification

X, y = make_classification(n_samples=1000, weights=[0.95], flip_y=0, random_state=0)
print(X.shape, np.bincount(y))
X, y = make_blobs(n_samples=6, centers=[[0, 0], [10, 10]], cluster_std=0.5, random_state=0)
print(X.round(1).tolist())
```

## train_test_split — отложить тест {#split}

```python norun
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=0, stratify=y)
```

- `stratify=y` — сохранить доли классов в обеих частях; при редком классе обязательно.
- `random_state` — одно и то же деление при каждом запуске.
- `shuffle=False` — без перемешивания, для временных рядов.

Порядок результата — сначала обе части `X`, затем обе части `y`; его путают чаще всего. Почти одинаковые строки (кадры одного видео, замеры одной детали) не должны попасть в обе части — см. `GroupKFold`.

```python
import numpy as np
from sklearn.model_selection import train_test_split

X = np.arange(40).reshape(20, 2)
y = np.array([0] * 16 + [1] * 4)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
print(X_train.shape, X_test.shape)
print(np.bincount(y_train), np.bincount(y_test))
```

## KFold, StratifiedKFold — разбиения для кросс-валидации {#kfold}

```python norun
KFold(n_splits=5, shuffle=False, random_state=None)
StratifiedKFold(n_splits=5, shuffle=False, random_state=None)
```

Каждая строка попадает в проверочную часть ровно один раз. По умолчанию строки **не перемешиваются**: если данные отсортированы по классу, `KFold` без `shuffle=True` проверит модель на классе, которого она не видела. `StratifiedKFold` держит доли классов и включается сам, когда классификатору передают `cv=5`.

```python
import numpy as np
from sklearn.model_selection import KFold, StratifiedKFold

y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
X = np.zeros((8, 1))
for train, test in KFold(2).split(X):
    print("KFold     ", test, "classes in train:", np.unique(y[train]))
for train, test in StratifiedKFold(2).split(X, y):
    print("Stratified", test, "classes in train:", np.unique(y[train]))
```

## GroupKFold, TimeSeriesSplit — когда строки связаны {#groups}

```python norun
GroupKFold(n_splits=5).split(X, y, groups)
TimeSeriesSplit(n_splits=5, gap=0).split(X)
```

`GroupKFold` не разрывает группу: все снимки одной детали или одного человека — либо в обучении, либо в проверке. `TimeSeriesSplit` всегда проверяет на том, что **позже** обучения; `gap` пропускает строки между ними. Обычное перемешивание в обоих случаях завышает оценку.

```python
import numpy as np
from sklearn.model_selection import GroupKFold, TimeSeriesSplit

X = np.zeros((6, 1))
part = np.array(["a", "a", "b", "b", "c", "c"])
for train, test in GroupKFold(3).split(X, groups=part):
    print("train", np.unique(part[train]), "test", np.unique(part[test]))
for train, test in TimeSeriesSplit(3).split(X):
    print("train", train, "test", test)
```
