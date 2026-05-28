import { useState } from 'react';
import { AlertTriangle, Download, ImageDown, Palette, Sparkles, RefreshCcw } from 'lucide-react';
import type { CreativeVariant, TemplateScore } from '../types';
import { EMPTY_TEMPLATE_SCORE } from '../types';
import { Spinner } from './Spinner';
import { HtmlEditor } from './HtmlEditor';
import { EmailPhoneMock } from './SmsPreview';
import { downloadText } from '../utils';

interface CreativeVariantsProps {
  variants: CreativeVariant[];
  loading: boolean;
  filenamePrefix: string;
  direction: string;
  onDirectionChange: (next: string) => void;
  onGenerate: () => void;
  onUpdateVariantHtml: (index: number, html: string) => void;
  onScoreVariant: (index: number) => Promise<void>;
  scoringIndex: number | null;
  model?: string;
}

export function CreativeVariants({
  variants,
  loading,
  filenamePrefix,
  direction,
  onDirectionChange,
  onGenerate,
  onUpdateVariantHtml,
  onScoreVariant,
  scoringIndex,
  model,
}: CreativeVariantsProps): JSX.Element {
  const [activeIndex, setActiveIndex] = useState(0);

  return (
    <div className="card">
      <div className="card-header">
        <div className="flex items-center gap-2">
          <Palette size={16} className="text-fgv-700 dark:text-fgv-300" />
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">Variações criativas</h3>
        </div>
        <button onClick={onGenerate} disabled={loading} className="btn-primary btn-sm">
          {loading ? <Spinner size={12} /> : <Sparkles size={12} />}
          Gerar 3 variações
        </button>
      </div>
      <div className="card-body space-y-4">
        <p className="text-xs text-slate-500 dark:text-slate-400">
          A IA cria 3 layouts alternativos do corpo do email e gera um header próprio para cada
          variação, usando os headers do catálogo como referência visual. O PNG é salvo em tamanho
          nativo (1536×1024) em <code>api/generated_headers/</code> e exibido no HTML em 600px de
          largura — envie o arquivo para a pasta da FGV antes de produção.
        </p>
        <div>
          <label className="label">Direção criativa (opcional)</label>
          <textarea
            value={direction}
            onChange={(e) => onDirectionChange(e.target.value)}
            rows={3}
            className="input mt-1.5"
            placeholder="Ex: destaque os benefícios do MBA com blocos coloridos e linguagem motivacional"
          />
        </div>

        {variants.length > 0 && (
          <div className="space-y-4">
            <div className="flex gap-1 border-b border-slate-200 dark:border-slate-800">
              {variants.map((v, i) => (
                <button
                  key={i}
                  onClick={() => setActiveIndex(i)}
                  className={`px-3 py-2 text-xs font-medium border-b-2 -mb-px transition-colors ${
                    activeIndex === i
                      ? 'border-fgv-700 text-fgv-700 dark:border-fgv-400 dark:text-fgv-300'
                      : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
                  }`}
                >
                  {v.variant_label}
                </button>
              ))}
            </div>

            {variants[activeIndex] && (
              <VariantBody
                variant={variants[activeIndex]}
                index={activeIndex}
                filenamePrefix={filenamePrefix}
                onUpdateHtml={(html) => onUpdateVariantHtml(activeIndex, html)}
                onScore={() => onScoreVariant(activeIndex)}
                scoring={scoringIndex === activeIndex}
                model={model}
              />
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function VariantBody({
  variant,
  index,
  filenamePrefix,
  onUpdateHtml,
  onScore,
  scoring,
  model,
}: {
  variant: CreativeVariant;
  index: number;
  filenamePrefix: string;
  onUpdateHtml: (html: string) => void;
  onScore: () => Promise<void>;
  scoring: boolean;
  model?: string;
}): JSX.Element {
  const score: TemplateScore = variant.template_score || EMPTY_TEMPLATE_SCORE;
  const status = score.status || 'not_generated';
  const filename = `${filenamePrefix}${variant.variant_index}.html`;
  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-slate-200 bg-slate-50/50 p-4 dark:border-slate-800 dark:bg-slate-800/40">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex-1">
            <div className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">Abordagem</div>
            <div className="text-sm font-semibold text-slate-900 dark:text-slate-100">{variant.approach || variant.variant_label}</div>
          </div>
          {variant.cta_text && (
            <div>
              <div className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">CTA</div>
              <div className="text-sm font-semibold text-fgv-700 dark:text-fgv-300">{variant.cta_text}</div>
            </div>
          )}
          <div className="ml-auto flex items-center gap-3">
            <div className="text-right">
              <div className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">Score</div>
              <div className="text-lg font-bold text-slate-900 dark:text-slate-100">
                {score.total}
                <span className="text-xs text-slate-400 dark:text-slate-500">/{score.max_total}</span>
              </div>
            </div>
            <button onClick={onScore} disabled={scoring} className="btn-secondary btn-sm">
              {scoring ? <Spinner size={12} /> : <RefreshCcw size={12} />}
              Calcular score
            </button>
            <button
              onClick={() => downloadText(filename, variant.html)}
              className="btn-primary btn-sm"
            >
              <Download size={12} />
              Baixar
            </button>
          </div>
        </div>

        {status === 'generated' && score.categories?.length > 0 && (
          <div className="mt-3 grid grid-cols-2 md:grid-cols-5 gap-2">
            {score.categories.map((cat) => (
              <div key={cat.key} className="rounded border border-slate-200 bg-white p-2 dark:border-slate-700 dark:bg-slate-900">
                <div className="text-[10px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  {cat.label}
                </div>
                <div className="mt-0.5 text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {cat.score}/{cat.max}
                </div>
                <div className="progress-track mt-1">
                  <div
                    className="progress-fill"
                    style={{ width: `${cat.max ? (cat.score / cat.max) * 100 : 0}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <VariantHeaderPreview variant={variant} />

      <div className="grid grid-cols-1 xl:grid-cols-[1fr_420px] gap-4">
        <div className="card overflow-hidden">
          <div className="card-header py-3">
            <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">Edição HTML</span>
          </div>
          <HtmlEditor key={`variant_${index}`} value={variant.html} onChange={onUpdateHtml} model={model} />
        </div>
        <div className="card">
          <div className="card-header py-3">
            <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">Preview</span>
          </div>
          <div className="card-body flex justify-center py-6">
            <EmailPhoneMock html={variant.html} />
          </div>
        </div>
      </div>
    </div>
  );
}

function VariantHeaderPreview({ variant }: { variant: CreativeVariant }): JSX.Element | null {
  if (variant.header_error) {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-900/20 dark:text-amber-200">
        <AlertTriangle size={14} />
        <span>
          Não foi possível gerar o header desta variação ({variant.header_error}). A variação manteve
          o header original.
        </span>
      </div>
    );
  }

  if (!variant.header_url) return null;

  const filename = variant.header_filename || 'header.png';
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
      <div className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
        Header gerado
      </div>
      <img
        src={variant.header_url}
        alt={`Header da variação ${variant.variant_index}`}
        className="h-10 w-auto rounded border border-slate-200 dark:border-slate-700"
        style={{ aspectRatio: '1536 / 1024' }}
      />
      <span className="font-mono text-[11px] text-slate-500 dark:text-slate-400">{filename}</span>
      <a
        href={variant.header_url}
        download={filename}
        className="btn-secondary btn-sm ml-auto"
        title="Baixar PNG para enviar à pasta da FGV"
      >
        <ImageDown size={12} />
        Baixar PNG
      </a>
    </div>
  );
}
