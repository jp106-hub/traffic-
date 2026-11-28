import React from 'react';
import { LucideIcon, TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { formatNumber } from '../../utils/formatters';

interface StatCardProps {
  label: string;
  value: number | string | null | undefined;
  icon: LucideIcon;
  trend?: {
    value: number;
    isPositive?: boolean;
    period?: string;
  };
  suffix?: string;
  color?: 'blue' | 'green' | 'amber' | 'red' | 'purple' | 'cyan';
  subtitle?: string;
  onClick?: () => void;
}

export const StatCard: React.FC<StatCardProps> = ({
  label,
  value,
  icon: Icon,
  trend,
  suffix = '',
  color = 'blue',
  subtitle,
  onClick,
}) => {
  const colorStyles = {
    blue: {
      bg: 'bg-blue-500/10 dark:bg-blue-500/10',
      text: 'text-blue-500 dark:text-blue-400',
      border: 'border-blue-500/20',
      ring: 'group-hover:ring-blue-500/30',
    },
    green: {
      bg: 'bg-emerald-500/10 dark:bg-emerald-500/10',
      text: 'text-emerald-500 dark:text-emerald-400',
      border: 'border-emerald-500/20',
      ring: 'group-hover:ring-emerald-500/30',
    },
    amber: {
      bg: 'bg-amber-500/10 dark:bg-amber-500/10',
      text: 'text-amber-500 dark:text-amber-400',
      border: 'border-amber-500/20',
      ring: 'group-hover:ring-amber-500/30',
    },
    red: {
      bg: 'bg-rose-500/10 dark:bg-rose-500/10',
      text: 'text-rose-500 dark:text-rose-400',
      border: 'border-rose-500/20',
      ring: 'group-hover:ring-rose-500/30',
    },
    purple: {
      bg: 'bg-purple-500/10 dark:bg-purple-500/10',
      text: 'text-purple-500 dark:text-purple-400',
      border: 'border-purple-500/20',
      ring: 'group-hover:ring-purple-500/30',
    },
    cyan: {
      bg: 'bg-cyan-500/10 dark:bg-cyan-500/10',
      text: 'text-cyan-500 dark:text-cyan-400',
      border: 'border-cyan-500/20',
      ring: 'group-hover:ring-cyan-500/30',
    },
  }[color];

  const formattedValue =
    typeof value === 'number' ? formatNumber(value) : value ?? '-';

  return (
    <div
      onClick={onClick}
      className={`group relative rounded-2xl border border-gray-800 bg-gray-900/80 p-5 shadow-lg backdrop-blur-sm transition-all duration-300 hover:border-gray-700 hover:shadow-xl ${
        onClick ? 'cursor-pointer' : ''
      }`}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold tracking-wider text-gray-400 uppercase">
            {label}
          </p>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-bold tracking-tight text-white lg:text-3xl">
              {formattedValue}
            </span>
            {suffix && <span className="text-sm font-medium text-gray-400">{suffix}</span>}
          </div>
        </div>

        <div className={`rounded-xl p-3 border ${colorStyles.border} ${colorStyles.bg} ${colorStyles.text} transition-transform group-hover:scale-110 duration-200`}>
          <Icon className="w-5 h-5" />
        </div>
      </div>

      {(trend || subtitle) && (
        <div className="mt-4 flex items-center justify-between border-t border-gray-800/80 pt-3 text-xs">
          {trend ? (
            <div className="flex items-center gap-1.5 font-medium">
              {trend.value > 0 ? (
                <span className="flex items-center text-emerald-400">
                  <TrendingUp className="mr-0.5 h-3.5 w-3.5" />
                  +{trend.value}%
                </span>
              ) : trend.value < 0 ? (
                <span className="flex items-center text-rose-400">
                  <TrendingDown className="mr-0.5 h-3.5 w-3.5" />
                  {trend.value}%
                </span>
              ) : (
                <span className="flex items-center text-gray-400">
                  <Minus className="mr-0.5 h-3.5 w-3.5" />
                  0%
                </span>
              )}
              {trend.period && <span className="text-gray-400">vs {trend.period}</span>}
            </div>
          ) : (
            <div />
          )}

          {subtitle && <span className="text-gray-400 truncate max-w-[140px]">{subtitle}</span>}
        </div>
      )}
    </div>
  );
};
