"""Calculate HR dashboard insights and render a static SVG preview from the cleaned CSV."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "HR_Analytics_Cleaned.csv"
SVG_PATH = ROOT / "HR_Analytics_Dashboard_Preview.svg"
INSIGHTS_PATH = ROOT / "HR_Insights.txt"
MEASURES_PATH = ROOT / "HR_Measures.dax"

EXPECTED_COLUMNS = [
    "Employee_ID", "Gender", "Age", "City", "Department", "Job_Role", "Education_Level",
    "Employment_Type", "Joining_Date", "Tenure_Years", "Monthly_Salary_PKR",
    "Performance_Rating", "Training_Hours_Last_Year", "Job_Satisfaction_Score", "Overtime",
    "Attrition", "Exit_Date",
]

NAVY = "#12314D"
BLUE = "#2D78B7"
BLUE_DARK = "#1B5E91"
TEAL = "#1D9A9A"
AMBER = "#E49A36"
INK = "#24384B"
MUTED = "#687C8F"
PALE = "#EFF4F8"
PANEL = "#FFFFFF"
GRID = "#E5EDF3"


def money(value: float) -> str:
    return f"PKR {value:,.0f}"


def text(x: float, y: float, value: object, size: int = 12, color: str = INK, weight: int = 400, anchor: str = "start") -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}px" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>'


def rounded_rect(x: float, y: float, width: float, height: float, fill: str, radius: int = 12, stroke: str | None = None) -> str:
    edge = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"{edge}/>'


def panel(x: float, y: float, width: float, height: float, title: str, subtitle: str = "") -> list[str]:
    result = [rounded_rect(x, y, width, height, PANEL, 12, GRID), text(x + 16, y + 24, title, 15, NAVY, 600)]
    if subtitle:
        result.append(text(x + width - 16, y + 23, subtitle, 10, MUTED, 400, "end"))
    return result


def bar_panel(x: float, y: float, width: float, height: float, title: str,
              values: list[tuple[str, float, str]], color: str = BLUE,
              label_width: int = 140, rows: int | None = None, value_size: int = 10) -> list[str]:
    """A compact, direct-labeled horizontal bar chart."""
    out = panel(x, y, width, height, title)
    if not values:
        return out + [text(x + 16, y + 55, "No rows", 12, MUTED)]
    shown = values[: rows or len(values)]
    max_value = max((max(0, v) for _, v, _ in shown), default=0) or 1
    top = y + 42
    available = height - 51
    row_h = available / max(1, len(shown))
    label_x = x + 15
    bar_x = x + label_width
    right_pad = 58
    bar_width = max(30, width - label_width - right_pad - 14)
    for index, (label, value, display) in enumerate(shown):
        cy = top + row_h * index + row_h / 2
        short_label = label if len(label) <= 23 else label[:20] + "…"
        out.append(text(label_x, cy + 3.5, short_label, 10, INK, 400))
        out.append(f'<rect x="{bar_x}" y="{cy - 4:.1f}" width="{bar_width}" height="8" rx="4" fill="{PALE}"/>')
        fill_w = max(2, bar_width * max(0, value) / max_value)
        out.append(f'<rect x="{bar_x}" y="{cy - 4:.1f}" width="{fill_w:.1f}" height="8" rx="4" fill="{color}"/>')
        out.append(text(x + width - 13, cy + 3.5, display, value_size, MUTED, 500, "end"))
    return out


def summary_panel(x: float, y: float, width: float, height: float, title: str, lines: list[str], accent: str = TEAL) -> list[str]:
    out = panel(x, y, width, height, title)
    for i, line in enumerate(lines):
        out.append(f'<circle cx="{x + 21}" cy="{y + 51 + i * 23}" r="3.5" fill="{accent}"/>')
        out.append(text(x + 34, y + 55 + i * 23, line, 11, INK))
    return out


def main() -> None:
    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
    if df.columns.tolist() != EXPECTED_COLUMNS:
        raise ValueError("Cleaned CSV columns do not match the expected 17-column schema")
    if len(df) != 1000 or not df["Employee_ID"].is_unique:
        raise ValueError("Expected 1,000 rows and unique Employee_ID values")

    numeric = ["Age", "Tenure_Years", "Monthly_Salary_PKR", "Performance_Rating", "Training_Hours_Last_Year", "Job_Satisfaction_Score"]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="raise")
    df["Joining_Date"] = pd.to_datetime(df["Joining_Date"], errors="raise")
    df["Exit_Date"] = pd.to_datetime(df["Exit_Date"], errors="coerce")

    total_employees = int(df["Employee_ID"].nunique())
    average_salary = float(df["Monthly_Salary_PKR"].mean())
    attrition_count = int(df.loc[df["Attrition"].eq("Yes"), "Employee_ID"].nunique())
    attrition_rate = attrition_count / total_employees
    average_performance = float(df["Performance_Rating"].mean())

    dept_count = df.groupby("Department").size().sort_values(ascending=False)
    city_count = df.groupby("City").size().sort_values(ascending=False)
    dept_salary = df.groupby("Department")["Monthly_Salary_PKR"].mean().sort_values(ascending=False)
    role_salary = df.groupby("Job_Role")["Monthly_Salary_PKR"].mean().sort_values(ascending=False)
    dept_attrition_count = df.loc[df["Attrition"].eq("Yes")].groupby("Department").size()
    dept_attrition_rate = (dept_attrition_count / df.groupby("Department").size()).fillna(0).sort_values(ascending=False)
    rating_count = df["Performance_Rating"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0).sort_index()
    dept_training = df.groupby("Department")["Training_Hours_Last_Year"].mean().sort_values(ascending=False)
    gender_count = df["Gender"].value_counts().sort_values(ascending=False)
    employment_count = df["Employment_Type"].value_counts().sort_values(ascending=False)
    age_bins = pd.cut(df["Age"], bins=[17, 24, 34, 44, 54, 65], labels=["18–24", "25–34", "35–44", "45–54", "55–65"])
    age_count = age_bins.value_counts().reindex(["18–24", "25–34", "35–44", "45–54", "55–65"], fill_value=0)
    age_count = age_count[age_count.gt(0)].sort_values(ascending=False)

    attrs_by_dept = dept_attrition_count.reindex(dept_count.index, fill_value=0)
    dep_n = dept_count.idxmax()
    dep_small = dept_count.idxmin()
    dep_salary_high = dept_salary.idxmax()
    dep_salary_low = dept_salary.idxmin()
    dep_attr_high = dept_attrition_rate.idxmax()
    training_high = dept_training.idxmax()
    training_low = dept_training.idxmin()
    top_city = city_count.idxmax()
    top_age = age_count.idxmax()
    gender_pct = gender_count / total_employees * 100
    employment_pct = employment_count / total_employees * 100

    insight_lines = [
        "HR Analytics Dashboard – Pakistan | Dataset Insights",
        "=" * 61,
        "Source: HR_Analytics_Cleaned.csv (simulated records; no real employee information).",
        f"Rows: {len(df):,} | unique Employee_ID: {df['Employee_ID'].nunique():,} | columns: {len(df.columns)}",
        "",
        "Dashboard KPI calculations (same definitions as HR_Measures.dax):",
        f"  Total Employees: {total_employees:,}",
        f"  Average Salary: {money(average_salary)} per month",
        f"  Attrition Count: {attrition_count:,}",
        f"  Attrition Rate: {attrition_rate:.2%}",
        f"  Average Performance: {average_performance:.2f} / 5",
        "",
        "Workforce distribution:",
        f"  Largest department: {dep_n} — {int(dept_count.loc[dep_n])} employees ({dept_count.loc[dep_n] / total_employees:.1%}).",
        f"  Smallest department: {dep_small} — {int(dept_count.loc[dep_small])} employees ({dept_count.loc[dep_small] / total_employees:.1%}).",
        f"  Largest city workforce: {top_city} — {int(city_count.loc[top_city])} employees ({city_count.loc[top_city] / total_employees:.1%}).",
        f"  Most represented age band: {top_age} — {int(age_count.loc[top_age])} employees.",
        "  Gender distribution: " + "; ".join(f"{name}: {int(count)} ({gender_pct.loc[name]:.1f}%)" for name, count in gender_count.items()),
        "  Employment type distribution: " + "; ".join(f"{name}: {int(count)} ({employment_pct.loc[name]:.1f}%)" for name, count in employment_count.items()),
        "",
        "Salary and compensation:",
        f"  Highest average department salary: {dep_salary_high} — {money(dept_salary.loc[dep_salary_high])} per month.",
        f"  Lowest average department salary: {dep_salary_low} — {money(dept_salary.loc[dep_salary_low])} per month.",
        f"  Difference between those department averages: {money(dept_salary.loc[dep_salary_high] - dept_salary.loc[dep_salary_low])} ({(dept_salary.loc[dep_salary_high] / dept_salary.loc[dep_salary_low] - 1):.1%} above the lower average).",
        "  Highest paid job-role averages are summarized in the dashboard preview (top 8 roles).",
        "",
        "Attrition, performance, and training:",
        f"  Highest department attrition rate: {dep_attr_high} — {dept_attrition_rate.loc[dep_attr_high]:.1%} ({int(attrs_by_dept.loc[dep_attr_high])} of {int(dept_count.loc[dep_attr_high])} employees).",
        "  Attrition count by department: " + "; ".join(f"{name}: {int(attrs_by_dept.loc[name])}" for name in dept_count.index),
        "  Performance rating counts: " + "; ".join(f"{int(rating)}: {int(count)}" for rating, count in rating_count.items()),
        f"  Mean annual training hours — highest: {training_high} ({dept_training.loc[training_high]:.1f}); lowest: {training_low} ({dept_training.loc[training_low]:.1f}).",
        "",
        "Interpretation note: these patterns describe this seeded synthetic sample and do not represent a real company or Pakistani workforce benchmark.",
    ]
    INSIGHTS_PATH.write_text("\n".join(insight_lines) + "\n", encoding="utf-8")

    # Validate the requested measures against actual CSV columns and definitions.
    dax = MEASURES_PATH.read_text(encoding="utf-8")
    required_dax = {
        "Total Employees": "DISTINCTCOUNT('HR_Analytics_Cleaned'[Employee_ID])",
        "Average Salary": "AVERAGE('HR_Analytics_Cleaned'[Monthly_Salary_PKR])",
        "Attrition Count": "'HR_Analytics_Cleaned'[Attrition] = \"Yes\"",
        "Attrition Rate": "DIVIDE([Attrition Count], [Total Employees], 0)",
        "Average Performance": "AVERAGE('HR_Analytics_Cleaned'[Performance_Rating])",
    }
    missing = [name for name, formula in required_dax.items() if formula not in dax]
    referenced = ["Employee_ID", "Monthly_Salary_PKR", "Attrition", "Performance_Rating"]
    missing_columns = [name for name in referenced if name not in df.columns]
    if missing or missing_columns:
        raise ValueError(f"DAX/CSV check failed; measures={missing}, columns={missing_columns}")

    # 1600×900 static dashboard mockup; chart values are calculated from the CSV above.
    W, H = 1600, 900
    margin, gap = 28, 12
    col_w = (W - 2 * margin - 2 * gap) / 3
    panel_h = 150
    row_gap = 8
    svg: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        '<title id="title">HR Analytics Dashboard – Pakistan</title>',
        '<desc id="desc">Static 16 by 9 dashboard preview with KPIs, workforce, salary, attrition, performance, training, and demographic charts from 1,000 simulated employee rows. Filter chips are visual only; interactive Power BI report is not included in this preview.</desc>',
        f'<rect width="{W}" height="{H}" fill="{PALE}"/>',
        f'<rect x="0" y="0" width="{W}" height="76" fill="{NAVY}"/>',
        text(32, 34, "HR Analytics Dashboard – Pakistan", 25, "#FFFFFF", 600),
        text(32, 59, "People, pay, performance and retention | 1,000 simulated employee records", 12, "#D5E4F0"),
        rounded_rect(1320, 20, 245, 34, "#1C4567", 17),
        text(1442, 42, "SIMULATED DATA  •  POWER BI PREVIEW", 11, "#E8F2FA", 500, "middle"),
    ]
    filters = ["Department  ▾", "City  ▾", "Gender  ▾", "Employment Type  ▾", "Attrition  ▾"]
    fx = 30
    for label in filters:
        widths = {"Department  ▾": 220, "City  ▾": 182, "Gender  ▾": 182, "Employment Type  ▾": 235, "Attrition  ▾": 195}
        cw = widths[label]
        svg += [rounded_rect(fx, 89, cw, 35, PANEL, 7, GRID), text(fx + 12, 112, label, 12, MUTED, 500)]
        fx += cw + 12
    svg.append(text(1568, 112, "Filter mockup — slicers planned in PBIX", 10, MUTED, 400, "end"))

    kpis = [
        ("TOTAL EMPLOYEES", f"{total_employees:,}", "unique employee IDs", BLUE),
        ("AVERAGE MONTHLY SALARY", money(average_salary), "PKR per employee", TEAL),
        ("ATTRITION RATE", f"{attrition_rate:.1%}", f"{attrition_count} attrition records", AMBER),
        ("AVERAGE PERFORMANCE", f"{average_performance:.2f} / 5", "mean rating", BLUE_DARK),
    ]
    kpi_gap, kpi_x, kpi_w, kpi_y, kpi_h = 12, 28, (W - 56 - 3 * 12) / 4, 136, 82
    for i, (label, value, context, accent) in enumerate(kpis):
        x = kpi_x + i * (kpi_w + kpi_gap)
        svg += [rounded_rect(x, kpi_y, kpi_w, kpi_h, PANEL, 10, GRID), f'<rect x="{x}" y="{kpi_y}" width="5" height="{kpi_h}" rx="2.5" fill="{accent}"/>', text(x + 17, kpi_y + 22, label, 10, MUTED, 600), text(x + 17, kpi_y + 52, value, 23, NAVY, 600), text(x + 17, kpi_y + 70, context, 10, MUTED)]

    def triples(series: pd.Series, fmt=lambda v: f"{v:,.0f}") -> list[tuple[str, float, str]]:
        return [(str(idx), float(value), fmt(value)) for idx, value in series.items()]

    row0 = 232
    panels: list[list[str]] = []
    # Workforce composition
    panels.append(bar_panel(0, 0, col_w, panel_h, "Employees by Department", triples(dept_count), BLUE, label_width=150))
    panels.append(bar_panel(0, 0, col_w, panel_h, "Employees by City", triples(city_count), TEAL, label_width=118))
    panels.append(bar_panel(0, 0, col_w, panel_h, "Gender Distribution", triples(gender_count), BLUE_DARK, label_width=104))
    # Pay and attrition
    panels.append(bar_panel(0, 0, col_w, panel_h, "Average Salary by Department", triples(dept_salary, lambda v: f"{v/1000:.0f}k"), TEAL, label_width=150))
    panels.append(bar_panel(0, 0, col_w, panel_h, "Average Salary by Job Role · Top 8", triples(role_salary.head(8), lambda v: f"{v/1000:.0f}k"), BLUE, label_width=178))
    attr_labels = [(name, float(attrs_by_dept.loc[name]), f"{int(attrs_by_dept.loc[name])} · {dept_attrition_rate.get(name,0):.0%}") for name in dept_count.index]
    panels.append(bar_panel(0, 0, col_w, panel_h, "Attrition by Department · count / rate", attr_labels, AMBER, label_width=150, value_size=9))
    # Development and demographics
    panels.append(bar_panel(0, 0, col_w, panel_h, "Performance Rating Distribution", triples(rating_count, lambda v: f"{v:,.0f}"), BLUE_DARK, label_width=95))
    panels.append(bar_panel(0, 0, col_w, panel_h, "Average Training Hours by Department", triples(dept_training, lambda v: f"{v:.1f} h"), TEAL, label_width=150))
    panels.append(bar_panel(0, 0, col_w, panel_h, "Employment Type Distribution", triples(employment_count), BLUE, label_width=130))
    panels.append(bar_panel(0, 0, col_w, panel_h, "Employee Age Distribution", triples(age_count), BLUE_DARK, label_width=95))

    for index, panel_parts in enumerate(panels):
        row, col = divmod(index, 3)
        x = margin + col * (col_w + gap)
        y = row0 + row * (panel_h + row_gap)
        # panel_parts were authored at origin. Shift their SVG geometry using a nested group transform.
        svg.append(f'<g transform="translate({x:.1f},{y:.1f})">')
        for part in panel_parts:
            # Translate coordinates uniformly by applying the nested transform at the source origin.
            svg.append(part)
        svg.append("</g>")

    # Highlight callouts in the final two cells of row four.
    row4_y = row0 + 3 * (panel_h + row_gap)
    svg += summary_panel(margin + col_w + gap, row4_y, col_w, panel_h, "Workforce Snapshot", [
        f"{dep_n} is the largest team ({int(dept_count.loc[dep_n])} employees).",
        f"{top_city} is the largest city hub ({int(city_count.loc[top_city])}).",
        f"Most represented age band: {top_age} ({int(age_count.loc[top_age])}).",
    ])
    svg += summary_panel(margin + 2 * (col_w + gap), row4_y, col_w, panel_h, "Salary & People Development", [
        f"Highest average department salary: {dep_salary_high} ({money(dept_salary.loc[dep_salary_high])}).",
        f"Highest department attrition rate: {dep_attr_high} ({dept_attrition_rate.loc[dep_attr_high]:.1%}).",
        f"Average training hours range: {dept_training.min():.1f}–{dept_training.max():.1f} by department.",
    ], AMBER)
    # Correct the first row panels' origin by moving every chart group's local origin after markup generation.
    # The nested transform requires content coordinates relative to each cell; adjust source origin values.
    # Re-render chart groups from origin-translated snippets by wrapping a translate(-x,-y) offset.
    # (Groups above are translated but component coordinates already include 0-based values, so they are correct.)
    svg.append(text(28, 889, "Static preview · filter controls are illustrative · synthetic data only · load the CSV and measures in Power BI for interactivity", 10, MUTED))
    svg.append("</svg>")
    SVG_PATH.write_text("\n".join(svg), encoding="utf-8")

    print(f"Rows: {len(df)}; columns: {len(df.columns)}; unique IDs: {df['Employee_ID'].nunique()}")
    print(f"Total Employees={total_employees}; Average Salary={average_salary:.2f}; Attrition Count={attrition_count}; Attrition Rate={attrition_rate:.4%}; Average Performance={average_performance:.4f}")
    print(f"Largest department={dep_n} ({dept_count.loc[dep_n]}); highest department salary={dep_salary_high} ({dept_salary.loc[dep_salary_high]:.0f}); highest department attrition rate={dep_attr_high} ({dept_attrition_rate.loc[dep_attr_high]:.2%})")
    print(f"Generated {SVG_PATH.name} and {INSIGHTS_PATH.name}; DAX measure references match cleaned CSV columns.")


if __name__ == "__main__":
    main()
