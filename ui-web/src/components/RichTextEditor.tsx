import { useEffect, useRef } from 'react';
import {
  Bold,
  Italic,
  Underline,
  Link2,
  Unlink,
  List,
  ListOrdered,
  Undo2,
  Redo2,
  Eraser,
  AlignLeft,
  AlignCenter,
  AlignRight,
} from 'lucide-react';

interface RichTextEditorProps {
  value: string;
  onChange: (next: string) => void;
  height?: number;
}

// Fontes seguras para email — boa cobertura em Outlook, Gmail, Apple Mail, Yahoo.
// Cada item inclui a stack completa para fallback gracioso.
const EMAIL_SAFE_FONTS: Array<{ label: string; stack: string }> = [
  { label: 'Arial', stack: 'Arial, Helvetica, sans-serif' },
  { label: 'Helvetica', stack: 'Helvetica, Arial, sans-serif' },
  { label: 'Verdana', stack: 'Verdana, Geneva, sans-serif' },
  { label: 'Tahoma', stack: 'Tahoma, Geneva, sans-serif' },
  { label: 'Trebuchet MS', stack: '"Trebuchet MS", Helvetica, sans-serif' },
  { label: 'Calibri', stack: 'Calibri, "Helvetica Neue", Helvetica, Arial, sans-serif' },
  { label: 'Segoe UI', stack: '"Segoe UI", Tahoma, Geneva, Verdana, sans-serif' },
  { label: 'Georgia', stack: 'Georgia, "Times New Roman", Times, serif' },
  { label: 'Times New Roman', stack: '"Times New Roman", Times, serif' },
  { label: 'Garamond', stack: 'Garamond, "Times New Roman", Times, serif' },
  { label: 'Courier New', stack: '"Courier New", Courier, monospace' },
];

// Tamanhos comuns para corpo, subtítulos e títulos de email.
const EMAIL_FONT_SIZES: string[] = [
  '10px',
  '12px',
  '14px',
  '16px',
  '18px',
  '20px',
  '24px',
  '28px',
  '32px',
  '36px',
];

/**
 * Editor visual que renderiza o HTML do email em um iframe e habilita designMode,
 * de modo que o operador edita apenas o TEXTO sem perder a estrutura/inline-styles
 * exigidos pelo SFMC/Outlook. As tabelas, tabelas de layout, cores e imagens são
 * preservadas — o usuário só pode trocar o conteúdo textual e formatação básica.
 */
