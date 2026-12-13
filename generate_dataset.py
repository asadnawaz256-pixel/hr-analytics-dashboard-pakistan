"""Generate a reproducible synthetic Pakistan HR analytics dataset."""

from __future__ import annotations

import numpy as np
import pandas as pd


SEED = 20261211
N_EMPLOYEES = 1_000
AS_OF_DATE = pd.Timestamp("2026-12-11")

DEPARTMENTS = {
    "Human Resources": ["HR Officer", "Recruiter", "HR Manager", "HR Analyst"],
    "Finance": ["Accounts Officer", "Financial Analyst", "Accountant", "Finance Manager"],
    "Information Technology": ["Software Engineer", "IT Support Specialist", "Data Analyst", "IT Manager"],
    "Sales": ["Sales Executive", "Sales Representative", "Key Account Manager", "Sales Manager"],
    "Marketing": ["Marketing Executive", "Digital Marketer", "Content Specialist", "Marketing Manager"],
    "Operations": ["Operations Officer", "Supply Chain Analyst", "Operations Supervisor", "Operations Manager"],
    "Customer Service": ["Customer Support Agent", "Call Center Representative", "Service Team Lead", "Service Manager"],
}

# Monthly PKR ranges by role seniority, deliberately broad enough for variation.
ROLE_BANDS = {
    "Officer": (55_000, 145_000), "Recruiter": (60_000, 150_000), "Manager": (180_000, 450_000),
    "Analyst": (80_000, 240_000), "Engineer": (100_000, 350_000), "Specialist": (65_000, 190_000),
    "Accountant": (70_000, 220_000), "Executive": (60_000, 190_000), "Representative": (45_000, 130_000),
    "Marketer": (65_000, 220_000), "Supervisor": (85_000, 240_000), "Agent": (40_000, 100_000),
    "Lead": (110_000, 280_000),
}


