---
id: sk-tune
title: Проверка, подбор, сохранение
branch: ml
group: scikit-learn
track: ai
summary: Кросс-валидация, поиск параметров, кривая обучения, выбор порога, важность признаков и модель в файле.
---

Порядок честной работы: отложить тест, на остальном подбирать параметры кросс-валидацией, а тест открыть **один раз** — в конце. Если смотреть на него при каждой правке, он превращается в обучающие данные.

## cross_val_score, cross_validate, cross_val_predict — оценка по частям {#crossval}

```python norun
cross_val_score(model, X, y, cv=5, scoring=None)
cross_validate(model, X, y, cv=5, scoring=["accuracy", "f1"], return_train_score=False)
cross_val_predict(model, X, y, cv=5, method="predict")
```

Модель обучается `cv` раз, каждый раз проверяясь на своей части. Смотрите и на среднее, и на разброс: разница моделей меньше разброса ничего не доказывает. Сама переданная модель остаётся **необученной**. `scoring` — имя метрики; ошибки идут со знаком минус (`"neg_mean_absolute_error"`), чтобы «больше — лучше» было верно всегда. `cross_val_predict` даёт ответ для каждой строки — для матрицы ошибок.

```python
from sklearn.datasets import load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
model = make_pipeline(StandardScaler(), LogisticRegression())
scores = cross_val_score(model, X, y, cv=5)
print(scores.round(2), f"mean {scores.mean():.2f} +- {scores.std():.2f}")
result = cross_validate(model, X, y, cv=5, scoring=["accuracy", "f1_macro"], return_train_score=True)
print(sorted(result))
```

## GridSearchCV, RandomizedSearchCV — подбор параметров {#grid}

```python norun
GridSearchCV(model, param_grid, cv=5, scoring=None, n_jobs=None, refit=True)
RandomizedSearchCV(model, param_distributions, n_iter=10, random_state=None)
```

`GridSearchCV` пробует все сочетания, `RandomizedSearchCV` — `n_iter` случайных: при трёх и более параметрах он выгоднее. Параметр шага конвейера — `шаг__параметр`. После `fit`: `best_params_`, `best_score_`, `best_estimator_`; лучшая модель уже переобучена на всех данных, и `search.predict` работает. `best_score_` немного завышен — его выбрали как лучший, поэтому нужен отдельный тест.

```python
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
grid = {"svc__C": [0.1, 1, 10], "svc__gamma": [0.001, 0.01, 0.1]}
search = GridSearchCV(make_pipeline(StandardScaler(), SVC()), grid, cv=5).fit(X_train, y_train)
print(len(search.cv_results_["params"]), "combinations, best:", search.best_params_)
print(f"cross-validation {search.best_score_:.2f}, test {search.score(X_test, y_test):.2f}")
```

## learning_curve, validation_curve — чего не хватает модели {#curves}

```python norun
learning_curve(model, X, y, train_sizes=[0.1, 0.5, 1.0], cv=5)
validation_curve(model, X, y, param_name="max_depth", param_range=[1, 2, 4], cv=5)
```

`learning_curve` меняет число строк: если оценка на проверке ещё растёт — помогут новые данные; если обе кривые сошлись низко — нужна модель сложнее. `validation_curve` меняет один параметр: точка, где обучение ещё растёт, а проверка уже нет, — начало переобучения.

```python
from sklearn.datasets import load_digits
from sklearn.model_selection import validation_curve
from sklearn.tree import DecisionTreeClassifier

X, y = load_digits(return_X_y=True)
depths = [2, 5, 10, 20]
train, check = validation_curve(DecisionTreeClassifier(random_state=0), X, y,
                                param_name="max_depth", param_range=depths, cv=5)
for d, a, b in zip(depths, train.mean(axis=1), check.mean(axis=1)):
    print(f"depth {d:2}: train {a:.2f}  check {b:.2f}")
```

## TunedThresholdClassifierCV, FixedThresholdClassifier — порог под цену ошибки {#threshold}

```python norun
TunedThresholdClassifierCV(model, scoring="balanced_accuracy", cv=None)
FixedThresholdClassifier(model, threshold=0.2)
```

`predict` режет по 0,5, хотя пропустить брак обычно дороже ложной тревоги. Обёртка подбирает порог кросс-валидацией под нужную метрику; найденный — `best_threshold_`. Свою цену ошибки задают функцией через `make_scorer`.

```python
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, make_scorer
from sklearn.model_selection import TunedThresholdClassifierCV, train_test_split


def saved_money(y_true, y_pred):
    """A missed defect costs 50, a false alarm costs 1."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return -(50 * fn + fp)


X, y = make_classification(4000, weights=[0.95], class_sep=0.7, random_state=0)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
plain = LogisticRegression().fit(X_train, y_train)
tuned = TunedThresholdClassifierCV(LogisticRegression(), scoring=make_scorer(saved_money)).fit(X_train, y_train)
print("threshold below 0.5:", tuned.best_threshold_ < 0.5)
print("cost at 0.5:", -saved_money(y_test, plain.predict(X_test)),
      " tuned:", -saved_money(y_test, tuned.predict(X_test)))
```

## permutation_importance — какие признаки нужны {#importance}

```python norun
permutation_importance(model, X_test, y_test, n_repeats=5, scoring=None, random_state=None)
```

Перемешивает один столбец и смотрит, насколько упала оценка. Работает с любой моделью. Считайте на проверочных данных. Два похожих признака подменяют друг друга, и оба выглядят ненужными.

```python
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(0)
X = rng.normal(size=(600, 3))
y = (X[:, 0] + 0.5 * X[:, 1] > 0).astype(int)              # the third column is noise
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0)
model = RandomForestClassifier(random_state=0).fit(X_train, y_train)
result = permutation_importance(model, X_test, y_test, n_repeats=10, random_state=0)
print("order:", np.argsort(-result.importances_mean))
print("noise column is near zero:", abs(result.importances_mean[2]) < 0.03)
```

## joblib.dump, joblib.load — сохранить модель в файл {#save}

```python norun
joblib.dump(model, "model.joblib")
model = joblib.load("model.joblib")
```

Сохраняйте **весь конвейер**, а не одну модель: иначе потеряется масштабирование. Два правила:

- файл — это pickle: открывать можно только **свои** файлы, чужой может выполнить любой код;
- загружать той же версией scikit-learn; с другой будет предупреждение, а ответы не гарантируются. Рядом запишите версию пакета.

```python
import joblib
import sklearn
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_iris(return_X_y=True)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X, y)
joblib.dump({"model": model, "sklearn": sklearn.__version__}, "model.joblib")
saved = joblib.load("model.joblib")
print(saved["sklearn"] == sklearn.__version__, (saved["model"].predict(X) == model.predict(X)).all())
```

## clone, get_params, set_params — копия с теми же настройками {#clone}

```python norun
clone(model)                  # same parameters, not fitted
model.set_params(C=10)
```

`clone` нужен, когда одну заготовку обучают много раз в своём цикле: обученная модель копии не достаётся. `get_params` показывает все параметры, у конвейера — вместе с вложенными; опечатка в `set_params` — сразу `ValueError`.

```python
from sklearn.base import clone
from sklearn.linear_model import Ridge

model = Ridge(alpha=2.0).fit([[0.0], [1.0]], [0.0, 1.0])
copy = clone(model)
print(copy.get_params()["alpha"], hasattr(model, "coef_"), hasattr(copy, "coef_"))
try:
    model.set_params(alfa=1.0)
except ValueError as error:
    print("ValueError:", str(error)[:24])
```
