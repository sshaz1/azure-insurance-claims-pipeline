# Azure Insurance Claims Analytics Pipeline

This document covers the Azure infrastructure, data processing, and cloud execution of the Insurance Claims Analytics Pipeline.

The project uses **Azure Data Lake Storage Gen2, Azure Databricks, PySpark, Delta Lake, and Unity Catalog** to process synthetic insurance claims through a Bronze → Silver → Gold Medallion Architecture.

The completed pipeline processes **1,144 historical claim records**, maintains **1,000 current claims**, and produces three reporting-ready Gold tables.

## 1. Architecture

```mermaid
flowchart TD
    A["Python-Generated Claims CSVs"] --> B["Azure Data Lake Storage Gen2"]
    B --> C["Bronze: Raw Ingestion"]
    C --> D["Silver: Validation and Cleaning"]
    D --> E["Gold: Reporting Tables"]
    F["Azure Databricks Job"] -.-> C
    F -.-> D
    F -.-> E
```

| Layer | Purpose | Output |
|---|---|---|
| Bronze | Ingest raw claims and preserve historical versions | `bronze.claims_raw` |
| Silver | Validate, deduplicate, quarantine, and retain current versions | `silver.claims_current`, `silver.claims_quarantine` |
| Gold | Calculate business KPIs and aggregated reports | Three Gold Delta tables |

A manually triggered Azure Databricks Job orchestrates the three processing stages sequentially.

## 2. Azure Infrastructure and Cost Management

### Subscription and Budget

The project was developed using an Azure for Students subscription with an initial $100 USD credit.

Configured a **$20 monthly budget** with alerts at 50%, 80%, and 100% of the budget.

![Azure Cost Management budget](../screenshots/01-cost-budget.png)

*Monthly budget configured to monitor development spending. Budget alerts do not automatically stop charges.*

### Resource Group

Created `rg-insurance-claims-dev` to organize the project's Azure resources.

![Azure resource group](../screenshots/02-resource-group.png)

### Azure Data Lake Storage Gen2

Created the storage account `stclaims2026shaz` in West US 2.

| Setting | Configuration |
|---|---|
| Performance | Standard |
| Redundancy | Locally redundant storage (LRS) |
| Access tier | Hot |
| Hierarchical namespace | Enabled |
| Container | `claims` |

![Azure Data Lake Storage Gen2](../screenshots/03-adls-gen2.png)

The project stores 12 monthly CSV files organized into year and month directories.

Example storage path:

`claims/raw/year=2026/month=01/`

![First claims CSV upload](../screenshots/04-first-csv-upload.png)

*January 2026 synthetic insurance claims uploaded to ADLS Gen2.*

### Azure Databricks

Deployed the `dbw-insurance-claims-dev` workspace in West US 2 using the Premium tier and Serverless compute.

![Azure Databricks workspace](../screenshots/05-databricks-workspace.png)

Databricks provides the PySpark processing environment, Delta Lake operations, and Unity Catalog data management used throughout the pipeline.

## 3. Secure Storage Integration

Configured a managed-identity connection between Azure Databricks and ADLS Gen2.

| Component | Name |
|---|---|
| Access Connector | `ac-insurance-claims-dev` |
| Storage credential | `sc_insurance_claims` |
| External location | `el_insurance_claims` |
| Authentication | Managed identity |

The Access Connector supplies the managed identity, the storage credential registers it in Unity Catalog, and the external location associates it with an ADLS Gen2 storage path.

![Unity Catalog external location](../screenshots/07-external-location.png)

Verified the required storage operations, including read, list, write, and delete access.

![ADLS Gen2 connection verification](../screenshots/06-storage-connection.png)

**Key learning:** Managed identities allow Databricks to access Azure Storage without embedding account keys or passwords in notebooks.

Optional file-event functionality was left disabled because the pipeline uses manual execution.

## 4. Bronze Layer — Raw Data Ingestion