def main() -> None:
    rng = np.random.default_rng(SEED)
    cities = np.array(["Karachi", "Lahore", "Islamabad", "Rawalpindi", "Faisalabad", "Peshawar", "Quetta", "Multan", "Sialkot", "Hyderabad"])
    city_weights = np.array([.30, .22, .15, .10, .07, .05, .025, .04, .02, .025])
    dept_names = np.array(list(DEPARTMENTS))
    dept_weights = np.array([.10, .13, .23, .18, .12, .14, .10])
    genders = np.array(["Female", "Male", "Non-binary"])
    gender_weights = [.29, .705, .005]
    education_levels = np.array(["Matriculation", "Intermediate", "Bachelor's", "Master's", "MPhil/PhD"])
    education_weights = [.07, .16, .48, .25, .04]
    employment_types = np.array(["Permanent", "Contract", "Intern"])
    employment_weights = [.79, .18, .03]
    performance_ratings = np.array([1, 2, 3, 4, 5])
    rating_weights = [.04, .13, .52, .26, .05]

    employee_ids = [f"PK{number:05d}" for number in range(1, N_EMPLOYEES + 1)]
    ages = rng.integers(21, 61, size=N_EMPLOYEES)
    departments = rng.choice(dept_names, size=N_EMPLOYEES, p=dept_weights)
    roles = [rng.choice(DEPARTMENTS[department]) for department in departments]
    joining_dates = pd.to_datetime(rng.integers(pd.Timestamp("2011-01-01").value // 86_400_000_000_000,
                                               (AS_OF_DATE - pd.Timedelta(days=30)).value // 86_400_000_000_000,
                                               size=N_EMPLOYEES), unit="D")
    tenure = ((AS_OF_DATE - joining_dates).days / 365.25).round(1)
    employment = rng.choice(employment_types, size=N_EMPLOYEES, p=employment_weights)
    ratings = rng.choice(performance_ratings, size=N_EMPLOYEES, p=rating_weights)
    satisfaction = rng.choice([1, 2, 3, 4, 5], size=N_EMPLOYEES, p=[.08, .16, .30, .31, .15])
    overtime = rng.choice(["Yes", "No"], size=N_EMPLOYEES, p=[.32, .68])
    training_hours = np.clip(rng.gamma(shape=2.2, scale=10.0, size=N_EMPLOYEES).round(), 0, 80).astype(int)

    salaries = []
    for role in roles:
        low, high = next((band for key, band in ROLE_BANDS.items() if key in role), (55_000, 180_000))
        salaries.append(int(round(rng.uniform(low, high) / 1_000) * 1_000))

    # Greater attrition odds for short-tenure, lower-satisfaction employees.
    age_adjust = np.clip((ages - 21) / 39, 0, 1)
    exit_probability = np.clip(.055 + .035 * (satisfaction <= 2) + .02 * (tenure < 2) + .01 * (overtime == "Yes") - .012 * age_adjust, .025, .16)
    attrition = rng.random(N_EMPLOYEES) < exit_probability
    exit_dates = np.full(N_EMPLOYEES, None, dtype=object)
    for index in np.flatnonzero(attrition):
        start = joining_dates[index] + pd.Timedelta(days=1)
        exit_dates[index] = (start + pd.Timedelta(days=int(rng.integers(0, max(2, (AS_OF_DATE - start).days + 1))))).date().isoformat()

    frame = pd.DataFrame({
        "Employee_ID": employee_ids,
        "Gender": rng.choice(genders, size=N_EMPLOYEES, p=gender_weights),
        "Age": ages,
        "City": rng.choice(cities, size=N_EMPLOYEES, p=city_weights),
        "Department": departments,
        "Job_Role": roles,
        "Education_Level": rng.choice(education_levels, size=N_EMPLOYEES, p=education_weights),
        "Employment_Type": employment,
        "Joining_Date": joining_dates.strftime("%Y-%m-%d"),
        "Tenure_Years": tenure,
        "Monthly_Salary_PKR": salaries,
        "Performance_Rating": ratings,
        "Training_Hours_Last_Year": training_hours,
        "Job_Satisfaction_Score": satisfaction,
        "Overtime": overtime,
        "Attrition": np.where(attrition, "Yes", "No"),
        "Exit_Date": exit_dates,
    })
    frame.to_csv("HR_Analytics_Pakistan.csv", index=False, encoding="utf-8-sig")

    # Validate structure, completeness, uniqueness, types, and salary bounds.
    assert len(frame) == N_EMPLOYEES
    assert frame.columns.tolist() == [
        "Employee_ID", "Gender", "Age", "City", "Department", "Job_Role", "Education_Level",
        "Employment_Type", "Joining_Date", "Tenure_Years", "Monthly_Salary_PKR",
        "Performance_Rating", "Training_Hours_Last_Year", "Job_Satisfaction_Score", "Overtime",
        "Attrition", "Exit_Date",
    ]
    assert not frame.duplicated().any()
    assert frame["Employee_ID"].is_unique
    assert not frame[frame.columns.difference(["Exit_Date"])].isna().any().any()
    assert frame["Monthly_Salary_PKR"].between(40_000, 450_000).all()
    assert frame.loc[frame["Attrition"].eq("No"), "Exit_Date"].isna().all()
    assert frame.loc[frame["Attrition"].eq("Yes"), "Exit_Date"].notna().all()
    assert pd.to_numeric(frame["Age"], errors="raise").between(21, 60).all()
    assert pd.to_numeric(frame["Performance_Rating"], errors="raise").between(1, 5).all()
    assert pd.to_numeric(frame["Job_Satisfaction_Score"], errors="raise").between(1, 5).all()
    print(f"Created {len(frame):,} records; duplicate IDs: {frame['Employee_ID'].duplicated().sum()}; missing non-exit values: {int(frame.drop(columns=['Exit_Date']).isna().sum().sum())}")
    print(f"Salary PKR range: {frame['Monthly_Salary_PKR'].min():,}–{frame['Monthly_Salary_PKR'].max():,}; attrition records: {int(attrition.sum())}")
    print(frame.dtypes.to_string())


if __name__ == "__main__":
    main()
