import argparse
import time
import json
import os
from model import train_kmeans
from preprocessor import load_and_preprocess
from reconstructor import reconstruct_image
from visualizer import plot_evaluation_curves, plot_3d_clusters

if __name__=="__main__": 
    parser = argparse.ArgumentParser(description="Image Compression")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--plot", action="store_true")
    args=parser.parse_args()
    start_time=time.time()

    matrix,original_shape=load_and_preprocess(args.input)
    candidate_k_values=[4, 6, 8, 10, 12, 14, 16, 18, 20]

    model_metrics,train_model=train_kmeans(matrix, candidate_k_values)
    output_directory = os.path.dirname(args.output) or "."
    os.makedirs(output_directory, exist_ok=True)
    final_image = reconstruct_image(train_model, original_shape)
    final_image.save(args.output)

    end_time=time.time()

    if args.plot:
        plot_evaluation_curves(
            candidate_k_values,
            model_metrics,
            os.path.join(output_directory, "evaluation_curves.png"),
        )
        plot_3d_clusters(
            matrix,
            train_model,
            os.path.join(output_directory, "3d_clusters.png"),
        )

    time_taken=end_time-start_time
    clean_metrics = model_metrics.copy()
    clean_metrics.pop("inertia_scores", None)
    clean_metrics.pop("db_scores", None)

    metrics_dict = {
        "input": args.input,
        "output": args.output,
        "execution_time_seconds": time_taken,
        "clustering_metrics": clean_metrics
    }
    print(json.dumps(metrics_dict, indent=4))

    