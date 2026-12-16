
# ---------------------------------------------------------
# Reusable insurance claims validation
# ---------------------------------------------------------

from pyspark.sql import functions as F


def validate_claims(df):
    """
    Validate insurance claims using six data quality rules.

    Args:
        df: PySpark DataFrame containing raw claim records.

    Returns:
        A DataFrame with converted fields and error flags.
    """

    # Convert source strings into usable data types.
    # Invalid conversions return NULL.
    df = (
        df
        .withColumn(
            "submitted_date",
            F.expr("try_cast(date_submitted AS DATE)")
        )
        .withColumn(
            "closed_date",
            F.expr("try_cast(date_closed AS DATE)")
        )
        .withColumn(
            "claimed",
            F.expr("try_cast(claimed_amount AS DECIMAL(12,2))")
        )
        .withColumn(
            "approved",
            F.expr("try_cast(approved_amount AS DECIMAL(12,2))")
        )
    )

    # Create Boolean flags for the six tested error types.
    df = (
        df
        .withColumn(
            "missing_id",
            F.col("claim_id").isNull()
            | (F.trim(F.col("claim_id")) == "")
        )
        .withColumn(
            "invalid_status",
            ~F.col("status").isin("OPEN", "APPROVED", "DENIED")
        )
        .withColumn(
            "negative_amount",
            F.col("claimed") < 0
        )
        .withColumn(
            "invalid_date",
            F.col("submitted_date").isNull()
        )
        .withColumn(
            "invalid_chronology",
            F.col("closed_date") < F.col("submitted_date")
        )
        .withColumn(
            "excessive_approval",
            (F.col("claimed") > 0)
            & (F.col("approved") > F.col("claimed"))
        )
    )

    return df

def remove_duplicates(df, original_columns):
    """
    Remove exact duplicate records while preserving
    legitimate claim updates with different values.

    Args:
        df: DataFrame containing insurance claims.
        original_columns: Columns used to identify exact duplicates.

    Returns:
        A DataFrame without exact duplicate rows.
    """

    # Compare only the original CSV fields.
    # Derived validation columns are not needed.
    return df.dropDuplicates(original_columns)

def prepare_quarantine(df):
    """
    Add rejection reasons and separate valid and invalid claims.

    Args:
        df: DataFrame containing validation flags.

    Returns:
        Two DataFrames: valid records and quarantined records.
    """

    # Match each validation flag to a readable error message.
    validation_rules = {
        "missing_id": "Missing claim ID",
        "invalid_status": "Invalid claim status",
        "negative_amount": "Negative claimed amount",
        "invalid_date": "Invalid submission date",
        "invalid_chronology": "Closure before submission",
        "excessive_approval": "Approved amount exceeds claimed amount"
    }

    # Start with an empty array for each record.
    df = df.withColumn(
        "rejection_reasons",
        F.array().cast("array<string>")
    )

    # Append a message whenever a validation rule fails.
    for column, message in validation_rules.items():

        df = df.withColumn(
            "rejection_reasons",
            F.when(
                F.col(column) == True,
                F.array_append(
                    F.col("rejection_reasons"),
                    F.lit(message)
                )
            ).otherwise(F.col("rejection_reasons"))
        )

    # Separate records according to whether errors were found.
    valid_df = df.filter(F.size("rejection_reasons") == 0)
    invalid_df = df.filter(F.size("rejection_reasons") > 0)

    return valid_df, invalid_df
