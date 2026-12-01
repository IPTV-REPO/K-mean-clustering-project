import argparse
import json
import os
import pathlib
import sys
import tempfile
import time
import boto3

from model import train_kmeans
from preprocessor import load_and_preprocess
from reconstructor import reconstruct_image
from visualizer import plot_3d_clusters, plot_evaluation_curves

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
CANDIDATE_K_VALUES = [4, 6, 8, 10, 12, 14, 16, 18, 20]


def process_image_file(file_path, output_dir, candidate_k_values=None, plot=False):
    if candidate_k_values is None:
        candidate_k_values = CANDIDATE_K_VALUES

    # Skip hidden files, directories, and unsupported image formats.
    if not file_path.is_file() or file_path.name.startswith("."):
        return None, None

    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return None, None

    output_path = pathlib.Path(output_dir) / f"compressed_{file_path.name}"

    try:
        start_time = time.time()

        # Preprocess the image into a matrix suitable for K-Means.
        matrix, original_shape = load_and_preprocess(str(file_path))

        # Test candidate K values and select/train the final model.
        model_metrics, train_model = train_kmeans(matrix, candidate_k_values)

        # Reconstruct the compressed image using the trained model.
        final_image = reconstruct_image(train_model, original_shape)
        final_image.save(output_path)

        end_time = time.time()

        generated_plots = []
        if plot:
            curves_path = pathlib.Path(output_dir) / f"{file_path.stem}_curves.png"
            clusters_path = pathlib.Path(output_dir) / f"{file_path.stem}_3d_clusters.png"

            plot_evaluation_curves(
                candidate_k_values,
                model_metrics,
                curves_path,
            )
            plot_3d_clusters(
                matrix,
                train_model,
                clusters_path,
            )

            generated_plots.extend([curves_path, clusters_path])

        # Remove detailed score arrays from the output JSON.
        clean_metrics = model_metrics.copy()
        clean_metrics.pop("inertia_scores", None)
        clean_metrics.pop("db_scores", None)

        metrics_dict = {
            "input": str(file_path),
            "output": str(output_path),
            "execution_time_seconds": end_time - start_time,
            "clustering_metrics": clean_metrics,
        }

        return metrics_dict, generated_plots

    except Exception as exc:
        print(f"Failed to process {file_path.name}: {exc}")
        return None, None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Image Compression Worker")

    parser.add_argument(
        "--input_bucket",
        required=False,
        default=os.getenv("INPUT_BUCKET"),
    )
    parser.add_argument(
        "--input_key",
        required=False,
        default=os.getenv("INPUT_KEY"),
    )
    parser.add_argument(
        "--output_bucket",
        required=False,
        default=os.getenv("OUTPUT_BUCKET"),
    )
    parser.add_argument("--plot", action="store_true", default=True)

    args = parser.parse_args()

    if not args.input_bucket or not args.input_key or not args.output_bucket:
        sys.stderr.write(
            "Error: input_bucket, input_key, and output_bucket "
            "must be provided as arguments or environment variables.\n"
        )
        sys.exit(1)

    s3 = boto3.client("s3")

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_dir = pathlib.Path(temp_dir)

        filename = pathlib.Path(args.input_key).name
        stem = pathlib.Path(args.input_key).stem
        local_input_path = temp_dir / filename
        local_output_path = temp_dir / f"compressed_{filename}"
        local_json_path = temp_dir / f"{stem}_report.json"

        # 1. Download input image from S3
        s3.download_file(
            args.input_bucket,
            args.input_key,
            str(local_input_path),
        )

        # 2. Process image and generate outputs
        result, plot_paths = process_image_file(
            local_input_path,
            temp_dir,
            plot=args.plot,
        )

        if result:
            # Save metrics report locally
            with open(local_json_path, "w") as f:
                json.dump(result, f, indent=4)

            # 3. Upload Compressed Image -> images/
            s3_image_key = f"images/compressed_{filename}"
            s3.upload_file(
                str(local_output_path),
                args.output_bucket,
                s3_image_key,
                ExtraArgs={"ContentType": "image/jpeg"},
            )

            # 4. Upload Metric Plots -> plots/
            if plot_paths:
                for plot_file in plot_paths:
                    s3_plot_key = f"plots/{plot_file.name}"
                    s3.upload_file(
                        str(plot_file),
                        args.output_bucket,
                        s3_plot_key,
                        ExtraArgs={"ContentType": "image/png"},
                    )

            # 5. Upload JSON Metrics Report -> metrics/
            s3_json_key = f"metrics/{stem}_report.json"
            s3.upload_file(
                str(local_json_path),
                args.output_bucket,
                s3_json_key,
                ExtraArgs={"ContentType": "application/json"},
            )

            print(f"Successfully processed {args.input_key}:")
            print(f" - Image:   s3://{args.output_bucket}/{s3_image_key}")
            print(f" - Metrics: s3://{args.output_bucket}/{s3_json_key}")
            if plot_paths:
                print(f" - Plots:   s3://{args.output_bucket}/plots/")