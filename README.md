# K-Means Image Color Compression: an MLOps / AWS Learning Project

A K-means based image color quantization pipeline, built over two months as a 3rd-year engineering student interested in MLOps and cloud/DevOps. The project goes from a local Python pipeline, to a Docker container, to manual exploration of AWS services, to Terraform-managed core infrastructure in `eu-west-3` (Paris).

> **Scope note:** This is a learning project. It shows the progression and the reasoning behind each step. It is **not** a fully automated production system. The sections below say clearly what is codified in Terraform and what was only explored by hand in the AWS Console.

---

## 1. Project Overview

**Goal:** compress/quantize images by reducing them to `k` representative colors, evaluate which `k` is a good choice, and explore running the workload in the cloud.

### Project progression

| Stage | What was done | Status |
|-------|---------------|--------|
| **1. Python core & tests** | Modular compression and cluster-selection pipeline, verified locally first | Implemented and tested |
| **2. Docker & AWS Console exploration** | Containerized the worker; manually explored S3, ECR, ECS Fargate, Lambda triggers, IAM roles, CloudWatch | Docker image: implemented. AWS flow: **explored manually in the Console** |
| **3. Terraform IaC** | Codified core infrastructure: S3 buckets, IAM roles/policies, security groups, EC2 worker | Implemented in `terraform/` |

#### 1. Python core & tests
The pipeline was built and verified locally before any cloud work:

- `preprocessor.py`: image loading and pixel-matrix preparation
- `model.py`: clustering, `k` evaluation and selection
- `reconstructor.py`: rebuilding the compressed image from cluster centers
- `visualizer.py`: metric plots
- `main.py`: entry point / worker
- `tests/`: edge cases, integration, model, and preprocessing tests

#### 2. Docker & AWS Console exploration
The workload was containerized (`Dockerfile`, `.dockerignore`, `requirements.txt`). I then explored cloud orchestration **manually in the AWS Console**: S3 buckets, ECR, ECS Fargate, Lambda event triggers, IAM roles, and CloudWatch.

#### 3. Terraform IaC (`terraform/`)
Core infrastructure in `eu-west-3` was codified to provision and tear down S3 buckets, IAM roles/policies, security groups, and an EC2 worker:

```
terraform/
├── providers.tf
├── variables.tf
├── terraform.tfvars
├── .terraform.lock.hcl
├── s3.tf
├── iam.tf
└── ec2.tf
```

### Transparency
- I built and learned this project over about two months as a 3rd-year student.
- I used AI assistance to help scaffold the Terraform code while I was learning IaC concepts. I reviewed and adjusted it as I went.
- **Managed by Terraform:** S3 buckets, IAM roles/policies, security groups, EC2 worker.
- **Explored manually in the AWS Console (not in Terraform yet):** ECR, ECS Fargate, Lambda S3 trigger, and the CloudWatch setup.

---

## 2. Model, Worker & Python Pipeline

### `main.py` as an image compression worker

`main.py` runs as a one-shot worker: download an image from S3, process it, upload the results to S3.

**Inputs** (CLI flags or environment variables):

| CLI flag | Environment variable | Description |
|----------|---------------------|-------------|
| `--input_bucket` | `INPUT_BUCKET` | S3 bucket containing the source image |
| `--input_key` | `INPUT_KEY` | S3 object key of the source image |
| `--output_bucket` | `OUTPUT_BUCKET` | S3 bucket for outputs |
| `--plot` | n/a | `action="store_true", default=True` (plots enabled by default) |

If a required bucket or key is missing, the script exits cleanly with an error.

**Execution flow:**

1. Uses `boto3` (`s3.download_file`) to fetch the input image into an isolated `tempfile.TemporaryDirectory()`, created fresh for each execution.
2. Calls `process_image_file(local_input_path, temp_dir, plot=args.plot)`.
3. Uploads artifacts with `s3.upload_file` to the output bucket:

| Artifact | Content type | Output key |
|----------|--------------|------------|
| Compressed image | `image/jpeg` | `images/compressed_<filename>` |
| Metric plots (when `plot_paths` exist) | `image/png` | `plots/<plot_file.name>` |
| Metrics report | `application/json` | `metrics/<stem>_report.json` |

### Clustering and `k` selection

1. **Candidate fitting:** for each candidate in `k_values`, fit `MiniBatchKMeans(n_clusters=k, random_state=42)` on a training sample.
2. **Scores per candidate:**
   - Normalized inertia: `inertia_ / sample_count`
   - Davies-Bouldin index: `davies_bouldin_score`
3. **Evaluation:** `evaluate_elbow` produces `elbow_k`. `evaluate_davies_bouldin` returns `db_k` and `min_score`.
4. **Selection rule:**
   - If `elbow_k` is `None`: fall back to `db_k` (`agreed = False`).
   - If `elbow_k == db_k`: use that value (`agreed = True`).
   - If they disagree (`agreed = False`): compute `target_k = (elbow_k + db_k) / 2.0`, find the candidate(s) in `k_values` closest to `target_k`, and pick `max(closest_candidates)`.
