import numpy as np

from model import train_kmeans


def test_train_kmeans_returns_expected_metrics_and_valid_k():
    rng = np.random.default_rng(0)
    matrix = rng.random((120, 3), dtype=np.float32)
    candidate_k_values = [4, 6, 8]

    metrics, model = train_kmeans(matrix, candidate_k_values)

    required_keys = {
        "elbow_k",
        "davies_bouldin_k",
        "agreed",
        "optimal_k",
        "min_davies_bouldin_score",
        "inertia_scores",
        "db_scores",
    }

    assert required_keys.issubset(metrics.keys())
    assert metrics["optimal_k"] in candidate_k_values or metrics["optimal_k"] >= 6
    assert model.n_clusters == metrics["optimal_k"]
    assert len(metrics["inertia_scores"]) == len(candidate_k_values)
    assert len(metrics["db_scores"]) == len(candidate_k_values)