**Notebook:** `01_bronze_ingestion.ipynb`

Bronze ingests monthly CSV files from ADLS Gen2 into the managed Delta table `bronze.claims_raw`.

The dataset contains:

| Metric | Result |
|---|---:|
| Monthly CSV files | 12 |
| Unique claims | 1,000 |
| Historical claim updates | 144 |
| Total Bronze records | 1,144 |
| Original source columns | 10 |
| Ingestion metadata columns | 3 |

The ingestion metadata includes the source file, ingestion timestamp, and batch identifier.

![Bronze Delta table](../screenshots/08-bronze-delta-table.png)

### Repeatable Ingestion

The notebook checks whether the Bronze table already exists before initializing it.

It then compares monthly batch identifiers against previously ingested batches using a PySpark left anti join.

- New batches are appended.
- Previously processed batches are skipped.
- Existing Bronze records are preserved.

A successful rerun detected no new batches and maintained the expected **1,144 records**.

**Limitation:** Batch-level deduplication assumes complete, unchanged monthly files. It does not recover partially ingested batches or detect changes within previously processed files.

## 5. Silver Layer — Validation and Quarantine

**Notebook:** `02_silver_validation.ipynb`

Silver transforms Bronze records into validated, reporting-ready claim data.

It uses reusable functions from `src/claims_validation.py` for:

- Data type conversions and 10 validation rules.
- Exact duplicate removal.
- Rejection-reason generation and quarantine separation.
- Selection of the latest valid claim version.

### Validation Rules

| Category | Checks |
|---|---|
| Identifiers | Missing claim ID, missing policy ID |
| Status | Invalid claim status |
| Dates | Invalid submission date, invalid chronology, invalid update timestamp, invalid closure |
| Financial | Negative claimed amount, excessive approval, invalid financial business rules |

The first Silver implementation successfully selected 1,000 current claims from 1,144 historical records.

![Silver Delta table](../screenshots/09-silver-delta-table.png)

### Data Quality Testing

Created a separate corrupted test dataset in ADLS Gen2, with an `expected_results.json` manifest.

![Corrupted test data upload](../screenshots/10-test-data-upload.png)

Local PySpark and Delta Lake testing verified:

| Test metric | Result |
|---|---:|
| Total test records | 1,201 |
| Exact duplicates | 57 |
| Unique records after deduplication | 1,144 |
| Valid records | 1,028 |
| Quarantined records | 116 |
| Injected error categories verified | 6/6 |

The six intentionally injected error categories matched their expected aggregate counts. The additional business rules were also applied during validation.

These corrupted-data tests were performed **locally**, separately from the deployed clean-data Silver pipeline.

### Incremental Delta Lake MERGE

Implemented Delta Lake `MERGE` to maintain `silver.claims_current`.

- Inserts previously unseen claim IDs.
- Updates existing claims when a newer valid version arrives.
- Preserves existing versions when incoming timestamps are older or equal.
- Quarantines invalid records with human-readable rejection reasons.

Rejected records are stored in `silver.claims_quarantine`, with a deterministic record hash used to avoid inserting identical rejected records repeatedly.

![Incremental Silver MERGE](../screenshots/11-silver-merge.png)

**Azure verification:** 1,000 current claims persisted successfully, with zero validation failures in the clean dataset.

## 6. Gold Layer — Reporting and Analytics

**Notebook:** `04_gold_reporting.ipynb`

The Gold layer aggregates validated Silver claims into three managed Delta tables.

| Table | Purpose | Rows |
|---|---|---:|
| `gold.claims_overview` | Portfolio-level KPIs | 1 |
| `gold.claims_by_region` | Geographic comparisons | 5 |
| `gold.claims_by_type` | Insurance-category comparisons | 4 |

Gold transformations were developed and tested locally before deployment to Azure Databricks.

Each reporting run recalculates the small aggregate datasets and refreshes their Delta tables using overwrite operations.

