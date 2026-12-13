# HR Analytics Dashboard – Pakistan

![Power BI](https://img.shields.io/badge/Power%20BI-Desktop-F2C811?logo=powerbi&logoColor=black)
![DAX](https://img.shields.io/badge/DAX-5%20measures-1F4E99)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-data%20cleaning-150458?logo=pandas&logoColor=white)
![Dataset](https://img.shields.io/badge/dataset-1%2C000%20synthetic%20employees-4F81BD)
![Status](https://img.shields.io/badge/status-complete-2E7D32)

A Power BI portfolio project for exploring workforce composition, monthly salary, performance, training, satisfaction, and attrition in a fictional Pakistan-based company. The 1,000 employee records are **synthetic/simulated** and contain no real employee information. All insights describe this generated sample only.

![HR Analytics Dashboard – Pakistan (exported from Power BI Desktop)](HR_Analytics_Dashboard_PowerBI_Preview.png)

## Project files

- `HR_Analytics_Dashboard.pbix` — **the completed interactive Power BI report** (one page, 4 KPI cards, 7 charts, 4 slicers, custom blue-and-white theme).
- `HR_Analytics_Dashboard_PowerBI_Preview.png` — preview of the report, rendered from Power BI Desktop's own *Export to PDF*.
- `HR_Analytics_Dashboard_PowerBI_Export.pdf` — the PDF exported from Power BI Desktop.
- `docs/Technical_Report.md` — full technical report: data, DAX model, design, build process, validation and findings.
- `backup/` — local copies of the earlier partial PBIX, README, and static preview (kept locally; not in the Git repository).
- `HR_Analytics_Pakistan.csv` — original seeded source dataset; preserved.
- `HR_Analytics_Cleaned.csv` — validated, Power BI-ready dataset (1,000 rows, 17 fields).
- `HR_Measures.dax` — five core DAX measures and model format-string notes.
- `clean_data.py` — Pandas cleaning and data-quality validation.
- `data_quality_report.txt` — cleaning actions and validation results.
- `build_dashboard_assets.py` — calculates summary insights and renders the static dashboard preview.
- `HR_Insights.txt` — actual metric and category summaries from the cleaned CSV.
- `HR_Analytics_Dashboard_Preview.svg` / `.png` — earlier static design mock-up made with Python (not a Power BI export); slicer shapes are illustrative and not interactive.
- `generate_dataset.py` — reproducible synthetic data generator.
- `requirements.txt` — NumPy and Pandas dependencies.

## Tools

- Python 3.10+ with Pandas and NumPy for generation, cleaning, and validation.
- Power BI Desktop 64-bit for the interactive data model, DAX measures, slicers, and report visuals.
- CSV/UTF-8 for straightforward import into Power BI Desktop.

The existing project virtual environment can be activated in PowerShell with:

```powershell
.\.venv\Scripts\Activate.ps1
```

The requirements file is limited to the generator and cleaning dependencies. The dashboard asset script uses Pandas and the Python standard library:

```powershell
python build_dashboard_assets.py
```

To recreate the cleaned file and quality report from the original source, run `python clean_data.py`. To recreate the original synthetic CSV, run `python generate_dataset.py`; this deliberately regenerates the source file, so keep a backup if you want to preserve a customized source dataset.

## Dataset and model notes

- Dates use ISO `YYYY-MM-DD`; age is in years, tenure in years, and training hours are for the previous year.
- Performance and satisfaction scores are integers from 1 to 5.
- Salary is a whole PKR monthly amount.
- `Exit_Date` is intentionally blank for active employees.
- The cleaned CSV passed checks for the expected 17 columns, duplicate rows and IDs, missing required fields, salary/age/score/training ranges, and attrition/exit-date consistency.

## Dataset insights

These results are calculated from the synthetic cleaned CSV and are descriptive of this sample only:

- Information Technology is the largest department with 200 employees (20.0%); Human Resources is smallest with 91 (9.1%).
- Karachi has the most employees: 314 (31.4%).
- Average monthly salary is PKR 187,975. Sales has the highest department average (PKR 216,023); Human Resources has the lowest (PKR 159,165).
- Attrition is 64 employees (6.4%). Marketing has the highest department rate at 10.2% (12 of 118).
- Average performance is 3.10/5; rating 3 is most common (533 employees).
- Average annual training ranges from 20.0 hours in Finance to 23.1 in Information Technology.
- The sample is 72.2% male, 27.7% female, and 0.1% non-binary; 78.1% permanent, 18.5% contract, and 3.4% interns.

## Power BI dashboard (completed 2026-12-13)

`HR_Analytics_Dashboard.pbix` is a single 1920×1080 page, **HR Overview**, built in Power BI Desktop (version 2.160, November 2026) on the cleaned CSV.

**Data model.** There is one import table, `HR_Analytics_Cleaned`, loaded from `HR_Analytics_Cleaned.csv` with typed columns: whole numbers for age, salary, ratings, and training hours; a decimal for tenure; dates for joining and exit dates. It holds the five measures from `HR_Measures.dax`. The format strings are `#,0` for Total Employees, `"PKR "#,0` for Average Salary (shown as e.g. PKR 187,975), `0.00%` for Attrition Rate, and `0.00` for Average Performance.

**Layout.**

| Area | Visuals |
|---|---|
| Header | Navy title banner with subtitle |
| Slicers (dropdown, multi-select) | Department · City · Gender · Employment Type |
| KPI cards | Total Employees · Average Salary (PKR) · Attrition Rate (%) · Average Performance (1–5) |
| Row 1 | Employees by Department · Average Salary by Department (PKR) · Attrition Rate by Department (tooltip shows attrition count) |
| Row 2 | Employees by City · Avg Training Hours by Department · Performance Rating Distribution · Gender Distribution (donut) |

**Theme.** The report uses a custom theme, *HR Blue and White*, which is embedded in the PBIX. It has a navy (`#0B2E59`) and corporate-blue (`#1F4E99`) palette, white rounded cards on a light blue-grey page (`#EEF3F9`), and Segoe UI typography.

**Verification.**
- Every visual's values were queried from the running Power BI model with DAX and compared with an independent Pandas calculation on the CSV. All nine checks matched: the four KPIs; employees by department, city, gender, and rating; average salary, training hours, and attrition rate by department.
- The slicers were tested in Power BI Desktop. Department = Marketing gave 118 employees, PKR 177,093, and 10.17% attrition. Adding City = Karachi, Gender = Female, and Employment Type = Permanent gave 9 employees, PKR 175,333, 22.22% attrition, and 3.00 average performance. All 11 data visuals updated each time, and the results matched Pandas exactly.
- Slicers also cross-filter each other; for example, Intern disappears from Employment Type when no interns match the other selections.

**Refreshing.** The query reads `D:\HR Analytical Dashboard\HR_Analytics_Cleaned.csv`. If the folder moves, update the path in **Transform data → Data source settings**, then select **Refresh**.

`HR_Analytics_Dashboard_Preview.svg` and its PNG companion are earlier static mock-ups. The Power BI export is `HR_Analytics_Dashboard_PowerBI_Preview.png`.
