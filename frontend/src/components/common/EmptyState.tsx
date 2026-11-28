import React from 'react';
import { LucideIcon, Inbox } from 'lucide-react';

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description?: string;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon: Icon = Inbox,
  title,
  description,
  actionLabel,
  onAction,
  className = '',
}) => {
  return (
    <div
      className={`flex flex-col items-center justify-center p-12 text-center rounded-xl border border-dashed border-gray-700 dark:border-gray-800 bg-gray-800/30 dark:bg-gray-900/30 ${className}`}
    >
      <div className="p-4 rounded-full bg-gray-800 dark:bg-gray-800/80 text-gray-400 mb-4 ring-1 ring-gray-700/50">
        <Icon className="w-8 h-8" />
      </div>
      <h3 className="text-base font-semibold text-gray-200">{title}</h3>
      {description && (
        <p className="text-sm text-gray-400 max-w-sm mt-1">{description}</p>
      )}
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          className="mt-4 px-4 py-2 rounded-lg text-sm font-medium bg-blue-600 hover:bg-blue-500 text-white transition-colors shadow-lg shadow-blue-500/20"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
};
