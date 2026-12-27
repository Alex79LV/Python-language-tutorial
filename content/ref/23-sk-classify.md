---
id: sk-classify
title: Классификация
branch: ml
group: scikit-learn
track: ai
summary: Базовая модель, логистическая регрессия, соседи, деревья, лес, бустинг, опорные векторы, наивный Байес и небольшая нейросеть.
---

С чего начать: `DummyClassifier` как точка отсчёта, затем `LogisticRegression` с масштабированием, затем `RandomForestClassifier` или `HistGradientBoostingClassifier`. Для таблиц этого обычно хватает; для снимков и звука берут нейросети.

У большинства классификаторов есть `class_weight="balanced"`: ошибки на редком классе становятся дороже.

## DummyClassifier — точка отсчёта {#dummy}

```python norun
DummyClassifier(strategy="prior")
```

Не смотрит на признаки и всегда отвечает самым частым классом. Если настоящая модель не лучше, она ничему не научилась. На редком классе такая «модель» получает высокую точность — поэтому одной точности мало. Для регрессии — `DummyRegressor`, он отвечает средним.

```python
from sklearn.datasets import make_classification
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, recall_score

X, y = make_classification(n_samples=1000, weights=[0.95], flip_y=0, random_state=0)
guess = DummyClassifier().fit(X, y).predict(X)
print("accuracy:", accuracy_score(y, guess), " recall:", recall_score(y, guess))
```

## LogisticRegression — линейная граница и вероятности {#logreg}

```python norun
LogisticRegression(C=1.0, l1_ratio=0.0, class_weight=None, max_iter=100, solver="lbfgs")
```

- `C` — **обратная** сила регуляризации: меньше `C` — проще модель.
- `l1_ratio=1` вместе с `solver="saga"` или `"liblinear"` обнуляет лишние веса. Прежний параметр `penalty` с версии 1.8 устарел.
- `ConvergenceWarning` почти всегда означает, что признаки не приведены к одному масштабу; увеличивать `max_iter` — второй шаг.

Веса — `coef_`, сдвиг — `intercept_`. Сравнивать веса между собой можно только при одинаковом масштабе признаков.

```python
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
for C in (0.001, 1.0):
    model = make_pipeline(StandardScaler(), LogisticRegression(C=C)).fit(X_train, y_train)
    print(f"C={C}: test {model.score(X_test, y_test):.3f}, largest weight {abs(model[-1].coef_).max():.2f}")
```

## KNeighborsClassifier — ближайшие соседи {#knn}

```python norun
KNeighborsClassifier(n_neighbors=5, weights="uniform", metric="minkowski")
```

Обучения почти нет: модель запоминает данные и при ответе голосует по `k` ближайшим. Маленькое `k` повторяет шум, большое — сглаживает границу. Масштаб признаков обязателен. Ответ тем медленнее, чем больше данных. `weights="distance"` — ближние важнее.

```python
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

X, y = make_moons(400, noise=0.3, random_state=0)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0)
for k in (1, 15, 250):
    model = KNeighborsClassifier(k).fit(X_train, y_train)
    print(f"k={k:3}: train {model.score(X_train, y_train):.2f}  test {model.score(X_test, y_test):.2f}")
```

## DecisionTreeClassifier, export_text — дерево вопросов {#tree}

```python norun
DecisionTreeClassifier(max_depth=None, min_samples_leaf=1, random_state=None)
```

Последовательность вопросов «признак меньше порога?». Без ограничений дерево заучивает обучающую выборку целиком; сдерживают `max_depth` и `min_samples_leaf`. Главное достоинство — правила можно прочитать: `export_text`. Масштаб не нужен.

```python
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier, export_text

data = load_iris()
tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(data.data, data.target)
print(export_text(tree, feature_names=data.feature_names))
```

## RandomForestClassifier — голосование деревьев {#forest}

```python norun
RandomForestClassifier(n_estimators=100, max_depth=None, min_samples_leaf=1,
                       max_features="sqrt", oob_score=False, n_jobs=None, random_state=None)
```

Каждое дерево видит случайную часть строк и признаков, ответы усредняются. Хороший выбор почти без настройки. Больше деревьев — не хуже, только дольше. `oob_score=True` даёт оценку без отдельной проверочной части: каждое дерево проверяется на строках, которых не видело. `n_jobs=-1` — все ядра.

`feature_importances_` показывает, чем деревья пользовались, но завышает признаки с множеством разных значений; надёжнее `permutation_importance`.

```python
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

data = load_breast_cancer()
X_train, X_test, y_train, y_test = train_test_split(data.data, data.target, random_state=0, stratify=data.target)
forest = RandomForestClassifier(100, oob_score=True, random_state=0).fit(X_train, y_train)
print(f"train {forest.score(X_train, y_train):.2f}  oob {forest.oob_score_:.2f}  test {forest.score(X_test, y_test):.2f}")
print(len(forest.estimators_), "trees")
```

