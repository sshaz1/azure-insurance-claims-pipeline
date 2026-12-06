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