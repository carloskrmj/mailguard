import { useCallback, useEffect, useState } from 'react';
import { ChevronRight, Folder, FolderOpen, Upload, X } from 'lucide-react';
import {
  listSfmcFolders,
  uploadHtmlToSfmc,
  type SfmcFolder,
} from '../api';
import { Spinner } from './Spinner';
import { useToast } from './Toast';

interface SfmcUploadModalProps {
  open: boolean;
  onClose: () => void;
  html: string;
  defaultAssetName: string;
  defaultSubjectLine?: string;
}

interface BreadcrumbEntry {
  id: number;
  name: string;
}

const ROOT_LABEL = 'Content Builder';

export function SfmcUploadModal({
  open,
  onClose,
  html,
  defaultAssetName,
  defaultSubjectLine,
}: SfmcUploadModalProps): JSX.Element | null {
  const toast = useToast();
  const [assetName, setAssetName] = useState(defaultAssetName);
  const [subjectLine, setSubjectLine] = useState(defaultSubjectLine || '');
  const [breadcrumb, setBreadcrumb] = useState<BreadcrumbEntry[]>([]);
  const [currentParentId, setCurrentParentId] = useState<number | null>(null);
  const [folders, setFolders] = useState<SfmcFolder[]>([]);
  const [loadingFolders, setLoadingFolders] = useState(false);
  const [uploading, setUploading] = useState(false);

  const fetchFolders = useCallback(
    async (parentId: number | null) => {
      setLoadingFolders(true);
      try {
        const res = await listSfmcFolders(parentId);
        setCurrentParentId(res.parent_id);
        setFolders(res.folders);
      } catch (err) {
        toast.error(
          err instanceof Error ? err.message : 'Erro ao listar pastas do SFMC.',
        );
        setFolders([]);
      } finally {
        setLoadingFolders(false);
      }
    },
    [toast],
  );

  // Reset modal state every time it opens
  useEffect(() => {
    if (!open) return;
    setAssetName(defaultAssetName);
    setSubjectLine(defaultSubjectLine || '');
    setBreadcrumb([]);
    setCurrentParentId(null);
    setFolders([]);
    fetchFolders(null);
  }, [open, defaultAssetName, defaultSubjectLine, fetchFolders]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !uploading) onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose, uploading]);

  if (!open) return null;

  function enterFolder(folder: SfmcFolder) {
    setBreadcrumb((prev) => [...prev, { id: folder.id, name: folder.name }]);
    fetchFolders(folder.id);
  }

  function goToBreadcrumb(index: number) {
    if (index < 0) {
      setBreadcrumb([]);
      fetchFolders(null);
      return;
    }
    const next = breadcrumb.slice(0, index + 1);
    setBreadcrumb(next);
    fetchFolders(next[next.length - 1].id);
  }

  async function handleUpload() {
    const name = assetName.trim();
    if (!name) {
      toast.warning('Informe um nome para o asset.');
      return;
    }
    if (!html.trim()) {
      toast.warning('Não há HTML salvo para enviar.');
      return;
    }
    if (currentParentId == null) {
      toast.warning('Selecione uma pasta de destino.');
      return;
    }
    setUploading(true);
    try {
      const res = await uploadHtmlToSfmc({
        asset_name: name,
        html_content: html,
        folder_id: currentParentId,
        subject_line: subjectLine.trim() || undefined,
      });
      toast.success(`Asset enviado para o SFMC. ID: ${res.asset_id}`);
      onClose();
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Erro ao enviar HTML para o SFMC.',
      );
    } finally {
      setUploading(false);
    }
  }

  const currentFolderName =
    breadcrumb.length > 0 ? breadcrumb[breadcrumb.length - 1].name : ROOT_LABEL;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Enviar para Salesforce"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
      onClick={() => {
        if (!uploading) onClose();
      }}
    >
      <div
        className="flex max-h-[85vh] w-full max-w-3xl flex-col overflow-hidden rounded-xl bg-white shadow-2xl dark:bg-slate-900"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3 dark:border-slate-800">
          <div>
            <h2 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
              Enviar HTML para o Salesforce
            </h2>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Escolha a pasta de destino no Content Builder e confirme o nome do asset.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={uploading}
            className="rounded-md p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-700 disabled:opacity-50 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-200"
            aria-label="Fechar"
          >
            <X size={16} />
          </button>
        </div>

        <div className="flex-1 overflow-auto px-5 py-4 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <label className="label">Nome do asset</label>
              <input
                value={assetName}
                onChange={(e) => setAssetName(e.target.value)}
                className="input mt-1.5"
                placeholder="Ex.: FASE4.1-Agendamento-MBA"
              />
            </div>
            <div>
              <label className="label">Linha de assunto (opcional)</label>
              <input
                value={subjectLine}
                onChange={(e) => setSubjectLine(e.target.value)}
                className="input mt-1.5"
                placeholder="Subject usado no Content Builder"
              />
            </div>
          </div>

          <div>
            <div className="label mb-1.5">Pasta de destino</div>
            <div className="flex flex-wrap items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-800/60">
              <button
                type="button"
                onClick={() => goToBreadcrumb(-1)}
                className={`rounded px-1.5 py-0.5 transition-colors ${
                  breadcrumb.length === 0
                    ? 'bg-white font-semibold text-fgv-700 shadow-sm dark:bg-slate-900 dark:text-fgv-300'
                    : 'text-slate-600 hover:bg-white hover:text-fgv-700 dark:text-slate-300 dark:hover:bg-slate-900 dark:hover:text-fgv-300'
                }`}
              >
                {ROOT_LABEL}
              </button>
              {breadcrumb.map((entry, i) => (
                <span key={entry.id} className="flex items-center gap-1">
                  <ChevronRight size={12} className="text-slate-400 dark:text-slate-500" />
                  <button
                    type="button"
                    onClick={() => goToBreadcrumb(i)}
                    className={`rounded px-1.5 py-0.5 transition-colors ${
                      i === breadcrumb.length - 1
                        ? 'bg-white font-semibold text-fgv-700 shadow-sm dark:bg-slate-900 dark:text-fgv-300'
                        : 'text-slate-600 hover:bg-white hover:text-fgv-700 dark:text-slate-300 dark:hover:bg-slate-900 dark:hover:text-fgv-300'
                    }`}
                  >
                    {entry.name}
                  </button>
                </span>
              ))}
            </div>

            <div className="mt-2 max-h-72 overflow-auto rounded-md border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-950">
              {loadingFolders ? (
                <div className="flex items-center justify-center py-8">
                  <Spinner size={18} />
                </div>
              ) : folders.length === 0 ? (
                <div className="px-4 py-6 text-center text-xs text-slate-500 dark:text-slate-400">
                  Esta pasta não possui subpastas. Você pode enviar diretamente para ela.
                </div>
              ) : (
                <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                  {folders.map((f) => (
                    <li key={f.id}>
                      <button
                        type="button"
                        onClick={() => enterFolder(f)}
                        className="flex w-full items-center gap-2 px-3 py-2 text-left text-xs text-slate-700 hover:bg-slate-50 dark:text-slate-200 dark:hover:bg-slate-800"
                      >
                        <Folder size={14} className="text-fgv-700 dark:text-fgv-300" />
                        <span className="flex-1 truncate">{f.name}</span>
                        <ChevronRight size={12} className="text-slate-400 dark:text-slate-500" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="rounded-md border border-fgv-200 bg-fgv-50 px-3 py-2 text-xs dark:border-fgv-900/60 dark:bg-fgv-900/20">
            <div className="flex items-center gap-2 text-fgv-800 dark:text-fgv-200">
              <FolderOpen size={14} />
              <span>
                Destino:{' '}
                <span className="font-semibold">
                  {ROOT_LABEL}
                  {breadcrumb.length > 0 && ` > ${breadcrumb.map((b) => b.name).join(' > ')}`}
                </span>
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3 dark:border-slate-800 dark:bg-slate-800/60">
          <span className="mr-auto text-[11px] text-slate-500 dark:text-slate-400">
            Será enviado para <span className="font-semibold">{currentFolderName}</span>.
          </span>
          <button
            type="button"
            onClick={onClose}
            disabled={uploading}
            className="btn-ghost btn-sm"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={handleUpload}
            disabled={uploading || loadingFolders || !assetName.trim()}
            className="btn-primary btn-sm"
          >
            {uploading ? <Spinner size={12} /> : <Upload size={12} />}
            {uploading ? 'Enviando...' : 'Enviar para esta pasta'}
          </button>
        </div>
      </div>
    </div>
  );
}
