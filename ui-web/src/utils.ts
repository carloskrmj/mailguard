export function phaseSortKey(phaseName: string): [number, number, number, string] {
  const match = /^fase(\d+)\.(\d+)$/.exec(phaseName);
  if (match) return [0, Number(match[1]), Number(match[2]), phaseName];
  return [1, 0, 0, phaseName];
}

export function comparePhases(a: string, b: string): number {
  const ka = phaseSortKey(a);
  const kb = phaseSortKey(b);
  for (let i = 0; i < ka.length; i++) {
    if (ka[i] < kb[i]) return -1;
    if (ka[i] > kb[i]) return 1;
  }
  return 0;
}

export function downloadText(filename: string, content: string, mime = 'text/html'): void {
  const blob = new Blob([content], { type: `${mime};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function classNames(...args: Array<string | false | null | undefined>): string {
  return args.filter(Boolean).join(' ');
}
