import { useMemo } from 'react';

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function SmsPhoneMock({ text }: { text: string }): JSX.Element {
  const safeText = useMemo(() => escapeHtml(text || '').replace(/\n/g, '<br/>'), [text]);
  return (
    <div className="flex justify-center">
      <div className="relative w-[280px] h-[460px] overflow-hidden rounded-[36px] border-[10px] border-slate-800 bg-[#ecebea] shadow-xl">
        <div className="absolute left-1/2 top-0 z-10 h-4 w-28 -translate-x-1/2 rounded-b-xl bg-slate-800" />
        <div className="bg-[#16325C] px-2 pt-5 pb-2.5 text-center text-[12px] text-white">
          [FROM NAME]
        </div>
        <div className="p-3">
          <div
            className="inline-block max-w-[214px] break-words whitespace-pre-wrap rounded-xl bg-white px-3 py-2.5 text-[13px] leading-snug text-slate-900 shadow-sm"
            dangerouslySetInnerHTML={{ __html: safeText || '<span style="color:#94a3b8">SMS vazio</span>' }}
          />
        </div>
      </div>
    </div>
  );
}

export function EmailPhoneMock({
  html,
  subject,
}: {
  html: string;
  subject?: string;
}): JSX.Element {
  return (
    <div className="flex flex-col items-center gap-2">
      <div className="text-[11px] uppercase tracking-wider text-slate-400 dark:text-slate-500">
        Preview mobile
      </div>
      <div className="relative w-[320px] overflow-hidden rounded-[38px] border-[10px] border-slate-800 bg-white shadow-2xl dark:border-slate-700">
        {/* Notch */}
        <div className="absolute left-1/2 top-0 z-20 h-4 w-24 -translate-x-1/2 rounded-b-2xl bg-slate-800 dark:bg-slate-700" />
        {/* Status bar */}
        <div className="flex items-center justify-between bg-slate-800 dark:bg-slate-700 px-4 pt-5 pb-1.5">
          <span className="text-[9px] font-medium text-slate-300">9:41</span>
          <span className="text-[9px] text-slate-400 tracking-wide">&#x258C;&#x258C;&#x258C; Wi-Fi</span>
        </div>
        {/* Email app navigation bar */}
        <div className="bg-slate-100 dark:bg-slate-800 px-3 py-1.5 border-b border-slate-200 dark:border-slate-700">
          <span className="text-[10px] font-medium text-fgv-700 dark:text-fgv-300">
            &#8249; Caixa de entrada
          </span>
        </div>
        {/* Sender + subject */}
        <div className="bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-700 px-3 py-2.5 space-y-1.5">
          <div className="flex items-center gap-2">
            <div className="h-7 w-7 flex-shrink-0 rounded-full bg-fgv-700 dark:bg-fgv-500 flex items-center justify-center">
              <span className="text-[8px] font-bold text-white leading-none">FG</span>
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-[10px] font-semibold text-slate-900 dark:text-slate-100 leading-none">
                FGV DICOM
              </div>
              <div className="text-[9px] text-slate-400 dark:text-slate-500 leading-none mt-0.5">
                no-reply@fgv.br
              </div>
            </div>
            <span className="text-[9px] text-slate-400 dark:text-slate-500 flex-shrink-0">Agora</span>
          </div>
          <div className="text-[11px] font-semibold text-slate-900 dark:text-slate-100 leading-tight line-clamp-2">
            {subject || '(sem assunto)'}
          </div>
        </div>
        {/* Email content — renderizado em 600px e escalado 50% para caber no frame */}
        <div className="overflow-hidden bg-white" style={{ height: '520px' }}>
          {html ? (
            <div
              style={{
                width: '600px',
                height: '1040px',
                transform: 'scale(0.5)',
                transformOrigin: 'top left',
              }}
            >
              <iframe
                srcDoc={html}
                title="Email preview"
                style={{ width: '600px', height: '1040px', border: 0 }}
              />
            </div>
          ) : (
            <div className="flex h-full items-center justify-center text-[11px] text-slate-400">
              Sem conteúdo
            </div>
          )}
        </div>
        {/* Home indicator */}
        <div className="flex justify-center bg-slate-50 dark:bg-slate-800 py-2">
          <div className="h-1 w-20 rounded-full bg-slate-300 dark:bg-slate-600" />
        </div>
      </div>
    </div>
  );
}
