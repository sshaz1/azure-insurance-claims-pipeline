## Microsoft Azure

Microsoft Azure is a cloud computing platform that allows us to store, manage, and process data using Microsoft's cloud infrastructure instead of relying entirely on local hardware.

### Azure Services Used

| Azure Service | Purpose |
|---|---|
| **Resource Group** | Organizes and manages related Azure resources. |
| **Azure Data Lake Storage Gen2** | Stores our synthetic insurance claims CSV files. |
| **Azure Databricks** | Processes insurance claims using Python and PySpark. |
| **Access Connector** | Allows Databricks to securely access Azure Storage using a managed identity. |
| **Unity Catalog** | Organizes data catalogs, schemas, tables, and access permissions. |
| **Azure Cost Management** | Monitors cloud spending through a $20 monthly budget and alerts. |

### Data Flow

Our pipeline currently follows this process:

```mermaid
flowchart TD
    A[Python-Generated CSV Files] --> B[Azure Data Lake Storage Gen2]
    B --> C[Azure Databricks / PySpark]
    C --> D[Bronze Delta Lake Table]
    D --> E[Silver: Validation and Cleaning]
    E --> F[Gold: Reporting and Analytics]
    F --> G[Power BI Dashboard]

    style D fill:#a87950,color:#fff
    style E fill:#7a8794,color:#fff
    style F fill:#d4a936,color:#000
```

We uploaded **12 monthly CSV files (January–December 2026)** into Azure Data Lake Storage Gen2.

ADLS Gen2 acts as our cloud storage system, while Databricks reads and processes the files using PySpark.

### Connecting Databricks to Azure Storage

To securely connect Azure Databricks to ADLS Gen2, we configured three components:

| Component | What It Does | Why We Need It |
|---|---|---|
| **Access Connector** | Creates a managed identity for Databricks to use when accessing Azure resources. | Allows secure authentication without storing passwords or access keys in code. |
| **Storage Credential** | Registers the Access Connector's managed identity in Unity Catalog. | Tells Databricks which identity to use when authenticating with Azure Storage. |
| **External Location** | Connects a storage path (ADLS Gen2) to a storage credential. | Tells Databricks where our insurance claims files are stored and how to access them. |

**How they work together:**

1. **Access Connector:** Provides the identity.
2. **Storage Credential:** Registers that identity in Databricks.
3. **External Location:** Associates the identity with our Azure Storage path.

This allows Databricks to securely read and write insurance claims data without embedding storage credentials in our PySpark notebooks.

### PySpark

**PySpark** is the Python API for Apache Spark, a distributed data processing engine designed to process large datasets.

We use PySpark in Azure Databricks to read CSV files, transform DataFrames, and store processed records in Delta Lake tables.

### Medallion Architecture

Our project follows the **Medallion Architecture**, which organizes data into three layers:

| Layer | Purpose |
|---|---|
| **Bronze (Raw)** | Preserves ingested records, including historical claim versions and source metadata. |
| **Silver (Clean)** | Validates records, handles claim updates, removes duplicates, and separates invalid data. |
| **Gold (Analytics)** | Produces trusted reporting tables containing claim counts, payouts, processing times, and other business metrics. |

**Why use this architecture?**

Separating raw, cleaned, and reporting data improves traceability, data quality, and reliability. Each layer has a specific responsibility, making the pipeline easier to maintain and troubleshoot.

# Azure Infrastructure Setup

Documentation of Azure resources, configurations, and key learnings for the Insurance Claims Analytics Pipeline.

## 1. Subscription and Cost Management

Configured Azure Cost Management to monitor spending before deploying resources.

| Setting | Value |
|---|---|
| Subscription | Azure for Students ($100 USD credit) |
| Budget | `insurance-pipeline-budget` |
| Monthly budget | $20 |
| Alerts | 50%, 80%, 100% |
| Reset period | Monthly |

![Azure Cost Management Budget](../screenshots/01-cost-budget.png)

