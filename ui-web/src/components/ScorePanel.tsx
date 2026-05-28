import { Award, RefreshCcw, AlertTriangle, Info, BookOpen } from 'lucide-react';
import type { TemplateScore } from '../types';
import { Spinner } from './Spinner';

interface ScorePanelProps {
  score: TemplateScore;
  stale: boolean;
  loading: boolean;
  onRegenerate: () => void;
}

export function ScorePanel({ score, stale, loading, onRegenerate }: ScorePanelProps): JSX.Element {
  const status = score.status || 'not_generated';
  return (
    <div className="card">
      <div className="card-header">
        <div className="flex items-center gap-2">
          <Award size={16} className="text-fgv-700 dark:text-fgv-300" />
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">Avaliação do template</h3>
        </div>
        <button onClick={onRegenerate} disabled={loading} className="btn-secondary btn-sm">
          {loading ? <Spinner size={12} /> : <RefreshCcw size={12} />}
          Recalcular score
        </button>
      </div>

      <div className="card-body grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-5">
        <div className="grid grid-cols-2 lg:grid-cols-1 gap-3">
          <ScoreBigCard label="Score total" value={`${score.total} / ${score.max_total}`} />
          <ScoreBigCard label="Percentual" value={`${score.percentage}%`} />
          {score.evaluated_at && (
            <div className="lg:col-span-1 col-span-2 text-[11px] text-slate-500 dark:text-slate-400">
              Avaliado em: {score.evaluated_at}
              {score.model && <> · {score.model}</>}
            </div>
          )}
        </div>

        <div className="space-y-3">
          {status === 'error' && (
            <Banner kind="error">
              Falha ao gerar score: {score.error || 'erro desconhecido'}
            </Banner>
          )}
          {status === 'not_generated' && (
            <Banner kind="info">Score ainda não foi gerado para este template.</Banner>
          )}
          {stale && (
            <Banner kind="warning">
              Score desatualizado em relação ao HTML atual. Recalcule para refletir as últimas
              edições.
            </Banner>
          )}

          <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
            {score.categories.map((cat) => (
              <div key={cat.key} className="rounded-md border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  {cat.label}
                </div>
                <div className="mt-1 text-lg font-semibold text-slate-900 dark:text-slate-100">
                  {cat.score}
                  <span className="text-xs text-slate-400 dark:text-slate-500">/{cat.max}</span>
                </div>
                <div className="progress-track mt-1.5">
                  <div
                    className="progress-fill"
                    style={{ width: `${cat.max ? (cat.score / cat.max) * 100 : 0}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          {score.knowledge && (
            <div className="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
              <BookOpen size={12} />
              Base de evidência: {score.knowledge.local_pdf_count ?? 0} PDF(s) local(is)
              {score.knowledge.fallback_articles_used ? ' (com fallback em artigos)' : ' (sem fallback web)'}
            </div>
          )}

          {(score.justifications?.length ?? 0) > 0 && (
            <details className="rounded-md border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
              <summary className="cursor-pointer select-none px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:text-slate-200 dark:hover:bg-slate-800">
                Justificativas e evidências ({score.justifications!.length})
              </summary>
              <div className="space-y-3 p-3">
                {score.justifications!.map((j, i) => (
                  <div key={i} className="rounded-md border border-slate-100 bg-slate-50/50 p-3 dark:border-slate-800 dark:bg-slate-800/40">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-fgv-700 dark:text-fgv-300">
                      {j.category_key}
                    </div>
                    {j.reason && (
                      <p className="mt-1 text-sm text-slate-700 whitespace-pre-wrap dark:text-slate-300">{j.reason}</p>
                    )}
                    {(j.evidence?.length ?? 0) > 0 && (
                      <ul className="mt-2 space-y-1.5">
                        {j.evidence!.map((ev, k) => (
                          <li key={k} className="text-xs text-slate-600 dark:text-slate-400">
                            <strong>{ev.source || 'fonte não informada'}</strong>
                            {ev.source_type && <span className="ml-1 text-slate-400 dark:text-slate-500">[{ev.source_type}]</span>}
                            {ev.page && <span className="ml-1 text-slate-400 dark:text-slate-500">p.{ev.page}</span>}
                            {ev.snippet && <div className="mt-0.5 italic text-slate-500 dark:text-slate-400">{ev.snippet}</div>}
                            {ev.url && (
                              <a
                                href={ev.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-fgv-500 hover:underline dark:text-fgv-300"
                              >
                                {ev.url}
                              </a>
                            )}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            </details>
          )}
        </div>
      </div>
    </div>
  );
}

function ScoreBigCard({ label, value }: { label: string; value: string }): JSX.Element {
  return (
    <div className="rounded-lg border border-slate-200 bg-gradient-to-br from-white to-slate-50 px-4 py-4 dark:border-slate-800 dark:from-slate-900 dark:to-slate-800/60">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
        {label}
      </div>
      <div className="mt-1 text-2xl font-bold text-fgv-700 dark:text-fgv-300">{value}</div>
    </div>
  );
}

function Banner({
  kind,
  children,
}: {
  kind: 'info' | 'warning' | 'error';
  children: React.ReactNode;
}): JSX.Element {
  const styles =
    kind === 'error'
      ? 'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200'
      : kind === 'warning'
      ? 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200'
      : 'border-slate-200 bg-slate-50 text-slate-700 dark:border-slate-700 dark:bg-slate-800/50 dark:text-slate-300';
  const Icon = kind === 'error' ? AlertTriangle : kind === 'warning' ? AlertTriangle : Info;
  return (
    <div className={`flex items-start gap-2 rounded-md border px-3 py-2 text-xs ${styles}`}>
      <Icon size={14} className="mt-0.5" />
      <div className="flex-1">{children}</div>
    </div>
  );
}
