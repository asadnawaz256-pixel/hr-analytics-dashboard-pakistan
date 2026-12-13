"""Clean and validate the synthetic HR CSV without changing the source file."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
SOURCE = BASE_DIR / "HR_Analytics_Pakistan.csv"
CLEANED = BASE_DIR / "HR_Analytics_Cleaned.csv"
REPORT = BASE_DIR / "data_quality_report.txt"

EXPECTED_COLUMNS = [
    "Employee_ID", "Gender", "Age", "City", "Department", "Job_Role", "Education_Level",
    "Employment_Type", "Joining_Date", "Tenure_Years", "Monthly_Salary_PKR",
    "Performance_Rating", "Training_Hours_Last_Year", "Job_Satisfaction_Score", "Overtime",
    "Attrition", "Exit_Date",
]
NUMERIC_RANGES = {
    "Age": (18, 65),
    "Monthly_Salary_PKR": (40_000, 450_000),
    "Performance_Rating": (1, 5),
    "Training_Hours_Last_Year": (0, 80),
    "Job_Satisfaction_Score": (1, 5),
}
INTEGER_COLUMNS = ["Age", "Monthly_Salary_PKR", "Performance_Rating", "Training_Hours_Last_Year", "Job_Satisfaction_Score"]
DATE_COLUMNS = ["Joining_Date", "Exit_Date"]
TEXT_COLUMNS = ["Employee_ID", "Gender", "City", "Department", "Job_Role", "Education_Level", "Employment_Type", "Overtime", "Attrition"]


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)

    source_df = pd.read_csv(SOURCE, encoding="utf-8-sig")
    report_lines = [
        "HR Analytics Pakistan — Data Quality Report",
        "=" * 49,
        f"Source: {SOURCE.name}",
        f"Cleaned output: {CLEANED.name}",
        "Original source was read only and not overwritten.",
        "",
        "1. Source structure and data types",
        f"Rows: {len(source_df)}",
        f"Columns found: {len(source_df.columns)}",
        f"Columns match expected 17-field schema: {source_df.columns.tolist() == EXPECTED_COLUMNS}",
        "Source data types:",
    ]
    report_lines.extend(f"  {column}: {dtype}" for column, dtype in source_df.dtypes.items())

    missing_before = source_df.isna().sum()
    blank_exit_active = int((source_df["Exit_Date"].isna() & source_df["Attrition"].eq("No")).sum()) if {"Exit_Date", "Attrition"}.issubset(source_df.columns) else 0
    duplicate_rows_before = int(source_df.duplicated().sum())
    duplicate_ids_before = int(source_df["Employee_ID"].duplicated().sum()) if "Employee_ID" in source_df.columns else -1
    report_lines += [
        "",
        "2. Missing values and duplicates before cleaning",
        "Missing values by column:",
    ]
    report_lines.extend(f"  {column}: {int(count)}" for column, count in missing_before.items())
    report_lines += [
        f"Blank Exit_Date for active employees (expected): {blank_exit_active}",
        f"Duplicate full rows: {duplicate_rows_before}",
        f"Duplicate Employee_ID values: {duplicate_ids_before}",
        "",
        "3. Cleaning actions",
    ]

    df = source_df.copy()
    schema_matches = df.columns.tolist() == EXPECTED_COLUMNS
    if not schema_matches:
        raise ValueError(f"Expected exactly 17 columns in the documented order; found {df.columns.tolist()}")

    trimmed_cells = 0
    for column in TEXT_COLUMNS:
        before = df[column].copy()
        df[column] = df[column].astype("string").str.strip()
        trimmed_cells += int((before.fillna("").astype(str) != df[column].fillna("").astype(str)).sum())
        df[column] = df[column].replace("", pd.NA)

    numeric_coercion_failures = {}
    for column in [*INTEGER_COLUMNS, "Tenure_Years"]:
        original_nonblank = df[column].notna()
        df[column] = pd.to_numeric(df[column], errors="coerce")
        numeric_coercion_failures[column] = int((original_nonblank & df[column].isna()).sum())
    for column in DATE_COLUMNS:
        raw_nonblank = df[column].notna() & df[column].astype("string").str.strip().ne("")
        parsed = pd.to_datetime(df[column], errors="coerce")
        numeric_coercion_failures[column] = int((raw_nonblank & parsed.isna()).sum())
        df[column] = parsed

    rows_deduplicated = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    report_lines += [
        f"Whitespace-only trimming changes: {trimmed_cells}",
        f"Duplicate full rows removed: {rows_deduplicated}",
        f"Numeric/date parse failures: {sum(numeric_coercion_failures.values())}",
        "Parse failures by column: " + (", ".join(f"{k}={v}" for k, v in numeric_coercion_failures.items()) or "none"),
    ]

    # Keep date fields in ISO form for predictable CSV import in Power BI.
    for column in DATE_COLUMNS:
        df[column] = df[column].dt.strftime("%Y-%m-%d")
    for column in INTEGER_COLUMNS:
        if df[column].notna().all():
            df[column] = df[column].astype("int64")

    validations: list[tuple[str, bool, str]] = []
    validations.append(("Exactly 17 expected columns", df.columns.tolist() == EXPECTED_COLUMNS, f"found {len(df.columns)} columns"))
    validations.append(("Employee_ID present and nonblank", df["Employee_ID"].notna().all(), f"missing IDs: {int(df['Employee_ID'].isna().sum())}"))
    validations.append(("Employee_ID unique", df["Employee_ID"].is_unique, f"duplicate IDs: {int(df['Employee_ID'].duplicated().sum())}"))
    validations.append(("No duplicate full rows", not df.duplicated().any(), f"duplicate rows: {int(df.duplicated().sum())}"))
    for column, (minimum, maximum) in NUMERIC_RANGES.items():
        values = pd.to_numeric(df[column], errors="coerce")
        passed = values.notna().all() and values.between(minimum, maximum).all()
        detail = f"range {values.min()}–{values.max()}, allowed {minimum}–{maximum}; missing/invalid {int(values.isna().sum())}"
        validations.append((f"{column} valid", bool(passed), detail))
    tenure = pd.to_numeric(df["Tenure_Years"], errors="coerce")
    validations.append(("Tenure_Years numeric and nonnegative", tenure.notna().all() and tenure.ge(0).all(), f"missing/invalid {int(tenure.isna().sum())}, minimum {tenure.min()}"))
    valid_attrition = df["Attrition"].isin(["Yes", "No"]).all()
    validations.append(("Attrition values are Yes/No", bool(valid_attrition), f"unexpected values: {sorted(df.loc[~df['Attrition'].isin(['Yes', 'No']), 'Attrition'].dropna().unique().tolist())}"))
    active_blank = df.loc[df["Attrition"].eq("No"), "Exit_Date"].isna().all()
    exited_has_date = df.loc[df["Attrition"].eq("Yes"), "Exit_Date"].notna().all()
    validations.append(("Active employees retain blank Exit_Date", bool(active_blank), f"active employees with an exit date: {int(df.loc[df['Attrition'].eq('No'), 'Exit_Date'].notna().sum())}"))
    validations.append(("Exited employees have Exit_Date", bool(exited_has_date), f"exited employees missing exit date: {int(df.loc[df['Attrition'].eq('Yes'), 'Exit_Date'].isna().sum())}"))
    validations.append(("No missing required fields", not df.drop(columns=["Exit_Date"]).isna().any().any(), f"required-field nulls: {int(df.drop(columns=['Exit_Date']).isna().sum().sum())}"))

    # ISO text date output preserves the intended blank Exit_Date cells in CSV.
    df.to_csv(CLEANED, index=False, encoding="utf-8-sig", na_rep="")
    saved_df = pd.read_csv(CLEANED, encoding="utf-8-sig")
    report_lines += ["", "4. Validation results"]
    report_lines.extend(f"{'PASS' if passed else 'FAIL'} — {name}: {detail}" for name, passed, detail in validations)
    report_lines += [
        "",
        "5. Cleaned output data types (Pandas CSV import)",
    ]
    report_lines.extend(f"  {column}: {dtype}" for column, dtype in saved_df.dtypes.items())
    report_lines += [
        "",
        "6. Missing values after cleaning",
        "Missing values by column (blank Exit_Date for active employees is intentional):",
    ]
    report_lines.extend(f"  {column}: {int(count)}" for column, count in saved_df.isna().sum().items())
    report_lines += ["", f"Final rows: {len(saved_df)}", f"Overall: {'PASS' if all(passed for _, passed, _ in validations) else 'FAIL'}"]
    REPORT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"Cleaned output: {CLEANED.name} ({len(saved_df):,} rows, {len(saved_df.columns)} columns)")
    print(f"Quality report: {REPORT.name}")
    print(f"Whitespace adjustments: {trimmed_cells}; duplicate rows removed: {rows_deduplicated}")
    print(f"Intentional blank Exit_Date values for active employees: {blank_exit_active}")
    for name, passed, detail in validations:
        print(f"{'PASS' if passed else 'FAIL'} — {name}: {detail}")
    if not all(passed for _, passed, _ in validations):
        raise SystemExit("Data validation failed; review data_quality_report.txt")


if __name__ == "__main__":
    main()
