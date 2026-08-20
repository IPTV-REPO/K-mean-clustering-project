import numpy as np
from mpl_toolkits.mplot3d import Axes3D
import logging
logging.getLogger("matplotlib").setLevel(logging.ERROR)
import matplotlib.pyplot as plt

def plot_evaluation_curves(k_values, model_metrics, output_path):
    inertia_scores = model_metrics["inertia_scores"]
    db_scores = model_metrics["db_scores"]
    elbow_k = model_metrics["elbow_k"]
    db_k = model_metrics["davies_bouldin_k"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

    ax1.plot(k_values, inertia_scores, marker="o")
    if elbow_k is not None:
        ax1.axvline(elbow_k, color="red", linestyle="--")
        if elbow_k in k_values:
            elbow_index = k_values.index(elbow_k)
            ax1.scatter(
                elbow_k,
                inertia_scores[elbow_index],
                color="red",
                s=80,
                zorder=5,
            )

    ax1.set_title("Elbow Method")
    ax1.set_xlabel("k")
    ax1.set_ylabel("Inertia")

    ax2.plot(k_values, db_scores, marker="o")
    ax2.axvline(db_k, color="red", linestyle="--")
    if db_k in k_values:
        db_index = k_values.index(db_k)
        ax2.scatter(
            db_k,
            db_scores[db_index],
            color="red",
            s=80,
            zorder=5,
        )

    ax2.set_title("Davies-Bouldin Score")
    ax2.set_xlabel("k")
    ax2.set_ylabel("Score")

    plt.tight_layout()
    plt.savefig(output_path)
    plt.close(fig)


def plot_3d_clusters(matrix, model, output_path):
    sample_size = min(2500, matrix.shape[0])
    sample_indices = np.random.choice(matrix.shape[0], size=sample_size, replace=False)
    sampled_matrix = matrix[sample_indices]
    scaled_centers = model.cluster_centers_ 
    

    fig = plt.figure()
    ax = fig.add_subplot(111, projection="3d")
    ax.scatter(
        sampled_matrix[:, 0],
        sampled_matrix[:, 1],
        sampled_matrix[:, 2],
        c=sampled_matrix,
        alpha=0.6,
    )
    ax.scatter(
        scaled_centers[:, 0],
        scaled_centers[:, 1],
        scaled_centers[:, 2],
        c=scaled_centers,
        marker="o",
        s=200,
        edgecolors="black",
        linewidths=1.5,
    )
    ax.set_xlabel("Red")
    ax.set_ylabel("Green")
    ax.set_zlabel("Blue")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_zlim(0, 1)

    plt.tight_layout()
    plt.savefig(output_path)
    plt.close(fig)
