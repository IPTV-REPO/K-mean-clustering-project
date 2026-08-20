import numpy as np
from sklearn.metrics import davies_bouldin_score
from sklearn.cluster import MiniBatchKMeans
from kneed import KneeLocator
from preprocessor import load_and_preprocess

def evaluate_elbow(k_values,inertia_scores):
    kl=KneeLocator(k_values, inertia_scores, curve="convex", direction="decreasing")
    return kl.elbow

def evaluate_davies_bouldin(k_values,db_scores):
    best_index=np.argmin(db_scores)
    best_k=k_values[best_index]
    min_score = db_scores[best_index]

    return best_k,min_score
    


def train_kmeans(matrix, k_values):
    inertia_scores = []
    db_scores = []
    if matrix.shape[0] > 30000:
        np.random.seed(42)
        sample_indices = np.random.choice(matrix.shape[0], size=30000, replace=False)
        train_sample = matrix[sample_indices]
    else:
        train_sample = matrix

    # fit a model for each k and collect inertia
    for k in k_values:
        model = MiniBatchKMeans(n_clusters=k, random_state=42)
        model.fit(train_sample)
        mean_inertia = model.inertia_ / train_sample.shape[0]
        inertia_scores.append(mean_inertia)
        score=davies_bouldin_score(train_sample,model.labels_)
        db_scores.append(score)

    elbow_k = evaluate_elbow(k_values, inertia_scores)
    db_k ,min_score= evaluate_davies_bouldin(k_values, db_scores)

    if elbow_k is None:
        selected_k = db_k
        agreed = False
    elif elbow_k == db_k:
        selected_k = elbow_k
        agreed = True
    else:
        agreed = False
        target_k = (elbow_k + db_k) / 2.0
        distances = [abs(k - target_k) for k in k_values]
        minimum_distance = min(distances)
        closest_candidates = [
            k for k, distance in zip(k_values, distances)
            if distance == minimum_distance
        ]
        selected_k = max(closest_candidates)

    optimal_k = max(selected_k, 6)

    # train final model with optimal k
    final_model = MiniBatchKMeans(n_clusters=optimal_k, random_state=42)
    final_model.fit(matrix)

    metrics_dict = {
    "elbow_k": int(elbow_k) if elbow_k else None,
    "davies_bouldin_k": int(db_k),
    "agreed": agreed,
    "optimal_k": int(optimal_k),
    "min_davies_bouldin_score": float(min_score),
    "inertia_scores": [float(score) for score in inertia_scores],
    "db_scores": [float(score) for score in db_scores]
    }
    return metrics_dict ,final_model


if __name__ == "__main__":
    matrix, original_shape = load_and_preprocess("C:/Users/HP/Documents/kraya/project/K-means-MLops/data/beach.jpg")
    candidate_k_values = [4, 6, 8, 10, 12, 14, 16, 18, 20]
    metrics, train_model = train_kmeans(matrix, candidate_k_values)
    print(metrics)
    

