---
id: sk-prep
title: Подготовка признаков
branch: ml
group: scikit-learn
track: ai
summary: Масштаб, категории, пропуски, степени признаков, текст в числа, отбор признаков и конвейер, который не даёт подсмотреть в тест.
---

Преобразователь узнаёт параметры из данных в `fit` (среднее, список категорий), а применяет их в `transform`. Учить его можно **только на обучающей части**: `fit_transform(X_train)`, затем `transform(X_test)`. Если вызвать `fit` на всех данных сразу, тест «подскажет» модели — это утечка. Проще всего не ошибиться, если собрать всё в `make_pipeline`.

## StandardScaler, MinMaxScaler, RobustScaler — общий масштаб {#scale}

```python norun
StandardScaler()                         # mean 0, standard deviation 1
MinMaxScaler(feature_range=(0, 1))       # smallest -> 0, largest -> 1
RobustScaler()                           # median and quartiles: outliers matter less
```

Нужны моделям, которые сравнивают расстояния или складывают признаки с весами: `KNeighborsClassifier`, `SVC`, `LogisticRegression`, `MLPClassifier`, `KMeans`, `PCA`. Деревьям и лесам масштаб не важен. Обратно — `inverse_transform`.

```python
import numpy as np
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

X = np.array([[1.0], [2.0], [3.0], [4.0], [100.0]])     # the last one is an outlier
for scaler in (StandardScaler(), MinMaxScaler(), RobustScaler()):
    print(f"{type(scaler).__name__:15}", scaler.fit_transform(X).ravel().round(2))
scaler = StandardScaler().fit(X[:4])
print("new value:", scaler.transform([[10.0]]).round(2), "mean:", scaler.mean_)
```

## OneHotEncoder, OrdinalEncoder — слова в числа {#onehot}

```python norun
OneHotEncoder(handle_unknown="error", sparse_output=True, drop=None)
OrdinalEncoder(categories="auto")
```

`OneHotEncoder` заводит по столбцу на категорию: порядок между ними не придумывается. По умолчанию результат — разреженная матрица; чтобы увидеть числа, нужен `sparse_output=False`. Незнакомая категория при `predict` — ошибка; с `handle_unknown="ignore"` вся строка станет нулями. `OrdinalEncoder` ставит номера; он уместен, когда порядок есть на самом деле, и его надо задать самому — иначе будет алфавитный.

```python
import numpy as np
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder

X = np.array([["steel"], ["brass"], ["steel"]])
encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(X)
print(encoder.get_feature_names_out(["metal"]))
print(encoder.transform([["steel"], ["copper"]]))
sizes = [["small"], ["large"], ["medium"]]
print(OrdinalEncoder(categories=[["small", "medium", "large"]]).fit_transform(sizes).ravel())
```

Метки `y` кодировать не нужно: классификаторы принимают строки.

## SimpleImputer — заполнить пропуски {#impute}

```python norun
SimpleImputer(strategy="mean", fill_value=None, add_indicator=False)
```

Большинство моделей не принимают `nan`. `strategy` — `"mean"`, `"median"`, `"most_frequent"` или `"constant"` (с `fill_value`). `add_indicator=True` добавляет столбец «здесь был пропуск»: иногда важен сам факт. `HistGradientBoostingClassifier` обходится без заполнения.

```python
import numpy as np
from sklearn.impute import SimpleImputer

X = np.array([[1.0, 10.0], [np.nan, 20.0], [3.0, np.nan], [8.0, 30.0]])
print(SimpleImputer(strategy="median").fit_transform(X))
print(SimpleImputer(strategy="median", add_indicator=True).fit_transform(X)[1])
```

## PolynomialFeatures — степени и произведения {#poly}

```python norun
PolynomialFeatures(degree=2, interaction_only=False, include_bias=True)
```

Из `a, b` получаются `1, a, b, a², ab, b²` — и линейная модель рисует кривую. Число столбцов растёт очень быстро. С моделью, у которой есть свой сдвиг, ставьте `include_bias=False`.

```python
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

poly = PolynomialFeatures(2, include_bias=False)
print(poly.fit_transform([[2.0, 3.0]]), poly.get_feature_names_out(["a", "b"]))
x = np.arange(6.0).reshape(-1, 1)
y = (x ** 2).ravel()
print("line:", round(LinearRegression().fit(x, y).score(x, y), 3),
      "parabola:", round(make_pipeline(poly, LinearRegression()).fit(x, y).score(x, y), 3))
```

