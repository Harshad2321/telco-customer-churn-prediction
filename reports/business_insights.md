# Telco Customer Churn — Business Insights & Retention Strategy

## 1. Executive Summary & Answers to Core Business Questions

| Business Question | Verified Analytical Answer |
|---|---|
| **1. Why are customers leaving?** | Churn is strongly associated with **contract flexibility** (Month-to-month: 42.71% churn, Cramér's V = 0.4101), **early-lifecycle friction** (0–12 months tenure: 47.44% churn), **fiber-optic service issues or pricing** (41.89% churn), **electronic check billing** (45.29% churn), and **lack of support/security add-ons** (41.64%–41.77% churn). |
| **2. Which segments have the highest churn?** | Among high-volume segments, **Month-to-month + New (0–12m)** has a **51.35%** churn rate (1,024 of 1,994 customers), **Electronic check** has **45.29%**, and **Fiber optic** has **41.89%**. |
| **3. What characteristics are associated with churn?** | Lower tenure (median 10 vs. 38 months; Mann-Whitney *p* < 0.001, Cohen's *d* = −0.852) and higher monthly charges (median \$79.65 vs. \$64.43; *p* < 0.001, *d* = 0.446). Gender (*p* = 0.487) and phone service (*p* = 0.339) show no statistically significant association. |
| **4. How much monthly revenue is associated with churn?** | **\$139,130.85/month** (30.50% of the **\$456,116.60/month** total recurring revenue base) is associated with the 1,869 churned customers. |
| **5. How can the business prioritize retention?** | Combine **revenue exposure** with **calibrated ML churn probabilities** (Tuned Random Forest: 0.841 ROC-AUC, 0.751 recall) to focus outreach on high-ARPU, early-tenure, month-to-month fiber customers rather than low-volume segments or blanket discounts. |

---

## 2. Revenue Exposure Analysis

| Metric | Value | Share / Comparison |
|---|---:|---|
| Total Customer Base | 7,043 | 100.00% |
| Retained Customers | 5,174 | 73.46% |
| Churned Customers | 1,869 | 26.54% |
| Total Monthly Recurring Revenue | \$456,116.60 | 100.00% |
| Monthly Revenue — Retained Customers | \$316,985.75 | 69.50% |
| Monthly Revenue — Churned Customers | \$139,130.85 | 30.50% |
| Overall Average Revenue Per User (ARPU) | \$64.76 | — |
| Churned Customer ARPU | \$74.44 | +\$13.17/mo vs. retained |
| Retained Customer ARPU | \$61.27 | — |

### Revenue Exposure vs. Recoverable Revenue (Critical Distinction)

- **Revenue at Risk (\$139,130.85/month):** This figure represents the total monthly billing associated with customers who churned in the historical dataset. It measures **financial exposure**, not guaranteed recoverable profit.
- **Realistically Recoverable Revenue:** Retention campaigns incur incentive costs (discounts, support hours, onboarding outreach), and not all churn is preventable (e.g., customer relocation or involuntary churn). Actual net revenue saved can only be established through **controlled A/B retention experiments** measuring incremental lift over a holdout group.

---

## 3. High-Impact Customer Segments (Volume + Churn + Revenue)

All recommendations prioritize segments with **substantial customer volume** (≥ 20% of base) rather than small niche groups with noisy percentages.

| Dimension | Segment | Customers | Churned | Churn Rate | Churned Monthly Rev | Share of Churned Rev |
|---|---|---:|---:|---:|---:|---:|
| Contract × Tenure | Month-to-month × New (0–12m) | 1,994 (28.3%) | 1,024 | 51.35% | \$68,301.45 | 49.09% |
| Contract Type | Month-to-month | 3,875 (55.0%) | 1,655 | 42.71% | \$120,847.10 | 86.86% |
| Internet Service | Fiber optic | 3,096 (44.0%) | 1,297 | 41.89% | \$114,300.05 | 82.15% |
| Payment Method | Electronic check | 2,365 (33.6%) | 1,071 | 45.29% | \$84,288.75 | 60.58% |
| Support Add-on | No Tech Support (w/ Internet) | 3,473 (49.3%) | 1,446 | 41.64% | \$110,709.80 | 79.57% |
| Security Add-on | No Online Security (w/ Internet) | 3,498 (49.7%) | 1,461 | 41.77% | \$112,762.75 | 81.05% |

*Note: Statistical associations (Chi-square, Mann-Whitney U, Cramér's V) demonstrate strong correlation, not direct causation. For example, electronic check users may overlap heavily with month-to-month and fiber-optic cohorts.*

---

## 4. Actionable Retention Strategy

### 1. First-90-Day Onboarding & Milestone Check-Ins
- **Target Segment:** New Month-to-month customers (`0–12 months` tenure; 1,994 customers, 51.35% churn, \$68,301.45/mo exposure).
- **Analytical Finding:** Nearly half (49.09%) of all churned monthly revenue comes from new month-to-month subscribers; median tenure of churned customers is 10 months vs. 38 months for retained customers.
- **Recommended Action:** Launch structured 30/60/90-day onboarding check-ins, proactive billing clarity outreach, and early service-health verification.
- **Expected Business Outcome:** Reduced early-stage friction and improved survival past the critical 12-month threshold.
- **Metric to Monitor:** 90-day and 12-month cohort retention rates (measured via A/B holdout vs. control).

### 2. Contract Migration Incentives
- **Target Segment:** Month-to-month customers with tenure > 6 months and moderate-to-high monthly charges (`Month-to-month` overall: 3,875 customers, \$120,847.10/mo exposure).
- **Analytical Finding:** Churn drops from 42.71% (Month-to-month) to 11.27% (One year) and 2.83% (Two year).
- **Recommended Action:** Offer targeted annual-contract upgrade incentives (e.g., waived setup/upgrade fees or modest loyalty credits) to stable month-to-month customers.
- **Expected Business Outcome:** Lower voluntary churn volatility and more predictable recurring revenue.
- **Metric to Monitor:** Month-to-month → 1-year/2-year conversion rate and net revenue retention after discount cost.

### 3. Fiber-Optic Service & Value Audit
- **Target Segment:** Fiber optic subscribers (3,096 customers, 41.89% churn, \$114,300.05/mo exposure, \$91.50 average monthly charge).
- **Analytical Finding:** Fiber-optic customers account for 82.15% of all churned monthly revenue and pay significantly higher monthly bills than DSL (\$58.10) or no-internet (\$21.08) customers.
- **Recommended Action:** Conduct root-cause service quality audits (speed, outage tickets, installation experience) and benchmark fiber pricing against local competitors.
- **Expected Business Outcome:** Identification of whether fiber churn is driven by technical reliability or price sensitivity.
- **Metric to Monitor:** Fiber-optic churn rate, NPS/CSAT, and support ticket volume per 1,000 subscribers.

### 4. Tech Support & Online Security Bundling
- **Target Segment:** Internet subscribers without `TechSupport` (41.64% churn) or `OnlineSecurity` (41.77% churn).
- **Analytical Finding:** Customers with Tech Support (15.17% churn) or Online Security (14.61% churn) churn at roughly one-third the rate of those without them.
- **Recommended Action:** Bundle complimentary 3-month trials of Online Security or priority Tech Support for high-risk fiber and new-tenure customers.
- **Expected Business Outcome:** Increased product stickiness and higher switching costs without eroding base ARPU.
- **Metric to Monitor:** Add-on attach rate, trial-to-paid conversion, and churn delta between bundled vs. unbundled cohorts.

### 5. Auto-Pay Migration & Risk-Scored Outreach
- **Target Segment:** Electronic check payers (45.29% churn, \$84,288.75/mo exposure) and top-decile risk customers scored by the ML pipeline.
- **Analytical Finding:** Automatic payment methods (Credit card: 15.24%, Bank transfer: 16.71%) show roughly one-third the churn rate of Electronic check. The Tuned Random Forest produces well-calibrated probabilities suitable for ranking customers.
- **Recommended Action:** Incentivize auto-pay enrollment (e.g., small one-time bill credit) and route the top 20% highest-risk, high-ARPU customers to retention specialists.
- **Expected Business Outcome:** Reduced involuntary/payment-friction churn and higher ROI per retention dollar spent.
- **Metric to Monitor:** Auto-pay enrollment rate, precision@K of outreach lists, and incremental retention lift in controlled campaigns.