*Figure 1: Monthly budget with three spending alerts.*

**Key learning:** Azure budgets provide spending alerts but do not enforce spending limits.

## 2. Azure Resource Group

Created a resource group to organize the project's Azure infrastructure.

| Setting | Value |
|---|---|
| Resource group | `rg-insurance-claims-dev` |
| Subscription | Azure for Students |
| Region | Canada East |

![Azure Resource Group](../screenshots/02-resource-group.png)

*Figure 2: Resource group for the Insurance Claims Analytics Pipeline.*

**Key learning:** Resource groups organize related Azure resources and simplify management, monitoring, and cleanup.

## 3. Azure Data Lake Storage Gen2

Created an ADLS Gen2 storage account to store synthetic insurance claims and future Delta Lake tables.

| Setting | Value |
|---|---|
| Storage account | `stclaims2026shaz` |
| Region | West US 2 |
| Performance | Standard |
| Redundancy | LRS |
| Hierarchical namespace | Enabled |
| Access tier | Hot |

![Azure Data Lake Storage Gen2](../screenshots/03-adls-gen2.png)

*Figure 3: Successfully deployed ADLS Gen2 storage account.*

**Key learning:** Hierarchical namespace enables Data Lake Gen2 functionality. I also resolved an Azure for Students deployment restriction by switching from Canada East to an allowed region, West US 2.

## 4. First Claims Data Upload

Created a private `claims` container in ADLS Gen2 and uploaded the first synthetic insurance claims CSV.

**Storage path:** `claims/raw/year=2026/month=01/`

![First CSV Upload](../screenshots/04-first-csv-upload.png)

*Figure 4: January 2026 claims successfully uploaded to ADLS Gen2.*

**Key learning:** ADLS Gen2 supports hierarchical directories for organizing data by year and month. I also configured the Storage Blob Data Contributor role to resolve a Microsoft Entra ID permissions error.

## 5. Azure Databricks Workspace

Deployed Azure Databricks to process insurance claims using PySpark and Delta Lake.

| Setting | Value |
|---|---|
| Workspace | `dbw-insurance-claims-dev` |
| Region | West US 2 |
| Pricing tier | Premium |
| Workspace type | Serverless |

![Azure Databricks Workspace](../screenshots/05-databricks-workspace.png)

*Figure 5: Active Azure Databricks workspace.*

**Key learning:** Azure Databricks provides managed Spark processing for building scalable data pipelines and Delta Lake tables.

## 6. Databricks and ADLS Gen2 Integration

Connected Azure Databricks to ADLS Gen2 using Unity Catalog, an Access Connector, and a system-assigned managed identity.

| Component | Name |
|---|---|
| Access Connector | `ac-insurance-claims-dev` |
| Storage credential | `sc_insurance_claims` |
| External location | `el_insurance_claims` |
| Authentication | Managed identity |

![External Location](../screenshots/07-external-location.png)

*Figure 6: Unity Catalog external location connected to ADLS Gen2.*

![Connection Test](../screenshots/06-storage-connection.png)

*Figure 7: All six core storage permission checks passed.*

**Key learning:** Managed identities allow Databricks to access Azure Storage without embedding credentials in code. File Events were disabled after encountering additional permission requirements, while standard storage operations remained functional.

## 7. First Bronze Delta Table

Used PySpark in Azure Databricks to ingest January 2026 insurance claims from ADLS Gen2 into a managed Delta Lake table.

- **Table:** `bronze.claims_raw`
- **Schema:** 10 source columns + 3 ingestion metadata columns
- **Storage format:** Delta Lake

![Bronze Delta Table](../screenshots/08-bronze-delta-table.png)

*Figure 8: Bronze Delta table successfully created in Unity Catalog.*

**Key learning:** Delta Lake provides reliable table storage, while Unity Catalog organizes and governs data assets.

## 8. Silver Delta Table

Created a Silver Delta table using PySpark to validate insurance claims and retain the latest version of each claim.

