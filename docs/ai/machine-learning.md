# LUMA machine learning

`std.ml` includes CPU algorithms implemented in Python: ordinary least-squares linear regression, binary logistic regression by gradient descent, k-nearest-neighbor classification, a numeric-feature decision-tree classifier, centroid k-means, and a one-hidden-layer tanh neural regressor. Training data is a list of objects or a `std.data` table. Configure `features` and `target`; if features are omitted, all row fields except the target are selected.

`std.ml.split(rows, ratio, seed)` returns `{train, test}` lists. Models expose `train`, `predict`, `evaluate`, and `save`; `std.ml.load(path)` restores a saved model. Model files use JSON format `luma-ml-1`. Paths are confined to the project root.

Linear and neural regressors report MSE and R². Logistic, KNN and decision-tree classifiers report accuracy. K-means is unsupervised and has no supervised `evaluate` metric. These algorithms are small, dependency-free baselines, not a high-performance numerical stack. The neural network is intentionally small and CPU-only.
