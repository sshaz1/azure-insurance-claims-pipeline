# PySpark Learning Notes

This document tracks the PySpark concepts and commands I learn while building the Azure Insurance Claims Analytics Pipeline.

## 1. Introduction to PySpark

**PySpark** is the Python API for Apache Spark, a distributed data processing engine.

In this project, I'll use PySpark in Azure Databricks to ingest, validate, transform, and store insurance claims using Delta Lake.

## 2. Reading Data from Azure Storage

### Define storage paths

```python
# Base path to our ADLS Gen2 claims container.
STORAGE_PATH = "abfss://claims@stclaims2026shaz.dfs.core.windows.net/"

# Path to the January 2026 claims CSV.
JANUARY_FILE = (
    STORAGE_PATH + "raw/year=2026/month=01/claims_2026_01.csv"
)
```

**Key learning:** `abfss://` allows Spark to access Azure Data Lake Storage Gen2 using a secure filesystem protocol.

### List files using Databricks utilities

```python
# List files in the January directory.
display(dbutils.fs.ls(STORAGE_PATH + "raw/year=2026/month=01/"))
```

**Key learning:** `dbutils.fs.ls()` lists files in a directory, while `display()` presents the results as a table. `dbutils` is specific to Databricks rather than PySpark.

### Read a CSV into a PySpark DataFrame

```python
# Read the January claims CSV.
claims_df = (
    spark.read
    .option("header", True)
    .option("inferSchema", False)
    .csv(JANUARY_FILE)
)

# Display the first 10 records.
display(claims_df.limit(10))
```

**Key learning:**
- `spark.read` provides access to Spark's data readers.
- `header=True` uses the CSV's first row as column names.
- `inferSchema=False` keeps columns as strings, useful for initial raw-data ingestion.
- `.csv()` reads the file into a Spark DataFrame.
- `.limit(10)` restricts the displayed results to 10 records.

### Sample output

[View January 2026 Claims Sample (CSV)](samples/january_claims_sample.csv)

GitHub can display the linked CSV as a table. The sample contains fictional insurance claims generated for this project.

## 3. PySpark DataFrames

*To be documented as we continue working with DataFrames.*

## 4. Data Cleaning and Validation

*To be documented during Silver layer development.*

## 5. Delta Lake Operations

*To be documented during Bronze, Silver, and Gold table development.*