- **Table:** `silver.claims_current`
- **Historical records:** 1,144
- **Current claims:** 1,000
- **Older versions excluded:** 144
- **Validation failures:** 0

![Silver Delta Table](../screenshots/09-silver-delta-table.png)

*Figure 10: Silver Delta table containing 1,000 validated current claims.*

**Key learning:** PySpark window functions help identify the latest claim version, while Delta Lake stores trusted data for downstream reporting.

## 9. Test Data Upload

Created a separate `test/` directory in ADLS Gen2 for intentionally corrupted insurance claims and their expected validation results.

- **Test CSVs:** `claims/test/year=2026/month=01/` through `month=12/`
- **Expected results:** `claims/test/expected_results.json`
- **Purpose:** Test duplicate detection, data validation, and quarantine handling without modifying the original clean datasets.

![Test Data Upload](../screenshots/10-test-data-upload.png)

*Figure 10: ADLS Gen2 test directory containing monthly test data and the expected-results manifest.*

**Key learning:** Separating clean and test datasets allows controlled data quality testing. The JSON manifest provides expected results that can be compared against Databricks validation outcomes.


## Silver Layer — Incremental Processing and Quarantine

The Silver layer was updated to use reusable PySpark validation functions and Delta Lake `MERGE` for incremental claim processing.

### Implementation

- Reused 10 data quality validation rules from `src/claims_validation.py`.
- Removed exact duplicate source records while preserving legitimate claim updates.
- Selected the latest valid version of each claim using PySpark window functions.
- Implemented Delta Lake `MERGE` to insert new claims and update existing claims only when newer valid versions are available.
- Created `silver.claims_quarantine` to preserve rejected records with their validation failure reasons.
- Added deterministic record hashes to prevent repeated quarantine inserts.

### Azure Databricks Results

The updated Silver pipeline was executed successfully against the existing clean Bronze dataset.

| Metric | Result |
|---|---:|
| Bronze records processed | 1,144 |
| Current claims saved | 1,000 |
| Historical updates represented | 144 |
| Quarantined records | 0 |
| Delta Lake MERGE | Successful |
| Silver table verification | Passed |

The clean dataset contained no validation failures, so the quarantine table was created without rejected records. Separate local testing verified 116 quarantined records from intentionally corrupted test data.

### Deployment Evidence

![Successful Silver Delta MERGE and quarantine table creation](../screenshots/11-silver-merge.png)

*Azure Databricks successfully merged current insurance claims into Silver and created the quarantine Delta table.*


## Gold Layer — Insurance Claims Reporting

The Gold layer transforms validated Silver claims into three reporting-ready Delta tables using PySpark aggregations.

### Implementation

- Developed and tested Gold transformations locally using PySpark and Delta Lake.
- Calculated portfolio-level KPIs, including claim counts, approval rates, financial totals, and average processing time.
- Aggregated claims by geographic region and insurance type.
- Used dynamic validation checks to reconcile Gold totals with the Silver source.
- Deployed the completed notebook to Azure Databricks using Serverless compute.
- Created managed Delta tables in the `gold` schema.
- Implemented repeatable table refreshes using Delta Lake overwrite operations.

### Azure Databricks Results

| Metric | Result |
|---|---:|
| Source Silver claims | 1,000 |
| Gold overview rows | 1 |
| Regional reporting rows | 5 |
| Insurance-type reporting rows | 4 |
| Total claims verified | 1,000 |
| Gold Delta verification | Passed |

All three Gold tables were successfully persisted and read back in Azure Databricks.

### Deployment Evidence

![Successful Gold reporting deployment in Azure Databricks](../screenshots/12-gold-reporting.png)

*Azure Databricks successfully created and verified all three Gold reporting tables.*


## Azure Databricks — Medallion Pipeline Orchestration

Configured a multi-task Azure Databricks Job to orchestrate the complete insurance claims pipeline.

### Job Configuration

