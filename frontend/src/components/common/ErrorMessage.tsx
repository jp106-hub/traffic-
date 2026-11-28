import React from 'react';
import { AlertCircle, RotateCcw } from 'lucide-react';

interface ErrorMessageProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
  className?: string;
}

export const ErrorMessage: React.FC<ErrorMessageProps> = ({
  title = 'Something went wrong',
  message = 'Failed to load data from the server. Please check connection and try again.',
  onRetry,
  className = '',
}) => {
  return (
    <div
      className={`rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 text-rose-300 dark:bg-rose-950/20 ${className}`}
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="w-6 h-6 text-rose-500 shrink-0 mt-0.5" />
        <div className="flex-1">
          <h3 className="font-semibold text-rose-200">{title}</h3>
          <p className="text-sm text-rose-300/80 mt-1">{message}</p>
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold bg-rose-500/20 text-rose-200 hover:bg-rose-500/30 transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Try Again
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
