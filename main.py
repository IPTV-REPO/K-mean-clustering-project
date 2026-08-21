import argparse
import json
import pathlib
import time

from model import train_kmeans
from preprocessor import load_and_preprocess
from reconstructor import reconstruct_image
from visualizer import plot_3d_clusters, plot_evaluation_curves

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
CANDIDATE_K_VALUES = [4, 6, 8, 10, 12, 14, 16, 18, 20]


def process_image_file(file_path, output_dir, candidate_k_values=None, plot=False):
    if candidate_k_values is None:
        candidate_k_values = CANDIDATE_K_VALUES

    if not file_path.is_file() or file_path.name.startswith("."):
        return None

    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return None

    output_path = pathlib.Path(output_dir) / f"compressed_{file_path.name}"

    try:
        start_time = time.time()
        matrix, original_shape = load_and_preprocess(str(file_path))
        model_metrics, train_model = train_kmeans(matrix, candidate_k_values)
        final_image = reconstruct_image(train_model, original_shape)
        final_image.save(output_path)
        end_time = time.time()

        if plot:
            plot_evaluation_curves(
                candidate_k_values,
                model_metrics,
                pathlib.Path(output_dir) / f"{file_path.stem}_curves.png",
            )
            plot_3d_clusters(
                matrix,
                train_model,
                pathlib.Path(output_dir) / f"{file_path.stem}_3d_clusters.png",
            )

        clean_metrics = model_metrics.copy()
        clean_metrics.pop("inertia_scores", None)
        clean_metrics.pop("db_scores", None)

        metrics_dict = {
            "input": str(file_path),
            "output": str(output_path),
            "execution_time_seconds": end_time - start_time,
            "clustering_metrics": clean_metrics,
        }
        return metrics_dict

    except Exception as exc:
        print(f"Failed to process {file_path.name}: {exc}")
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Image Compression")
    parser.add_argument("--input_dir", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()

    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    batch_results = []
    for file_path in pathlib.Path(args.input_dir).iterdir():
        metrics = process_image_file(
            file_path,
            output_dir,
            candidate_k_values=CANDIDATE_K_VALUES,
            plot=args.plot,
        )
        if metrics is not None:
            batch_results.append(metrics)

    experiment_results_path = output_dir / "experiment_results.json"
    experiment_results_path.write_text(json.dumps(batch_results, indent=4), encoding="utf-8")
    print(json.dumps(batch_results, indent=4))

    