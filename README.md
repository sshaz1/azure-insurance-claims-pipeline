# Azure Insurance Claims Analytics Pipeline

**Status: Completed — end-to-end Azure Databricks execution verified (December 16, 2026)**

An end-to-end data engineering portfolio project that processes fictional Canadian insurance claims using **Azure Data Lake Storage Gen2, Azure Databricks, PySpark, Delta Lake, and Unity Catalog**. It applies data quality checks, maintains the latest valid claim state, and builds reporting-ready aggregates using a **Bronze → Silver → Gold** Medallion Architecture.

> **Synthetic data only.** Northstar Insurance is a fictional business created for this learning project. The pipeline is a portfolio demonstration, not a production insurance platform.

## Business problem

A fictional insurer receives monthly claims files from regional offices. Claims can change status, source files may contain duplicate or invalid records, and inconsistent data can undermine reporting. This project creates a traceable workflow from raw files to validated current claims and consistent business metrics.

## Architecture

```mermaid
flowchart TD
    A[Python synthetic claims generator] --> B[ADLS Gen2: monthly CSV files]
    B --> C[Bronze: raw claims and ingestion metadata]
    C --> D[Silver: validate and deduplicate]
    D -->|Valid claim versions| E[Silver: latest current claims via Delta MERGE]
    D -->|Invalid records| Q[Silver: quarantine and rejection reasons]
    E --> F[Gold: overview, region, and claim-type KPIs]
    J[Databricks Job: manual trigger] -.-> C
    J -.-> D
    J -.-> F
```

A **three-task Azure Databricks Job** runs Bronze, Silver, and Gold sequentially on serverless compute. There are **no automatic triggers**; jobs are run manually to control cloud costs.

## Technology stack

| Area | Technologies |
|---|---|
| Synthetic data and tests | Python, JSON |
| Cloud storage | Azure Data Lake Storage Gen2 |
| Data processing | Azure Databricks, PySpark |
| Lakehouse storage | Delta Lake, Unity Catalog |
| Authentication | Azure managed identity, Databricks Access Connector |
| Orchestration | Azure Databricks Jobs (serverless) |
| Local development | Python, PySpark, Delta Lake, WSL |
| Reporting | PySpark Gold aggregate tables (no Power BI dashboard) |

## Data pipeline

| Layer | Implementation | Outcome |
|---|---|---|
| **Bronze** | Ingests 12 monthly CSV files, captures source metadata, skips already processed batches on reruns | **1,144 historical rows** |
| **Silver** | Applies 10 validation rules, removes exact duplicates, quarantines failures, selects latest valid claim versions, and uses Delta `MERGE` | **1,000 current claims** |
| **Gold** | Calculates portfolio, regional, and insurance-type KPIs; refreshes three managed Delta reporting tables | **1 overview, 5 region, 4 type rows** |

**Stored tables:** `bronze.claims_raw`, `silver.claims_current`, `silver.claims_quarantine`, `gold.claims_overview`, `gold.claims_by_region`, and `gold.claims_by_type`.

## Validation and controlled testing

The reusable validation logic in [`src/claims_validation.py`](src/claims_validation.py) checks required IDs, status values, dates and update chronology, closure consistency, and financial rules. Invalid records receive human-readable rejection reasons.

A separate, deliberately corrupted test dataset was evaluated **locally** against an expected-results JSON manifest, without replacing the clean Azure Bronze data:

| Test result | Count |
|---|---:|
| Input test records | 1,201 |
| Exact duplicates removed | 57 |
| Unique records | 1,144 |
| Valid records | 1,028 |
| Quarantined records | 116 |
| Injected error categories matching the manifest | 6 of 6 |

The clean dataset used for the Azure end-to-end run contained **zero quarantined records**. This does not mean the corrupted dataset was ingested through the deployed Azure pipeline.

## Reporting results

| KPI | Result |
|---|---:|
| Current claims | 1,000 |
| Open / Approved / Denied | 52 / 716 / 232 |
| Approval rate among resolved claims | 75.53% |
| Total claimed | $9,929,061.00 CAD |
| Total approved | $5,347,667.23 CAD |
| Average processing time for resolved claims | 17.46 days |

Regional and claim-type reports reconcile with the overall claim counts and financial totals. These statistics are generated from **synthetic data**, not real-world insurer performance.

## Cloud execution and evidence

On **December 16, 2026**, the manually triggered `job-insurance-claims-medallion` completed successfully, running **Bronze → Silver → Gold** in **6 minutes, 40 seconds**. Bronze rerun checks skipped already processed batches and preserved 1,144 rows; Silver maintained 1,000 current claims; Gold refreshed and verified all three reporting tables.

![Successful Azure Databricks Medallion pipeline job](screenshots/14-databricks-job-success.png)

See the **[Azure deployment documentation](azure/README.md)** for infrastructure configuration, managed-identity storage access, all deployment screenshots, individual processing results, and detailed Gold KPIs.

## Repository guide

| Path | Contents |
|---|---|
| [`src/`](src/) | Synthetic claims generation, error injection, reusable validation |
| [`pyspark/notebooks/`](pyspark/notebooks/) | Bronze ingestion, Silver processing, local quarantine testing, Gold reporting |
| [`azure/README.md`](azure/README.md) | Detailed cloud deployment and verification documentation |
| [`screenshots/`](screenshots/) | Azure setup, pipeline, and reporting evidence |

Monthly source/test data and locally generated Delta files are excluded from Git. The project uses sample-generation scripts rather than real customer information.

## Scope and limitations

- Bronze batch detection assumes complete, unchanged monthly files; it is not designed to recover partial ingestions or concurrent writers.
- Newer claim versions are handled by Silver `MERGE`, but conflicting versions with identical update timestamps are not fully resolved or exhaustively tested.
- The manifest verifies aggregate counts for six injected error types; not all business-rule edge cases were independently tested.
- Gold tables are rebuilt from current Silver data, rather than maintained through incremental aggregate updates.
- **Azure Data Factory, automatic scheduling, Power BI, and a SQL warehouse are not part of the completed project scope.**

The objective was to demonstrate a clear, functioning cloud data engineering workflow while limiting complexity and Azure spending. A $20 Azure budget alert was configured for monitoring; it is **not** a hard spending cap.
