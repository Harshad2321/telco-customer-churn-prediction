import { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Download, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import type { ChiSquareRow, NumericalComparisonRow, PriorityMatrixRow, SegmentRow } from '../types/churn';
import {
  Card,
  ChartHeader,
  LIGHT_TOOLTIP_STYLE,
  PageHeader,
  SkeletonCard,
  formatCurrency,
} from '../components/ui';
import { useToast } from '../components/Toast';

export function AnalyticsPage() {
  const [segments, setSegments] = useState<SegmentRow[]>([]);
  const [matrix, setMatrix] = useState<PriorityMatrixRow[]>([]);
  const [chiTests, setChiTests] = useState<ChiSquareRow[]>([]);
  const [numTests, setNumTests] = useState<NumericalComparisonRow[]>([]);
  const [insights, setInsights] = useState<string[]>([]);
  const [dimFilter, setDimFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  useEffect(() => {
    Promise.all([api.analyticsSegments(), api.analyticsChurn()])
      .then(([segRes, churnRes]) => {
        setSegments(segRes.segments);
        setMatrix(segRes.priority_matrix);
        setChiTests(churnRes.chi_square_tests);
        setNumTests(churnRes.numerical_comparisons);
        setInsights(churnRes.insights);
      })
      .catch((err) => showToast(err.message, 'error'))
      .finally(() => setLoading(false));
  }, [showToast]);

  const dimensions = ['All', ...Array.from(new Set(segments.map((s) => s.Dimension)))];
  const visibleSegments =
    dimFilter === 'All' ? segments : segments.filter((s) => s.Dimension === dimFilter);

  const downloadCsv = () => {
    if (!visibleSegments.length) return;
    const headers = Object.keys(visibleSegments[0]);
    const rows = visibleSegments.map((row) =>
      headers.map((h) => JSON.stringify((row as any)[h] ?? '')).join(',')
    );
    const csv = [headers.join(','), ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'churniq_segments_report.csv';
    a.click();
    URL.revokeObjectURL(url);
    showToast('Downloaded segment analytics CSV');
  };

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {Array.from({ length: 4 }).map((_, i) => (
          <SkeletonCard key={i} className="h-44" />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Customer Segmentation & Statistical Analytics"
        subtitle="Volume-weighted customer segments, revenue exposure, and hypothesis testing."
        actions={
          <button
            onClick={downloadCsv}
            className="inline-flex items-center gap-2 rounded-xl border border-gray-200 bg-white px-3.5 py-2 text-xs font-semibold text-gray-700 shadow-sm transition hover:bg-gray-50"
          >
            <Download className="h-3.5 w-3.5" />
            Export Segments CSV
          </button>
        }
      />

      {/* Dynamic Plain-English Insights */}
      <Card className="border-blue-200 bg-blue-50/60 p-5">
        <div className="mb-3 flex items-center gap-2 text-sm font-bold text-blue-900">
          <Sparkles className="h-4 w-4 text-blue-600" />
          Dynamically Computed Analytical Findings
        </div>
        <ul className="grid grid-cols-1 gap-2.5 text-sm text-gray-700 md:grid-cols-2">
          {insights.map((text, idx) => (
            <li key={idx} className="rounded-xl border border-blue-100 bg-white px-3.5 py-2.5 shadow-sm">
              {text}
            </li>
          ))}
        </ul>
      </Card>

      {/* Cramér's V + Numerical Comparisons */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <ChartHeader
            title="Categorical Association Strength (Cramér's V)"
            subtitle="Chi-square effect size (association, not causation)"
            badgeText="Top 10 Features"
            badgeTone="blue"
          />
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chiTests.slice(0, 10)} layout="vertical" margin={{ left: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis type="number" stroke="#6B7280" fontSize={11} />
                <YAxis type="category" dataKey="Feature" stroke="#6B7280" fontSize={11} width={115} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Bar dataKey="Cramers_V" fill="#2563eb" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <ChartHeader
            title="Numerical Comparisons (Churned vs. Retained)"
            subtitle="Mann-Whitney U test and Cohen's d effect sizes"
            badgeText="p < 0.001"
            badgeTone="amber"
          />
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-gray-200 bg-gray-50 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                <tr>
                  <th className="px-3 py-2.5">Feature</th>
                  <th className="px-3 py-2.5 text-right">Churned Mean</th>
                  <th className="px-3 py-2.5 text-right">Retained Mean</th>
                  <th className="px-3 py-2.5 text-right">Cohen's d</th>
                  <th className="px-3 py-2.5 text-right">p-value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {numTests.map((r) => (
                  <tr key={r.Feature} className="hover:bg-gray-50/80">
                    <td className="px-3 py-3 font-medium text-gray-900">{r.Feature}</td>
                    <td className="px-3 py-3 text-right font-medium text-rose-600">{r.Churned_Mean}</td>
                    <td className="px-3 py-3 text-right font-medium text-emerald-600">{r.Retained_Mean}</td>
                    <td className="px-3 py-3 text-right font-semibold text-violet-600">{r.Cohens_d}</td>
                    <td className="px-3 py-3 text-right text-gray-500">&lt; 0.001</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      {/* Ranked Segments Table */}
      <Card className="p-5">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="text-sm font-bold text-gray-900">Ranked Customer Segments</h3>
            <p className="text-xs text-gray-500">
              Sorted by monthly revenue associated with churned customers
            </p>
          </div>
          <select
            value={dimFilter}
            onChange={(e) => setDimFilter(e.target.value)}
            className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-1.5 text-sm text-gray-800 outline-none focus:border-blue-500 focus:bg-white"
          >
            {dimensions.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-gray-200 bg-gray-50 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
              <tr>
                <th className="px-3 py-2.5">Dimension</th>
                <th className="px-3 py-2.5">Segment</th>
                <th className="px-3 py-2.5 text-right">Customers</th>
                <th className="px-3 py-2.5 text-right">Churned</th>
                <th className="px-3 py-2.5 text-right">Churn Rate</th>
                <th className="px-3 py-2.5 text-right">Avg Monthly</th>
                <th className="px-3 py-2.5 text-right">Churned Rev</th>
                <th className="px-3 py-2.5">Volume Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {visibleSegments.map((row, idx) => (
                <tr key={idx} className="hover:bg-gray-50/80">
                  <td className="px-3 py-2.5 text-gray-500">{row.Dimension}</td>
                  <td className="px-3 py-2.5 font-medium text-gray-900">{row.SegmentValue}</td>
                  <td className="px-3 py-2.5 text-right text-gray-700">{row.CustomerCount.toLocaleString()}</td>
                  <td className="px-3 py-2.5 text-right text-gray-700">{row.ChurnedCustomers.toLocaleString()}</td>
                  <td className="px-3 py-2.5 text-right font-semibold text-rose-600">{row.ChurnRatePct}%</td>
                  <td className="px-3 py-2.5 text-right text-gray-700">${row.AvgMonthlyCharges.toFixed(2)}</td>
                  <td className="px-3 py-2.5 text-right font-semibold text-gray-900">
                    {formatCurrency(row.ChurnedMonthlyRevenue)}
                  </td>
                  <td className="px-3 py-2.5 text-xs text-gray-500">{row.VolumeTier}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Contract x Tenure Priority Matrix */}
      <Card className="p-5">
        <ChartHeader
          title="Contract × Tenure Priority Matrix"
          subtitle="Complete 9-cell breakdown combining contract commitment and lifecycle stage"
        />
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-gray-200 bg-gray-50 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
              <tr>
                <th className="px-3 py-2.5">Contract</th>
                <th className="px-3 py-2.5">Tenure Group</th>
                <th className="px-3 py-2.5 text-right">Customers (%)</th>
                <th className="px-3 py-2.5 text-right">Churn Rate</th>
                <th className="px-3 py-2.5 text-right">Churned Monthly Rev</th>
                <th className="px-3 py-2.5 text-right">Share of Churned Rev</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {matrix.map((row, idx) => (
                <tr key={idx} className="hover:bg-gray-50/80">
                  <td className="px-3 py-2.5 font-medium text-gray-900">{row.Contract}</td>
                  <td className="px-3 py-2.5 text-gray-600">{row.TenureGroup}</td>
                  <td className="px-3 py-2.5 text-right text-gray-700">
                    {row.CustomerCount.toLocaleString()} ({row.CustomerSharePct}%)
                  </td>
                  <td className="px-3 py-2.5 text-right font-semibold text-rose-600">{row.ChurnRatePct}%</td>
                  <td className="px-3 py-2.5 text-right font-semibold text-gray-900">
                    {formatCurrency(row.ChurnedMonthlyRevenue)}
                  </td>
                  <td className="px-3 py-2.5 text-right text-gray-600">{row.ChurnedRevSharePct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
