import { useEffect, useMemo } from 'react';
import { AlertTriangle, RefreshCcw, Send } from 'lucide-react';
import type { HtmlPayload, SmsPayload, SmsRules } from '../types';
import { Spinner } from './Spinner';

interface ChannelsPanelProps {
  payload: HtmlPayload;
  smsText: string;
  onSmsTextChange: (next: string) => void;
  onSmsAnalysis: (analysis: { char_count: number; rules: SmsRules }) => void;
  onRegenerateSms: () => Promise<void>;
  smsRegenLoading: boolean;
}

function buildSmsValidations(rules: SmsRules): string[] {
  const out: string[] = [];
  if (!rules.starts_with_prefix) out.push('O SMS precisa começar com "FGV: ".');
  if (!rules.ends_with_optout) out.push('O SMS precisa terminar com "(p/ sair envie ENCERRAR)".');
  if (rules.has_accents) out.push('Remova acentos e cedilha do SMS.');
  if (!rules.contains_only_allowed_variables)
    out.push('Use apenas variáveis permitidas no SMS.');
  if (!rules.contains_link_tag) out.push('Inclua a variável obrigatória %%LinkSMS%% no SMS.');
  if (!rules.within_total_limit) out.push('SMS acima do limite configurado.');
  return out;
}

function analyzeLocally(text: string): { char_count: number; rules: SmsRules } {
  const PREFIX = 'FGV: ';
  const OPTOUT = '(p/ sair envie ENCERRAR)';
  const LINK = '%%LinkSMS%%';
  const ALLOWED_VARS = [
    'Nome',
    'NomeCurso',
    'DataEntrevistaTexto',
    'HoraEntrevista',
    'LocalEntrevista',
    'InicioTurmaTexto',
    'DataFimOfertaTexto',
    'HashEntrevista',
    'LinkProcesso',
    'UrlPrograma',
    'LinkSMS',
  ];
  const t = text || '';
  const char_count = t.length;
  const starts_with_prefix = t.startsWith(PREFIX);
  const ends_with_optout = t.trim().endsWith(OPTOUT);
  const has_accents = /[áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ]/.test(t);
  const tokens = Array.from(t.matchAll(/%%([A-Za-z]+)%%/g)).map((m) => m[1]);
  const contains_only_allowed_variables = tokens.every((tok) => ALLOWED_VARS.includes(tok));
  const contains_link_tag = t.includes(LINK);
  const body_budget = 130;
  const body_text_budget_if_link = 109;
  const within_total_limit = char_count <= 160;
  const body_estimated_chars = Math.max(0, char_count - (contains_link_tag ? LINK.length : 0));
  return {
    char_count,
    rules: {
      starts_with_prefix,
      ends_with_optout,
      has_accents,
      contains_only_allowed_variables,
      contains_link_tag,
      within_total_limit,
      body_estimated_chars,
      body_budget,
      body_text_budget_if_link,
    },
  };
}

export function ChannelsPanel({
  payload,
  smsText,
  onSmsTextChange,
  onSmsAnalysis,
  onRegenerateSms,
  smsRegenLoading,
}: ChannelsPanelProps): JSX.Element {
  const smsPayload: SmsPayload | undefined = payload.sms;
  const analysis = useMemo(() => analyzeLocally(smsText), [smsText]);
  const validations = useMemo(() => buildSmsValidations(analysis.rules), [analysis]);
  const maxChars = smsPayload?.max_chars ?? 160;

  useEffect(() => {
    onSmsAnalysis(analysis);
  }, [analysis, onSmsAnalysis]);

  return (
    <div className="flex flex-col gap-3">
      <textarea
        value={smsText}
        onChange={(e) => onSmsTextChange(e.target.value)}
        rows={10}
        className="input font-mono text-xs leading-relaxed"
        placeholder="FGV: ..."
      />
      <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
        <span>
          {analysis.char_count} / {maxChars} caracteres
        </span>
        <span>
          Corpo: {analysis.rules.body_estimated_chars ?? 0} / {analysis.rules.body_budget ?? 130}
          {analysis.rules.contains_link_tag && (
            <> · com %%LinkSMS%%: {analysis.rules.body_text_budget_if_link ?? 109}</>
          )}
        </span>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={onRegenerateSms}
          disabled={smsRegenLoading}
          className="btn-secondary btn-sm"
        >
          {smsRegenLoading ? <Spinner size={12} /> : <RefreshCcw size={12} />}
          Reprocessar SMS
        </button>
        {smsPayload?.source && (
          <span className="chip">
            <Send size={11} />
            fonte: {smsPayload.source}
          </span>
        )}
      </div>
      {validations.length > 0 && (
        <div className="space-y-1.5">
          {validations.map((msg, i) => (
            <div
              key={i}
              className="flex items-start gap-2 rounded-md border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
            >
              <AlertTriangle size={12} className="mt-0.5" />
              {msg}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
