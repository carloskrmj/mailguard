import { useCallback, useEffect, useMemo, useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { PhasesOverview } from './components/PhasesOverview';
import { StepWorkspace } from './components/StepWorkspace';
import { ToastProvider, useToast } from './components/Toast';
import { ThemeProvider } from './components/Theme';
import { LoadingOverlay } from './components/Spinner';
import { getPhases, uploadDocx } from './api';
import type {
  CreativeVariant,
  HtmlPayload,
  Phase,
  PhasesResult,
  PhaseStep,
} from './types';
import { comparePhases } from './utils';

// Configuração fixa do app. Para trocar o modelo OpenAI, edite o valor abaixo
// (ver README — "Configuração fixa").
const MODEL = 'gpt-4.1-mini';

function AppShell(): JSX.Element {
  const toast = useToast();
  const [phases, setPhases] = useState<Record<string, Phase>>({});
  const [orderedKeys, setOrderedKeys] = useState<string[]>([]);
  const [_result, setResult] = useState<PhasesResult | null>(null);
  const [selectedPhase, setSelectedPhase] = useState<string | null>(null);
  const [selectedStep, setSelectedStep] = useState<string | null>(null);
  const [loadingPhases, setLoadingPhases] = useState(true);
  const [activeTab, setActiveTab] = useState<'ide' | 'mestradao'>('ide');

  // Per-step payloads (mirrors Streamlit st.session_state['generated_html_payloads'])
  const [payloads, setPayloads] = useState<Record<string, HtmlPayload>>({});
  const [creativeVariants, setCreativeVariants] = useState<Record<string, CreativeVariant[]>>({});
  const [creativeDirections, setCreativeDirections] = useState<Record<string, string>>({});

  const selectedKey = selectedPhase && selectedStep ? `${selectedPhase}::${selectedStep}` : null;

  useEffect(() => {
    getPhases()
      .then((res) => {
        setResult(res.result);
        setPhases(res.phases);
        setOrderedKeys(res.ordered_phase_keys);
      })
      .catch(() => undefined)
      .finally(() => setLoadingPhases(false));
  }, []);

  const handleUploadDocx = useCallback(
    async (file: File) => {
      try {
        const res = await uploadDocx(file, MODEL);
        setResult(res.result);
        setPhases(res.phases);
        setOrderedKeys(res.ordered_phase_keys);
        setSelectedPhase(null);
        setSelectedStep(null);
        setPayloads({});
        setCreativeVariants({});
        setCreativeDirections({});
        toast.success('Fases geradas e salvas com sucesso.');
      } catch (err) {
        toast.error(err instanceof Error ? err.message : 'Erro ao gerar fases.');
      }
    },
    [toast]
  );

  const handleSelect = useCallback((phaseKey: string, stepKey: string) => {
    setSelectedPhase(phaseKey);
    setSelectedStep(stepKey);
  }, []);

  const currentPayload = selectedKey ? payloads[selectedKey] ?? null : null;
  const currentVariants = selectedKey ? creativeVariants[selectedKey] ?? [] : [];
  const currentDirection = selectedKey ? creativeDirections[selectedKey] ?? '' : '';

  const stepPayload: PhaseStep | null = useMemo(() => {
    if (!selectedPhase || !selectedStep) return null;
    const phase = phases[selectedPhase];
    if (!phase) return null;
    const step = (phase as Phase)[selectedStep];
    if (!step || typeof step !== 'object') return null;
    return step as PhaseStep;
  }, [phases, selectedPhase, selectedStep]);

  const phaseName = selectedPhase
    ? (phases[selectedPhase] as Phase | undefined)?.nome_fase || selectedPhase
    : '';

  const sortedKeys = useMemo(() => [...orderedKeys].sort(comparePhases), [orderedKeys]);

  return (
    <div className="flex h-full w-full overflow-hidden bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar
        phases={phases}
        orderedKeys={sortedKeys}
        selectedPhase={selectedPhase}
        selectedStep={selectedStep}
        onSelect={handleSelect}
      />

      <div className="flex flex-1 flex-col overflow-hidden">
        <TopBar onUploadDocx={handleUploadDocx} model={MODEL} />

        <div className="flex items-center gap-1 border-b border-slate-200 bg-white px-6 dark:border-slate-800 dark:bg-slate-900">
          <TabButton active={activeTab === 'ide'} onClick={() => setActiveTab('ide')}>
            Régua IDE
          </TabButton>
          <TabButton active={activeTab === 'mestradao'} onClick={() => setActiveTab('mestradao')}>
            Mestradão
          </TabButton>
        </div>

        <main className="relative flex-1 overflow-y-auto p-6">
          {loadingPhases && <LoadingOverlay label="Carregando fases..." />}

          {activeTab === 'ide' && (
            <>
              {sortedKeys.length === 0 ? (
                <EmptyState />
              ) : selectedKey && stepPayload && selectedPhase && selectedStep ? (
                <StepWorkspace
                  phaseKey={selectedPhase}
                  phaseName={phaseName}
                  stepKey={selectedStep}
                  stepPayload={stepPayload}
                  model={MODEL}
                  htmlPayload={currentPayload}
                  onUpdatePayload={(next) =>
                    setPayloads((prev) => ({ ...prev, [selectedKey]: next }))
                  }
                  creativeVariants={currentVariants}
                  creativeDirection={currentDirection}
                  onUpdateCreativeVariants={(next) =>
                    setCreativeVariants((prev) => ({ ...prev, [selectedKey]: next }))
                  }
                  onUpdateCreativeDirection={(next) =>
                    setCreativeDirections((prev) => ({ ...prev, [selectedKey]: next }))
                  }
                  phases={phases}
                  onBack={() => {
                    setSelectedPhase(null);
                    setSelectedStep(null);
                  }}
                />
              ) : (
                <PhasesOverview
                  phases={phases}
                  orderedKeys={sortedKeys}
                  onSelect={handleSelect}
                />
              )}
            </>
          )}

          {activeTab === 'mestradao' && (
            <div className="card">
              <div className="card-body text-center py-12 text-sm text-slate-500 dark:text-slate-400">
                Conteúdo do Mestradão em breve.
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

function TabButton({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}): JSX.Element {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`px-4 py-3 text-sm font-medium border-b-2 -mb-px transition-colors ${
        active
          ? 'border-fgv-700 text-fgv-700 dark:border-fgv-400 dark:text-fgv-300'
          : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
      }`}
    >
      {children}
    </button>
  );
}

function EmptyState(): JSX.Element {
  return (
    <div className="card">
      <div className="card-body text-center py-16">
        <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Nenhuma fase carregada ainda.</h2>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          Envie um arquivo <strong>.docx</strong> em <strong>Gerar novas fases</strong> para iniciar a
          régua.
        </p>
      </div>
    </div>
  );
}

export default function App(): JSX.Element {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AppShell />
      </ToastProvider>
    </ThemeProvider>
  );
}
