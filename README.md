# KaxaNuk Skills Assessment Project

**Author:** Kyle Azuma  
**Date:** 2026-01-11

## Overview

This repository contains my submission for the **KaxaNuk Skills Assessment Project**.

The project implements a Python-based validation framework to assess the **data quality and integrity** of a financial dataset containing **6,081 securities**. The framework identifies structural pipeline failures and logical content anomalies to distinguish between **provider errors and legitimate corporate events**.

Key results include **186 system-level failures** and **5,993 content-level flags** detected for further analysis and interpretation.

---

## Scope of Analysis

The framework evaluates data quality across two distinct layers:

1. **System-level assembly issues**
   - Captured via a system logger
   - Reflect upstream pipeline failures that prevent full validation

2. **Content-level logical issues**
   - Market data integrity violations
   - Extreme price movements requiring corporate action context
   - Instability in fundamental data relative to reporting frequency

---

## Validation Logic

The analysis is organized into three conceptual categories:

### Market Data Integrity
- Price consistency (Low ≤ High, positive prices)
- Volume validity (non-negative volume)
- Extreme daily returns (±50%)

### Fundamental Data Stability
- Frequency-based checks on shares outstanding and balance sheet metrics
- Flags excessive changes inconsistent with quarterly reporting norms

### Corporate Action Context
- Explicit detection of stock split metadata
- Differentiation between legitimate corporate events and provider errors

Validation thresholds were selected to reflect clear **market mechanics and regulatory reporting norms** rather than arbitrary statistical cutoffs.

---

## Outputs

Running the script produces the following artifacts:

- `flagged_issues.csv` — consolidated content-level validation flags
- `logger_summary.csv` — aggregated system-level assembly errors
- `data_pipeline_issue_summary.png` — visual summary of detected issues by category

A final console summary reports:
- Total files processed
- System assembly errors
- Content-level flags
- Output file locations

---

## Project Structure

```
kaxanuk-skills-assessment/
├── main.py                # Python validation engine
├── KN_Assessment_Report.pdf # Analysis & interpretation report
├── Output/                # Generated audit artifacts
│   ├── flagged_issues.csv # Categorized content-level flags
│   ├── logger_summary.csv # Aggregated assembly errors
│   └── data_pipeline_issue_summary.png # Visual summary of issues by category 
└── README.md
```

---

## Execution

```
python main.py
```
