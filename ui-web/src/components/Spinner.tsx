import { Loader2 } from 'lucide-react';

export function Spinner({ size = 16, className = '' }: { size?: number; className?: string }): JSX.Element {
  return <Loader2 size={size} className={`animate-spin ${className}`} />;
}

export function LoadingOverlay({ label }: { label: string }): JSX.Element {
  return (
    <div className="absolute inset-0 z-10 flex items-center justify-center bg-white/70 backdrop-blur-sm rounded-xl dark:bg-slate-950/70">
      <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm shadow-md dark:border-slate-700 dark:bg-slate-900">
        <Spinner size={18} className="text-fgv-700 dark:text-fgv-300" />
        <span className="text-slate-700 dark:text-slate-200">{label}</span>
      </div>
    </div>
  );
}
