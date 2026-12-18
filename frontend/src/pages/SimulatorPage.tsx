import React, { useEffect, useState } from 'react';
import { Calculator, DollarSign, ShieldAlert, TrendingUp, Users } from 'lucide-react';
import { api } from '../services/api';
import type { RetentionSimulationRequest, RetentionSimulationResponse } from '../types/churn';
import {
  Card,
  KpiCard,
  PageHeader,
  VerdictPanel,
  formatCurrencyExact,
} from '../components/ui';
import { useToast } from '../components/Toast';

const INITIAL_SIM: RetentionSimulationRequest = {
  segment_name: 'Month-to-month × New (0-12m)',
  targeted_customers: 1000,
  offer_cost_per_customer: 25,
  expected_uplift: 0.18,
  monthly_revenue: 68.5,
  retention_duration: 6,
  contribution_margin: 0.7,
};

export function SimulatorPage() {
  const [form, setForm] = useState<RetentionSimulationRequest>(INITIAL_SIM);
  const [result, setResult] = useState<RetentionSimulationResponse | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const { showToast } = useToast();

  const loadHistory = () => {
    api.simulationHistory().then(setHistory).catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const runSim = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.simulateRetention(form);
      setResult(res);
      showToast('Retention scenario calculated & saved');
      loadHistory();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const inputCls =
    'w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-800 outline-none transition focus:border-blue-500 focus:bg-white';
  const labelCls = 'mb-1 block text-xs font-semibold text-gray-600';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Retention Strategy Simulator"
        subtitle="Model campaign ROI, net benefit, and break-even uplift before launching retention offers."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="p-6">
          <form onSubmit={runSim} className="space-y-4">
            <div>
              <label className={labelCls}>Target Segment</label>
              <select
                value={form.segment_name}
                onChange={(e) => setForm({ ...form, segment_name: e.target.value })}
                className={inputCls}
              >
                <option value="Month-to-month × New (0-12m)">Month-to-month × New (0-12m)</option>
                <option value="Fiber optic Subscribers">Fiber optic Subscribers</option>
                <option value="Electronic Check Payers">Electronic Check Payers</option>
                <option value="No Tech Support Cohort">No Tech Support Cohort</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Targeted Customers</label>
              <input
                type="number"
                min={1}
                value={form.targeted_customers}
                onChange={(e) => setForm({ ...form, targeted_customers: Number(e.target.value) })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Offer Cost per Customer ($)</label>
              <input
                type="number"
                step="0.5"
                min={0}
                value={form.offer_cost_per_customer}
                onChange={(e) => setForm({ ...form, offer_cost_per_customer: Number(e.target.value) })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Expected Retention Uplift (%)</label>
              <input
                type="number"
                step="1"
                min={1}
                max={100}
                value={Math.round(form.expected_uplift * 100)}
                onChange={(e) => setForm({ ...form, expected_uplift: Number(e.target.value) / 100 })}
                className={inputCls}
              />
            </div>
            <div>
              <label className={labelCls}>Monthly Revenue per Customer ($)</label>
              <input
                type="number"
                step="0.5"
                min={1}
                value={form.monthly_revenue}
                onChange={(e) => setForm({ ...form, monthly_revenue: Number(e.target.value) })}
                className={inputCls}
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className={labelCls}>Duration (Months)</label>
                <input
                  type="number"
                  min={1}
                  max={60}
                  value={form.retention_duration}
                  onChange={(e) => setForm({ ...form, retention_duration: Number(e.target.value) })}
                  className={inputCls}
                />
              </div>
              <div>
                <label className={labelCls}>Margin (%)</label>
                <input
                  type="number"
                  min={1}
                  max={100}
                  value={Math.round(form.contribution_margin * 100)}
                  onChange={(e) => setForm({ ...form, contribution_margin: Number(e.target.value) / 100 })}
                  className={inputCls}
                />
              </div>
            </div>
            <button
              type="submit"
              className="mt-2 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0A0E1A] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#162038]"
            >
              <Calculator className="h-4 w-4 text-blue-400" />
              Run Scenario Simulation
            </button>
          </form>
        </Card>

        <div className="space-y-6 lg:col-span-2">
          {result ? (
            <>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
                <KpiCard
                  label="Est. Customers Saved"
                  value={result.customers_saved.toLocaleString()}
                  icon={<Users className="h-4 w-4 text-blue-600" />}
                  tone="blue"
                />
                <KpiCard
                  label="Gross Revenue Retained"
                  value={formatCurrencyExact(result.gross_revenue_retained)}
                  icon={<DollarSign className="h-4 w-4 text-emerald-600" />}
                  tone="success"
                />
                <KpiCard
                  label="Campaign Cost"
                  value={formatCurrencyExact(result.total_offer_cost)}
                  icon={<ShieldAlert className="h-4 w-4 text-amber-600" />}
                  tone="warning"
                />
                <KpiCard
                  label="Net Benefit"
                  value={formatCurrencyExact(result.net_benefit)}
                  tone={result.net_benefit >= 0 ? 'success' : 'danger'}
                />
                <KpiCard
                  label="Scenario ROI"
                  value={`${result.roi_pct}%`}
                  icon={<TrendingUp className="h-4 w-4 text-emerald-600" />}
                  tone={result.roi_pct >= 0 ? 'success' : 'danger'}
                />
                <KpiCard
                  label="Break-Even Uplift"
                  value={`${(result.break_even_uplift * 100).toFixed(2)}%`}
                  subtext="Minimum uplift to cover cost"
                  tone="purple"
                />
              </div>

              <VerdictPanel
                verdict={result.net_benefit >= 0 ? 'positive' : 'danger'}
                pillLabel={result.net_benefit >= 0 ? 'POSITIVE SCENARIO ROI' : 'NEGATIVE SCENARIO ROI'}
                headline={`${formatCurrencyExact(result.net_benefit)} projected net benefit (${result.roi_pct}% ROI)`}
                summary={result.scenario_disclaimer}
                leftTitle="CAMPAIGN ASSUMPTIONS"
                leftItems={[
                  <>
                    Targeting <strong>{result.targeted_customers.toLocaleString()}</strong> customers in{' '}
                    <strong>{result.segment_name}</strong>.
                  </>,
                  <>
                    Offer cost <strong>${result.offer_cost_per_customer.toFixed(2)}</strong>/customer with{' '}
                    <strong>{(result.expected_uplift * 100).toFixed(1)}%</strong> assumed uplift.
                  </>,
                ]}
                rightTitle="BREAK-EVEN & MARGIN"
                rightItems={[
                  <>
                    Break-even uplift required: <strong>{(result.break_even_uplift * 100).toFixed(2)}%</strong>.
                  </>,
                  <>
                    Evaluated over <strong>{result.retention_duration} months</strong> at{' '}
                    <strong>{(result.contribution_margin * 100).toFixed(0)}%</strong> contribution margin.
                  </>,
                ]}
                nextAction="Run a 10% randomized holdout pilot to measure actual incremental retention lift before scaling."
              />
            </>
          ) : (
            <Card className="flex h-64 flex-col items-center justify-center p-6 text-center">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-gray-100">
                <Calculator className="h-6 w-6 text-gray-500" />
              </div>
              <p className="text-sm font-semibold text-gray-800">Configure Campaign Parameters</p>
              <p className="mt-1 text-xs text-gray-500">
                Adjust offer cost, expected uplift, and retention duration to calculate scenario ROI.
              </p>
            </Card>
          )}

          {history.length > 0 && (
            <Card className="p-5">
              <h3 className="mb-3 text-sm font-bold text-gray-900">Saved Simulation Scenarios</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-gray-200 bg-gray-50 font-semibold uppercase text-gray-500">
                    <tr>
                      <th className="px-3 py-2">Segment</th>
                      <th className="px-3 py-2 text-right">Targeted</th>
                      <th className="px-3 py-2 text-right">Saved</th>
                      <th className="px-3 py-2 text-right">Net Benefit</th>
                      <th className="px-3 py-2 text-right">ROI</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {history.slice(0, 6).map((h) => (
                      <tr key={h.id} className="hover:bg-gray-50/80">
                        <td className="px-3 py-2 font-medium text-gray-800">{h.segment_name}</td>
                        <td className="px-3 py-2 text-right text-gray-600">{h.targeted_customers}</td>
                        <td className="px-3 py-2 text-right text-gray-600">{h.customers_saved}</td>
                        <td className="px-3 py-2 text-right font-semibold text-emerald-700">
                          {formatCurrencyExact(h.net_benefit)}
                        </td>
                        <td className="px-3 py-2 text-right font-bold text-gray-900">{h.roi_pct}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
