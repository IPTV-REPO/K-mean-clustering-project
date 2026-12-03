<div align="center">

<h1>K-Means Image Color Compression</h1>

<p>An MLOps and cloud learning project: K-means color quantization with automatic cluster selection, packaged as a containerized S3 worker, with core AWS infrastructure managed in Terraform.</p>

<img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/scikit--learn-MiniBatchKMeans-F7931E?style=flat-square&logo=scikitlearn&logoColor=white" alt="scikit-learn">
<img src="https://img.shields.io/badge/Docker-containerized-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker">
<img src="https://img.shields.io/badge/Terraform-IaC-7B42BC?style=flat-square&logo=terraform&logoColor=white" alt="Terraform">
<img src="https://img.shields.io/badge/AWS-eu--west--3-FF9900?style=flat-square&logo=amazonwebservices&logoColor=white" alt="AWS">

</div>



## Contents

1. [Goals](#1-goals)
2. [Project Overview](#2-project-overview)
3. [Tech Stack](#3-tech-stack)
4. [Folder Structure](#4-folder-structure)
5. [How It Works](#5-how-it-works)
6. [Model, Worker and Python Pipeline](#6-model-worker-and-python-pipeline)
7. [Containerization, CloudWatch and Architecture Comparison](#7-containerization-cloudwatch-and-architecture-comparison)
8. [Security, Repository Hygiene and Conclusion](#8-security-repository-hygiene-and-conclusion)

---

## 1. Goals

This project is intended to:

- Build a modular K-means image color compression pipeline and verify it with tests.
- Select the number of colors automatically, by combining the elbow method and the Davies-Bouldin index under a documented rule.
- Package the pipeline as a container that reads images from S3 and writes the compressed image, plots, and a metrics report back to S3.
- Explore event-driven execution on AWS (S3, Lambda, ECS Fargate, CloudWatch).
- Practice infrastructure as code by managing core AWS infrastructure in Terraform, with reproducible provisioning and teardown.

---

## 2. Project Overview

The pipeline compresses and quantizes images by reducing them to `k` representative colors and evaluates which cluster count works best. It runs locally, in a container, and as part of AWS infrastructure explored in two ways: manually in the Console, and through Terraform.



### Project progression

```mermaid
flowchart LR
    A["1. Python core<br/>and tests"] --> B["2. Docker<br/>containerization"]
    B --> C["3a. AWS Console exploration<br/>(S3, ECR, ECS, Lambda, CloudWatch)"]
    B --> D["3b. Terraform IaC<br/>(S3, IAM, EC2)"]
    D -.->|next| E["Codify the S3 / Lambda / ECS flow<br/>in Terraform, adding<br/>SQS, VPC and security"]

    classDef python fill:#3776AB,stroke:#285A85,color:#fff
    classDef docker fill:#2496ED,stroke:#1A73BA,color:#fff
    classDef aws fill:#FF9900,stroke:#B36B00,color:#141920
    classDef terraform fill:#7B42BC,stroke:#5E3192,color:#fff
    classDef next fill:#FFF4E0,stroke:#F5A623,color:#7A4B00,stroke-dasharray:5 4

    class A python
    class B docker
    class C aws
    class D terraform
    class E next
```

1. **Python core and tests.** The modular compression and cluster-selection pipeline was built and verified locally first.
2. **Docker and AWS Console exploration.** The workload was containerized. Cloud orchestration was then configured manually in the AWS Console: S3 buckets, ECR, ECS Fargate, Lambda event triggers, IAM roles, and CloudWatch.
3. **Terraform IaC.** Core infrastructure in `eu-west-3` was codified to provision and tear down S3 buckets, IAM roles and policies, security groups, and an EC2 worker.



---

## 3. Tech Stack

| Layer | Technology | Used for |
|---|---|---|
| Language | Python 3.12 | Pipeline and worker |
| Machine learning | scikit-learn (`MiniBatchKMeans`, `davies_bouldin_score`) | Clustering and cluster-count evaluation |
| Visualization | Matplotlib (`Agg` backend) | Headless metric plots |
| AWS SDK | boto3 | S3 download and upload in `main.py` |
| Containers | Docker | Packaging the worker |
| Infrastructure as code | Terraform (`eu-west-3`) | S3, IAM, security groups, EC2 worker |
| AWS services (Terraform) | S3, IAM, EC2 | Storage, access control, worker host |
| AWS services (manual) |  S3, ECR, ECS Fargate, Lambda, CloudWatch | Event-driven container flow and logging |

---

## 4. Folder Structure

```text
K-mean-clustering-project/
├── main.py              # S3 image-processing worker (entry point)
├── preprocessor.py      # Image loading and pixel-matrix preparation
├── model.py             # Clustering, k evaluation and selection
├── reconstructor.py     # Rebuilds the compressed image from cluster centers
├── visualizer.py        # Metric plots
├── tests/               # Edge cases, integration, model, and preprocessing tests
├── Dockerfile
├── .dockerignore
├── requirements.txt
└── terraform/
    ├── providers.tf
    ├── variables.tf
    ├── terraform.tfvars
    ├── .terraform.lock.hcl
    ├── s3.tf
    ├── iam.tf
    └── ec2.tf
```

---

## 5. How It Works

1. **Input.** An image is placed in the S3 input bucket. The worker receives the bucket and key through CLI flags or environment variables.
2. **Download.** `main.py` downloads the image into an isolated temporary directory.
3. **Cluster-count selection.** `MiniBatchKMeans` is fitted for each candidate `k` on a training sample. The elbow method and the Davies-Bouldin index each propose a value, and a documented rule combines them, with a minimum of 6 colors.
4. **Compression.** The final model is fitted on the complete image pixel matrix, and the image is reconstructed from the cluster centers.
5. **Output.** The compressed image, metric plots, and a JSON metrics report are uploaded to the S3 output bucket under `images/`, `plots/`, and `metrics/`.

Sections 6 and 7 describe the worker, the selection rule, and the AWS flow in detail.

---

## 6. Model, Worker and Python Pipeline

### 6.1 Image compression worker (`main.py`)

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

    classDef start fill:#1F6FEB,stroke:#1558BD,color:#fff
    classDef decision fill:#F5A623,stroke:#C77F0A,color:#1a1a1a
    classDef error fill:#D64545,stroke:#A83232,color:#fff
    classDef s3op fill:#3F8624,stroke:#2D6318,color:#fff
    classDef process fill:#7B42BC,stroke:#5E3192,color:#fff
    classDef output fill:#0F9D8F,stroke:#0B7A6F,color:#fff

    class A start
    class B decision
    class X error
    class C,E s3op
    class D process
    class F,G,H output
```

Each execution uses its own isolated temporary directory, and S3 access goes through `boto3`.

| Artifact | Content type | Output key |
|---|---|---|
| Compressed image | `image/jpeg` | `images/compressed_<filename>` |
| Metric plots (when `plot_paths` exist) | `image/png` | `plots/<plot_file.name>` |
| Metrics report | `application/json` | `metrics/<stem>_report.json` |

### 6.2 Clustering and optimal cluster-count selection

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

A minimum floor is then applied: `optimal_k = max(selected_k, 6)`. The final `MiniBatchKMeans` model is fitted on the complete image pixel matrix.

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
### 6.3 Sample outputs and evaluation visuals

| Original image | Compressed image (`k = <optimal_k>`) |
| Original image | Compressed image (`k = 8`) |
| --- | --- |
| <img width="500" height="504" alt="Original sample image 4" src="https://github.com/user-attachments/assets/a30f8024-8ada-4f48-a9b0-c22cb94047a1" /> | <img width="496" height="500" alt="Compressed sample image compressed_4" src="https://github.com/user-attachments/assets/fa137502-8b23-47b9-9a2b-5cd95e2c4845" /> |

- **Compression summary:** Compare the original (`4.webp`) vs. compressed (`compressed_4.webp`) file size/palette reduction and note that `optimal_k = 8` was selected for this sample.

| Evaluation curves | 3D cluster visualization |
| --- | --- |
| <img width="1000" height="400" alt="4_curves" src="https://github.com/user-attachments/assets/fa6dc60d-cd78-42e3-8f57-f302f560d3e6" /> | <img width="640" height="480" alt="4_3d_clusters" src="https://github.com/user-attachments/assets/7d81de43-4ebf-4d00-a96d-13161de72fae" /> |

| Metric key  Sample `4.webp` value  Notes / interpretation |
| --- |
|<img width="437" height="204" alt="Screenshot 2026-12-03 215422" src="https://github.com/user-attachments/assets/dab4a232-9d53-42ed-8ece-f10121154c2f" />


- **Metrics context:** Briefly note what `elbow_k` (`10`), `davies_bouldin_k` (`4`), `agreed` (`false`), and `min_davies_bouldin_score` (`~0.706`) show on this sample.
---
| Original image | Compressed image (`k = 10`) |
| --- | --- |
|  <img width="2946" height="2105" alt="5" src="https://github.com/user-attachments/assets/58e2eb0e-aee7-4d7e-a11f-7bb442a4108e" />|<img width="2946" height="2105" alt="compressed_5" src="https://github.com/user-attachments/assets/c271f61c-33dc-4883-8e24-619c6b79dee3" />|

- **Compression summary:** Compare the original (`5.webp`) vs. compressed (`compressed_5.webp`) file size/palette reduction and note that `optimal_k = 10` was selected for this sample.

| Evaluation curves | 3D cluster visualization |
| --- | --- |
| <img width="1000" height="400" alt="5_curves" src="https://github.com/user-attachments/assets/b41bc097-50a7-4249-892b-f4b6760c12e5" />| <img width="640" height="480" alt="5_3d_clusters" src="https://github.com/user-attachments/assets/a8e84636-221f-4ba1-a679-d2a901e0b562" />
 

| Metric key  Sample `5.webp` value  Notes / interpretation |
| --- |
|<img width="416" height="208" alt="Screenshot 2026-12-03 220606" src="https://github.com/user-attachments/assets/6c76a248-bce4-4954-a3f4-31655610c654" />



- **Metrics context:** Briefly note what `elbow_k` (`10`), `davies_bouldin_k` (`10`), `agreed` (`true`), and `min_davies_bouldin_score` (`~0.707`) show on this sample.
---
## 7. Containerization, CloudWatch and Architecture Comparison

### 7.1 Container build

| Item | Value |
|---|---|
| Base image | Debian `trixie` with Python 3.12.15 |
| Virtual environment | `/opt/venv`, copied into `/app` |
| `PYTHONDONTWRITEBYTECODE` | `1` |
| `PYTHONUNBUFFERED` | `1` (logs stream directly to stdout, which suits CloudWatch) |
| `MPLBACKEND` | `Agg` (headless plotting) |
| Entrypoint | `python main.py` |

### 7.2 Event-driven flow (manually configured in the AWS Console, `eu-west-3`)

> **Note.** This flow was configured manually in the AWS Console. It is not yet codified in Terraform.

```mermaid
flowchart LR
    U["Image upload"] --> S1[("S3 input bucket")]
    S1 -->|"s3:ObjectCreated:*"| L["Lambda"]
    L -->|invokes| E["ECS Fargate task<br/>(image from ECR)<br/>runs main.py"]
    E --> S2[("S3 output bucket<br/>images/ · plots/ · metrics/")]
    L -.->|logs| CW["CloudWatch"]
    E -.->|logs| CW

    classDef user fill:#545B64,stroke:#3B4048,color:#fff
    classDef s3 fill:#3F8624,stroke:#2D6318,color:#fff
    classDef lambda fill:#ED7100,stroke:#B35400,color:#fff
    classDef ecs fill:#2496ED,stroke:#1A73BA,color:#fff
    classDef cw fill:#E7157B,stroke:#B30F5F,color:#fff

    class U user
    class S1,S2 s3
    class L lambda
    class E ecs
    class CW cw
```

1. An image is uploaded to the S3 input bucket.

 <img width="788" height="290" alt="Screenshot 2026-11-30 134151" src="https://github.com/user-attachments/assets/dd6d2f66-05cd-4425-b83c-8d392b9edb25" />

2. The upload (`s3:ObjectCreated:*`) triggers a Lambda function.
<img width="1359" height="457" alt="Screenshot 2026-12-03 222155" src="https://github.com/user-attachments/assets/ebe39d64-6180-45ac-bedf-08abeb233c07" />

3. Lambda triggers the processing job on ECS Fargate, using an image from ECR.
  <img width="1310" height="482" alt="Screenshot 2026-12-03 222648" src="https://github.com/user-attachments/assets/cd5ef77a-222b-44d4-80a9-0b78e12458fd" />
4. ECS Fargate launches the containerized worker, which runs `main.py` and writes outputs to the S3 output bucket under `images/`, `plots/`, and `metrics/`.

5. Amazon CloudWatch collects logs and supports monitoring and debugging of failed or successful runs.
<img width="1332" height="534" alt="Screenshot 2026-12-03 222842" src="https://github.com/user-attachments/assets/d040ba71-57a7-4024-8f9c-a80eb8eb50d9" />
<img width="1408" height="768" alt="Gemini_Generated_Image_u0b1lfu0b1lfu0b1" src="https://github.com/user-attachments/assets/d85c7d88-bd7e-4e4f-b383-3f09b8e83708" />

**Note:** metrics are written as a JSON report to S3. They are not published as custom CloudWatch metrics.

### 7.3 Terraform Infrastructure (`eu-west-3`)

| Layer / File | Provisioned Resources | Role in Architecture |
| --- | --- | --- |
| `s3.tf` | S3 buckets | Stores input/output objects and pipeline artifacts |
| `iam.tf` | IAM roles & policies | Grants least-privilege access across compute and storage |
| `ec2.tf` | EC2 instance & security groups | Provides compute host and network boundary rules in `eu-west-3` |

**Why Terraform is the better fit today**

- Infrastructure in `eu-west-3` can be created and torn down reproducibly.
- `terraform destroy` makes cleanup predictable and helps control cost.
- S3 buckets must be emptied before destroy; otherwise AWS returns `BucketNotEmpty`.

---

## 8. Security, Repository Hygiene and Conclusion

### 8.1 Security

| Control | Detail |
|---|---|
| S3 Block Public Access | Enabled on buckets |
| Default encryption | `AES256` |
| Credentials | IAM roles instead of static access keys |

### 8.2 Repository hygiene

| Practice | Detail |
|---|---|
| Excluded from Git | Terraform state, caches, the `.terraform/` directory, and `.env` files |
| Tracked in Git | `.terraform.lock.hcl`, to keep provider versions consistent |
| `terraform.tfvars` | Audited to contain non-sensitive values only |
| Cleanup | Empty the buckets, run `terraform destroy`, then check the Console for leftover resources |

> **Important.** Resources created manually in the Console are not removed by `terraform destroy`. Check for leftover ECR repositories, ECS resources, Lambda functions, and CloudWatch log groups.

### 8.3 Conclusion and next steps

The project progressed from a locally tested Python pipeline, to a Docker image, to manual configuration in the AWS Console, and then to Terraform for the core infrastructure. The Python pipeline and the Terraform configuration are implemented. The container, Lambda, and ECS components were explored and configured manually in AWS, but the complete workflow has not yet been automated with Terraform.

**Next milestone:** codify the containerized S3 → Lambda → ECS Fargate (ECR) flow, including the CloudWatch log configuration, in Terraform, so the full event-driven architecture can be created and destroyed from code.
