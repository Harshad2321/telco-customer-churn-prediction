import { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Search, X } from 'lucide-react';
import { api } from '../services/api';
import type { CustomerListItem } from '../types/churn';
import { Card, PageHeader, RiskBadge } from '../components/ui';
import { useToast } from '../components/Toast';

export function CustomersPage() {
  const [search, setSearch] = useState('');
  const [contract, setContract] = useState('All');
  const [risk, setRisk] = useState('All');
  const [churnStatus, setChurnStatus] = useState('All');
  const [sortBy, setSortBy] = useState('PredictedProbability');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [items, setItems] = useState<CustomerListItem[]>([]);
  const [selected, setSelected] = useState<Record<string, any> | null>(null);
  const { showToast } = useToast();

  useEffect(() => {
    api
      .customers({
        search,
        contract,
        risk_category: risk,
        churn_status: churnStatus,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: 15,
      })
      .then((res) => {
        setItems(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      })
      .catch((err) => showToast(err.message, 'error'));
  }, [search, contract, risk, churnStatus, sortBy, sortDir, page, showToast]);

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(col);
      setSortDir('desc');
    }
    setPage(1);
  };

  const openDetail = (id: string) => {
    api
      .customerDetail(id)
      .then(setSelected)
      .catch((err) => showToast(err.message, 'error'));
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Customer Explorer"
        subtitle="Search 7,043 subscribers. Historical Churn Status is displayed separately from Model Risk Score."
      />

      <Card className="p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search Customer ID..."
              className="w-full rounded-lg border border-gray-200 bg-gray-50 py-2 pl-9 pr-3 text-sm text-gray-800 outline-none focus:border-blue-500 focus:bg-white"
            />
          </div>

          <select
            value={contract}
            onChange={(e) => {
              setContract(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:bg-white"
          >
            <option value="All">All Contracts</option>
            <option value="Month-to-month">Month-to-month</option>
            <option value="One year">One year</option>
            <option value="Two year">Two year</option>
          </select>

          <select
            value={risk}
            onChange={(e) => {
              setRisk(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:bg-white"
          >
            <option value="All">All Predicted Risk Tiers</option>
            <option value="High">High Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="Low">Low Risk</option>
          </select>

          <select
            value={churnStatus}
            onChange={(e) => {
              setChurnStatus(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-800 outline-none focus:border-blue-500 focus:bg-white"
          >
            <option value="All">All Historical Churn</option>
            <option value="Yes">Historical: Churned (Yes)</option>
            <option value="No">Historical: Retained (No)</option>
          </select>
        </div>
      </Card>

      <Card className="p-5">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-gray-200 bg-gray-50 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
              <tr>
                <th className="cursor-pointer px-3 py-2.5" onClick={() => toggleSort('customerID')}>
                  Customer ID
                </th>
                <th className="cursor-pointer px-3 py-2.5" onClick={() => toggleSort('Contract')}>
                  Contract
                </th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort('tenure')}>
                  Tenure
                </th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort('MonthlyCharges')}>
                  Monthly
                </th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort('TotalCharges')}>
                  Total
                </th>
                <th className="cursor-pointer px-3 py-2.5" onClick={() => toggleSort('Churn')}>
                  Historical Churn
                </th>
                <th
                  className="cursor-pointer px-3 py-2.5 text-right"
                  onClick={() => toggleSort('PredictedProbability')}
                >
                  Predicted Risk
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {items.map((c) => (
                <tr
                  key={c.customerID}
                  onClick={() => openDetail(c.customerID)}
                  className="cursor-pointer transition hover:bg-gray-50/90"
                >
                  <td className="px-3 py-2.5 font-semibold text-blue-600">{c.customerID}</td>
                  <td className="px-3 py-2.5 text-gray-700">{c.Contract}</td>
                  <td className="px-3 py-2.5 text-right text-gray-700">{c.tenure}m</td>
                  <td className="px-3 py-2.5 text-right text-gray-700">${c.MonthlyCharges.toFixed(2)}</td>
                  <td className="px-3 py-2.5 text-right text-gray-500">${c.TotalCharges.toFixed(2)}</td>
                  <td className="px-3 py-2.5">
                    <span
                      className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                        c.Churn === 'Yes'
                          ? 'border-rose-200 bg-rose-50 text-rose-700'
                          : 'border-gray-200 bg-gray-100 text-gray-700'
                      }`}
                    >
                      {c.Churn}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    <span className="mr-2 font-semibold text-gray-900">{c.PredictedRiskPct}%</span>
                    <RiskBadge category={c.PredictedRiskCategory} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-4 flex items-center justify-between border-t border-gray-200 pt-4 text-xs text-gray-500">
          <span>
            Showing page {page} of {totalPages} ({total.toLocaleString()} customers)
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="inline-flex items-center gap-1 rounded-lg border border-gray-200 bg-white px-3 py-1.5 font-medium text-gray-700 shadow-sm disabled:opacity-40"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Prev
            </button>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
              className="inline-flex items-center gap-1 rounded-lg border border-gray-200 bg-white px-3 py-1.5 font-medium text-gray-700 shadow-sm disabled:opacity-40"
            >
              Next <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </Card>

      {/* Customer Detail Drawer */}
      {selected && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/40 backdrop-blur-sm">
          <div className="h-full w-full max-w-md overflow-y-auto border-l border-gray-200 bg-white p-6 shadow-xl">
            <div className="mb-5 flex items-center justify-between">
              <div>
                <h3 className="text-lg font-bold text-gray-900">{selected.customerID}</h3>
                <p className="text-xs text-gray-500">{selected.TenureGroup}</p>
              </div>
              <button
                onClick={() => setSelected(null)}
                className="rounded-lg border border-gray-200 p-1.5 text-gray-500 hover:bg-gray-100 hover:text-gray-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mb-5 grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-gray-200 bg-gray-50 p-3">
                <div className="text-[11px] font-semibold uppercase text-gray-500">Historical Churn</div>
                <div className="mt-1 text-base font-bold text-gray-900">{selected.Churn}</div>
              </div>
              <div className="rounded-xl border border-gray-200 bg-gray-50 p-3">
                <div className="text-[11px] font-semibold uppercase text-gray-500">Predicted Risk</div>
                <div className="mt-1 flex items-center gap-2">
                  <span className="text-base font-bold text-gray-900">{selected.PredictedRiskPct}%</span>
                  <RiskBadge category={selected.PredictedRiskCategory} />
                </div>
              </div>
            </div>

            <div className="space-y-2 text-xs">
              {[
                ['Contract', selected.Contract],
                ['Tenure', `${selected.tenure} months`],
                ['Monthly Charges', `$${selected.MonthlyCharges}`],
                ['Total Charges', `$${selected.TotalCharges ?? 0}`],
                ['Internet Service', selected.InternetService],
                ['Online Security', selected.OnlineSecurity],
                ['Tech Support', selected.TechSupport],
                ['Payment Method', selected.PaymentMethod],
                ['Paperless Billing', selected.PaperlessBilling],
                ['Gender / Senior', `${selected.gender} / ${selected.SeniorCitizenLabel}`],
              ].map(([k, v]) => (
                <div key={String(k)} className="flex justify-between border-b border-gray-100 py-2">
                  <span className="text-gray-500">{k}</span>
                  <span className="font-semibold text-gray-900">{v}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
