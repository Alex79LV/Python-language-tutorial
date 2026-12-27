---
id: sk-regress
title: Регрессия
branch: ml
group: scikit-learn
track: ai
summary: Предсказать число — прямая, регуляризация, устойчивость к выбросам, лес и преобразование ответа.
---

Ответ регрессии — число. `score` возвращает R²: 1 — точно, 0 — не лучше среднего, меньше нуля — хуже среднего. Ошибку в единицах измерения даёт `mean_absolute_error`.

## LinearRegression — прямая по точкам {#linear}

```python norun
LinearRegression(fit_intercept=True, positive=False)
```

Наименьшие квадраты: `y = X @ coef_ + intercept_`. Масштабировать не обязательно. За пределами обучающих данных прямая продолжается как ни в чём не бывало — предсказаниям там верить нельзя.

```python
import numpy as np
from sklearn.linear_model import LinearRegression

volts = np.array([[1.0], [2.0], [3.0], [4.0]])
code = np.array([207.0, 411.0, 617.0, 821.0])          # an ADC at known voltages
line = LinearRegression().fit(volts, code)
print("slope:", line.coef_.round(2), " offset:", round(line.intercept_, 2))
print("at 2.5 V:", line.predict([[2.5]]).round(1))
```

## Ridge, Lasso, ElasticNet — линейная с ограничением весов {#ridge}

```python norun
Ridge(alpha=1.0)
Lasso(alpha=1.0)
ElasticNet(alpha=1.0, l1_ratio=0.5)
```

`Ridge` уменьшает все веса и спасает, когда признаки похожи друг на друга. `Lasso` обнуляет лишние — заодно отбирает признаки. Больше `alpha` — сильнее ограничение (у `LogisticRegression` наоборот: там `C`). Масштаб нужен. `RidgeCV` и `LassoCV` подбирают `alpha` сами.

```python
import numpy as np
from sklearn.linear_model import Lasso, LinearRegression, Ridge

rng = np.random.default_rng(0)
x = rng.normal(size=50)
X = np.column_stack([x, x + rng.normal(0, 0.01, 50), rng.normal(size=50)])   # two almost equal columns
y = 3 * x + rng.normal(0, 0.1, 50)
for model in (LinearRegression(), Ridge(1.0), Lasso(0.1)):
    print(f"{type(model).__name__:17}", model.fit(X, y).coef_.round(2))
```

## HuberRegressor, RANSACRegressor — когда есть выбросы {#robust}

```python norun
HuberRegressor(epsilon=1.35)
RANSACRegressor(estimator=None, residual_threshold=None, random_state=None)
```

Квадрат ошибки позволяет одной плохой точке увести прямую. `HuberRegressor` уменьшает вес далёких точек, `RANSACRegressor` ищет прямую, с которой согласно большинство, а остальное отбрасывает; какие точки признаны хорошими — `inlier_mask_`.

```python
import numpy as np
from sklearn.linear_model import HuberRegressor, LinearRegression, RANSACRegressor

X = np.arange(20.0).reshape(-1, 1)
y = 2 * X.ravel() + 1
y[[17, 19]] = 0                                      # the sensor dropped out twice
print("least squares:", LinearRegression().fit(X, y).coef_.round(2))
print("Huber:        ", HuberRegressor().fit(X, y).coef_.round(2))
ransac = RANSACRegressor(random_state=0).fit(X, y)
print("RANSAC:       ", ransac.estimator_.coef_.round(2), "rejected:", np.flatnonzero(~ransac.inlier_mask_))
```

## RandomForestRegressor, DecisionTreeRegressor, KNeighborsRegressor — без формулы {#trees}

```python norun
RandomForestRegressor(n_estimators=100, min_samples_leaf=1, max_features=1.0, random_state=None)
```

Повторяют любую кривую, но ответ — среднее виденных значений, поэтому **за край данных они не выходят**: предсказание там постоянно. Для растущего ряда это ошибка, для защиты от нелепых значений — удобство.

```python
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

X = np.arange(10.0).reshape(-1, 1)
y = 5 * X.ravel()
forest = RandomForestRegressor(random_state=0).fit(X, y)
line = LinearRegression().fit(X, y)
print("inside  4.5:", forest.predict([[4.5]]).round(1), line.predict([[4.5]]).round(1))
print("outside 20 :", forest.predict([[20.0]]).round(1), line.predict([[20.0]]).round(1))
```

## TransformedTargetRegressor — учить логарифм ответа {#target}

```python norun
TransformedTargetRegressor(regressor, func=np.log, inverse_func=np.exp)
```

Цены, сроки, размеры часто меняются «в разы». Модель учится на `log(y)`, а ответ сразу переводится обратно — не нужно помнить о `np.exp`. Если в ответах есть нули, берут `np.log1p` и `np.expm1`.

```python
import numpy as np
from sklearn.compose import TransformedTargetRegressor
from sklearn.linear_model import LinearRegression

hours = np.arange(8.0).reshape(-1, 1)
cells = 100 * 2 ** hours.ravel()                     # doubles every hour
plain = LinearRegression().fit(hours, cells)
logged = TransformedTargetRegressor(LinearRegression(), func=np.log, inverse_func=np.exp).fit(hours, cells)
print("true 200, plain:", plain.predict([[1.0]]).round(), " log:", logged.predict([[1.0]]).round())
```
