# Power BI Dashboard Implementation Guide — Telco Customer Churn

This guide provides step-by-step instructions to build an interactive executive & retention-analytics dashboard in **Power BI Desktop** using the clean CSV exports generated in `outputs/dashboard_data/`.

> **Note:** A `.pbix` binary file is not included because Power BI Desktop is a Windows GUI application. All required data tables, relationships, DAX measures, and layout specifications are provided below so the dashboard can be assembled in minutes.

---

## 1. Prepared Dashboard Datasets (`outputs/dashboard_data/`)

| File | Granularity | Primary Use in Power BI |
|---|---|---|
| `customer_churn_master.csv` | 1 row per customer (7,043 rows) | Primary fact/analysis table powering dynamic slicers, KPI cards, and cross-filtering |
| `churn_segment_summary.csv` | Aggregated by 7 dimensions | Pre-computed segment ranking & volume-tier table |
| `contract_churn_summary.csv` | Contract Type (3 rows) | Contract-level summary & quick validation |
| `tenure_churn_summary.csv` | Tenure Group (3 rows) | Lifecycle-stage summary |
| `revenue_exposure_summary.csv` | 4 key revenue dimensions | Revenue exposure & ARPU comparison |
| `service_churn_summary.csv` | 6 service dimensions | Add-on & internet service attach-rate analysis |

### Recommended Data Model
- **Primary Table:** Import `customer_churn_master.csv` as the main table (`CustomerChurn`) so all slicers (`gender`, `Contract`, `TenureGroup`, `InternetService`, `PaymentMethod`) cross-filter every KPI and visual dynamically.
- **Reference Tables (Optional):** Import `churn_segment_summary.csv` or `revenue_exposure_summary.csv` for dedicated executive summary tables.

---

## 2. Recommended DAX Measures

Create a dedicated `_Measures` table in Power BI (`Home -> Enter Data -> _Measures`) and add the following DAX measures on `CustomerChurn`:

```dax
Total Customers =
COUNTROWS(CustomerChurn)

Churned Customers =
SUM(CustomerChurn[ChurnFlag])

Retained Customers =
[Total Customers] - [Churned Customers]

Churn Rate =
DIVIDE([Churned Customers], [Total Customers], 0)

Total Monthly Revenue =
SUM(CustomerChurn[MonthlyCharges])

Revenue Associated With Churned Customers =
CALCULATE(
    SUM(CustomerChurn[MonthlyCharges]),
    CustomerChurn[ChurnFlag] = 1
)

Retained Monthly Revenue =
CALCULATE(
    SUM(CustomerChurn[MonthlyCharges]),
    CustomerChurn[ChurnFlag] = 0
)

Churned Revenue Share =
DIVIDE([Revenue Associated With Churned Customers], [Total Monthly Revenue], 0)

Average Monthly Charge (ARPU) =
AVERAGE(CustomerChurn[MonthlyCharges])

Churned ARPU =
CALCULATE(
    AVERAGE(CustomerChurn[MonthlyCharges]),
    CustomerChurn[ChurnFlag] = 1
)
```

---

## 3. Dashboard Layout & Visual Specifications

### Top Row — KPI Cards (5 Cards)
1. **Total Customers** (`7,043`)
2. **Churned Customers** (`1,869`)
3. **Churn Rate** (`26.54%`)
4. **Total Monthly Revenue** (`$456.12K`)
5. **Revenue Associated With Churned Customers** (`$139.13K` | `30.50%` of revenue)

> **Labeling Note:** Always label `$139.13K` as *"Monthly Revenue Associated with Churned Customers (Exposure)"* rather than *"Guaranteed Loss"* or *"Recoverable Savings"*.

### Left Slicer Panel (Global Filters)
Configure horizontal or vertical dropdown slicers synced across pages:
- **Gender** (`CustomerChurn[gender]`)
- **Contract Type** (`CustomerChurn[Contract]`)
- **Tenure Group** (`CustomerChurn[TenureGroup]`)
- **Internet Service** (`CustomerChurn[InternetService]`)
- **Payment Method** (`CustomerChurn[PaymentMethod]`)

### Main Visual Grid (2 Rows × 3 Columns)
1. **Churn by Contract Type** — Clustered Bar/Column Chart (`Axis: Contract`, `Values: Churn Rate`, `Tooltip: Total Customers, Churned Customers`).
2. **Churn by Tenure Group** — Column Chart (`Axis: TenureGroup`, sorted `New (0-12m) -> Medium-Term (13-36m) -> Long-Term (37-72m)`, `Values: Churn Rate`).
3. **Churn by Payment Method** — Horizontal Bar Chart (`Axis: PaymentMethod`, `Values: Churn Rate`, sorted descending).
4. **Churn by Internet Service** — Clustered Column Chart (`Axis: InternetService`, `Values: Churn Rate` & `Churned Customers`).
5. **Monthly Charges vs. Churn** — Boxplot (custom visual) or Clustered Bar Chart using `MonthlyChargeGroup` (`Low (<$35)`, `Medium ($35-$70)`, `High ($70-$95)`, `Premium (>$95)`) vs. `Churn Rate` and `Average Monthly Charge (ARPU)` by `Churn`.
6. **Revenue Exposure by Segment** — Matrix or Stacked Bar Chart (`Axis: Contract` or `TenureGroup`, `Values: Revenue Associated With Churned Customers`, `Churned Revenue Share`).

---

## 4. Formatting & UX Best Practices
- **Color Palette:** Use a restrained two-tone semantic palette: Slate Blue (`#2B6CB0`) for retained/baseline metrics and Coral Red (`#E53E3E`) for churned/high-risk highlights.
- **Dynamic Titles:** Use conditional formatting or clear subtitles showing the active filter context.
- **Tooltips:** Include `Total Customers` on every churn-rate visual so stakeholders never misinterpret a high percentage on a small segment.
