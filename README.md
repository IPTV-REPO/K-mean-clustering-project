# K-Means Image Color Compression

An MLOps and cloud learning project: K-means color quantization with automatic cluster selection, packaged as a containerized S3 worker, with core AWS infrastructure managed in Terraform.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-MiniBatchKMeans-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-containerized-2496ED?style=flat-square&logo=docker&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC?style=flat-square&logo=terraform&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-eu--west--3-FF9900?style=flat-square&logo=amazonwebservices&logoColor=white)

> **Scope.** This is a learning project built over about two months by a 3rd-year engineering student. It is not a production system. This document states explicitly which parts are implemented and tested, which are managed by Terraform, and which were only explored manually in the AWS Console.

## Contents

1. [Project Overview](#1-project-overview)
2. [Model, Worker and Python Pipeline](#2-model-worker-and-python-pipeline)
3. [Containerization, CloudWatch and Architecture Comparison](#3-containerization-cloudwatch-and-architecture-comparison)
4. [Security, Repository Hygiene and Conclusion](#4-security-repository-hygiene-and-conclusion)

---

## 1. Project Overview

The goal is to compress and quantize images by reducing them to `k` representative colors, evaluate which cluster count works best, and explore running the workload in the cloud.

### Status at a glance

| Component | Status |
|---|---|
| K-means pipeline and `k` selection | Implemented and tested locally |
| Dockerized S3 worker (`main.py`) | Implemented |
| Terraform: S3, IAM, security groups, EC2 worker (`eu-west-3`) | Implemented |
| S3 → Lambda → ECS Fargate (ECR) flow, CloudWatch | Explored manually in the AWS Console; not yet in Terraform |

### Project progression

```mermaid
flowchart LR
    A["1. Python core<br/>and tests"] --> B["2. Docker and<br/>AWS Console exploration"]
    B --> C["3. Terraform IaC"]
    C -.->|next| D["Codify the S3 / Lambda / ECS flow"]
```

**1. Python core and tests.** The modular compression and cluster-selection pipeline was built and verified locally first:

| File | Responsibility |
|---|---|
| `preprocessor.py` | Image loading and pixel-matrix preparation |
| `model.py` | Clustering, `k` evaluation and selection |
| `reconstructor.py` | Rebuilding the compressed image from cluster centers |
| `visualizer.py` | Metric plots |
| `main.py` | Entry point and S3 worker |
| `tests/` | Edge cases, integration, model, and preprocessing tests |

**2. Docker and AWS Console exploration.** The workload was containerized (`Dockerfile`, `.dockerignore`, `requirements.txt`). Cloud orchestration was then explored manually in the AWS Console: S3 buckets, ECR, ECS Fargate, Lambda event triggers, IAM roles, and CloudWatch.

**3. Terraform IaC (`terraform/`).** Core infrastructure in `eu-west-3` was codified to provision and tear down S3 buckets, IAM roles and policies, security groups, and an EC2 worker:

```text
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

| Topic | Detail |
|---|---|
| Timeline | Built and learned over about two months. |
| AI assistance | AI was used to help scaffold the Terraform while learning IaC concepts. |
| Managed by Terraform | S3 buckets, IAM roles and policies, security groups, EC2 worker. |
| Explored in the Console only | ECR, ECS Fargate, Lambda S3 trigger, CloudWatch setup. |

---

## 2. Model, Worker and Python Pipeline

### 2.1 Image compression worker (`main.py`)

`main.py` runs as a one-shot worker: it downloads an image from S3, processes it, and uploads the results to S3.

**Inputs** (CLI flags or environment variables):

| CLI flag | Environment variable | Description |
|---|---|---|
| `--input_bucket` | `INPUT_BUCKET` | S3 bucket containing the source image |
| `--input_key` | `INPUT_KEY` | S3 object key of the source image |
| `--output_bucket` | `OUTPUT_BUCKET` | S3 bucket for outputs |
| `--plot` | n/a | `action="store_true", default=True` (enabled by default) |

If a required bucket or key is missing, the script exits cleanly with an error.

**Execution flow:**

```mermaid
flowchart TD
    A["main.py"] --> B{"Bucket and key provided?"}
    B -->|No| X["Exit with error"]
    B -->|Yes| C["s3.download_file into<br/>tempfile.TemporaryDirectory()"]
    C --> D["process_image_file(local_input_path, temp_dir, plot)"]
    D --> E["s3.upload_file to output bucket"]
    E --> F["images/compressed_&lt;filename&gt;"]
    E --> G["plots/&lt;plot_file.name&gt;"]
    E --> H["metrics/&lt;stem&gt;_report.json"]
```

Each execution uses its own isolated temporary directory, and S3 access goes through `boto3`.

| Artifact | Content type | Output key |
|---|---|---|
| Compressed image | `image/jpeg` | `images/compressed_<filename>` |
| Metric plots (when `plot_paths` exist) | `image/png` | `plots/<plot_file.name>` |
| Metrics report | `application/json` | `metrics/<stem>_report.json` |

### 2.2 Clustering and `k` selection

**Candidate fitting.** For each candidate in `k_values`, `MiniBatchKMeans(n_clusters=k, random_state=42)` is fitted on a training sample, and two scores are computed:

| Score | Definition |
|---|---|
| Normalized inertia | `inertia_ / sample_count` |
| Davies-Bouldin index | `davies_bouldin_score` |

**Evaluation.** `evaluate_elbow` returns `elbow_k`. `evaluate_davies_bouldin` returns `db_k` and `min_score`.

**Selection rule:**

| Condition | Result |
|---|---|
| `elbow_k` is `None` | `selected_k = db_k`, `agreed = False` |
| `elbow_k == db_k` | `selected_k = elbow_k`, `agreed = True` |
| They disagree | `agreed = False`; compute `target_k = (elbow_k + db_k) / 2.0`, find the candidate(s) in `k_values` closest to `target_k`, and pick `max(closest_candidates)` |

A minimum floor is then applied: `optimal_k = max(selected_k, 6)`. The final `MiniBatchKMeans` model is fitted on the full pixel matrix.

**Returned values.** The pipeline returns the reconstructed image(s), the plots, and a `metrics_dict`:

```python
metrics_dict = {
    "elbow_k": ...,
    "davies_bouldin_k": ...,
    "agreed": ...,
    "optimal_k": ...,
    "min_davies_bouldin_score": ...,
    "inertia_scores": ...,
    "db_scores": ...,
}
```

---

## 3. Containerization, CloudWatch and Architecture Comparison

### 3.1 Container build

| Item | Value |
|---|---|
| Base image | Debian `trixie` with Python 3.12.15 |
| Virtual environment | `/opt/venv`, copied into `/app` |
| `PYTHONDONTWRITEBYTECODE` | `1` |
| `PYTHONUNBUFFERED` | `1` (logs stream directly to stdout, which suits CloudWatch) |
| `MPLBACKEND` | `Agg` (headless plotting) |
| Entrypoint | `python main.py` (the `Dockerfile` uses the JSON array form `["python", "main.py"]`, with comma-separated entries) |

### 3.2 Event-driven flow (AWS Console exploration, `eu-west-3`)

> **Note.** This flow was built and tested manually in the AWS Console. It is not yet codified in Terraform.

```mermaid
flowchart LR
    U["Image upload"] --> S1[("S3 input bucket")]
    S1 -->|"s3:ObjectCreated:*"| L["Lambda"]
    L -->|invokes| E["ECS Fargate task<br/>(image from ECR)<br/>runs main.py"]
    E --> S2[("S3 output bucket<br/>images/ · plots/ · metrics/")]
    L -.->|logs| CW["CloudWatch"]
    E -.->|logs| CW
```

1. An image is uploaded to the S3 input bucket.
2. The upload (`s3:ObjectCreated:*`) triggers a Lambda function.
3. Lambda invokes the containerized worker, for example on ECS Fargate using an image from ECR.
4. The container runs `main.py` and writes outputs to the S3 output bucket under `images/`, `plots/`, and `metrics/`.
5. Amazon CloudWatch collects logs and supports monitoring and debugging of failed or successful runs.

**Clarifications:**

- Metrics are written as a JSON report to S3. They are not published as custom CloudWatch metrics.
- The original architecture diagram was AI-generated and contains minor synthetic text quirks. It illustrates the flow and is not a precise specification.

### 3.3 Terraform IaC vs. AWS Console workflow

| Aspect | Terraform IaC (`s3.tf`, `iam.tf`, `ec2.tf`) | AWS Console + Docker / ECR / ECS / Lambda / S3 |
|---|---|---|
| Reproducibility | High: the same code produces the same infrastructure | Low: manual steps are hard to repeat exactly |
| Cleanup | `terraform destroy` | Manual; easy to leave resources behind |
| Auditability | Reviewable in Git | Depends on documentation and memory |
| Learning value | IaC concepts, state, plan and apply | Understanding the services and how they connect |
| Architecture | S3, IAM, security groups, EC2 worker | Event-driven: S3 → Lambda → ECS Fargate (ECR) → S3, with CloudWatch logs |
| Current status | Implemented | Explored manually |

**Why Terraform is the better fit today**

- Infrastructure in `eu-west-3` can be created and torn down reproducibly.
- `terraform destroy` makes cleanup predictable and helps control cost.
- S3 buckets must be emptied before destroy; otherwise AWS returns `BucketNotEmpty`.

**Why the container flow is the target architecture**

- It is event-driven and scales per upload, with no always-on instance.
- It fits the containerized worker well.
- It becomes most valuable once ECR, ECS, Lambda, and the S3 trigger are codified in Terraform.

---

## 4. Security, Repository Hygiene and Conclusion

### 4.1 Security

| Control | Detail |
|---|---|
| S3 Block Public Access | Enabled on buckets |
| Default encryption | `AES256` |
| Credentials | IAM roles instead of static access keys |

### 4.2 Repository hygiene

| Practice | Detail |
|---|---|
| Excluded from Git | Terraform state, caches, the `.terraform/` directory, and `.env` files |
| Tracked in Git | `.terraform.lock.hcl`, to keep provider versions consistent |
| `terraform.tfvars` | Audited to contain non-sensitive values only |
| Cleanup | Empty the buckets, run `terraform destroy`, then check the Console for leftover resources |

> **Important.** Resources created manually in the Console are not removed by `terraform destroy`. Check for leftover ECR repositories, ECS resources, Lambda functions, and CloudWatch log groups.

### 4.3 Conclusion and next steps

Over two months, this project moved from a locally tested Python pipeline, to a Docker image, to hands-on AWS Console exploration, and then to Terraform for the core infrastructure. The Python pipeline and the Terraform configuration are implemented. The container, Lambda, and ECS flow is understood and tested manually but not automated. The main takeaway for me as a 3rd-year student was seeing how the pieces fit together, and why infrastructure as code matters once you have configured things by hand.

**Next milestone:** codify the containerized S3 → Lambda → ECS Fargate (ECR) flow, including the CloudWatch log configuration, in Terraform, so the full event-driven architecture can be created and destroyed from code.
