import React, { useState } from 'react';
import { Download, FileSpreadsheet, UploadCloud } from 'lucide-react';
import { api } from '../services/api';
import type { BatchPredictionResponse } from '../types/churn';
import { Card, ChartHeader, KpiCard, PageHeader, RiskBadge, formatCurrency } from '../components/ui';
import { useToast } from '../components/Toast';

export function BatchPage() {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<BatchPredictionResponse | null>(null);
  const [onlyHighRisk, setOnlyHighRisk] = useState(false);
  const { showToast } = useToast();

  const handleFile = async (selected: File) => {
    setFile(selected);
    setLoading(true);
    try {
      const res = await api.predictBatch(selected);
      setData(res);
      showToast(`Scored ${res.summary.total_records} records successfully`);
    } catch (err: any) {
      setData(null);
      showToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) handleFile(dropped);
  };

  const filteredRows = data
    ? data.results
        .filter((r) => (!onlyHighRisk ? true : r.risk_category === 'High'))
        .sort((a, b) => b.churn_probability - a.churn_probability)
    : [];

  const downloadResults = () => {
    if (!filteredRows.length) return;
    const headers = Object.keys(filteredRows[0]);
    const rows = filteredRows.map((row) =>
      headers.map((h) => JSON.stringify((row as any)[h] ?? '')).join(',')
    );
    const csv = [headers.join(','), ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'churniq_batch_predictions.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Batch CSV Prediction"
        subtitle="Upload a Telco customer CSV file to validate schema and score churn risk at scale."
        actions={
          data && (
            <button
              onClick={downloadResults}
              className="inline-flex items-center gap-2 rounded-xl border border-gray-200 bg-white px-3.5 py-2 text-xs font-semibold text-gray-700 shadow-sm transition hover:bg-gray-50"
            >
              <Download className="h-3.5 w-3.5" />
              Download Results CSV
            </button>
          )
        }
      />

      <Card className="p-6">
        <label
          onDragOver={(e) => e.preventDefault()}
          onDrop={onDrop}
          className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 bg-gray-50/70 p-10 text-center transition hover:border-blue-500 hover:bg-blue-50/30"
        >
          <UploadCloud className="mb-3 h-10 w-10 text-blue-600" />
          <p className="text-sm font-semibold text-gray-800">
            {loading
              ? 'Scoring CSV...'
              : file
              ? `Selected: ${file.name}`
              : 'Drag and drop a CSV file, or click to browse'}
          </p>
          <p className="mt-1 text-xs text-gray-500">
            Requires the 19 IBM Telco feature columns (optional customerID).
          </p>
          <input
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) handleFile(f);
            }}
          />
        </label>
      </Card>

      {data && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KpiCard
              label="Total Records"
              value={data.summary.total_records.toLocaleString()}
              icon={<FileSpreadsheet className="h-4 w-4 text-blue-600" />}
            />
            <KpiCard
              label="High-Risk Customers"
              value={data.summary.high_risk_count.toLocaleString()}
              subtext={`Medium: ${data.summary.medium_risk_count} · Low: ${data.summary.low_risk_count}`}
              tone="danger"
            />
            <KpiCard
              label="Avg Churn Probability"
              value={`${(data.summary.average_churn_probability * 100).toFixed(1)}%`}
              tone="warning"
            />
            <KpiCard
              label="High-Risk Monthly Rev"
              value={formatCurrency(data.summary.high_risk_monthly_revenue)}
              tone="danger"
            />
          </div>

          <Card className="p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <ChartHeader
                title="Scored Records (Sorted by Churn Probability)"
                subtitle="Vectorized batch inference via Random Forest pipeline"
              />
              <label className="inline-flex items-center gap-2 text-xs font-medium text-gray-700">
                <input
                  type="checkbox"
                  checked={onlyHighRisk}
                  onChange={(e) => setOnlyHighRisk(e.target.checked)}
                  className="rounded border-gray-300"
                />
                Show High-Risk Only
              </label>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-gray-200 bg-gray-50 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                  <tr>
                    <th className="px-3 py-2.5">Row</th>
                    <th className="px-3 py-2.5">Customer ID</th>
                    <th className="px-3 py-2.5">Contract</th>
                    <th className="px-3 py-2.5 text-right">Tenure</th>
                    <th className="px-3 py-2.5 text-right">Monthly</th>
                    <th className="px-3 py-2.5 text-right">Risk Score</th>
                    <th className="px-3 py-2.5">Risk Tier</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {filteredRows.slice(0, 100).map((r) => (
                    <tr key={r.row_index} className="hover:bg-gray-50/80">
                      <td className="px-3 py-2.5 text-gray-500">{r.row_index}</td>
                      <td className="px-3 py-2.5 font-medium text-gray-900">{r.customer_id || '—'}</td>
                      <td className="px-3 py-2.5 text-gray-600">{r.contract}</td>
                      <td className="px-3 py-2.5 text-right text-gray-700">{r.tenure}m</td>
                      <td className="px-3 py-2.5 text-right text-gray-700">${r.monthly_charges.toFixed(2)}</td>
                      <td className="px-3 py-2.5 text-right font-bold text-gray-900">{r.risk_score_pct}%</td>
                      <td className="px-3 py-2.5">
                        <RiskBadge category={r.risk_category} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
