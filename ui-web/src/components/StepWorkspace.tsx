import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  ChevronRight,
  Cloud,
  Code2,
  Download,
  FileUp,
  Lightbulb,
  Mail,
  MessageSquare,
  PlayCircle,
  Sparkles,
} from 'lucide-react';
import type { CreativeVariant, HtmlPayload, Phase, PhaseStep, SmsRules } from '../types';
import { EMPTY_TEMPLATE_SCORE } from '../types';
import { ScorePanel } from './ScorePanel';
import { HtmlEditor } from './HtmlEditor';
import { ChannelsPanel } from './ChannelsPanel';
import { CreativeVariants } from './CreativeVariants';
import { EmailPhoneMock, SmsPhoneMock } from './SmsPreview';
import { SfmcUploadModal } from './SfmcUploadModal';
import { Spinner } from './Spinner';
import { useToast } from './Toast';
import {
  extractSubject,
  generateCreativeVariants,
  generateTemplate,
  getFilenames,
  getSmsPreviewHtml,
  regenerateScore,
  regenerateSms,
} from '../api';
import type { FilenamesResponse } from '../api';
import { downloadText } from '../utils';

interface StepWorkspaceProps {
  phaseKey: string;
  phaseName: string;
  stepKey: string;
  stepPayload: PhaseStep;
  model: string;
  htmlPayload: HtmlPayload | null;
  onUpdatePayload: (next: HtmlPayload) => void;
  creativeVariants: CreativeVariant[];
  creativeDirection: string;
  onUpdateCreativeVariants: (next: CreativeVariant[]) => void;
  onUpdateCreativeDirection: (next: string) => void;
  phases: Record<string, Phase>;
  onBack: () => void;
}

function blankPayload(phaseKey: string, phaseName: string, stepKey: string): HtmlPayload {
  return {
    html: '',
    subject: '',
    content: '',
    title: '',
    cta_text: '',
    phase_key: phaseKey,
    phase_name: phaseName,
    step_key: stepKey,
    sms_text: '',
    sms: {
      text: '',
      char_count: 0,
      max_chars: 160,
      status: 'not_generated',
      source: 'manual_html',
      rules: {},
    },
    template_score: EMPTY_TEMPLATE_SCORE,
    pipeline: {
      stages: [
        { stage: 'email_generation', status: 'not_generated', artifacts: ['html'] },
        { stage: 'sms_adaptation', status: 'not_generated', artifacts: ['sms_text'] },
        { stage: 'template_scoring', status: 'not_generated', artifacts: ['template_score'] },
      ],
      reprocessable: { sms_only: true, score_only: true },
    },
  };
}

function buildScoreInputHash(payload: HtmlPayload): string {
  const data = JSON.stringify({
    title: (payload.title || '').trim(),
    content: (payload.content || '').trim(),
    cta_text: (payload.cta_text || '').trim(),
    html: (payload.html || '').trim(),
  });
  let hash = 0;
  for (let i = 0; i < data.length; i++) {
    hash = (hash * 31 + data.charCodeAt(i)) >>> 0;
  }
  return String(hash);
}