export function RichTextEditor({ value, onChange, height = 800 }: RichTextEditorProps): JSX.Element {

  const iframeRef = useRef<HTMLIFrameElement>(null);
  const observerRef = useRef<MutationObserver | null>(null);
  const lastEmittedRef = useRef<string>('');
  // onChange num ref para que o efeito de sync de value não dependa dele
  // (evita reinit do iframe a cada re-render do pai).
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;

  function attachToCurrentDoc() {
    const iframe = iframeRef.current;
    if (!iframe) return;
    const doc = iframe.contentDocument;
    if (!doc) return;

    // Garante editabilidade no documento atual
    doc.designMode = 'on';

    const emit = () => {
      const currentDoc = iframe.contentDocument;
      if (!currentDoc) return;
      const html = '<!doctype html>\n' + currentDoc.documentElement.outerHTML;
      lastEmittedRef.current = html;
      onChangeRef.current(html);
    };

    const observer = new MutationObserver(() => emit());
    observer.observe(doc.body || doc.documentElement, {
      childList: true,
      characterData: true,
      subtree: true,
      attributes: true,
    });
    observerRef.current = observer;
  }

  function writeContent(html: string) {
    const iframe = iframeRef.current;
    if (!iframe) return;
    const doc = iframe.contentDocument;
    if (!doc) return;

    // Disconnect observer ANTES de escrever para não emitir eventos da escrita.
    observerRef.current?.disconnect();
    observerRef.current = null;

    doc.open();
    doc.write(html || '<!doctype html><html><body></body></html>');
    doc.close();

    // Reanexa observer no documento novo (doc.write pode trocar o body).
    attachToCurrentDoc();
  }

  // Inicialização (uma única vez no mount)
  useEffect(() => {
    writeContent(value);
    lastEmittedRef.current = value;
    return () => {
      observerRef.current?.disconnect();
      observerRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Sync de mudanças externas: só re-escreve quando a value vier de fora.
  useEffect(() => {
    // Se a value que chegou foi originada pelo próprio editor, não faz nada
    // (a iframe já está com esse conteúdo, e re-escrever resetaria o cursor).
    if (value === lastEmittedRef.current) return;
    writeContent(value);
    lastEmittedRef.current = value;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);

  function withDoc(fn: (doc: Document) => void) {
    const iframe = iframeRef.current;
    const doc = iframe?.contentDocument;
    if (!doc || !iframe) return;
    // Refocus na window do iframe para que a seleção volte a ser ativa
    // (necessário quando o usuário acabou de interagir com algo fora do iframe,
    // como um dropdown ou botão, perdendo a "focused selection" daquele documento).
    iframe.contentWindow?.focus();
    fn(doc);
    // O MutationObserver dispara automaticamente após qualquer mutação.
  }

  function exec(command: string, val?: string) {
    withDoc((doc) => {
      try {
        doc.execCommand(command, false, val);
      } catch {
        // execCommand está depreciado mas continua suportado nos navegadores; ignora falhas.
      }
    });
  }

  function applyFontFamily(stack: string) {
    withDoc((doc) => {
      try {
        // Garante que o execCommand use inline CSS (span style="font-family")
        // em vez do deprecated <font face="...">.
        doc.execCommand('styleWithCSS', false, 'true');
        doc.execCommand('fontName', false, stack);
      } catch {
        // ignore
      }
    });
  }

  function applyFontSize(sizePx: string) {
    withDoc((doc) => {
      const sel = doc.getSelection();
      if (!sel || sel.rangeCount === 0 || sel.isCollapsed) return;
      try {
        doc.execCommand('styleWithCSS', false, 'true');
        // execCommand('fontSize') só aceita 1–7. Usamos 7 como sentinela e depois
        // sobrescrevemos a propriedade font-size com o valor real em px.
        doc.execCommand('fontSize', false, '7');
        // styleWithCSS=true gera <span style="font-size: xx-large">...
        const spans = Array.from(
          doc.querySelectorAll('span[style*="xx-large"]'),
        ) as HTMLElement[];
        spans.forEach((s) => {
          s.style.fontSize = sizePx;
        });
        // Fallback: alguns navegadores ainda produzem <font size="7"> mesmo com styleWithCSS.
        const fonts = Array.from(doc.querySelectorAll('font[size="7"]'));
        fonts.forEach((f) => {
          const span = doc.createElement('span');
          span.style.fontSize = sizePx;
          while (f.firstChild) span.appendChild(f.firstChild);
          f.parentNode?.replaceChild(span, f);
        });
      } catch {
        // ignore
      }
    });
  }

  function handleLink() {
    const url = window.prompt('URL do link (ex: %%LinkProcesso%% ou https://...)');
    if (!url) return;
    exec('createLink', url);
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-wrap items-center gap-1 border-b border-slate-100 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-800/60">
        <select
          aria-label="Fonte"
          title="Aplica a fonte ao texto selecionado"
          defaultValue=""
          onChange={(e) => {
            const stack = e.target.value;
            if (stack) applyFontFamily(stack);
            // Reseta para que o select sempre mostre "Fonte" no estado parado
            // (não tenta refletir a fonte da seleção atual).
            e.target.value = '';
          }}
          className="h-7 rounded-md border border-slate-200 bg-white px-2 text-xs text-slate-700 focus:border-fgv-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
        >
          <option value="">Font</option>
          {EMAIL_SAFE_FONTS.map((f) => (
            <option key={f.label} value={f.stack} style={{ fontFamily: f.stack }}>
              {f.label}
            </option>
          ))}
        </select>

        <select
          aria-label="Tamanho da fonte"
          title="Aplica o tamanho ao texto selecionado"
          defaultValue=""
          onChange={(e) => {
            const size = e.target.value;
            if (size) applyFontSize(size);
            e.target.value = '';
          }}
          className="h-7 rounded-md border border-slate-200 bg-white px-2 text-xs text-slate-700 focus:border-fgv-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
        >
          <option value="">Size</option>
          {EMAIL_FONT_SIZES.map((size) => (
            <option key={size} value={size}>
              {size}
            </option>
          ))}
        </select>

        <Divider />

        <ToolButton title="Negrito" onClick={() => exec('bold')}>
          <Bold size={14} />
        </ToolButton>
        <ToolButton title="Itálico" onClick={() => exec('italic')}>
          <Italic size={14} />
        </ToolButton>
        <ToolButton title="Sublinhado" onClick={() => exec('underline')}>
          <Underline size={14} />
        </ToolButton>

        <Divider />

        <ToolButton title="Lista com marcadores" onClick={() => exec('insertUnorderedList')}>
          <List size={14} />
        </ToolButton>
        <ToolButton title="Lista numerada" onClick={() => exec('insertOrderedList')}>
          <ListOrdered size={14} />
        </ToolButton>

        <Divider />

        <ToolButton title="Alinhar à esquerda" onClick={() => exec('justifyLeft')}>
          <AlignLeft size={14} />
        </ToolButton>
        <ToolButton title="Centralizar" onClick={() => exec('justifyCenter')}>
          <AlignCenter size={14} />
        </ToolButton>
        <ToolButton title="Alinhar à direita" onClick={() => exec('justifyRight')}>
          <AlignRight size={14} />
        </ToolButton>

        <Divider />

        <ToolButton title="Inserir link" onClick={handleLink}>
          <Link2 size={14} />
        </ToolButton>
        <ToolButton title="Remover link" onClick={() => exec('unlink')}>
          <Unlink size={14} />
        </ToolButton>

        <Divider />

        <ToolButton title="Desfazer" onClick={() => exec('undo')}>
          <Undo2 size={14} />
        </ToolButton>
        <ToolButton title="Refazer" onClick={() => exec('redo')}>
          <Redo2 size={14} />
        </ToolButton>

        <Divider />

        <ToolButton title="Limpar formatação" onClick={() => exec('removeFormat')}>
          <Eraser size={14} />
        </ToolButton>

        {/* <div className="ml-auto text-[11px] text-slate-500 dark:text-slate-400">
          Edita visualmente · preserva estrutura/CSS inline do template
        </div> */}
      </div>

      <div className="flex-1 bg-slate-100 dark:bg-slate-950">
        <iframe
          ref={iframeRef}
          title="Editor visual"
          className="w-full bg-white"
          style={{ height: `${height}px`, border: 0 }}
        />
      </div>
    </div>
  );
}

function ToolButton({
  onClick,
  title,
  children,
}: {
  onClick: () => void;
  title: string;
  children: React.ReactNode;
}): JSX.Element {
  return (
    <button
      type="button"
      onClick={onClick}
      title={title}
      className="inline-flex h-7 w-7 items-center justify-center rounded text-slate-600 hover:bg-white hover:text-fgv-700 hover:shadow-sm dark:text-slate-300 dark:hover:bg-slate-700 dark:hover:text-fgv-300"
    >
      {children}
    </button>
  );
}

function Divider(): JSX.Element {
  return <span className="mx-1 h-5 w-px bg-slate-200 dark:bg-slate-700" />;
}
