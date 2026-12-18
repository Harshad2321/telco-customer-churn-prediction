export interface DashboardKPIs {
  total_customers: number;
  churned_customers: number;
  retained_customers: number;
  churn_rate_pct: number;
  total_monthly_revenue: number;
  churned_monthly_revenue: number;
  retained_monthly_revenue: number;
  revenue_at_risk: number;
  churned_revenue_share_pct?: number;
  avg_tenure_months: number;
  overall_arpu: number;
  churned_arpu?: number;
  retained_arpu?: number;
}

export interface BreakdownItem {
  name: string;
  customers: number;
  churned: number;
  retained: number;
  churn_rate_pct: number;
  avg_monthly_charges: number;
  churned_monthly_revenue: number;
}

export interface PriorityMatrixRow {
  Contract: string;
  TenureGroup: string;
  CustomerCount: number;
  ChurnedCustomers: number;
  ChurnRatePct: number;
  AvgMonthlyCharges: number;
  ChurnedMonthlyRevenue: number;
  CustomerSharePct: number;
  ChurnedRevSharePct: number;
}

export interface DashboardOverviewResponse {
  kpis: DashboardKPIs;
  churn_split: { name: string; value: number; pct: number }[];
  by_contract: BreakdownItem[];
  by_tenure: BreakdownItem[];
  by_internet: BreakdownItem[];
  by_payment: BreakdownItem[];
  monthly_charge_distribution: BreakdownItem[];
  high_risk_segments: PriorityMatrixRow[];
}

export interface SegmentRow {
  Dimension: string;
  SegmentValue: string;
  CustomerCount: number;
  ChurnedCustomers: number;
  RetainedCustomers: number;
  ChurnRatePct: number;
  AvgMonthlyCharges: number;
  TotalMonthlyRevenue: number;
  ChurnedMonthlyRevenue: number;
  CustomerSharePct: number;
  ChurnedRevSharePct: number;
  VolumeTier: string;
}

export interface ChiSquareRow {
  Feature: string;
  Chi2: number;
  DoF: number;
  p_value: number;
  'Significant_0.05': boolean;
  Cramers_V: number;
}

export interface NumericalComparisonRow {
  Feature: string;
  Churned_Mean: number;
  Retained_Mean: number;
  Churned_Median: number;
  Retained_Median: number;
  MannWhitney_p: number;
  Cohens_d: number;
  Rank_Biserial_r: number;
}

export interface CustomerInput {
  customerID?: string;
  gender: 'Female' | 'Male';
  SeniorCitizen: 0 | 1;
  Partner: 'Yes' | 'No';
  Dependents: 'Yes' | 'No';
  tenure: number;
  PhoneService: 'Yes' | 'No';
  MultipleLines: 'Yes' | 'No' | 'No phone service';
  InternetService: 'DSL' | 'Fiber optic' | 'No';
  OnlineSecurity: 'Yes' | 'No' | 'No internet service';
  OnlineBackup: 'Yes' | 'No' | 'No internet service';
  DeviceProtection: 'Yes' | 'No' | 'No internet service';
  TechSupport: 'Yes' | 'No' | 'No internet service';
  StreamingTV: 'Yes' | 'No' | 'No internet service';
  StreamingMovies: 'Yes' | 'No' | 'No internet service';
  Contract: 'Month-to-month' | 'One year' | 'Two year';
  PaperlessBilling: 'Yes' | 'No';
  PaymentMethod:
    | 'Electronic check'
    | 'Mailed check'
    | 'Bank transfer (automatic)'
    | 'Credit card (automatic)';
  MonthlyCharges: number;
  TotalCharges?: number | null;
}

export interface FactorAttribution {
  feature: string;
  value: string;
  importance: number;
  direction: 'increases_risk' | 'reduces_risk' | 'neutral';
  explanation: string;
}

export interface PredictionResponse {
  customer_id?: string | null;
  churn_probability: number;
  risk_score_pct: number;
  predicted_churn: boolean;
  risk_category: 'Low' | 'Medium' | 'High';
  confidence_note: string;
  top_factors: FactorAttribution[];
  recommendations: string[];
}

export interface BatchCustomerResult {
  row_index: number;
  customer_id?: string | null;
  contract: string;
  tenure: number;
  monthly_charges: number;
  churn_probability: number;
  risk_score_pct: number;
  predicted_churn: boolean;
  risk_category: 'Low' | 'Medium' | 'High';
}

export interface BatchPredictionResponse {
  summary: {
    total_records: number;
    predicted_churn_count: number;
    high_risk_count: number;
    medium_risk_count: number;
    low_risk_count: number;
    average_churn_probability: number;
    high_risk_monthly_revenue: number;
  };
  results: BatchCustomerResult[];
}

export interface CustomerListItem {
  customerID: string;
  Contract: string;
  tenure: number;
  MonthlyCharges: number;
  TotalCharges: number;
  Churn: 'Yes' | 'No';
  PredictedProbability: number;
  PredictedRiskPct: number;
  PredictedRiskCategory: 'Low' | 'Medium' | 'High';
  InternetService: string;
  PaymentMethod: string;
}

export interface RetentionSimulationRequest {
  segment_name: string;
  targeted_customers: number;
  offer_cost_per_customer: number;
  expected_uplift: number;
  monthly_revenue: number;
  retention_duration: number;
  contribution_margin: number;
}

export interface RetentionSimulationResponse extends RetentionSimulationRequest {
  customers_saved: number;
  gross_revenue_retained: number;
  total_offer_cost: number;
  net_benefit: number;
  roi_pct: number;
  break_even_uplift: number;
  scenario_disclaimer: string;
}

export interface ModelMetricRow {
  model: string;
  cv_f1: number | null;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  roc_auc: number;
  log_loss: number;
  selected: boolean;
}

export interface ModelPerformanceResponse {
  models: ModelMetricRow[];
  confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
  roc_curve: { fpr: number; tpr: number }[];
  pr_curve: { recall: number; precision: number }[];
  feature_importance: { feature: string; importance: number }[];
  selection_rationale: string;
}
