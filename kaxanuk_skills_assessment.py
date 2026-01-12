# ============================================================
# KaxaNuk – Skills Assessment Project
# Kyle Azuma
# 01/11/2026
# ============================================================


# ============================================================
# 1. IMPORT LIBRARIES & BASIC SETUP
# ============================================================

# Libraries
import os
import pandas as pd
import matplotlib.pyplot as plt

pd.set_option("display.max_columns", 50)
pd.set_option("display.width", 120)


# ============================================================
# 2. DEFINE PATHS (INPUT + OUTPUT)
# ============================================================

# Base directories
BASE_DIR = os.getcwd()

# Input directories
INPUT_DIR = os.path.join(BASE_DIR, "Input")
DATA_DIR = os.path.join(INPUT_DIR, "Data")
UNIVERSE_DIR = os.path.join(INPUT_DIR, "Universe_Information")
LOGGER_PATH = os.path.join(INPUT_DIR, "logger.log")

# Output directory
OUTPUT_DIR = os.path.join(BASE_DIR, "Output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Detection thresholds
EXTREME_RETURN_THRESHOLD = 0.50      # ±50% daily return
FUNDAMENTAL_CHANGE_THRESHOLD = 0.05  # 5% of observations


# ============================================================
# 3. LOAD REFERENCE DATA (UNIVERSE + LOGGER)
# ============================================================

def load_reference_data():

    """Load static reference files used for context and diagnostics."""
    
    # Universe file
    universe_path = os.path.join(UNIVERSE_DIR, "Universe_Information.csv")

    if os.path.exists(universe_path):
        universe_df = pd.read_csv(universe_path)
        universe_df.columns = universe_df.columns.str.lower()
    else:
        print(f"CRITICAL ERROR: Universe file not found at {universe_path}")
        universe_df = pd.DataFrame()

    # System logger file
    if os.path.exists(LOGGER_PATH):
        with open(LOGGER_PATH, "r") as f:
            logger_lines = f.readlines()
    else:
        print(f"WARNING: Logger file not found at {LOGGER_PATH}")
        logger_lines = []

    return universe_df, logger_lines


# ============================================================
# 4. DATA VALIDATION FUNCTIONS (LOGIC CHECKS)
# ============================================================

def check_price_consistency(df, ticker):
    """Market price logic checks."""
    issues = []

    # Required OHLC columns
    price_cols = ["m_open", "m_high", "m_low", "m_close"]

    # Structural validation
    if not set(price_cols).issubset(df.columns):
        issues.append({
            "ticker": ticker,
            "issue_type": "missing_price_columns",
            "description": "One or more OHLC price columns are missing"
        })
        return issues

    # Logical price violations
    invalid_prices = df[
        (df["m_low"] > df["m_high"]) |
        (df[price_cols] <= 0).any(axis=1)
    ]

    if not invalid_prices.empty:
        issues.append({
            "ticker": ticker,
            "issue_type": "price_inconsistency",
            "description": "Low > High or non-positive prices detected"
        })

    return issues


def check_volume_consistency(df, ticker):
    """Trading volume sanity checks."""
    issues = []

    # Missing volume
    if "m_volume" not in df.columns:
        issues.append({
            "ticker": ticker,
            "issue_type": "missing_volume",
            "description": "Volume column is missing"
        })
        return issues

    # Negative volume
    if (df["m_volume"] < 0).any():
        issues.append({
            "ticker": ticker,
            "issue_type": "negative_volume",
            "description": "Negative trading volume detected"
        })

    return issues


def check_extreme_returns(df, ticker):
    """Large overnight price movement detection."""
    issues = []

    if "m_close" not in df.columns:
        return issues

    # Daily return calculation
    returns = df["m_close"].pct_change()
    returns = returns.replace([float("inf"), float("-inf")], pd.NA)

    # Threshold-based trigger
    if (returns.abs() >= EXTREME_RETURN_THRESHOLD).any():
        issues.append({
            "ticker": ticker,
            "issue_type": "extreme_return",
            "description": "Daily return exceeds ±50%"
        })

    return issues


def check_fundamental_stability(df, ticker):
    """Frequency-based fundamental stability check."""
    issues = []

    # Fundamental fields of interest
    fundamental_cols = [
        "fis_weighted_average_basic_shares_outstanding",
        "fbs_assets",
        "fbs_total_liabilities_and_equity"
    ]

    # Column availability filter
    existing_cols = [c for c in fundamental_cols if c in df.columns]
    if not existing_cols:
        return issues

    # Identify any-day changes
    change_flags = df[existing_cols].diff().abs().sum(axis=1) > 0

    # Frequency threshold
    if change_flags.mean() > FUNDAMENTAL_CHANGE_THRESHOLD:
        issues.append({
            "ticker": ticker,
            "issue_type": "unstable_fundamentals",
            "description": "Fundamental values change too frequently (>5% of observations)"
        })

    return issues


def check_split_consistency(df, ticker):
    """Explicit corporate action metadata detection."""
    issues = []

    split_cols = ["s_split_date_numerator", "s_split_date_denominator"]

    if not set(split_cols).issubset(df.columns):
        return issues

    # Presence-based split signal
    if df[split_cols].notna().all(axis=1).any():
        issues.append({
            "ticker": ticker,
            "issue_type": "split_event_detected",
            "description": "Stock split metadata present"
        })

    return issues


# ============================================================
# 5. MAIN FILE PROCESSING PIPELINE
# ============================================================

def main():

    # Load reference inputs
    universe_df, logger_lines = load_reference_data()

    # Container for all detected issues
    all_issues = []

    # Identify data files
    data_files = [f for f in os.listdir(DATA_DIR) if f.endswith(".csv")]
    total_files = len(data_files)

    # Columns required for validation logic
    REQUIRED_COLUMNS = [
        "m_date", "m_open", "m_high", "m_low", "m_close", "m_volume",
        "fis_weighted_average_basic_shares_outstanding",
        "fbs_assets",
        "fbs_total_liabilities_and_equity",
        "s_split_date_numerator",
        "s_split_date_denominator"
    ]

    # Sequential file processing
    for i, file_name in enumerate(data_files, start=1):

        # Periodic progress indicator
        if i % 500 == 1 or i == total_files:
            print(f"Processing files...   [{i}/{total_files}]")

        ticker = file_name.replace(".csv", "")
        file_path = os.path.join(DATA_DIR, file_name)

        # File ingestion
        try:
            df = pd.read_csv(
                file_path,
                usecols=lambda c: c in REQUIRED_COLUMNS,
                low_memory=False
            )
        except Exception as e:
            all_issues.append({
                "ticker": ticker,
                "issue_type": "file_read_error",
                "description": str(e)
            })
            continue

        # Chronological ordering
        if "m_date" in df.columns:
            df["m_date"] = pd.to_datetime(df["m_date"], errors="coerce")
            df = df.sort_values("m_date").reset_index(drop=True)

        # Apply validation checks
        all_issues.extend(check_price_consistency(df, ticker))
        all_issues.extend(check_volume_consistency(df, ticker))
        all_issues.extend(check_extreme_returns(df, ticker))
        all_issues.extend(check_fundamental_stability(df, ticker))
        all_issues.extend(check_split_consistency(df, ticker))


    # ========================================================
    # 6. AGGREGATION & OUTPUT (FLAGGED ISSUES)
    # ========================================================

    issues_df = pd.DataFrame(all_issues)

    # Financial category mapping
    ISSUE_CATEGORY_MAP = {
        "price_inconsistency": "Market Integrity",
        "negative_volume": "Market Integrity",
        "extreme_return": "Market Integrity",
        "split_event_detected": "Corporate Event",
        "unstable_fundamentals": "Fundamental Stability",
        "file_read_error": "System Assembly"
    }

    issues_df["category"] = issues_df["issue_type"].map(ISSUE_CATEGORY_MAP).fillna("Other")
    issues_df = issues_df[["ticker", "issue_type", "category", "description"]]

    issues_path = os.path.join(OUTPUT_DIR, "flagged_issues.csv")
    issues_df.to_csv(issues_path, index=False)


    # ========================================================
    # 7. LOGGER SUMMARY (SYSTEM-LEVEL FAILURES)
    # ========================================================

    logger_df = pd.DataFrame({"raw_log": [line.strip() for line in logger_lines]})
    
    # Defensive handling in case of empty logger
    if logger_df.empty:
        logger_summary = pd.DataFrame(columns=["error_message", "count"])
    else:
        logger_summary = logger_df["raw_log"].value_counts().reset_index()
        logger_summary.columns = ["error_message", "count"]

    logger_summary_path = os.path.join(OUTPUT_DIR, "logger_summary.csv")
    logger_summary.to_csv(logger_summary_path, index=False)


    # ============================================================
    # 8. VISUAL SUMMARY – DATA QUALITY & PIPELINE HEALTH
    # ============================================================
    
    # Count content-level issues by category
    category_counts = issues_df["category"].value_counts()
    
    # Add system assembly failures from logger
    assembly_failures_count = len(logger_df)
    
    # Combine into a single summary
    summary_counts = category_counts.copy()
    summary_counts["System Assembly"] = assembly_failures_count
    
    # Defensive guard for empty results
    if summary_counts.empty:
        print("No issues detected. Skipping visualization.")
    else:
        plt.figure()
        summary_counts.plot(kind="bar")
    
    plt.title("Detected Issues Across Data Pipeline")
    plt.xlabel("Issue Category")
    plt.ylabel("Number of Detections")
    
    # Annotate bar values
    for idx, value in enumerate(summary_counts):
        plt.text(idx, value, str(value), ha="center", va="bottom")
    
    plt.tight_layout()
    
    plot_path = os.path.join(OUTPUT_DIR, "data_pipeline_issue_summary.png")
    plt.savefig(plot_path)
    plt.close()


    # ========================================================
    # 9. FINAL CONSOLE SUMMARY
    # ========================================================

    print("\n" + "=" * 48)
    print("KaxaNuk Skills Assessment – Analysis Complete")
    print("=" * 48)
    print(f"Files processed        : {total_files}")
    print(f"System assembly errors : {assembly_failures_count}")
    print(f"Content-level flags    : {len(issues_df)}")
    print(f"Flagged issues output  : {issues_path}")
    print(f"Logger summary output  : {logger_summary_path}")
    print(f"Visual summary output  : {plot_path}")
    print("=" * 48 + "\n")


# ============================================================
# SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
