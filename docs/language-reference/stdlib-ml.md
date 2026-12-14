# std.ml

Import with `import std.ml`. The module provides small, in-process educational machine-learning implementations. It is not a replacement for optimized numerical frameworks.

## Model constructors

Each constructor accepts an optional configuration object:

| Constructor | Algorithm |
|---|---|
| `linear_regression(config)` | Linear least-squares regression |
| `logistic_regression(config)` | Logistic classification |
| `knn(config)` | k-nearest-neighbors classification |
| `decision_tree(config)` | Numeric-feature decision tree |
| `kmeans(config)` | k-means clustering |
| `neural_network(config)` | Small tanh neural network for numeric targets |

Common configuration:
- `features`: list of input column names; if omitted, all first-row keys except target are used.
- `target`: target column name; default `"label"`.
- `learning_rate`: logistic/neural training rate; default 0.1.
- `epochs`: training iterations; default 500 for logistic/neural, 50 for k-means.
- `hidden`: neural hidden-layer size; default max(3, feature_count × 2).
- `seed`: neural initialization seed; default 7.
- `k`: KNN neighbor count; default 3.
- `max_depth`: decision-tree maximum depth; default 5.
- `clusters`: k-means cluster count; default 3.

## Model methods/properties

| Member | Arguments | Description |
|---|---|---|
| `train(data)` | 1 | Train and return the model |
| `predict(record)` | 1 | Predict for one object with feature fields |
| `evaluate(data)` | 1 | Return metrics for labeled rows |
| `save(path)` | 1 | Save model JSON under project root |
| `features` | property | Selected feature names |
| `trained` | property | Whether training completed |

Evaluation returns `mse` and `r2` for linear/neural regression, and `accuracy` for logistic/KNN/tree classification. K-means is unsupervised and cannot use supervised `evaluate`.

## Other functions

- `split(data, ratio=0.8, seed=7)`: shuffle and split rows into `{train, test}`; requires at least two rows and a ratio strictly between 0 and 1.
- `load(path)`: load a supported `luma-ml-1` model JSON file from under the project root.

```luma
import std.ml
let data = [
    {hours: 1, score: 50},
    {hours: 2, score: 60},
    {hours: 3, score: 70},
    {hours: 4, score: 80},
]
let parts = std.ml.split(data, 0.75, 7)
let model = std.ml.linear_regression({features: ["hours"], target: "score"})
model.train(parts.train)
say model.predict({hours: 5})
say model.evaluate(parts.test)
```

Training expects numeric feature values. The implementations are intentionally compact and have algorithm-specific assumptions; validate data quality and model behavior before relying on predictions.
