import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Clock,
  DollarSign,
  RotateCcw,
  ShieldAlert,
  TrendingDown,
  UserMinus,
  Users,
} from 'lucide-react';
import { api } from '../services/api';
import type { DashboardOverviewResponse } from '../types/churn';
import {
  Card,
  ChartHeader,
  KpiCard,
  LIGHT_TOOLTIP_STYLE,
  PageHeader,
  SelectControl,
  SkeletonCard,
  formatCurrency,
} from '../components/ui';
import { useToast } from '../components/Toast';

const DEFAULT_FILTERS = {
  contract: 'All',
  internet_service: 'All',
  tenure_group: 'All',
  payment_method: 'All',
  gender: 'All',
  senior_citizen: 'All',
};

const DONUT_COLORS = ['#2563eb', '#e11d48'];

export function OverviewPage() {
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [data, setData] = useState<DashboardOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  useEffect(() => {
    setLoading(true);
    api
      .dashboardOverview(filters)
      .then(setData)
      .catch((err) => showToast(err.message, 'error'))
      .finally(() => setLoading(false));
  }, [filters, showToast]);

  const updateFilter = (key: keyof typeof DEFAULT_FILTERS, value: string) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Churn Overview"
        subtitle="Real-time customer retention, churn drivers, and monthly revenue exposure across 7,043 subscribers."
        actions={
          <button
            onClick={() => setFilters(DEFAULT_FILTERS)}
            className="inline-flex items-center gap-2 rounded-xl border border-gray-200 bg-white px-3.5 py-2 text-xs font-semibold text-gray-700 shadow-sm transition hover:bg-gray-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Filters
          </button>
        }
      />

      {/* Dynamic Filter Bar */}
      <Card className="p-4">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
          <SelectControl
            label="Contract"
            value={filters.contract}
            options={['All', 'Month-to-month', 'One year', 'Two year']}
            onChange={(v) => updateFilter('contract', v)}
          />
          <SelectControl
            label="Internet Service"
            value={filters.internet_service}
            options={['All', 'Fiber optic', 'DSL', 'No']}
            onChange={(v) => updateFilter('internet_service', v)}
          />
          <SelectControl
            label="Tenure Group"
            value={filters.tenure_group}
            options={['All', 'New (0-12m)', 'Medium-Term (13-36m)', 'Long-Term (37-72m)']}
            onChange={(v) => updateFilter('tenure_group', v)}
          />
          <SelectControl
            label="Payment Method"
            value={filters.payment_method}
            options={[
              'All',
              'Electronic check',
              'Mailed check',
              'Bank transfer (automatic)',
              'Credit card (automatic)',
            ]}
            onChange={(v) => updateFilter('payment_method', v)}
          />
          <SelectControl
            label="Gender"
            value={filters.gender}
            options={['All', 'Female', 'Male']}
            onChange={(v) => updateFilter('gender', v)}
          />
          <SelectControl
            label="Senior Citizen"
            value={filters.senior_citizen}
            options={['All', 'Yes', 'No']}
            onChange={(v) => updateFilter('senior_citizen', v)}
          />
        </div>
      </Card>

      {/* KPI Cards (4 per row on desktop) */}
      {loading || !data ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard
            label="Total Customers"
            value={data.kpis.total_customers.toLocaleString()}
            subtext={`Retained: ${data.kpis.retained_customers.toLocaleString()}`}
            icon={<Users className="h-4 w-4 text-blue-600" />}
          />
          <KpiCard
            label="Churned Customers"
            value={data.kpis.churned_customers.toLocaleString()}
            subtext="Historical churn count"
            icon={<UserMinus className="h-4 w-4 text-rose-600" />}
            tone="danger"
          />
          <KpiCard
            label="Overall Churn Rate"
            value={`${data.kpis.churn_rate_pct}%`}
            subtext="Share of filtered base"
            icon={<TrendingDown className="h-4 w-4 text-amber-600" />}
            tone="warning"
          />
          <KpiCard
            label="Monthly Revenue"
            value={formatCurrency(data.kpis.total_monthly_revenue)}
            subtext={`ARPU: $${data.kpis.overall_arpu.toFixed(2)}/mo`}
            icon={<DollarSign className="h-4 w-4 text-emerald-600" />}
            tone="success"
          />
          <KpiCard
            label="Revenue at Risk"
            value={formatCurrency(data.kpis.revenue_at_risk)}
            subtext="Churned monthly billing"
            icon={<ShieldAlert className="h-4 w-4 text-rose-600" />}
            tone="danger"
          />
          <KpiCard
            label="Avg Customer Tenure"
            value={`${data.kpis.avg_tenure_months} mo`}
            subtext="Average subscriber lifetime"
            icon={<Clock className="h-4 w-4 text-indigo-600" />}
            tone="blue"
          />
        </div>
      )}

      {/* Charts Grid */}
      {data && !loading && (
        <>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {/* Churn vs Retention Donut */}
            <Card className="p-5">
              <ChartHeader
                title="Churn vs. Retention Split"
                subtitle="Customer base proportion"
                badgeText={`${data.kpis.churn_rate_pct}% Churn`}
                badgeTone="red"
              />
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.churn_split}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={56}
                      outerRadius={84}
                      paddingAngle={3}
                    >
                      {data.churn_split.map((_, idx) => (
                        <Cell key={idx} fill={DONUT_COLORS[idx % DONUT_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={LIGHT_TOOLTIP_STYLE}
                      formatter={(val: number, name: string, item: any) => [
                        `${val.toLocaleString()} (${item.payload.pct}%)`,
                        name,
                      ]}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 flex justify-center gap-6 text-xs">
                {data.churn_split.map((s, idx) => (
                  <div key={s.name} className="flex items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: DONUT_COLORS[idx] }}
                    />
                    <span className="font-medium text-gray-700">
                      {s.name}: {s.pct}%
                    </span>
                  </div>
                ))}
              </div>
            </Card>

            {/* Churn by Contract */}
            <Card className="p-5">
              <ChartHeader
                title="Churn Rate by Contract Type"
                subtitle="Month-to-month vs. annual commitments"
              />
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_contract}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="name" stroke="#6B7280" fontSize={11} />
                    <YAxis stroke="#6B7280" fontSize={11} unit="%" />
                    <Tooltip
                      contentStyle={LIGHT_TOOLTIP_STYLE}
                      formatter={(val: number) => [`${val}%`, 'Churn Rate']}
                    />
                    <Bar dataKey="churn_rate_pct" fill="#2563eb" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Churn by Tenure Group */}
            <Card className="p-5">
              <ChartHeader
                title="Churn Rate by Tenure Group"
                subtitle="Lifecycle risk progression"
              />
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_tenure}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="name" stroke="#6B7280" fontSize={10} />
                    <YAxis stroke="#6B7280" fontSize={11} unit="%" />
                    <Tooltip
                      contentStyle={LIGHT_TOOLTIP_STYLE}
                      formatter={(val: number) => [`${val}%`, 'Churn Rate']}
                    />
                    <Bar dataKey="churn_rate_pct" fill="#e11d48" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {/* Churn by Internet Service */}
            <Card className="p-5">
              <ChartHeader
                title="Churn by Internet Service"
                subtitle="Fiber optic vs. DSL vs. Phone-only"
              />
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_internet}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="name" stroke="#6B7280" fontSize={11} />
                    <YAxis stroke="#6B7280" fontSize={11} unit="%" />
                    <Tooltip
                      contentStyle={LIGHT_TOOLTIP_STYLE}
                      formatter={(val: number) => [`${val}%`, 'Churn Rate']}
                    />
                    <Bar dataKey="churn_rate_pct" fill="#7c3aed" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Churn by Payment Method */}
            <Card className="p-5">
              <ChartHeader
                title="Churn by Payment Method"
                subtitle="Manual vs. automated billing"
              />
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_payment} layout="vertical" margin={{ left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis type="number" stroke="#6B7280" fontSize={11} unit="%" />
                    <YAxis type="category" dataKey="name" stroke="#6B7280" fontSize={10} width={115} />
                    <Tooltip
                      contentStyle={LIGHT_TOOLTIP_STYLE}
                      formatter={(val: number) => [`${val}%`, 'Churn Rate']}
                    />
                    <Bar dataKey="churn_rate_pct" fill="#0891b2" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Monthly Charges Distribution */}
            <Card className="p-5">
              <ChartHeader
                title="Monthly Charge Tiers vs. Churn"
                subtitle="Customer churn rate by spend tier"
              />
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.monthly_charge_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="name" stroke="#6B7280" fontSize={10} />
                    <YAxis stroke="#6B7280" fontSize={11} unit="%" />
                    <Tooltip
                      contentStyle={LIGHT_TOOLTIP_STYLE}
                      formatter={(val: number) => [`${val}%`, 'Churn Rate']}
                    />
                    <Bar dataKey="churn_rate_pct" fill="#d97706" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          {/* High-Risk Segment Breakdown */}
          <Card className="p-5">
            <ChartHeader
              title="High-Risk Segment Breakdown (Contract × Tenure)"
              subtitle="Ranked by monthly revenue associated with churned customers"
            />
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-gray-200 bg-gray-50 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                  <tr>
                    <th className="px-3 py-2.5">Contract</th>
                    <th className="px-3 py-2.5">Tenure Group</th>
                    <th className="px-3 py-2.5 text-right">Customers</th>
                    <th className="px-3 py-2.5 text-right">Churned</th>
                    <th className="px-3 py-2.5 text-right">Churn Rate</th>
                    <th className="px-3 py-2.5 text-right">Churned Monthly Rev</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {data.high_risk_segments.map((row, idx) => (
                    <tr key={idx} className="hover:bg-gray-50/80">
                      <td className="px-3 py-2.5 font-medium text-gray-900">{row.Contract}</td>
                      <td className="px-3 py-2.5 text-gray-600">{row.TenureGroup}</td>
                      <td className="px-3 py-2.5 text-right text-gray-700">{row.CustomerCount.toLocaleString()}</td>
                      <td className="px-3 py-2.5 text-right text-gray-700">{row.ChurnedCustomers.toLocaleString()}</td>
                      <td className="px-3 py-2.5 text-right font-semibold text-rose-600">{row.ChurnRatePct}%</td>
                      <td className="px-3 py-2.5 text-right font-semibold text-gray-900">
                        {formatCurrency(row.ChurnedMonthlyRevenue)}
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
