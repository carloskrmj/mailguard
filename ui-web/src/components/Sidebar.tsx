import { useEffect, useState } from 'react';
import { ChevronDown, Layers } from 'lucide-react';
import { classNames } from '../utils';
import type { Phase } from '../types';

interface SidebarProps {
  phases: Record<string, Phase>;
  orderedKeys: string[];
  selectedPhase: string | null;
  selectedStep: string | null;
  onSelect: (phaseKey: string, stepKey: string) => void;
}

export function Sidebar({
  phases,
  orderedKeys,
  selectedPhase,
  selectedStep,
  onSelect,
}: SidebarProps): JSX.Element {
  return (
    <aside className="flex h-full w-72 flex-col border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="border-b border-slate-100 px-5 py-5 dark:border-slate-800">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-12 w-full items-center justify-center rounded-md bg-white px-3 dark:bg-slate-100">
            <img
              src="/midia.png"
              alt="FGV DICOM"
              className="max-h-8 w-auto object-contain"
            />
          </div>
          <h1 className="mt-3 text-xl font-bold tracking-tight text-fgv-700 dark:text-fgv-300">
            MailGuard
          </h1>
          <p className="mt-0.5 text-[11px] font-medium uppercase tracking-wider text-slate-400 dark:text-slate-500">
            Régua CRM · FGV DICOM
          </p>
          <p className="mt-2 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
            Produção e validação de réguas de email e SMS com IA.
          </p>
        </div>
      </div>

      <div className="px-5 py-3 border-b border-slate-100 dark:border-slate-800">
        <div className="flex items-center gap-2 text-slate-700 dark:text-slate-200">
          <Layers size={16} className="text-fgv-700 dark:text-fgv-300" />
          <h3 className="text-sm font-semibold">Fases</h3>
          {orderedKeys.length > 0 && (
            <span className="chip-blue ml-auto">{orderedKeys.length}</span>
          )}
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-1">
        {orderedKeys.length === 0 && (
          <div className="px-3 py-6 text-center text-xs text-slate-500 dark:text-slate-400">
            Faça upload de um <strong>.docx</strong> para gerar as fases.
          </div>
        )}
        <PhaseAccordion
          phases={phases}
          orderedKeys={orderedKeys}
          selectedPhase={selectedPhase}
          selectedStep={selectedStep}
          onSelect={onSelect}
        />
      </nav>
    </aside>
  );
}

interface PhaseAccordionProps {
  phases: Record<string, Phase>;
  orderedKeys: string[];
  selectedPhase: string | null;
  selectedStep: string | null;
  onSelect: (phaseKey: string, stepKey: string) => void;
}

function PhaseAccordion({
  phases,
  orderedKeys,
  selectedPhase,
  selectedStep,
  onSelect,
}: PhaseAccordionProps): JSX.Element {
  // Uma fase aberta por vez. Inicia abrindo a do step selecionado, ou a primeira.
  const [openPhase, setOpenPhase] = useState<string | null>(
    selectedPhase ?? orderedKeys[0] ?? null
  );

  // Se um step for selecionado fora (ex.: clicando no PhasesOverview), expande automaticamente a fase dele.
  useEffect(() => {
    if (selectedPhase && selectedPhase !== openPhase) {
      setOpenPhase(selectedPhase);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedPhase, selectedStep]);

  return (
    <>
      {orderedKeys.map((phaseKey) => {
        const phase = phases[phaseKey] || {};
        const phaseName = (phase as { nome_fase?: string }).nome_fase || phaseKey;
        const steps = Object.keys(phase).filter((k) => k !== 'nome_fase');
        const isActivePhase = selectedPhase === phaseKey;
        const isOpen = openPhase === phaseKey;

        return (
          <div key={phaseKey} className="rounded-md">
            <button
              type="button"
              onClick={() => setOpenPhase(isOpen ? null : phaseKey)}
              aria-expanded={isOpen}
              className={classNames(
                'flex w-full items-center gap-2 rounded-md px-3 py-2 text-xs font-semibold uppercase tracking-wide transition-colors',
                isActivePhase
                  ? 'text-fgv-700 dark:text-fgv-300'
                  : 'text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200',
                isOpen ? 'bg-slate-50 dark:bg-slate-800/60' : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'
              )}
            >
              <ChevronDown
                size={12}
                className={classNames(
                  'shrink-0 transition-transform',
                  isOpen ? 'rotate-0' : '-rotate-90'
                )}
              />
              <span className="truncate flex-1 text-left">{phaseName}</span>
              <span
                className={classNames(
                  'rounded-full px-1.5 text-[10px] font-semibold',
                  isActivePhase
                    ? 'bg-fgv-100 text-fgv-700 dark:bg-fgv-500/20 dark:text-fgv-200'
                    : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
                )}
              >
                {steps.length}
              </span>
            </button>

            <div
              className={classNames(
                'grid transition-[grid-template-rows] duration-200 ease-out',
                isOpen ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]'
              )}
            >
              <div className="overflow-hidden">
                <div className="ml-2 mt-1 space-y-0.5 border-l border-slate-100 pl-2 dark:border-slate-800">
                  {steps.length === 0 && (
                    <div className="px-3 py-1 text-[11px] italic text-slate-400 dark:text-slate-500">
                      Sem etapas.
                    </div>
                  )}
                  {steps.map((stepKey) => {
                    const active = isActivePhase && selectedStep === stepKey;
                    return (
                      <button
                        key={stepKey}
                        onClick={() => onSelect(phaseKey, stepKey)}
                        className={classNames(
                          'block w-full truncate rounded-md px-3 py-1.5 text-left text-sm transition-colors',
                          active
                            ? 'bg-fgv-700 text-white shadow-sm dark:bg-fgv-500 dark:text-slate-950'
                            : 'text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
                        )}
                      >
                        {stepKey}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        );
      })}
    </>
  );
}