## make_pipeline, Pipeline — подготовка и модель вместе {#pipeline}

```python norun
make_pipeline(StandardScaler(), LogisticRegression())
Pipeline([("scale", StandardScaler()), ("model", LogisticRegression())])
```

Конвейер ведёт себя как одна модель: `fit` учит все шаги по порядку, `predict` пропускает данные через уже обученные. В кросс-валидации подготовка учится заново в каждом разбиении, и утечки нет. У `make_pipeline` имена шагов — имена классов строчными буквами. К шагу обращаются `pipe[-1]` или `pipe.named_steps["model"]`, к его параметру — через два подчёркивания: `model__C`.

```python
from sklearn.datasets import load_wine
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
plain = KNeighborsClassifier().fit(X_train, y_train)
pipe = make_pipeline(StandardScaler(), KNeighborsClassifier()).fit(X_train, y_train)
print("raw:", round(plain.score(X_test, y_test), 3), " scaled:", round(pipe.score(X_test, y_test), 3))
print(list(pipe.named_steps))
pipe.set_params(kneighborsclassifier__n_neighbors=3)
print(pipe[-1].n_neighbors)
```

## ColumnTransformer, make_column_transformer — разным столбцам разное {#columns}

```python norun
ColumnTransformer([(name, transformer, columns), ...], remainder="drop")
```

`columns` — номера столбцов или, для таблицы pandas, их названия. Столбцы, которые не перечислены, по умолчанию **выбрасываются**; оставить их — `remainder="passthrough"`.

```python
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

table = pd.DataFrame({"metal": ["steel", "brass", "steel"], "length": [10.0, 20.0, 30.0], "id": [1, 2, 3]})
prepare = ColumnTransformer([
    ("category", OneHotEncoder(sparse_output=False), ["metal"]),
    ("number", StandardScaler(), ["length"]),
])
print(prepare.fit_transform(table).round(2))
print(prepare.get_feature_names_out())          # the column "id" is gone
```

## CountVectorizer, TfidfVectorizer — текст в таблицу {#text}

```python norun
TfidfVectorizer(ngram_range=(1, 1), min_df=1, max_features=None, lowercase=True)
```

`CountVectorizer` считает слова, `TfidfVectorizer` ещё и уменьшает вес слов, которые есть почти везде. На входе — список строк, на выходе — разреженная матрица. Слово по умолчанию — от **двух** букв: `a` и `я` пропадают. `ngram_range=(1, 2)` добавляет пары слов: «не работает» перестаёт быть двумя отдельными словами.

```python
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

texts = ["motor is hot", "motor is noisy", "door is open"]
count = CountVectorizer()
print(count.fit_transform(texts).toarray())
print(count.get_feature_names_out())
tfidf = TfidfVectorizer().fit(texts)
row = tfidf.transform(["motor is hot"]).toarray()[0]
print({w: round(float(row[i]), 2) for w, i in sorted(tfidf.vocabulary_.items()) if row[i] > 0})
```

## SelectKBest, VarianceThreshold — оставить полезные признаки {#select}

```python norun
SelectKBest(score_func=f_classif, k=10)
VarianceThreshold(threshold=0.0)
```

`VarianceThreshold` убирает постоянные столбцы, `SelectKBest` оставляет `k` признаков, сильнее всего связанных с ответом, — каждый проверяется **по отдельности**. Отбор смотрит в `y`, поэтому его место внутри конвейера: сделанный заранее на всех данных, он сильно завышает оценку.

```python
import numpy as np
from sklearn.feature_selection import SelectKBest
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

rng = np.random.default_rng(0)
X, y = rng.normal(size=(100, 2000)), np.arange(100) % 2     # pure noise: nothing to learn
leaked = SelectKBest(k=10).fit_transform(X, y)
print("selected before the split:", cross_val_score(LogisticRegression(), leaked, y).mean().round(2))
honest = make_pipeline(SelectKBest(k=10), LogisticRegression())
print("selected inside:          ", cross_val_score(honest, X, y).mean().round(2))
```

Данные — чистый шум, честный ответ — около 0,5.