The notebook validates claim counts and financial totals against the Silver source.

![Gold Delta reporting tables](../screenshots/12-gold-reporting.png)

### Overall Claims KPIs

| KPI | Result |
|---|---:|
| Total claims | 1,000 |
| Open claims | 52 |
| Approved claims | 716 |
| Denied claims | 232 |
| Approval rate | 75.53% |
| Total claimed amount | $9,929,061.00 |
| Total approved amount | $5,347,667.23 |
| Average processing time | 17.46 days |

The approval rate uses only resolved claims (approved and denied). Average processing time measures the number of days between submission and closure for resolved claims.

![Overall Gold KPIs](../screenshots/15-gold-kpi-overview.png)

### Regional Reporting

Five geographic regions are compared using claim volume, approved amounts, and approval rates.

![Regional Gold KPIs](../screenshots/16-gold-kpi-regions.png)

### Insurance Type Reporting

Four insurance categories—Home, Auto, Health, and Travel—are analyzed.

![Insurance type Gold KPIs](../screenshots/17-gold-kpi-types.png)

### Business Insights

- **Health** had the highest insurance-type approval rate at 79.83%.
- **Home** had the lowest insurance-type approval rate at 71.61%.
- **Alberta** recorded the highest claim volume, with 215 claims.
- **Atlantic Canada** had the highest regional approval rate at 77.16%.

All business results are derived from synthetic data and do not represent real insurance industry statistics.

## 7. Azure Databricks Job Orchestration

Configured a multi-task Databricks Job to execute the Medallion pipeline in sequence.

**Job:** `job-insurance-claims-medallion`

| Task | Notebook | Dependency |
|---|---|---|
| `bronze_ingestion` | `01_bronze_ingestion` | None |
| `silver_validation` | `02_silver_validation` | Bronze succeeds |
| `gold_reporting` | `04_gold_reporting` | Silver succeeds |

The job uses Serverless compute, with performance optimization disabled and no automatic schedule or file-arrival trigger.

![Databricks Job configuration](../screenshots/13-databricks-job-configuration.png)

### End-to-End Execution

On December 16, 2026, the complete job was executed successfully.

| Metric | Result |
|---|---|
| Trigger | Manual |
| Execution status | Succeeded |
| Total duration | 6 minutes, 40 seconds |
| Bronze | Completed |
| Silver | Completed |
| Gold | Completed |

The end-to-end execution preserved the existing Bronze data, maintained the current Silver claims, and refreshed all three Gold reporting tables.

![Successful Databricks Job execution](../screenshots/14-databricks-job-success.png)

*Successful execution of the complete Bronze → Silver → Gold pipeline.*

## 8. Key Engineering Takeaways

This project demonstrates:

- **Cloud data engineering:** ADLS Gen2, Databricks, and secure storage integration.
- **Distributed processing:** PySpark DataFrames, transformations, aggregations, and window functions.
- **Data quality:** Reusable validation rules, deduplication, rejection reasons, and quarantine.
- **Delta Lake:** Managed tables, schema enforcement, incremental `MERGE`, and repeatable reporting refreshes.
- **Pipeline orchestration:** Serverless Databricks Jobs with sequential task dependencies and failure-aware execution.
- **Cost management:** Local-first development, manually triggered cloud runs, and Azure budget monitoring.

### Scope and Limitations

The pipeline was built as a portfolio demonstration using synthetic claims data.

It supports repeated execution against the current dataset, but it is not a fully production-hardened ingestion system. Limitations include batch-level ingestion assumptions, unresolved equal-timestamp conflicts, and limited edge-case testing of incremental updates.

Azure Data Factory, scheduled execution, and Power BI dashboards are intentionally excluded from the completed scope.

**Final status:** The Bronze, Silver, and Gold layers were deployed, verified individually, and executed successfully through a single Azure Databricks Job.
