import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, DollarSign, Target, TrendingUp } from 'lucide-react';
import { api } from '../services/api';
import type { PriorityMatrixRow } from '../types/churn';
import {
  Card,
  KpiCard,
  PageHeader,
  SkeletonCard,
  VerdictPanel,
  formatCurrencyExact,
} from '../components/ui';
import { useToast } from '../components/Toast';

export function InsightsPage() {
  const [kpis, setKpis] = useState<Record<string, number> | null>(null);
  const [insights, setInsights] = useState<string[]>([]);
  const [topMatrix, setTopMatrix] = useState<PriorityMatrixRow[]>([]);
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  useEffect(() => {
    Promise.all([api.analyticsRevenue(), api.analyticsChurn(), api.analyticsSegments()])
      .then(([revRes, churnRes, segRes]) => {
        setKpis(revRes.kpis);
        setInsights(churnRes.insights);
        setTopMatrix(segRes.priority_matrix.slice(0, 4));
      })
      .catch((err) => showToast(err.message, 'error'))
      .finally(() => setLoading(false));
  }, [showToast]);

  if (loading || !kpis) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <SkeletonCard key={i} className="h-36" />
        ))}
      </div>
    );
  }

  const recommendations = [
    {
      title: '1. First-90-Day Onboarding Program',
      segment: 'Month-to-month × New (0–12m)',
      action: 'Proactive 30/60/90-day onboarding check-ins and billing clarity outreach.',
      metric: '90-day and 12-month cohort retention rate (A/B holdout).',
    },
    {
      title: '2. Annual Contract Migration Incentives',
      segment: 'Month-to-month Subscribers (tenure > 6m)',
      action: 'Offer waived upgrade fees or modest loyalty credits for 1-year/2-year commitment.',
      metric: 'Contract conversion rate and net revenue retention after offer cost.',
    },
    {
      title: '3. Fiber-Optic Quality & Pricing Audit',
      segment: 'Fiber optic Internet Subscribers',
      action: 'Audit outage/support tickets and benchmark local fiber pricing.',
      metric: 'Fiber churn rate, CSAT, and support ticket frequency.',
    },
    {
      title: '4. Tech Support & Online Security Bundling',
      segment: 'Unbundled Internet Customers',
      action: 'Provide complimentary 3-month Online Security / Tech Support trials.',
      metric: 'Add-on attach rate and churn delta between bundled vs. unbundled cohorts.',
    },
  ];

  const topSeg = topMatrix[0];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Business Insights"
        subtitle="Dynamically computed revenue exposure, priority segments, and retention strategy."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Total Monthly Revenue"
          value={formatCurrencyExact(kpis.total_monthly_revenue)}
          subtext={`${kpis.total_customers.toLocaleString()} total subscribers`}
          icon={<DollarSign className="h-4 w-4 text-emerald-600" />}
          tone="success"
        />
        <KpiCard
          label="Revenue Associated w/ Churn"
          value={formatCurrencyExact(kpis.churned_monthly_revenue)}
          subtext={`${kpis.churned_revenue_share_pct}% of monthly revenue`}
          icon={<AlertTriangle className="h-4 w-4 text-rose-600" />}
          tone="danger"
        />
        <KpiCard
          label="Churned vs Retained ARPU"
          value={`$${kpis.churned_arpu.toFixed(2)} vs $${kpis.retained_arpu.toFixed(2)}`}
          subtext="Churned users pay more monthly"
          icon={<TrendingUp className="h-4 w-4 text-amber-600" />}
          tone="warning"
        />
        <KpiCard
          label="Overall Churn Rate"
          value={`${kpis.churn_rate_pct}%`}
          subtext={`${kpis.churned_customers.toLocaleString()} churned customers`}
          icon={<Target className="h-4 w-4 text-blue-600" />}
          tone="blue"
        />
      </div>

      <VerdictPanel
        verdict="warning"
        pillLabel="REVENUE EXPOSURE"
        headline={`${formatCurrencyExact(kpis.churned_monthly_revenue)}/month associated with churned accounts`}
        summary="This figure measures historical monthly billing from churned subscribers—not guaranteed financial loss or automatically recoverable savings."
        leftTitle="KEY EXPOSURE FACTS"
        leftItems={[
          <>
            Churned customers represent <strong>{kpis.churn_rate_pct}%</strong> of accounts but{' '}
            <strong>{kpis.churned_revenue_share_pct}%</strong> of monthly recurring revenue.
          </>,
          topSeg ? (
            <>
              Top priority segment (<strong>{topSeg.Contract} × {topSeg.TenureGroup}</strong>) accounts for{' '}
              <strong>{topSeg.ChurnedRevSharePct}%</strong> of all churned revenue.
            </>
          ) : (
            'High-ARPU month-to-month cohorts drive the largest share of revenue exposure.'
          ),
        ]}
        rightTitle="METHODOLOGICAL CAVEATS"
        rightItems={[
          'Observational associations (Chi-square, Cramér’s V) do not establish direct causation.',
          'Net retention savings depend on offer cost and incremental lift measured via A/B holdout tests.',
        ]}
        nextAction="Prioritize controlled onboarding & contract-migration pilots on Month-to-month × New (0–12m) subscribers."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="mb-3 text-sm font-bold text-gray-900">Dataset-Derived Findings</h3>
          <ul className="space-y-2.5 text-sm text-gray-700">
            {insights.map((ins, i) => (
              <li key={i} className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
                <span>{ins}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="p-5">
          <h3 className="mb-3 text-sm font-bold text-gray-900">Top Priority Segments</h3>
          <div className="space-y-2.5">
            {topMatrix.map((m, i) => (
              <div
                key={i}
                className="flex items-center justify-between rounded-xl border border-gray-200 bg-gray-50/70 px-3.5 py-2.5 text-sm"
              >
                <div>
                  <div className="font-semibold text-gray-900">
                    {m.Contract} × {m.TenureGroup}
                  </div>
                  <div className="text-xs text-gray-500">
                    {m.CustomerCount.toLocaleString()} customers ({m.CustomerSharePct}% of base)
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-bold text-rose-600">{m.ChurnRatePct}% churn</div>
                  <div className="text-xs font-medium text-gray-600">
                    {formatCurrencyExact(m.ChurnedMonthlyRevenue)}/mo
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card className="p-5">
        <h3 className="mb-4 text-sm font-bold text-gray-900">Actionable Retention Playbook</h3>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {recommendations.map((rec, i) => (
            <div key={i} className="rounded-xl border border-gray-200 bg-gray-50/60 p-4">
              <div className="font-bold text-gray-900">{rec.title}</div>
              <div className="mt-1 text-xs font-medium text-gray-500">Target: {rec.segment}</div>
              <p className="mt-2 text-sm text-gray-700">{rec.action}</p>
              <div className="mt-2 text-xs font-semibold text-emerald-700">Monitor: {rec.metric}</div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
