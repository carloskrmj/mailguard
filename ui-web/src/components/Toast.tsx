import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { AlertTriangle, CheckCircle2, Info, X } from 'lucide-react';

type ToastKind = 'success' | 'error' | 'info' | 'warning';

interface Toast {
  id: number;
  kind: ToastKind;
  message: string;
}

interface ToastCtx {
  push: (kind: ToastKind, message: string) => void;
  success: (message: string) => void;
  error: (message: string) => void;
  info: (message: string) => void;
  warning: (message: string) => void;
}

const ToastContext = createContext<ToastCtx | null>(null);

export function useToast(): ToastCtx {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used within <ToastProvider>');
  return ctx;
}

export function ToastProvider({ children }: { children: ReactNode }): JSX.Element {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const push = useCallback((kind: ToastKind, message: string) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, kind, message }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, kind === 'error' ? 8000 : 4500);
  }, []);

  const value = useMemo<ToastCtx>(
    () => ({
      push,
      success: (m) => push('success', m),
      error: (m) => push('error', m),
      info: (m) => push('info', m),
      warning: (m) => push('warning', m),
    }),
    [push]
  );

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed top-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start gap-3 rounded-lg border shadow-md px-4 py-3 text-sm bg-white dark:bg-slate-900 ${
              t.kind === 'success'
                ? 'border-emerald-200 text-emerald-800 dark:border-emerald-500/30 dark:text-emerald-200'
                : t.kind === 'error'
                ? 'border-rose-200 text-rose-800 dark:border-rose-500/30 dark:text-rose-200'
                : t.kind === 'warning'
                ? 'border-amber-200 text-amber-800 dark:border-amber-500/30 dark:text-amber-200'
                : 'border-slate-200 text-slate-800 dark:border-slate-700 dark:text-slate-200'
            }`}
          >
            <div className="mt-0.5">
              {t.kind === 'success' && <CheckCircle2 size={18} className="text-emerald-600 dark:text-emerald-400" />}
              {t.kind === 'error' && <AlertTriangle size={18} className="text-rose-600 dark:text-rose-400" />}
              {t.kind === 'warning' && <AlertTriangle size={18} className="text-amber-600 dark:text-amber-400" />}
              {t.kind === 'info' && <Info size={18} className="text-slate-500 dark:text-slate-400" />}
            </div>
            <div className="flex-1 whitespace-pre-wrap">{t.message}</div>
            <button
              type="button"
              onClick={() => setToasts((prev) => prev.filter((x) => x.id !== t.id))}
              className="text-slate-400 hover:text-slate-700 dark:text-slate-500 dark:hover:text-slate-200"
              aria-label="Fechar"
            >
              <X size={16} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