## HistGradientBoostingClassifier, HistGradientBoostingRegressor — бустинг {#boosting}

```python norun
HistGradientBoostingClassifier(learning_rate=0.1, max_iter=100, max_leaf_nodes=31,
                               early_stopping="auto", categorical_features="from_dtype")
```

Деревья строятся по очереди: каждое исправляет ошибки предыдущих. Часто самая точная модель для таблиц и быстрая на больших данных. Принимает `nan` без заполнения. `max_iter` — число деревьев: в отличие от леса, лишние здесь вредят. Ранняя остановка при `"auto"` включается, когда строк больше 10 000.

```python
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split

X, y = load_breast_cancer(return_X_y=True)
X[::7, 0] = np.nan                               # missing values are fine here
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
model = HistGradientBoostingClassifier(max_iter=50, random_state=0).fit(X_train, y_train)
print(f"test {model.score(X_test, y_test):.2f}, trees {model.n_iter_}")
```

## SVC, LinearSVC, SVR — опорные векторы {#svm}

```python norun
SVC(C=1.0, kernel="rbf", gamma="scale", class_weight=None)
LinearSVC(C=1.0)
```

Ищет границу с самым широким зазором. Ядро `rbf` даёт кривую границу; больше `gamma` — извилистее. Нужен одинаковый масштаб. Время `SVC` растёт быстрее квадрата числа строк: больше десятков тысяч — берите `LinearSVC` или бустинг. Вероятности — через `CalibratedClassifierCV`.

```python
from sklearn.datasets import make_moons
from sklearn.svm import SVC

X, y = make_moons(200, noise=0.15, random_state=0)
for kernel in ("linear", "rbf"):
    model = SVC(kernel=kernel).fit(X, y)
    print(f"{kernel:6} accuracy {model.score(X, y):.2f}, support vectors {len(model.support_)}")
```

## GaussianNB, MultinomialNB — наивный Байес {#bayes}

```python norun
GaussianNB()                 # numbers
MultinomialNB(alpha=1.0)     # counts: words in a text
```

Считает признаки независимыми. Учится за один проход и работает на очень малых данных. `MultinomialNB` — хорошая первая модель для текста; `alpha` не даёт слову, которого не было в классе, обнулить вероятность. Самим вероятностям верить нельзя: они слишком уверенные.

```python
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

texts = ["motor overheats", "motor is noisy", "invoice is late", "pay the invoice"]
topic = ["service", "service", "finance", "finance"]
model = make_pipeline(CountVectorizer(), MultinomialNB()).fit(texts, topic)
print(model.predict(["noisy motor again", "where is my invoice"]))
```

## MLPClassifier, MLPRegressor — небольшая нейросеть {#mlp}

```python norun
MLPClassifier(hidden_layer_sizes=(100,), activation="relu", alpha=0.0001,
              learning_rate_init=0.001, max_iter=200, early_stopping=False, random_state=None)
```

Полносвязная сеть без видеокарты и без PyTorch. `hidden_layer_sizes=(64, 32)` — два скрытых слоя. `max_iter` — эпохи, а не шаги. Масштаб признаков обязателен. Свёрток, своих слоёв и дообучения здесь нет — для них [PyTorch](#/ref/th-layers).

```python
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

X, y = load_digits(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X / 16.0, y, random_state=0, stratify=y)
net = MLPClassifier((32,), max_iter=1000, random_state=0).fit(X_train, y_train)
print("weights:", [w.shape for w in net.coefs_])
print("test above 0.95:", net.score(X_test, y_test) > 0.95)
```

## CalibratedClassifierCV, calibration_curve — вероятности, которым можно верить {#calibrate}

```python norun
CalibratedClassifierCV(estimator, method="sigmoid", cv=None)
```

Если модель говорит «0,8», верных среди таких ответов должно быть около 80 %. У SVM, наивного Байеса и часто у лесов это не так. Обёртка подправляет вероятности по проверочным частям; `method="isotonic"` гибче, но требует больше данных (от тысячи строк). Качество вероятностей меряет `brier_score_loss`: меньше — лучше.

```python
from sklearn.calibration import CalibratedClassifierCV
from sklearn.datasets import make_classification
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB

X, y = make_classification(2000, n_informative=5, n_redundant=10, random_state=0)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0)
raw = GaussianNB().fit(X_train, y_train)
calibrated = CalibratedClassifierCV(GaussianNB(), method="isotonic").fit(X_train, y_train)
for name, model in (("raw", raw), ("calibrated", calibrated)):
    print(f"{name:11}", round(brier_score_loss(y_test, model.predict_proba(X_test)[:, 1]), 3))
```
