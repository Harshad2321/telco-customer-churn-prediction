import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type { ModelPerformanceResponse } from '../types/churn';
import {
  Card,
  ChartHeader,
  LIGHT_TOOLTIP_STYLE,
  PageHeader,
  SkeletonCard,
  VerdictPanel,
} from '../components/ui';
import { useToast } from '../components/Toast';

export function ModelsPage() {
  const [data, setData] = useState<ModelPerformanceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  useEffect(() => {
    api
      .modelsPerformance()
      .then(setData)
      .catch((err) => showToast(err.message, 'error'))
      .finally(() => setLoading(false));
  }, [showToast]);

  if (loading || !data) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {Array.from({ length: 4 }).map((_, i) => (
          <SkeletonCard key={i} className="h-52" />
        ))}
      </div>
    );
  }

  const cm = data.confusion_matrix;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Model Performance & Diagnostics"
        subtitle="Verified 5-fold Stratified CV and held-out test-set metrics (n = 1,409)."
      />

      <VerdictPanel
        verdict="positive"
        pillLabel="SELECTED MODEL"
        headline="Tuned Random Forest deployed for churn risk scoring"
        summary={data.selection_rationale}
        leftTitle="SELECTION STRENGTHS"
        leftItems={[
          <>
            Highest cross-validated F1 (<strong>0.6339</strong>) and test F1 (<strong>0.6243</strong>).
          </>,
          <>
            Strong recall (<strong>76.20%</strong>) minimizes missed churners compared to Gradient Boosting (52.41%).
          </>,
        ]}
        rightTitle="PRECISION-RECALL TRADEOFF"
        rightItems={[
          <>
            Precision of <strong>52.88%</strong> means some retained customers receive low-cost outreach.
          </>,
          <>
            Calibrated probabilities (<strong>0.8388</strong> ROC-AUC) allow ranking customers by risk × ARPU.
          </>,
        ]}
        nextAction="Use predicted risk scores to target top-decile high-ARPU subscribers in controlled retention campaigns."
      />

      {/* Model Comparison Table */}
      <Card className="p-5">
        <ChartHeader
          title="Model Comparison (Held-Out Test Set)"
          subtitle="All models evaluated on the same stratified 80/20 split"
          badgeText="n = 1,409"
          badgeTone="blue"
        />
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-gray-200 bg-gray-50 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
              <tr>
                <th className="px-3 py-2.5">Model</th>
                <th className="px-3 py-2.5 text-right">CV F1</th>
                <th className="px-3 py-2.5 text-right">Accuracy</th>
                <th className="px-3 py-2.5 text-right">Precision</th>
                <th className="px-3 py-2.5 text-right">Recall</th>
                <th className="px-3 py-2.5 text-right">F1-Score</th>
                <th className="px-3 py-2.5 text-right">ROC-AUC</th>
                <th className="px-3 py-2.5 text-right">Log Loss</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {data.models.map((m) => (
                <tr key={m.model} className={m.selected ? 'bg-blue-50/70' : 'hover:bg-gray-50/80'}>
                  <td className="px-3 py-2.5 font-semibold text-gray-900">{m.model}</td>
                  <td className="px-3 py-2.5 text-right text-gray-600">
                    {m.cv_f1 !== null ? m.cv_f1.toFixed(4) : '—'}
                  </td>
                  <td className="px-3 py-2.5 text-right text-gray-700">{m.accuracy.toFixed(4)}</td>
                  <td className="px-3 py-2.5 text-right text-gray-700">{m.precision.toFixed(4)}</td>
                  <td className="px-3 py-2.5 text-right font-semibold text-emerald-700">{m.recall.toFixed(4)}</td>
                  <td className="px-3 py-2.5 text-right font-bold text-blue-700">{m.f1_score.toFixed(4)}</td>
                  <td className="px-3 py-2.5 text-right text-gray-800">{m.roc_auc.toFixed(4)}</td>
                  <td className="px-3 py-2.5 text-right text-gray-500">{m.log_loss.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Confusion Matrix + Feature Importance */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <ChartHeader
            title="Confusion Matrix — Tuned Random Forest"
            subtitle="Held-out test set (1,409 customers)"
          />
          <div className="grid grid-cols-2 gap-3 text-center">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                True Negative (Stay)
              </div>
              <div className="mt-2 text-3xl font-bold text-emerald-700">{cm.tn}</div>
            </div>
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                False Positive
              </div>
              <div className="mt-2 text-3xl font-bold text-amber-700">{cm.fp}</div>
            </div>
            <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                False Negative (Missed)
              </div>
              <div className="mt-2 text-3xl font-bold text-rose-700">{cm.fn}</div>
            </div>
            <div className="rounded-xl border border-blue-200 bg-blue-50/70 p-5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
                True Positive (Caught)
              </div>
              <div className="mt-2 text-3xl font-bold text-blue-700">{cm.tp}</div>
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <ChartHeader
            title="Top Feature Importances"
            subtitle="Random Forest Gini importance (encoded features)"
          />
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.feature_importance.slice(0, 10)} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis type="number" stroke="#6B7280" fontSize={11} />
                <YAxis type="category" dataKey="feature" stroke="#6B7280" fontSize={10} width={155} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Bar dataKey="importance" fill="#2563eb" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* ROC & Precision-Recall Curves */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <ChartHeader
            title="ROC Curve"
            subtitle="True Positive Rate vs. False Positive Rate"
            badgeText="AUC 0.8388"
            badgeTone="blue"
          />
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.roc_curve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="fpr" stroke="#6B7280" fontSize={11} type="number" domain={[0, 1]} />
                <YAxis stroke="#6B7280" fontSize={11} domain={[0, 1]} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Line type="monotone" dataKey="tpr" stroke="#2563eb" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <ChartHeader
            title="Precision–Recall Curve"
            subtitle="Tradeoff across classification thresholds"
          />
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.pr_curve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="recall" stroke="#6B7280" fontSize={11} type="number" domain={[0, 1]} />
                <YAxis stroke="#6B7280" fontSize={11} domain={[0, 1]} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Line type="monotone" dataKey="precision" stroke="#059669" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
