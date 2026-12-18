import React, { useEffect, useState } from 'react';
import { ArrowDownRight, ArrowUpRight, BrainCircuit, History, Minus } from 'lucide-react';
import { api } from '../services/api';
import type { CustomerInput, PredictionResponse } from '../types/churn';
import { Card, PageHeader, RiskBadge, VerdictPanel } from '../components/ui';
import { useToast } from '../components/Toast';

const INITIAL_FORM: CustomerInput = {
  customerID: '',
  gender: 'Female',
  SeniorCitizen: 0,
  Partner: 'No',
  Dependents: 'No',
  tenure: 4,
  PhoneService: 'Yes',
  MultipleLines: 'No',
  InternetService: 'Fiber optic',
  OnlineSecurity: 'No',
  OnlineBackup: 'No',
  DeviceProtection: 'No',
  TechSupport: 'No',
  StreamingTV: 'Yes',
  StreamingMovies: 'No',
  Contract: 'Month-to-month',
  PaperlessBilling: 'Yes',
  PaymentMethod: 'Electronic check',
  MonthlyCharges: 84.5,
  TotalCharges: 338.0,
};

export function PredictPage() {
  const [form, setForm] = useState<CustomerInput>(INITIAL_FORM);
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const { showToast } = useToast();

  const loadHistory = () => {
    api.predictionHistory().then(setHistory).catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload: CustomerInput = {
        ...form,
        customerID: form.customerID?.trim() || undefined,
        TotalCharges: form.TotalCharges ?? form.tenure * form.MonthlyCharges,
      };
      const res = await api.predictSingle(payload);
      setResult(res);
      showToast(`Predicted ${res.risk_category} Risk (${res.risk_score_pct}%)`);
      loadHistory();
    } catch (err: any) {
      showToast(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const setField = <K extends keyof CustomerInput>(key: K, val: CustomerInput[K]) => {
    setForm((prev) => ({ ...prev, [key]: val }));
  };

  const selectCls =
    'w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-800 outline-none transition focus:border-blue-500 focus:bg-white';
  const labelCls = 'mb-1 block text-xs font-semibold text-gray-600';

  const verdictType =
    result?.risk_category === 'High'
      ? 'danger'
      : result?.risk_category === 'Medium'
      ? 'warning'
      : 'positive';

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Churn Prediction"
        subtitle="Score an individual customer using the trained Random Forest pipeline and inspect key risk drivers."
      />

      {result && (
        <VerdictPanel
          verdict={verdictType}
          pillLabel={`${result.risk_category.toUpperCase()} RISK`}
          headline={`${result.risk_score_pct}% Churn Probability (${
            result.predicted_churn ? 'Predicted Churn' : 'Predicted Retain'
          })`}
          summary={result.confidence_note}
          leftTitle="TOP RISK & PROTECTIVE FACTORS"
          leftItems={result.top_factors.slice(0, 4).map((f) => (
            <span>
              <strong>
                {f.feature} ({f.value}):
              </strong>{' '}
              {f.explanation}
            </span>
          ))}
          rightTitle="RETENTION RECOMMENDATIONS"
          rightItems={result.recommendations.map((rec) => (
            <span>{rec}</span>
          ))}
          nextAction={
            result.recommendations[0] ||
            'Continue standard engagement; monitor monthly usage and billing.'
          }
        />
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        {/* Form */}
        <Card className="p-6 xl:col-span-2">
          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <label className={labelCls}>Customer ID (Optional)</label>
                <input
                  type="text"
                  value={form.customerID || ''}
                  onChange={(e) => setField('customerID', e.target.value)}
                  placeholder="e.g. CUST-9042"
                  className={selectCls}
                />
              </div>
              <div>
                <label className={labelCls}>Gender</label>
                <select
                  value={form.gender}
                  onChange={(e) => setField('gender', e.target.value as any)}
                  className={selectCls}
                >
                  <option value="Female">Female</option>
                  <option value="Male">Male</option>
                </select>
              </div>
              <div>
                <label className={labelCls}>Senior Citizen</label>
                <select
                  value={form.SeniorCitizen}
                  onChange={(e) => setField('SeniorCitizen', Number(e.target.value) as 0 | 1)}
                  className={selectCls}
                >
                  <option value={0}>No (0)</option>
                  <option value={1}>Yes (1)</option>
                </select>
              </div>
              <div>
                <label className={labelCls}>Partner</label>
                <select value={form.Partner} onChange={(e) => setField('Partner', e.target.value as any)} className={selectCls}>
                  <option value="Yes">Yes</option>
                  <option value="No">No</option>
                </select>
              </div>
              <div>
                <label className={labelCls}>Dependents</label>
                <select value={form.Dependents} onChange={(e) => setField('Dependents', e.target.value as any)} className={selectCls}>
                  <option value="Yes">Yes</option>
                  <option value="No">No</option>
                </select>
              </div>
              <div>
                <label className={labelCls}>Tenure (Months)</label>
                <input
                  type="number"
                  min={0}
                  max={120}
                  value={form.tenure}
                  onChange={(e) => setField('tenure', Number(e.target.value))}
                  className={selectCls}
                />
              </div>
            </div>

            <div className="border-t border-gray-200 pt-4">
              <div className="mb-3 text-xs font-bold uppercase tracking-wider text-gray-500">
                Services
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div>
                  <label className={labelCls}>Phone Service</label>
                  <select value={form.PhoneService} onChange={(e) => setField('PhoneService', e.target.value as any)} className={selectCls}>
                    <option value="Yes">Yes</option>
                    <option value="No">No</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Multiple Lines</label>
                  <select value={form.MultipleLines} onChange={(e) => setField('MultipleLines', e.target.value as any)} className={selectCls}>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                    <option value="No phone service">No phone service</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Internet Service</label>
                  <select value={form.InternetService} onChange={(e) => setField('InternetService', e.target.value as any)} className={selectCls}>
                    <option value="Fiber optic">Fiber optic</option>
                    <option value="DSL">DSL</option>
                    <option value="No">No</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Online Security</label>
                  <select value={form.OnlineSecurity} onChange={(e) => setField('OnlineSecurity', e.target.value as any)} className={selectCls}>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                    <option value="No internet service">No internet service</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Online Backup</label>
                  <select value={form.OnlineBackup} onChange={(e) => setField('OnlineBackup', e.target.value as any)} className={selectCls}>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                    <option value="No internet service">No internet service</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Device Protection</label>
                  <select value={form.DeviceProtection} onChange={(e) => setField('DeviceProtection', e.target.value as any)} className={selectCls}>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                    <option value="No internet service">No internet service</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Tech Support</label>
                  <select value={form.TechSupport} onChange={(e) => setField('TechSupport', e.target.value as any)} className={selectCls}>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                    <option value="No internet service">No internet service</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Streaming TV</label>
                  <select value={form.StreamingTV} onChange={(e) => setField('StreamingTV', e.target.value as any)} className={selectCls}>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                    <option value="No internet service">No internet service</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Streaming Movies</label>
                  <select value={form.StreamingMovies} onChange={(e) => setField('StreamingMovies', e.target.value as any)} className={selectCls}>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                    <option value="No internet service">No internet service</option>
                  </select>
                </div>
              </div>
            </div>

            <div className="border-t border-gray-200 pt-4">
              <div className="mb-3 text-xs font-bold uppercase tracking-wider text-gray-500">
                Contract &amp; Billing
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div>
                  <label className={labelCls}>Contract</label>
                  <select value={form.Contract} onChange={(e) => setField('Contract', e.target.value as any)} className={selectCls}>
                    <option value="Month-to-month">Month-to-month</option>
                    <option value="One year">One year</option>
                    <option value="Two year">Two year</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Paperless Billing</label>
                  <select value={form.PaperlessBilling} onChange={(e) => setField('PaperlessBilling', e.target.value as any)} className={selectCls}>
                    <option value="Yes">Yes</option>
                    <option value="No">No</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Payment Method</label>
                  <select value={form.PaymentMethod} onChange={(e) => setField('PaymentMethod', e.target.value as any)} className={selectCls}>
                    <option value="Electronic check">Electronic check</option>
                    <option value="Mailed check">Mailed check</option>
                    <option value="Bank transfer (automatic)">Bank transfer (automatic)</option>
                    <option value="Credit card (automatic)">Credit card (automatic)</option>
                  </select>
                </div>
                <div>
                  <label className={labelCls}>Monthly Charges ($)</label>
                  <input
                    type="number"
                    step="0.01"
                    min={0}
                    max={500}
                    value={form.MonthlyCharges}
                    onChange={(e) => setField('MonthlyCharges', Number(e.target.value))}
                    className={selectCls}
                  />
                </div>
                <div>
                  <label className={labelCls}>Total Charges ($)</label>
                  <input
                    type="number"
                    step="0.01"
                    min={0}
                    max={50000}
                    value={form.TotalCharges ?? ''}
                    onChange={(e) =>
                      setField('TotalCharges', e.target.value === '' ? null : Number(e.target.value))
                    }
                    className={selectCls}
                  />
                </div>
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex items-center gap-2 rounded-xl bg-[#0A0E1A] px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#162038] disabled:opacity-50"
              >
                <BrainCircuit className="h-4 w-4 text-blue-400" />
                {submitting ? 'Scoring...' : 'Predict Churn Risk'}
              </button>
            </div>
          </form>
        </Card>

        {/* Score Breakdown & History */}
        <div className="space-y-6">
          <Card className="p-6">
            {!result ? (
              <div className="flex h-64 flex-col items-center justify-center text-center">
                <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-gray-100">
                  <BrainCircuit className="h-6 w-6 text-gray-500" />
                </div>
                <p className="text-sm font-semibold text-gray-800">Ready to Score</p>
                <p className="mt-1 text-xs text-gray-500">
                  Adjust customer attributes and click Predict Churn Risk to view probability and drivers.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-gray-500">
                    Risk Gauge
                  </span>
                  <RiskBadge category={result.risk_category} />
                </div>

                <div>
                  <div className="flex items-baseline gap-2">
                    <span className="text-4xl font-bold text-gray-900">{result.risk_score_pct}%</span>
                    <span className="text-xs font-medium text-gray-500">
                      ({result.predicted_churn ? 'Predicted Churn' : 'Predicted Retain'})
                    </span>
                  </div>
                  <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-gray-100">
                    <div
                      className={`h-full transition-all duration-500 ${
                        result.risk_category === 'High'
                          ? 'bg-rose-600'
                          : result.risk_category === 'Medium'
                          ? 'bg-amber-500'
                          : 'bg-emerald-600'
                      }`}
                      style={{ width: `${result.risk_score_pct}%` }}
                    />
                  </div>
                </div>

                <div className="border-t border-gray-200 pt-4">
                  <div className="mb-2.5 text-xs font-bold uppercase tracking-wider text-gray-500">
                    Factor Breakdown
                  </div>
                  <div className="space-y-2">
                    {result.top_factors.map((f, i) => (
                      <div key={i} className="rounded-xl border border-gray-200 bg-gray-50/70 p-2.5 text-xs">
                        <div className="flex items-center justify-between font-semibold">
                          <span className="text-gray-800">
                            {f.feature}: <span className="text-blue-600">{f.value}</span>
                          </span>
                          {f.direction === 'increases_risk' ? (
                            <span className="inline-flex items-center gap-0.5 text-rose-600">
                              <ArrowUpRight className="h-3.5 w-3.5" /> Risk
                            </span>
                          ) : f.direction === 'reduces_risk' ? (
                            <span className="inline-flex items-center gap-0.5 text-emerald-600">
                              <ArrowDownRight className="h-3.5 w-3.5" /> Protective
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-0.5 text-gray-500">
                              <Minus className="h-3.5 w-3.5" /> Neutral
                            </span>
                          )}
                        </div>
                        <p className="mt-1 text-[11px] text-gray-500">{f.explanation}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </Card>

          {history.length > 0 && (
            <Card className="p-5">
              <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-gray-500">
                <History className="h-3.5 w-3.5" />
                Recent Predictions (Saved)
              </div>
              <div className="space-y-2 text-xs">
                {history.slice(0, 5).map((h) => (
                  <div
                    key={h.id}
                    className="flex items-center justify-between rounded-xl border border-gray-200 bg-gray-50/70 px-3 py-2"
                  >
                    <div>
                      <span className="font-semibold text-gray-900">{h.customer_id || `#${h.id}`}</span>
                      <span className="ml-2 text-gray-500">{h.contract}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-gray-700">
                        {(h.churn_probability * 100).toFixed(1)}%
                      </span>
                      <RiskBadge category={h.risk_category} />
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
