<div align="center">

# 🎨 K-Means Image Color Compression

### An MLOps & AWS learning project: from a local Python pipeline to Docker and Terraform

**Quantize images with K-means, pick `k` with two metrics, and explore how to run it in the cloud.**

<br>

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-MiniBatchKMeans-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)](https://www.terraform.io/)
[![AWS](https://img.shields.io/badge/AWS-eu--west--3-FF9900?style=for-the-badge&logo=amazonwebservices&logoColor=white)](https://aws.amazon.com/)

<br>

[**Overview**](#-project-overview) · [**Pipeline**](#-model-worker--python-pipeline) · [**Container & Cloud**](#-containerization-cloudwatch--architecture) · [**Terraform vs Console**](#-terraform-iac-vs-aws-console) · [**Security**](#-security--repo-hygiene) · [**Next Steps**](#-conclusion--next-steps)

</div>

---

> [!NOTE]
> This is a **learning project** built over about two months by a 3rd-year engineering student. It shows a progression and the reasoning behind each step. It is **not** a fully automated production system, and this README says clearly what is codified in Terraform versus only explored by hand in the AWS Console.

---

## ✨ Highlights

| | Feature | Status |
|:-:|---|---|
| 🧠 | **K-means color quantization** with `MiniBatchKMeans` | ✅ Implemented and tested |
| 📐 | **Automatic `k` selection** (elbow + Davies-Bouldin) | ✅ Implemented and tested |
| 📦 | **Dockerized S3 worker** (`main.py`) | ✅ Implemented |
| 🏗️ | **Terraform**: S3, IAM, security groups, EC2 worker | ✅ Implemented in `eu-west-3` |
| ⚡ | **S3 → Lambda → ECS Fargate (ECR) flow** | 🧪 Explored manually in the Console, not yet Terraform |

---

## 🗺 Project Overview

**Goal:** compress/quantize images by reducing them to `k` representative colors, evaluate which cluster count works best, and explore cloud execution.

### The progression

```mermaid
flowchart LR
    A["1️⃣ Python core & tests<br/><i>local, verified</i>"] --> B["2️⃣ Docker &<br/>AWS Console exploration<br/><i>containerized, manual cloud</i>"]
    B --> C["3️⃣ Terraform IaC<br/><i>core infra codified</i>"]
    C -.->|next milestone| D["🎯 Terraform the<br/>S3/Lambda/ECS flow"]

    style A fill:#3776AB,color:#fff,stroke:none
    style B fill:#2496ED,color:#fff,stroke:none
    style C fill:#7B42BC,color:#fff,stroke:none
    style D fill:#f5a623,color:#000,stroke:none
```

<table>
<tr>
<td width="33%" valign="top">

#### 1️⃣ Python core & tests
The modular pipeline was built and verified locally first:

- `preprocessor.py`
- `model.py`
- `reconstructor.py`
- `visualizer.py`
- `main.py`
- `tests/`: edge cases, integration, model, preprocessing

</td>
<td width="33%" valign="top">

#### 2️⃣ Docker & Console
Containerized the workload (`Dockerfile`, `.dockerignore`, `requirements.txt`), then **manually explored** in the AWS Console:

- S3 buckets
- ECR
- ECS Fargate
- Lambda triggers
- IAM roles
- CloudWatch

</td>
<td width="33%" valign="top">

#### 3️⃣ Terraform IaC
Core infrastructure in `eu-west-3`:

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

</td>
</tr>
</table>

### 🤝 Transparency

| Topic | Detail |
|---|---|
| ⏱️ **Timeline** | Built and learned over about two months as a 3rd-year student |
| 🤖 **AI assistance** | Used AI to help scaffold the Terraform while learning IaC concepts |
| ✅ **Managed by Terraform** | S3 buckets, IAM roles/policies, security groups, EC2 worker |
| 🖱️ **Explored in the Console only** | ECR, ECS Fargate, Lambda S3 trigger, CloudWatch setup |

---

## 🧠 Model, Worker & Python Pipeline

### 🛠 `main.py` as an image compression worker

`main.py` is a one-shot worker: download an image from S3, process it, upload the results to S3.

**Inputs** (CLI flags or environment variables):

| CLI flag | Environment variable | Description |
|---|---|---|
| `--input_bucket` | `INPUT_BUCKET` | S3 bucket with the source image |
| `--input_key` | `INPUT_KEY` | S3 object key of the source image |
| `--output_bucket` | `OUTPUT_BUCKET` | S3 bucket for outputs |
| `--plot` | n/a | `action="store_true", default=True` (plots on by default) |

If a required bucket or key is missing, the script exits cleanly with an error.

```mermaid
flowchart TD
    A([▶️ main.py]) --> B{Bucket & key<br/>provided?}
    B -->|No| X([❌ Exit with error])
    B -->|Yes| C["📥 s3.download_file<br/><i>into TemporaryDirectory</i>"]
    C --> D["⚙️ process_image_file<br/>(local_input_path, temp_dir, plot)"]
    D --> E["📤 s3.upload_file"]
    E --> F[("🖼️ images/compressed_&lt;filename&gt;")]
    E --> G[("📊 plots/&lt;plot_file.name&gt;")]
    E --> H[("🧾 metrics/&lt;stem&gt;_report.json")]

    style A fill:#3776AB,color:#fff,stroke:none
    style X fill:#e74c3c,color:#fff,stroke:none
    style B fill:#f5a623,color:#000,stroke:none
```

Each execution uses its own isolated `tempfile.TemporaryDirectory()` and `boto3` for S3 access.

| Artifact | Content type | Output key |
|---|---|---|
| 🖼️ Compressed image | `image/jpeg` | `images/compressed_<filename>` |
| 📊 Metric plots (when `plot_paths` exist) | `image/png` | `plots/<plot_file.name>` |
| 🧾 Metrics report | `application/json` | `metrics/<stem>_report.json` |

### 🎯 Clustering & `k` selection

**Step 1: fit and score candidates.** For each candidate in `k_values`, fit `MiniBatchKMeans(n_clusters=k, random_state=42)` on a training sample and compute:

| Score | Formula |
|---|---|
| 📉 Normalized inertia | `inertia_ / sample_count` |
| 📐 Davies-Bouldin index | `davies_bouldin_score` |

**Step 2: evaluate.** `evaluate_elbow` returns `elbow_k`. `evaluate_davies_bouldin` returns `db_k` and `min_score`.

**Step 3: apply the selection rule.**

```mermaid
flowchart TD
    A{elbow_k is None?} -->|Yes| B["selected_k = db_k<br/>agreed = False"]
    A -->|No| C{elbow_k == db_k?}
    C -->|Yes| D["selected_k = elbow_k<br/>agreed = True"]
    C -->|No| E["agreed = False<br/>target_k = (elbow_k + db_k) / 2.0"]
    E --> F["Find candidate(s) in k_values<br/>closest to target_k"]
    F --> G["selected_k = max(closest_candidates)"]
    B --> H["optimal_k = max(selected_k, 6)"]
    D --> H
    G --> H
    H --> I["Fit final MiniBatchKMeans<br/>on the full matrix"]

    style A fill:#f5a623,color:#000,stroke:none
    style C fill:#f5a623,color:#000,stroke:none
    style H fill:#7B42BC,color:#fff,stroke:none
```

**Step 4: return.** A `metrics_dict` plus the reconstructed image(s) and plots:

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

> [!TIP]
> The `max(selected_k, 6)` floor is a deliberate minimum number of colors, so the compressed image does not collapse to too few colors.

---

## 🐳 Containerization, CloudWatch & Architecture

### 📦 Container build facts

| Item | Value |
|---|---|
| 🐧 Base | Debian `trixie` with Python 3.12.15 |
| 📁 Virtual env | `/opt/venv`, copied into `/app` |
| ⚙️ `PYTHONDONTWRITEBYTECODE` | `1` |
| 📜 `PYTHONUNBUFFERED` | `1` (logs stream straight to stdout, useful for CloudWatch) |
| 🖼️ `MPLBACKEND` | `Agg` (headless plotting, no display needed) |
| ▶️ Entrypoint | `python main.py` (the `Dockerfile` uses the JSON array form `["python", "main.py"]`, so entries are comma-separated) |

### ☁️ Event-driven flow (AWS Console exploration, `eu-west-3`)

> [!WARNING]
> This flow was built and tested **manually in the AWS Console**. It is **not** yet codified in Terraform.

```mermaid
flowchart LR
    U([👤 Upload image]) --> S1[("🪣 S3 input bucket")]
    S1 -->|"s3:ObjectCreated:*"| L["λ Lambda"]
    L -->|invokes| E["🐳 ECS Fargate task<br/><i>image from ECR</i><br/>runs main.py"]
    E --> S2[("🪣 S3 output bucket<br/>images/ · plots/ · metrics/")]
    E -.->|logs| CW["📈 CloudWatch"]
    L -.->|logs| CW

    style S1 fill:#3F8624,color:#fff,stroke:none
    style S2 fill:#3F8624,color:#fff,stroke:none
    style L fill:#FF9900,color:#000,stroke:none
    style E fill:#2496ED,color:#fff,stroke:none
    style CW fill:#E7157B,color:#fff,stroke:none
```

1. An image is uploaded to the **S3 input bucket**.
2. The upload (`s3:ObjectCreated:*`) triggers a **Lambda** function.
3. Lambda invokes the containerized worker, e.g. on **ECS Fargate** using an image from **ECR**.
4. The container runs `main.py` and writes outputs to the **S3 output bucket** under `images/`, `plots/`, and `metrics/`.
5. **Amazon CloudWatch** collects logs and helps monitor and debug failed or successful runs.

> [!NOTE]
> - Metrics are written as a **JSON report to S3**. They are **not** published as custom CloudWatch metrics.
> - The original architecture diagram was AI-generated and contains minor synthetic text quirks. Treat it as an illustration of the flow, not a precise spec.

---

## ⚖️ Terraform IaC vs. AWS Console

| Aspect | 🏗️ Terraform IaC<br/><sub>`s3.tf`, `iam.tf`, `ec2.tf`</sub> | 🖱️ AWS Console + Docker/ECR/ECS/Lambda/S3 |
|---|---|---|
| **Reproducibility** | High: same code gives the same infrastructure | Low: manual clicks are hard to repeat exactly |
| **Cleanup** | `terraform destroy` | Manual, easy to leave resources behind |
| **Auditability** | Reviewable in Git | Depends on memory and screenshots |
| **Learning value** | IaC concepts, state, plan/apply | Understanding services and how they connect |
| **Architecture** | S3, IAM, security groups, EC2 worker | Event-driven: S3 → Lambda → ECS Fargate (ECR) → S3, with CloudWatch logs |
| **Current status** | ✅ Implemented | 🧪 Explored manually |

<table>
<tr>
<td width="50%" valign="top">

#### 🏗️ Why Terraform is best right now
- Infrastructure can be created and torn down reproducibly in `eu-west-3`.
- `terraform destroy` makes cleanup predictable and helps control costs.
- S3 buckets must be **emptied before destroy**, otherwise AWS returns `BucketNotEmpty`.

</td>
<td width="50%" valign="top">

#### 🎯 Why the container flow is the target
- Event-driven, scales per upload, no always-on instance.
- A good fit for the containerized worker.
- Most valuable once ECR, ECS, Lambda, and the S3 trigger are codified in Terraform.

</td>
</tr>
</table>

---

## 🔐 Security & Repo Hygiene

### 🛡 Security

| Control | Detail |
|---|---|
| 🚫 **S3 Block Public Access** | Enabled on buckets |
| 🔒 **Default encryption** | `AES256` |
| 🎟️ **IAM roles, not static keys** | No long-lived credentials in code or containers |

### 🧹 Repo hygiene

| | Practice |
|:-:|---|
| ❌ | **Keep out of Git:** Terraform state, caches, the `.terraform/` directory, and `.env` files |
| ✅ | **Do track:** `.terraform.lock.hcl`, so provider versions stay consistent |
| 🔍 | **Audit** `terraform.tfvars` so it holds **non-sensitive values only** |
| 💣 | **After experiments:** empty the buckets, run `terraform destroy`, then check the Console for leftovers |

> [!IMPORTANT]
> Manually created resources are **not** removed by `terraform destroy`. Check for leftover ECR repositories, ECS resources, Lambda functions, and CloudWatch log groups.

---

## 🏁 Conclusion & Next Steps

Over two months, I moved from a local Python pipeline with tests, to a Docker image, to hands-on AWS Console exploration, and then to Terraform for the core infrastructure. The Python and Terraform parts are implemented. The container/Lambda/ECS flow is understood and tested manually but not automated. As a 3rd-year student, the main thing I gained was seeing how the pieces fit together, and why IaC matters once you have clicked through the console a few times.

### 🎯 Next milestone

Codify the containerized **S3 → Lambda → ECS Fargate (ECR)** flow, including the CloudWatch log configuration, in Terraform, so the full event-driven architecture can be created and destroyed from code.

---

## 🧰 Tech Stack

<div align="center">

![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![boto3](https://img.shields.io/badge/boto3-FF9900?style=flat-square&logo=amazonwebservices&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-7B42BC?style=flat-square&logo=terraform&logoColor=white)
![AWS](https://img.shields.io/badge/AWS_S3_·_IAM_·_EC2-FF9900?style=flat-square&logo=amazonwebservices&logoColor=white)

</div>

---

<div align="center">
<i>Built to learn how ML workloads move from a laptop to the cloud, one honest step at a time.</i>
</div>
