import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { AlertTriangle, CheckCircle2, Info, ShieldAlert } from 'lucide-react';

export function cn(...inputs: (string | undefined | null | false)[]) {
  return twMerge(clsx(inputs));
}

export function Card({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        'rounded-xl border border-gray-200 bg-white shadow-sm',
        className
      )}
    >
      {children}
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-gray-900">{title}</h1>
        <p className="mt-1 text-sm text-gray-500">{subtitle}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function KpiCard({
  label,
  value,
  subtext,
  icon,
  tone = 'default',
}: {
  label: string;
  value: string;
  subtext?: string;
  icon?: React.ReactNode;
  tone?: 'default' | 'blue' | 'success' | 'danger' | 'warning' | 'purple';
}) {
  const numberColor = {
    default: 'text-gray-900',
    blue: 'text-blue-600',
    success: 'text-emerald-600',
    danger: 'text-rose-600',
    warning: 'text-amber-600',
    purple: 'text-violet-600',
  }[tone];

  return (
    <Card className="p-5 transition-shadow duration-150 hover:shadow-md">
      <div className="flex items-start justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
          {label}
        </span>
        {icon && (
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gray-100 text-gray-600">
            {icon}
          </div>
        )}
      </div>
      <div className={cn('mt-3 text-2xl font-bold tracking-tight', numberColor)}>{value}</div>
      {subtext && <p className="mt-1.5 text-xs text-gray-500">{subtext}</p>}
    </Card>
  );
}

export function ChartHeader({
  title,
  subtitle,
  badgeText,
  badgeTone = 'blue',
}: {
  title: string;
  subtitle: string;
  badgeText?: string;
  badgeTone?: 'blue' | 'green' | 'red' | 'amber';
}) {
  const badgeCls = {
    blue: 'bg-blue-50 text-blue-700 border-blue-200',
    green: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    red: 'bg-rose-50 text-rose-700 border-rose-200',
    amber: 'bg-amber-50 text-amber-700 border-amber-200',
  }[badgeTone];

  return (
    <div className="mb-4 flex items-start justify-between gap-3">
      <div>
        <h3 className="text-sm font-bold text-gray-900">{title}</h3>
        <p className="text-xs text-gray-500">{subtitle}</p>
      </div>
      {badgeText && (
        <span
          className={cn(
            'shrink-0 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold',
            badgeCls
          )}
        >
          {badgeText}
        </span>
      )}
    </div>
  );
}

export function VerdictPanel({
  verdict,
  pillLabel,
  headline,
  summary,
  leftTitle,
  leftItems,
  rightTitle,
  rightItems,
  nextAction,
}: {
  verdict: 'positive' | 'warning' | 'danger' | 'info';
  pillLabel: string;
  headline: string;
  summary: string;
  leftTitle: string;
  leftItems: React.ReactNode[];
  rightTitle: string;
  rightItems: React.ReactNode[];
  nextAction: string;
}) {
  const styles = {
    positive: {
      wrapper: 'bg-emerald-50/70 border-emerald-200',
      pill: 'bg-emerald-600 text-white',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
    },
    warning: {
      wrapper: 'bg-amber-50/70 border-amber-200',
      pill: 'bg-amber-600 text-white',
      icon: <AlertTriangle className="h-3.5 w-3.5" />,
    },
    danger: {
      wrapper: 'bg-rose-50/70 border-rose-200',
      pill: 'bg-rose-600 text-white',
      icon: <ShieldAlert className="h-3.5 w-3.5" />,
    },
    info: {
      wrapper: 'bg-blue-50/70 border-blue-200',
      pill: 'bg-[#0A0E1A] text-white',
      icon: <Info className="h-3.5 w-3.5" />,
    },
  }[verdict];

  return (
    <div className={cn('rounded-2xl border p-5 shadow-sm', styles.wrapper)}>
      <div className="flex flex-wrap items-center gap-3">
        <span
          className={cn(
            'inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-bold uppercase tracking-wider',
            styles.pill
          )}
        >
          {styles.icon}
          {pillLabel}
        </span>
        <h3 className="text-base font-bold text-gray-900">{headline}</h3>
      </div>
      <p className="mt-2 text-sm text-gray-700">{summary}</p>

      <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-gray-200/80 bg-white p-4">
          <div className="mb-2 text-[11px] font-bold uppercase tracking-wider text-gray-500">
            {leftTitle}
          </div>
          <ul className="space-y-1.5 text-xs text-gray-700">
            {leftItems.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-gray-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="rounded-xl border border-gray-200/80 bg-white p-4">
          <div className="mb-2 text-[11px] font-bold uppercase tracking-wider text-gray-500">
            {rightTitle}
          </div>
          <ul className="space-y-1.5 text-xs text-gray-700">
            {rightItems.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-gray-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-4 rounded-xl border border-gray-200/80 bg-white px-4 py-2.5 text-xs text-gray-700">
        <span className="font-bold uppercase tracking-wider text-gray-500">
          Suggested Next Action:{' '}
        </span>
        <span className="font-medium text-gray-900">{nextAction}</span>
      </div>
    </div>
  );
}

export function RiskBadge({ category }: { category: 'Low' | 'Medium' | 'High' | string }) {
  const styles =
    category === 'High'
      ? 'bg-rose-50 text-rose-700 border-rose-200'
      : category === 'Medium'
      ? 'bg-amber-50 text-amber-700 border-amber-200'
      : 'bg-emerald-50 text-emerald-700 border-emerald-200';
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold',
        styles
      )}
    >
      {category}
    </span>
  );
}

export function SkeletonCard({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        'animate-pulse rounded-xl border border-gray-200 bg-white p-5 shadow-sm',
        className
      )}
    >
      <div className="h-3 w-24 rounded bg-gray-200" />
      <div className="mt-4 h-7 w-32 rounded bg-gray-200" />
      <div className="mt-3 h-3 w-40 rounded bg-gray-100" />
    </div>
  );
}

export function SelectControl({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (val: string) => void;
}) {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-[11px] font-semibold uppercase tracking-wider text-gray-500">
        {label}
      </label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-800 outline-none transition focus:border-blue-500 focus:bg-white"
      >
        {options.map((opt) => (
          <option key={opt} value={opt}>
            {opt}
          </option>
        ))}
      </select>
    </div>
  );
}

export const LIGHT_TOOLTIP_STYLE = {
  backgroundColor: '#FFFFFF',
  borderColor: '#E5E7EB',
  borderRadius: 10,
  color: '#111827',
  boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
};

export const formatCurrency = (val: number) =>
  new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(val);

export const formatCurrencyExact = (val: number) =>
  new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(val);