- **Job name:** `job-insurance-claims-medallion`
- **Compute:** Azure Databricks Serverless
- **Execution:** Manual, with no automatic schedule
- **Performance optimization:** Disabled to prioritize cost-conscious execution

### Task Dependencies

The job contains three sequential notebook tasks:

| Task | Notebook | Dependency |
|---|---|---|
| `bronze_ingestion` | `01_bronze_ingestion` | None |
| `silver_validation` | `02_silver_validation` | Bronze succeeds |
| `gold_reporting` | `04_gold_reporting` | Silver succeeds |

The dependency configuration ensures each processing layer runs only after the previous layer completes successfully.

### Design Decisions

- Used one multi-task job instead of independently executing each notebook.
- Configured Serverless compute to avoid managing dedicated Spark clusters.
- Disabled automatic scheduling to control development costs.
- Preserved existing Delta tables and implemented rerun-safe Bronze ingestion.
- Configured task dependencies to prevent downstream processing after upstream failures.

### Configuration Evidence

![Azure Databricks three-stage orchestration job](../screenshots/13-databricks-job-configuration.png)

*Databricks Job configuration showing Bronze → Silver → Gold notebook dependencies on Serverless compute.*

### Verification Status

The three-stage workflow has been configured. Individual Bronze, Silver, and Gold notebooks have been tested successfully in Azure.

End-to-end execution through the Databricks Job remains to be verified.


## End-to-End Databricks Job Verification

Successfully executed the complete insurance claims Medallion pipeline as a single Azure Databricks multi-task job.

### Execution Results

| Metric | Result |
|---|---|
| Job | `job-insurance-claims-medallion` |
| Trigger | Manual |
| Compute | Serverless |
| Execution status | Succeeded |
| Total duration | 6 minutes, 40 seconds |
| Bronze ingestion | Completed |
| Silver validation | Completed |
| Gold reporting | Completed |

### Verification

The job executed all three processing layers in sequence:

1. **Bronze:** Checked ADLS Gen2 monthly batches and preserved the existing 1,144 records without duplicate ingestion.
2. **Silver:** Processed validated claims and maintained the latest current versions using Delta Lake `MERGE`.
3. **Gold:** Refreshed three reporting-ready Delta tables and verified aggregate consistency.

The successful job run confirms that the notebook dependencies and serverless execution work together.

### Execution Evidence

![Successful Bronze Silver Gold Databricks job execution](../screenshots/14-databricks-job-success.png)

*Azure Databricks job timeline showing successful execution of the three-stage Medallion pipeline.*

## Gold Layer — Reporting Results

The completed Gold layer produces three reporting-ready Delta tables using validated current claims.

The following results were captured from the successful Azure Databricks Job execution.

### Portfolio-Level KPIs

The overall claims report summarizes 1,000 current insurance claims.

| Metric | Result |
|---|---:|
| Total claims | 1,000 |
| Open claims | 52 |
| Approved claims | 716 |
| Denied claims | 232 |
| Approval rate (resolved claims) | 75.53% |
| Total claimed amount | $9,929,061.00 |
| Total approved amount | $5,347,667.23 |
| Average processing time | 17.46 days |

![Gold reporting portfolio KPIs](../screenshots/15-gold-kpi-overview.png)

### Regional Claims Reporting

The regional report compares claim volumes, financial amounts, and approval rates across five Canadian regions.

![Gold reporting regional KPIs](../screenshots/16-gold-kpi-regions.png)

### Insurance Type Reporting

The insurance-type report compares Home, Auto, Health, and Travel claims.

![Gold reporting insurance type KPIs](../screenshots/17-gold-kpi-types.png)

### Business Insights

- **Health insurance** had the highest approval rate at 79.83%.
- **Home insurance** had the lowest approval rate at 71.61%.
- **Alberta** had the highest claim volume with 215 claims.
- **Atlantic Canada** had the highest regional approval rate at 77.16%.

All results were generated from synthetic insurance claims data and verified against the Silver reporting source.