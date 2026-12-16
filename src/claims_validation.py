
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
            "updated_at",
            F.expr("try_cast(last_updated_at AS TIMESTAMP)")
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
            "missing_policy_id",
            F.col("policy_id").isNull()
            | (F.trim(F.col("policy_id")) == "")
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


    # ---------------------------------------------------------
    # Additional Silver business validation rules
    # ---------------------------------------------------------

    df = (
        df

        # Every update must have a valid timestamp.
        # Updates cannot occur before the claim was submitted.
        .withColumn(
            "invalid_update_timestamp",
            F.col("updated_at").isNull()
            | (
                F.col("updated_at").cast("date")
                < F.col("submitted_date")
            )
        )

        # OPEN claims must not be closed.
        # APPROVED and DENIED claims must have closure dates.
        .withColumn(
            "invalid_closure",
            (
                (F.col("status") == "OPEN")
                & F.col("closed_date").isNotNull()
            )
            | (
                F.col("status").isin("APPROVED", "DENIED")
                & F.col("closed_date").isNull()
            )
        )

        # Preserve the original Silver financial business rules.
        .withColumn(
            "invalid_financial_rules",
            F.col("claimed").isNull()
            | F.col("approved").isNull()
            | (F.col("claimed") <= 0)
            | (F.col("approved") < 0)
            | (
                F.col("status").isin("OPEN", "DENIED")
                & (F.col("approved") != 0)
            )
            | (
                (F.col("status") == "APPROVED")
                & (F.col("approved") <= 0)
            )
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

    Returns:
        Two DataFrames: valid records and quarantined records.
    """

    # Map each validation flag to a readable rejection reason.
    validation_rules = {
        "missing_id": "Missing claim ID",
        "missing_policy_id": "Missing policy ID",
        "invalid_status": "Invalid claim status",
        "negative_amount": "Negative claimed amount",
        "invalid_date": "Invalid submission date",
        "invalid_chronology": "Closure before submission",
        "excessive_approval": "Approved amount exceeds claimed amount",
        "invalid_update_timestamp": "Invalid claim update timestamp",
        "invalid_closure": "Invalid claim closure information",
        "invalid_financial_rules": "Invalid financial business rules"
    }

    # Build one array expression instead of repeatedly
    # appending to arrays through nested conditions.
    reasons = [
        F.when(F.col(flag) == True, F.lit(message))
        for flag, message in validation_rules.items()
    ]

    # Remove NULL entries, keeping only failed rule messages.
    df = df.withColumn(
        "rejection_reasons",
        F.filter(
            F.array(*reasons),
            lambda reason: reason.isNotNull()
        )
    )

    # Separate accepted and rejected records.
    valid_df = df.filter(F.size("rejection_reasons") == 0)
    invalid_df = df.filter(F.size("rejection_reasons") > 0)

    return valid_df, invalid_df
