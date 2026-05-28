import { useState } from 'react';
import { ArrowRight, ChevronDown, FolderKanban, Quote } from 'lucide-react';
import type { Phase, PhaseStep } from '../types';

interface PhasesOverviewProps {
  phases: Record<string, Phase>;
  orderedKeys: string[];
  onSelect: (phaseKey: string, stepKey: string) => void;
}

function extractPhaseObjective(phase: Phase): string {
  const stepEntries = Object.entries(phase).filter(
    ([k, v]) => k !== 'nome_fase' && v && typeof v === 'object'
  ) as Array<[string, PhaseStep]>;

  if (stepEntries.length === 0) return '';

  const firstStepPrompt = stepEntries[0][1]?.prompt || '';
  if (!firstStepPrompt) return '';

  // Tenta isolar o primeiro parágrafo, ou a primeira frase completa.
  const firstParagraph = firstStepPrompt.split(/\n\s*\n/)[0]?.trim() || firstStepPrompt;
  const sentenceMatch = firstParagraph.match(/^[^.!?\n]+[.!?]/);
  const candidate = (sentenceMatch ? sentenceMatch[0] : firstParagraph).trim();

  if (candidate.length <= 240) return candidate;
  return candidate.slice(0, 237).trimEnd() + '...';
}

export function PhasesOverview({ phases, orderedKeys, onSelect }: PhasesOverviewProps): JSX.Element {
  const [openPhase, setOpenPhase] = useState<string | null>(orderedKeys[0] ?? null);

  function toggle(key: string) {
    setOpenPhase((prev) => (prev === key ? null : key));
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
          Plataforma de validação de conteúdo
        </h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Clique numa fase para abrir e selecione a etapa que deseja editar.
        </p>
      </div>

      <div className="space-y-2">
        {orderedKeys.map((phaseKey) => {
          const phase = phases[phaseKey] || {};
          const phaseName = (phase as { nome_fase?: string }).nome_fase || phaseKey;
          const steps = Object.keys(phase).filter((k) => k !== 'nome_fase');
          const isOpen = openPhase === phaseKey;
          const objective = extractPhaseObjective(phase);

          return (
            <div
              key={phaseKey}
              className="card overflow-hidden transition-shadow data-[open=true]:shadow-card-hover"
              data-open={isOpen}
            >
              <button
                type="button"
                onClick={() => toggle(phaseKey)}
                aria-expanded={isOpen}
                className="flex w-full items-center gap-3 px-5 py-4 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60"
              >
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-fgv-50 text-fgv-700 dark:bg-fgv-500/15 dark:text-fgv-300">
                  <FolderKanban size={16} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                    {phaseName}
                  </div>
                  <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                    {phaseKey} · {steps.length} etapa{steps.length !== 1 && 's'}
                  </div>
                </div>
                <span className="chip-blue hidden sm:inline-flex">
                  {steps.length} etapa{steps.length !== 1 && 's'}
                </span>
                <ChevronDown
                  size={18}
                  className={`text-slate-400 transition-transform dark:text-slate-500 ${
                    isOpen ? 'rotate-180' : ''
                  }`}
                />
              </button>

              <div
                className={`grid transition-[grid-template-rows] duration-300 ease-out ${
                  isOpen ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]'
                }`}
              >
                <div className="overflow-hidden">
                  <div className="space-y-4 border-t border-slate-100 px-5 py-4 dark:border-slate-800">
                    {objective && (
                      <div className="flex gap-2 rounded-md border border-slate-100 bg-slate-50/70 px-3 py-2.5 text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-800/40 dark:text-slate-300">
                        <Quote size={14} className="mt-0.5 shrink-0 text-fgv-500 dark:text-fgv-400" />
                        <div>
                          <div className="mb-0.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                            Objetivo
                          </div>
                          <p className="leading-relaxed">{objective}</p>
                        </div>
                      </div>
                    )}

                    <div>
                      <div className="label mb-2">Etapas</div>
                      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-1.5">
                        {steps.length === 0 && (
                          <p className="text-xs text-slate-400 dark:text-slate-500">
                            Sem etapas configuradas.
                          </p>
                        )}
                        {steps.map((step) => (
                          <button
                            key={step}
                            onClick={() => onSelect(phaseKey, step)}
                            className="group flex items-center justify-between rounded-md border border-slate-100 bg-white px-3 py-2 text-sm text-slate-700 transition-colors hover:border-fgv-200 hover:bg-fgv-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-fgv-500/30 dark:hover:bg-fgv-500/10"
                          >
                            <span className="truncate">{step}</span>
                            <ArrowRight
                              size={14}
                              className="text-slate-300 transition-colors group-hover:text-fgv-700 dark:text-slate-600 dark:group-hover:text-fgv-300"
                            />
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
