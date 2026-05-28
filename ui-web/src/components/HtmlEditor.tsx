import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Image as ImageIcon,
  Maximize2,
  Minimize2,
  Search,
  RotateCcw,
  Type,
  Code2,
  Pilcrow,
  Save,
  Wand2,
} from 'lucide-react';
import { RichTextEditor } from './RichTextEditor';
import { Spinner } from './Spinner';
import { useToast } from './Toast';
import { fixHtml, type HeaderAsset } from '../api';
import { HeadersModal } from './HeadersModal';

interface HtmlEditorProps {
  value: string;
  onChange: (next: string) => void;
  model?: string;
}

type Mode = 'rich' | 'html';

function normalizeHtml(html: string): string {
  return html.replace(/\r\n/g, '\n').replace(/\t/g, '  ');
}

function compactHtml(html: string): string {
  return html
    .replace(/>\s+</g, '><')
    .replace(/\n+/g, '\n')
    .replace(/[ \t]+\n/g, '\n')
    .trim();
}

const HEADER_IMG_REGEX = /<img\b([^>]*\balt\s*=\s*["']header["'][^>]*)>/i;

function findHeaderImgSrc(html: string): string | null {
  const tagMatch = html.match(HEADER_IMG_REGEX);
  if (!tagMatch) return null;
  const srcMatch = tagMatch[1].match(/\bsrc\s*=\s*["']([^"']*)["']/i);
  return srcMatch ? srcMatch[1] : null;
}

function replaceHeaderImgSrc(html: string, newSrc: string): { html: string; replaced: boolean } {
  let replaced = false;
  const next = html.replace(HEADER_IMG_REGEX, (_match, attrs: string) => {
    if (/\bsrc\s*=\s*["'][^"']*["']/i.test(attrs)) {
      replaced = true;
      const updated = attrs.replace(/\bsrc\s*=\s*["'][^"']*["']/i, `src="${newSrc}"`);
      return `<img${updated}>`;
    }
    replaced = true;
    return `<img src="${newSrc}"${attrs}>`;
  });
  return { html: next, replaced };
}

export function HtmlEditor({ value, onChange, model }: HtmlEditorProps): JSX.Element {
  const toast = useToast();
  const [mode, setMode] = useState<Mode>('rich');
  const [original] = useState(value);
  const [pendingHtml, setPendingHtml] = useState(value);
  const [fixing, setFixing] = useState(false);
  const [headersOpen, setHeadersOpen] = useState(false);

  const currentHeaderSrc = useMemo(() => findHeaderImgSrc(pendingHtml), [pendingHtml]);

  // Reconcile com mudanças externas (ex.: gerar template novamente, upload de HTML)
  useEffect(() => {
    setPendingHtml(value);
  }, [value]);

  const dirty = pendingHtml !== value;

  function handleSave() {
    if (!dirty) return;
    onChange(pendingHtml);
  }

  function handleRevert() {
    setPendingHtml(original);
    onChange(original);
  }

  function handlePickHeader(asset: HeaderAsset) {
    const { html, replaced } = replaceHeaderImgSrc(pendingHtml, asset.url);
    if (!replaced) {
      toast.warning('Não foi encontrado um <img alt="header"> no HTML atual.');
      return;
    }
    setPendingHtml(html);
    toast.success(`Header atualizado para ${asset.name}. Clique em Salvar para confirmar.`);
  }

  async function handleFixHtml() {
    if (!pendingHtml.trim()) {
      toast.warning('Não há HTML para corrigir.');
      return;
    }
    setFixing(true);
    try {
      const fixed = await fixHtml(pendingHtml, model || 'gpt-4.1-mini');
      if (fixed === pendingHtml) {
        toast.info('Nenhum problema de tag detectado.');
      } else {
        setPendingHtml(fixed);
        toast.success('Tags corrigidas. Revise no preview e clique em Salvar.');
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Erro ao corrigir HTML.');
    } finally {
      setFixing(false);
    }
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-3 py-2 dark:border-slate-800">
        <div className="flex gap-1 rounded-lg bg-slate-100 p-1 dark:bg-slate-800">
          <ModeTab active={mode === 'rich'} onClick={() => setMode('rich')}>
            <Pilcrow size={12} />
            Rich Text
          </ModeTab>
          <ModeTab active={mode === 'html'} onClick={() => setMode('html')}>
            <Code2 size={12} />
            HTML
          </ModeTab>
        </div>
        <button
          type="button"
          onClick={handleFixHtml}
          disabled={fixing}
          title="Audita o HTML e normaliza tags <p>, fontes e estruturas inconsistentes"
          className="btn-secondary btn-sm"
        >
          {fixing ? <Spinner size={12} /> : <Wand2 size={12} />}
          {fixing ? 'Corrigindo...' : 'Corrigir tags HTML'}
        </button>
        <button
          type="button"
          onClick={handleRevert}
          title="Reverter para o HTML original"
          className="btn-ghost btn-sm"
        >
          <RotateCcw size={12} />
          Reverter
        </button>
        <button
          type="button"
          onClick={() => setHeadersOpen(true)}
          title="Trocar a imagem do header"
          className="btn-secondary btn-sm"
        >
          <ImageIcon size={12} />
          Headers
        </button>
        {dirty && (
          <span className="chip-amber ml-auto" title="Há alterações que ainda não foram salvas">
            Não salvo
          </span>
        )}
        <button
          type="button"
          onClick={handleSave}
          disabled={!dirty}
          aria-label="Salvar alteração"
          className={`inline-flex h-10 w-24 items-center justify-center rounded-md bg-fgv-700 text-white shadow-sm transition-colors hover:bg-fgv-600 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-fgv-500 dark:text-slate-950 dark:hover:bg-fgv-400 ${
            dirty ? '' : 'ml-auto'
          }`}
          title={dirty ? 'Salvar alteração' : 'Nenhuma alteração pendente'}
        >
          <Save size={20} />
          Salvar
        </button>
      </div>

      <div className="flex-1 overflow-hidden">
        {mode === 'rich' ? (
          <RichTextEditor
            key={`rich_${original.length}`}
            value={pendingHtml}
            onChange={setPendingHtml}
          />
        ) : (
          <HtmlSourceEditor value={pendingHtml} onChange={setPendingHtml} />
        )}
      </div>

      <HeadersModal
        open={headersOpen}
        onClose={() => setHeadersOpen(false)}
        onPick={handlePickHeader}
        currentSrc={currentHeaderSrc ?? undefined}
      />
    </div>
  );
}

function ModeTab({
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
      className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
        active
          ? 'bg-white text-fgv-700 shadow-sm dark:bg-slate-900 dark:text-fgv-300'
          : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
      }`}
    >
      {children}
    </button>
  );
}

function HtmlSourceEditor({ value, onChange }: HtmlEditorProps): JSX.Element {
  const ref = useRef<HTMLTextAreaElement>(null);
  const [search, setSearch] = useState('');
  const [replace, setReplace] = useState('');
  const [expanded, setExpanded] = useState(false);
  const [local, setLocal] = useState(value);

  useEffect(() => {
    setLocal(value);
  }, [value]);

  function commit(next: string) {
    setLocal(next);
    onChange(next);
  }

  function doReplaceAll() {
    if (!search) return;
    try {
      const re = new RegExp(search.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'g');
      commit(local.replace(re, replace));
    } catch {
      // ignore invalid regex
    }
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-800/60">
        <button
          type="button"
          onClick={() => commit(normalizeHtml(local))}
          title="Normalizar quebras e tabs"
          className="btn-secondary btn-sm"
        >
          <Type size={12} />
          Normalizar
        </button>
        <button
          type="button"
          onClick={() => commit(compactHtml(local))}
          title="Compactar HTML"
          className="btn-secondary btn-sm"
        >
          <Minimize2 size={12} />
          Compactar
        </button>

        <div className="ml-auto flex items-center gap-1.5">
          <div className="flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-900">
            <Search size={12} className="text-slate-400 dark:text-slate-500" />
            <input
              className="w-28 bg-transparent text-xs focus:outline-none dark:text-slate-100 dark:placeholder-slate-500"
              placeholder="buscar"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <input
            className="w-28 rounded-md border border-slate-200 bg-white px-2 py-1 text-xs focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:placeholder-slate-500"
            placeholder="substituir por"
            value={replace}
            onChange={(e) => setReplace(e.target.value)}
          />
          <button type="button" onClick={doReplaceAll} className="btn-secondary btn-sm">
            Substituir
          </button>
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="btn-ghost btn-sm"
            title={expanded ? 'Reduzir' : 'Expandir'}
          >
            {expanded ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
          </button>
        </div>
      </div>

      <textarea
        ref={ref}
        value={local}
        onChange={(e) => commit(e.target.value)}
        spellCheck={false}
        className={`w-full flex-1 resize-none border-0 bg-white p-3 font-mono text-xs leading-relaxed text-slate-800 focus:outline-none dark:bg-slate-950 dark:text-slate-200 ${
          expanded ? 'min-h-[800px]' : 'min-h-[420px]'
        }`}
      />
      <div className="border-t border-slate-100 px-3 py-1.5 text-[11px] text-slate-500 dark:border-slate-800 dark:text-slate-400">
        {local.length.toLocaleString()} caracteres · {local.split('\n').length} linhas
      </div>
    </div>
  );
}
