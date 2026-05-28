import { Upload, Sparkles, FileText, Sun, Moon } from 'lucide-react';
import { useRef, useState } from 'react';
import { Spinner } from './Spinner';
import { useTheme } from './Theme';

interface TopBarProps {
  onUploadDocx: (file: File) => Promise<void>;
  model: string;
}

export function TopBar({ onUploadDocx, model }: TopBarProps): JSX.Element {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [loading, setLoading] = useState(false);
  const { theme, toggle } = useTheme();

  async function handleSelectFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    try {
      await onUploadDocx(file);
    } finally {
      setLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  }

  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-6 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-fgv-700 text-white shadow-sm dark:bg-fgv-500 dark:text-slate-950">
          <Sparkles size={18} />
        </div>
        <div>
          <h1 className="text-base font-semibold text-slate-900 leading-tight dark:text-slate-100">MailGuard</h1>
          <p className="text-xs text-slate-500 leading-tight dark:text-slate-400">
            Produção e validação de réguas CRM com IA
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <span className="hidden md:inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
          <FileText size={12} />
          modelo: <span className="font-semibold text-slate-800 dark:text-slate-100">{model}</span>
        </span>

        <button
          type="button"
          onClick={toggle}
          aria-label={theme === 'dark' ? 'Mudar para tema claro' : 'Mudar para tema escuro'}
          title={theme === 'dark' ? 'Tema claro' : 'Tema escuro'}
          className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
        >
          {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
        </button>

        <input
          ref={fileInputRef}
          type="file"
          accept=".docx"
          className="hidden"
          onChange={handleSelectFile}
        />
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={loading}
          className="btn-primary"
        >
          {loading ? <Spinner /> : <Upload size={16} />}
          {loading ? 'Gerando fases...' : 'Gerar novas fases (.docx)'}
        </button>
      </div>
    </header>
  );
}
