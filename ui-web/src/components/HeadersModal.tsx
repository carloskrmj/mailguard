import { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import { listHeaders, type HeaderAsset, type HeaderCategory } from '../api';
import { Spinner } from './Spinner';
import { useToast } from './Toast';

interface HeadersModalProps {
  open: boolean;
  onClose: () => void;
  onPick: (asset: HeaderAsset) => void;
  currentSrc?: string;
}

const TABS: Array<{ key: HeaderCategory; label: string }> = [
  { key: 'mba', label: 'MBA' },
  { key: 'pos', label: 'PÓS' },
];

export function HeadersModal({ open, onClose, onPick, currentSrc }: HeadersModalProps): JSX.Element | null {
  const toast = useToast();
  const [category, setCategory] = useState<HeaderCategory>('mba');
  const [items, setItems] = useState<Record<HeaderCategory, HeaderAsset[] | undefined>>({
    mba: undefined,
    pos: undefined,
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open) return;
    if (items[category] !== undefined) return;

    let cancelled = false;
    setLoading(true);
    listHeaders(category)
      .then((list) => {
        if (cancelled) return;
        setItems((prev) => ({ ...prev, [category]: list }));
      })
      .catch((err) => {
        if (cancelled) return;
        toast.error(err instanceof Error ? err.message : 'Erro ao carregar headers.');
        setItems((prev) => ({ ...prev, [category]: [] }));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [open, category, items, toast]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  const current = items[category];

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Selecionar header"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
      onClick={onClose}
    >
      <div
        className="flex max-h-[85vh] w-full max-w-4xl flex-col overflow-hidden rounded-xl bg-white shadow-2xl dark:bg-slate-900"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3 dark:border-slate-800">
          <div>
            <h2 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
              Selecionar header
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Escolha um arquivo .png para substituir o header do email.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
          >
            <X size={16} />
          </button>
        </div>

        <div className="flex items-center gap-1 border-b border-slate-100 bg-slate-50 px-5 py-2 dark:border-slate-800 dark:bg-slate-800/60">
          {TABS.map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setCategory(tab.key)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                category === tab.key
                  ? 'bg-white text-fgv-700 shadow-sm dark:bg-slate-900 dark:text-fgv-300'
                  : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {loading && current === undefined ? (
            <div className="flex h-40 items-center justify-center text-slate-500 dark:text-slate-400">
              <Spinner size={16} />
              <span className="ml-2 text-xs">Carregando headers...</span>
            </div>
          ) : !current || current.length === 0 ? (
            <div className="flex h-40 items-center justify-center text-xs text-slate-500 dark:text-slate-400">
              Nenhum header encontrado nesta categoria.
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              {current.map((asset) => {
                const active = currentSrc === asset.url;
                return (
                  <button
                    key={asset.url}
                    type="button"
                    onClick={() => {
                      onPick(asset);
                      onClose();
                    }}
                    className={`group flex flex-col overflow-hidden rounded-lg border bg-white text-left transition hover:shadow-md dark:bg-slate-800 ${
                      active
                        ? 'border-fgv-500 ring-2 ring-fgv-500/40'
                        : 'border-slate-200 dark:border-slate-700'
                    }`}
                    title={asset.name}
                  >
                    <div className="flex aspect-[600/180] items-center justify-center bg-slate-50 dark:bg-slate-900">
                      <img
                        src={asset.url}
                        alt={asset.name}
                        loading="lazy"
                        className="h-full w-full object-contain"
                      />
                    </div>
                    <div className="truncate px-2 py-1.5 text-[11px] text-slate-600 dark:text-slate-300">
                      {asset.name}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
