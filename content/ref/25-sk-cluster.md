---
id: sk-cluster
title: Без ответов — группы, сжатие, аномалии
branch: ml
group: scikit-learn
track: ai
summary: Кластеры KMeans и DBSCAN, главные компоненты, карта данных на плоскости, поиск необычных объектов.
---

Здесь нет `y`: модель ищет устройство самих данных. Правильного ответа, с которым можно сверить, тоже нет, поэтому результат смотрят глазами и проверяют на устойчивость. Масштаб признаков решает почти всё.

## KMeans, MiniBatchKMeans — заданное число групп {#kmeans}

```python norun
KMeans(n_clusters=8, n_init="auto", random_state=None)
```

Число групп задаёте вы. Группы получаются круглые и примерно одинаковые; вытянутые разрезает. Номера групп случайны: «0» в другом запуске может стать «1». После `fit`: `labels_`, `cluster_centers_`, `inertia_` (сумма квадратов расстояний; с ростом числа групп всегда падает).

```python
import numpy as np
from sklearn.cluster import KMeans
from sklearn.datasets import make_blobs

X, _ = make_blobs(300, centers=[[0, 0], [8, 0], [0, 8]], random_state=0)
model = KMeans(3, n_init=10, random_state=0).fit(X)
order = np.lexsort(model.cluster_centers_.round().T)
print(np.abs(model.cluster_centers_[order]).round(0))
print("sizes:", np.bincount(model.labels_))
```

## silhouette_score — сколько групп взять {#silhouette}

```python norun
silhouette_score(X, labels)
```

От −1 до 1: насколько объект ближе к своей группе, чем к соседней. Считают для нескольких чисел групп и берут наибольшее. Нужно не меньше двух групп; расстояния считаются попарно, поэтому на больших данных задайте `sample_size`.

```python
from sklearn.cluster import KMeans
from sklearn.datasets import make_blobs
from sklearn.metrics import silhouette_score

X, _ = make_blobs(300, centers=[[0, 0], [8, 0], [0, 8]], random_state=0)
for k in (2, 3, 4, 5):
    labels = KMeans(k, n_init=10, random_state=0).fit_predict(X)
    print(k, round(silhouette_score(X, labels), 2))
```

## DBSCAN, HDBSCAN — группы любой формы {#dbscan}

```python norun
DBSCAN(eps=0.5, min_samples=5)
```

Группа — там, где точек густо: не меньше `min_samples` в радиусе `eps`. Число групп находится само, форма любая, а одиночные точки получают метку **−1** — «шум». Трудность — подобрать `eps`; `HDBSCAN` обходится без него. Метода `predict` нет: новые точки не разложить.

```python
import numpy as np
from sklearn.cluster import DBSCAN, KMeans
from sklearn.datasets import make_moons

X, y = make_moons(300, noise=0.05, random_state=0)
X = np.vstack([X, [[3.0, 3.0]]])                     # one lonely point
labels = DBSCAN(eps=0.2).fit_predict(X)
print("groups:", sorted(set(labels.tolist())), " last point:", labels[-1])
print("moons separated by DBSCAN:", len({(a, b) for a, b in zip(labels[:-1].tolist(), y.tolist())}) == 2)
kmeans = KMeans(2, n_init=10, random_state=0).fit_predict(X[:-1])
print("moons separated by KMeans:", len({(a, b) for a, b in zip(kmeans.tolist(), y.tolist())}) == 2)
```

## AgglomerativeClustering — объединять по два {#agglomerative}

```python norun
AgglomerativeClustering(n_clusters=2, linkage="ward", distance_threshold=None)
```

Сначала каждый объект сам по себе, затем раз за разом сливаются две ближайшие группы. Можно задать не число групп, а расстояние, на котором остановиться: `n_clusters=None, distance_threshold=…`. Расстояния между всеми парами — поэтому для тысяч объектов, не для миллионов.

```python
import numpy as np
from sklearn.cluster import AgglomerativeClustering

holes = np.array([[10.0], [10.2], [25.0], [25.1], [25.3], [60.0]])     # measured positions, mm
model = AgglomerativeClustering(n_clusters=None, distance_threshold=2.0).fit(holes)
print("groups:", model.n_clusters_)
for label in np.unique(model.labels_):
    print(holes[model.labels_ == label].ravel())
```

## PCA, TruncatedSVD — меньше столбцов {#pca}

```python norun
PCA(n_components=None)       # an integer, or a share of the variance: 0.95
```

Находит направления, вдоль которых данные меняются сильнее всего. `PCA(0.95)` берёт столько компонент, чтобы сохранить 95 % разброса; доля каждой — `explained_variance_ratio_`. Без общего масштаба победит признак с самыми большими числами. `inverse_transform` возвращает приближение исходных данных. Для разреженных матриц (текст) — `TruncatedSVD`.

```python
from sklearn.datasets import load_digits
from sklearn.decomposition import PCA

X, _ = load_digits(return_X_y=True)
pca = PCA(0.95).fit(X)
small = pca.transform(X)
print(X.shape, "->", small.shape)
print("first shares:", pca.explained_variance_ratio_[:3].round(3))
back = pca.inverse_transform(small)
print("mean error of a pixel (0..16):", round(abs(X - back).mean(), 2))
```

## TSNE — карта для глаз {#tsne}

```python norun
TSNE(n_components=2, perplexity=30.0, random_state=None)
```

Раскладывает объекты на плоскости так, чтобы соседи остались соседями. Только для **рисунка**: расстояния между группами и их размеры ничего не значат, другой `random_state` даст другую картину. `perplexity` — примерно число соседей, меньше числа строк. Метода `transform` нет.

```python
from sklearn.datasets import load_digits
from sklearn.manifold import TSNE
from sklearn.neighbors import KNeighborsClassifier

X, y = load_digits(n_class=4, return_X_y=True)
X, y = X[:200], y[:200]
flat = TSNE(random_state=0).fit_transform(X)
print(X.shape, "->", flat.shape)
print("neighbours keep the class:", KNeighborsClassifier(5).fit(flat, y).score(flat, y) > 0.95)
```

## IsolationForest, LocalOutlierFactor, OneClassSVM — необычные объекты {#outliers}

```python norun
IsolationForest(contamination="auto", random_state=None)
LocalOutlierFactor(n_neighbors=20, novelty=False)
```

Учатся на обычных данных, когда примеров брака мало или нет. Ответ: **1** — обычный, **−1** — необычный. Непрерывная оценка — `score_samples` (меньше — страннее): по ней порог выбирают сами. `contamination=0.01` заставит назвать необычным примерно 1 % обучающих строк, даже если все хорошие. `LocalOutlierFactor` предсказывает для новых данных только с `novelty=True`.

```python
import numpy as np
from sklearn.ensemble import IsolationForest

rng = np.random.default_rng(0)
normal = rng.normal([50.0, 1.0], [2.0, 0.1], size=(500, 2))        # temperature, vibration
model = IsolationForest(random_state=0).fit(normal)
new = np.array([[50.0, 1.0], [51.0, 2.5], [80.0, 1.0]])
print(model.predict(new))
print("the first is the most normal:", model.score_samples(new).argmax() == 0)
```