export function StepWorkspace(props: StepWorkspaceProps): JSX.Element {
  const {
    phaseKey,
    phaseName,
    stepKey,
    stepPayload,
    model,
    htmlPayload,
    onUpdatePayload,
    creativeVariants,
    creativeDirection,
    onUpdateCreativeDirection,
    onUpdateCreativeVariants,
    onBack,
  } = props;

  const toast = useToast();
  const [generating, setGenerating] = useState(false);
  const [scoring, setScoring] = useState(false);
  const [regenSms, setRegenSms] = useState(false);
  const [creativeLoading, setCreativeLoading] = useState(false);
  const [variantScoringIndex, setVariantScoringIndex] = useState<number | null>(null);
  const [filenames, setFilenames] = useState<FilenamesResponse>({
    email_filename: 'template.html',
    sms_filename: 'SMS.html',
    creative_filename_prefix: 'CRIATIVO_V',
  });
  const [channel, setChannel] = useState<'email' | 'sms'>('email');

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [promptOpen, setPromptOpen] = useState(false);
  const [sfmcModalOpen, setSfmcModalOpen] = useState(false);

  const payload = htmlPayload ?? blankPayload(phaseKey, phaseName, stepKey);
  const hasContent = Boolean(htmlPayload?.html);

  const [smsText, setSmsText] = useState(payload.sms_text || payload.sms?.text || '');

  useEffect(() => {
    setSmsText(payload.sms_text || payload.sms?.text || '');
  }, [payload.sms_text, payload.sms?.text]);

  // Fetch filenames whenever inputs change
  useEffect(() => {
    let active = true;
    getFilenames({
      phase_key: phaseKey,
      phase_name: phaseName,
      step_key: stepKey,
      uploaded_html_filename: payload.uploaded_html_filename,
    })
      .then((r) => {
        if (active) setFilenames(r);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [phaseKey, phaseName, stepKey, payload.uploaded_html_filename]);

  const currentHash = useMemo(() => buildScoreInputHash(payload), [payload]);
  const scoreHash = payload.template_score?.template_hash || '';
  const scoreStale = !!scoreHash && scoreHash !== currentHash;

  async function handleGenerate() {
    setGenerating(true);
    try {
      const result = await generateTemplate({
        phase_key: phaseKey,
        phase_name: phaseName,
        step_key: stepKey,
        step_prompt: stepPayload.prompt || '',
        model,
        generate_subject: true,
      });
      onUpdatePayload(result);
      toast.success('Email, SMS e score gerados com sucesso.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Erro ao gerar template HTML.');
    } finally {
      setGenerating(false);
    }
  }

  async function handleUploadHtml(file: File) {
    const text = await file.text();
    const subject = await extractSubject(text).catch(() => '');
    const next: HtmlPayload = {
      ...payload,
      html: text,
      subject: subject || 'Assunto não disponível para HTML carregado',
      uploaded_html_filename: file.name,
      template_score: { ...EMPTY_TEMPLATE_SCORE },
    };
    onUpdatePayload(next);
    toast.success('Template HTML carregado com sucesso.');
  }

  async function handleRegenScore() {
    setScoring(true);
    try {
      const score = await regenerateScore(payload, model);
      onUpdatePayload({ ...payload, template_score: score });
      toast.success('Score recalculado com sucesso.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Erro ao recalcular score.');
    } finally {
      setScoring(false);
    }
  }

  async function handleRegenSms() {
    setRegenSms(true);
    try {
      const sms = await regenerateSms(payload, model);
      onUpdatePayload({ ...payload, sms, sms_text: sms.text || '' });
      toast.success('SMS reprocessado com sucesso.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Erro ao reprocessar SMS.');
    } finally {
      setRegenSms(false);
    }
  }

  async function handleDownloadSms() {
    try {
      const previewHtml = await getSmsPreviewHtml(smsText);
      downloadText(filenames.sms_filename, previewHtml, 'text/html');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Erro ao gerar preview do SMS.');
    }
  }

  async function handleGenerateCreatives() {
    setCreativeLoading(true);
    try {
      const score = payload.template_score;
      const variants = await generateCreativeVariants({
        phase_key: phaseKey,
        phase_name: phaseName,
        step_key: stepKey,
        step_payload: stepPayload,
        user_direction: creativeDirection,
        model,
        score_categories: score?.categories ?? [],
        score_justifications: score?.justifications ?? [],
      });
      onUpdateCreativeVariants(variants);
      toast.success('3 variações criativas geradas.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Erro ao gerar variações criativas.');
    } finally {
      setCreativeLoading(false);
    }
  }

  async function handleScoreVariant(index: number) {
    const variant = creativeVariants[index];
    if (!variant) return;
    setVariantScoringIndex(index);
    try {
      const score = await regenerateScore(
        {
          html: variant.html,
          title: stepPayload.titulo || phaseName,
          content: '',
          cta_text: variant.cta_text || '',
        } as Partial<HtmlPayload>,
        model
      );
      const next = creativeVariants.map((v, i) =>
        i === index ? { ...v, template_score: score } : v
      );
      onUpdateCreativeVariants(next);
      toast.success('Score da variação calculado.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Erro ao calcular score.');
    } finally {
      setVariantScoringIndex(null);
    }
  }

  const onHtmlChange = useCallback(
    (html: string) => {
      onUpdatePayload({ ...payload, html });
    },
    [payload, onUpdatePayload]
  );

  const onSmsTextChange = useCallback(
    (text: string) => {
      setSmsText(text);
      onUpdatePayload({
        ...payload,
        sms_text: text,
        sms: { ...payload.sms, text, source: 'manual_edit' },
      });
    },
    [payload, onUpdatePayload]
  );

  const onSmsAnalysis = useCallback(
    (analysis: { char_count: number; rules: SmsRules }) => {
      if (
        payload.sms?.char_count === analysis.char_count &&
        JSON.stringify(payload.sms?.rules || {}) === JSON.stringify(analysis.rules)
      ) {
        return;
      }
      onUpdatePayload({
        ...payload,
        sms: {
          ...payload.sms,
          char_count: analysis.char_count,
          rules: analysis.rules,
        },
      });
    },
    [payload, onUpdatePayload]
  );

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center gap-2 text-sm text-slate-500 dark:text-slate-400">
        <button
          type="button"
          onClick={onBack}
          className="btn-secondary btn-sm"
          title="Voltar para a lista de fases"
        >
          <ArrowLeft size={14} />
          Voltar
        </button>
        <span className="font-medium text-slate-700 dark:text-slate-200">{phaseName}</span>
        <ChevronRight size={14} />
        <span className="font-semibold text-slate-900 dark:text-slate-100">{stepKey}</span>
      </div>

      {/* 1. Generation */}
      <div className="card">
        <div className="card-header">
          <div className="flex items-center gap-2">
            <PlayCircle size={16} className="text-fgv-700 dark:text-fgv-300" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">1. Geração e entrada</h3>
          </div>
          <button onClick={() => setPromptOpen((v) => !v)} className="btn-ghost btn-sm">
            <Lightbulb size={12} />
            {promptOpen ? 'Ocultar prompt' : 'Ver prompt da etapa'}
          </button>
        </div>
        <div className="card-body space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <button onClick={handleGenerate} disabled={generating} className="btn-primary">
              {generating ? <Spinner size={14} /> : <Sparkles size={14} />}
              Gerar template HTML desta etapa
            </button>

            <input
              ref={fileInputRef}
              type="file"
              accept=".html,.htm"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleUploadHtml(f);
                if (fileInputRef.current) fileInputRef.current.value = '';
              }}
            />
            <button onClick={() => fileInputRef.current?.click()} className="btn-secondary">
              <FileUp size={14} />
              Carregar HTML
            </button>

            {payload.uploaded_html_filename && (
              <span className="chip-blue">{payload.uploaded_html_filename}</span>
            )}
            {payload.subject && (
              <span className="text-xs text-slate-500 truncate max-w-md dark:text-slate-400">
                <span className="font-medium text-slate-600 dark:text-slate-300">Assunto:</span> {payload.subject}
              </span>
            )}
          </div>

          {promptOpen && (
            <pre className="overflow-auto rounded-md border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-700 max-h-72 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300">
              {stepPayload.prompt || '(sem prompt definido)'}
            </pre>
          )}
        </div>
      </div>

      {hasContent && (
        <>
          {/* 2. Score */}
          <ScorePanel
            score={payload.template_score || EMPTY_TEMPLATE_SCORE}
            stale={scoreStale}
            loading={scoring}
            onRegenerate={handleRegenScore}
          />

          {/* 3. Edit + preview */}
          <div className="grid grid-cols-1 xl:grid-cols-[1fr_420px] gap-4">
            {/* Left: editor */}
            <div className="card overflow-hidden">
              <div className="card-header">
                <div className="flex items-center gap-2">
                  <Code2 size={16} className="text-fgv-700 dark:text-fgv-300" />
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    3. Edição e Canais
                  </h3>
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex gap-1 rounded-lg bg-slate-100 p-1 dark:bg-slate-800">
                    <button
                      type="button"
                      onClick={() => setChannel('email')}
                      className={`flex items-center gap-1.5 rounded-md px-3 py-0.5 text-sm font-medium transition-colors ${
                        channel === 'email'
                          ? 'bg-white text-fgv-700 shadow-sm dark:bg-slate-900 dark:text-fgv-300'
                          : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
                      }`}
                    >
                      <Mail size={14} />
                      Email
                    </button>
                    <button
                      type="button"
                      onClick={() => setChannel('sms')}
                      className={`flex items-center gap-1.5 rounded-md px-3 py-0.5 text-sm font-medium transition-colors ${
                        channel === 'sms'
                          ? 'bg-white text-fgv-700 shadow-sm dark:bg-slate-900 dark:text-fgv-300'
                          : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
                      }`}
                    >
                      <MessageSquare size={14} />
                      SMS
                    </button>
                  </div>
                  {channel === 'email' ? (
                    <>
                      <button
                        type="button"
                        onClick={() => setSfmcModalOpen(true)}
                        className="btn-secondary btn-sm"
                        title="Enviar este HTML para uma pasta do Salesforce Marketing Cloud"
                      >
                        <Cloud size={14} />
                        Upload Salesforce
                      </button>
                      <button
                        type="button"
                        onClick={() => downloadText(filenames.email_filename, payload.html)}
                        className="btn-primary btn-sm"
                        title={filenames.email_filename}
                      >
                        <Download size={14} />
                        Baixar HTML
                      </button>
                    </>
                  ) : (
                    <button
                      type="button"
                      onClick={handleDownloadSms}
                      className="btn-secondary btn-sm"
                      title={filenames.sms_filename}
                    >
                      <Download size={14} />
                      Baixar SMS
                    </button>
                  )}
                </div>
              </div>
              {channel === 'email' ? (
                <HtmlEditor
                  key={`${phaseKey}_${stepKey}`}
                  value={payload.html}
                  onChange={onHtmlChange}
                  model={model}
                />
              ) : (
                <div className="card-body">
                  <ChannelsPanel
                    payload={payload}
                    smsText={smsText}
                    onSmsTextChange={onSmsTextChange}
                    onSmsAnalysis={onSmsAnalysis}
                    onRegenerateSms={handleRegenSms}
                    smsRegenLoading={regenSms}
                  />
                </div>
              )}
            </div>

            {/* Right: phone preview */}
            <div className="card">
              <div className="card-header py-3">
                <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">
                  Preview
                </span>
              </div>
              <div className="card-body flex justify-center py-6">
                {channel === 'email' ? (
                  <EmailPhoneMock html={payload.html} subject={payload.subject} />
                ) : (
                  <SmsPhoneMock text={smsText} />
                )}
              </div>
            </div>
          </div>

          {/* 4. Creative variants */}
          <CreativeVariants
            variants={creativeVariants}
            loading={creativeLoading}
            filenamePrefix={filenames.creative_filename_prefix}
            direction={creativeDirection}
            onDirectionChange={onUpdateCreativeDirection}
            onGenerate={handleGenerateCreatives}
            onUpdateVariantHtml={(idx, html) => {
              const next = creativeVariants.map((v, i) => (i === idx ? { ...v, html } : v));
              onUpdateCreativeVariants(next);
            }}
            onScoreVariant={handleScoreVariant}
            scoringIndex={variantScoringIndex}
            model={model}
          />
        </>
      )}

      {!hasContent && (
        <div className="card">
          <div className="card-body text-center py-10">
            <Sparkles size={28} className="mx-auto text-fgv-300 dark:text-fgv-500" />
            <h4 className="mt-3 text-sm font-semibold text-slate-700 dark:text-slate-200">
              Nenhum HTML gerado para esta etapa.
            </h4>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Clique em <strong>Gerar template HTML</strong> ou carregue um arquivo HTML existente.
            </p>
          </div>
        </div>
      )}

      <SfmcUploadModal
        open={sfmcModalOpen}
        onClose={() => setSfmcModalOpen(false)}
        html={payload.html}
        defaultAssetName={filenames.email_filename.replace(/\.html?$/i, '')}
        defaultSubjectLine={payload.subject}
      />
    </div>
  );
}