5. **Minimum floor:** `optimal_k = max(selected_k, 6)`.
6. **Final model:** fit a final `MiniBatchKMeans` on the full pixel matrix.
7. **Returned values:** `metrics_dict` with the keys below, plus the reconstructed image(s) and plots.

```text
metrics_dict = {
  elbow_k, davies_bouldin_k, agreed, optimal_k,
  min_davies_bouldin_score, inertia_scores, db_scores
}
```

---

## 3. Containerization, CloudWatch & Architecture Comparison

### Container build

- **Base:** Debian `trixie` with Python 3.12.15
- Virtual environment at `/opt/venv`, copied into `/app`
- `PYTHONDONTWRITEBYTECODE=1`
- `PYTHONUNBUFFERED=1` (logs stream straight to stdout, which is useful for CloudWatch)
- `MPLBACKEND=Agg` (headless Matplotlib plotting, no display needed)
- Entrypoint: `python main.py`. The `Dockerfile` uses the JSON array form `["python", "main.py"]`, so the entries are comma-separated.

### Event-driven flow (AWS Console exploration, `eu-west-3`)

![Architecture diagram](docs/architecture.png)
<!-- Adjust the path to wherever the diagram lives in the repo. -->

This flow was built and tested **manually in the AWS Console**. It is **not** yet codified in Terraform.

1. An image is uploaded to the **S3 input bucket**.
2. The upload (`s3:ObjectCreated:*`) triggers a **Lambda** function.
3. Lambda invokes the containerized worker, e.g. on **ECS Fargate** using an image from **ECR**.
4. The container runs `main.py` and writes outputs to the **S3 output bucket** under `images/`, `plots/`, and `metrics/`.
5. **Amazon CloudWatch** collects logs and helps monitor and debug failed or successful runs.

**Clarifications:**
- Metrics are written as a **JSON report to S3**. They are **not** published as custom CloudWatch metrics.
- The architecture diagram was AI-generated and contains minor synthetic text quirks. Treat it as an illustration of the flow, not a precise spec.

### Terraform IaC vs. AWS Console + Docker/ECR/ECS/Lambda/S3

| Aspect | Terraform IaC (`s3.tf`, `iam.tf`, `ec2.tf`) | AWS Console + Docker/ECR/ECS/Lambda/S3 |
|--------|---------------------------------------------|----------------------------------------|
| Reproducibility | High: same code gives the same infrastructure | Low: manual clicks are hard to repeat exactly |
| Cleanup | `terraform destroy` | Manual, easy to leave resources behind |
| Auditability | Reviewable in Git | Depends on memory and screenshots |
| Learning value | IaC concepts, state, plan/apply | Understanding services and how they connect |
| Architecture | S3, IAM, security groups, EC2 worker | Event-driven: S3 → Lambda → ECS Fargate (from ECR) → S3, with CloudWatch logs |
| Current status | Implemented | Explored manually |

**Why Terraform is the best fit right now:**
- Infrastructure can be created and torn down reproducibly in `eu-west-3`.
- `terraform destroy` makes cleanup predictable and helps control costs.
- Note: S3 buckets must be **emptied before destroy**, otherwise AWS returns `BucketNotEmpty`.

**Why the container flow is the target architecture:**
- It is event-driven and scales per upload, with no always-on instance.
- It is a good fit for the containerized worker.
- It is most valuable once ECR, ECS, Lambda, and the S3 trigger are also codified in Terraform.

---

## 4. Security, Repo Hygiene & Conclusion

### Security
- **S3 Block Public Access** enabled on buckets.
- **Default encryption** with `AES256`.
- **IAM roles instead of static access keys**, with no long-lived credentials in code or containers.

### Repo hygiene
- Keep out of Git: Terraform state, caches, the `.terraform/` directory, and `.env` files.
- **Do track** `.terraform.lock.hcl` so provider versions stay consistent.
- Audit `terraform.tfvars` so it contains **non-sensitive values only**.
- After experiments, run `terraform destroy` (after emptying the buckets) and **check the AWS Console for leftover resources** created manually, such as ECR repositories, ECS resources, Lambda functions, and CloudWatch log groups.

### Conclusion & Next Steps

Over two months, I moved from a local Python pipeline with tests, to a Docker image, to hands-on AWS Console exploration, and then to Terraform for the core infrastructure. The Python and Terraform parts are implemented. The container/Lambda/ECS flow is understood and tested manually but not automated. As a 3rd-year student, the main thing I gained was seeing how the pieces fit together, and why IaC matters once you have clicked through the console a few times.

**Next milestone:** codify the containerized S3 → Lambda → ECS Fargate (ECR) flow, including the CloudWatch log configuration, in Terraform, so the full event-driven architecture can be created and destroyed from code.
