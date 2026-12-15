import { Check, Copy, Download } from 'lucide-react';
import { useLayoutEffect, useRef, useState, type RefObject } from 'react';
import { saveExport } from './export-file';
import { t } from './i18n';

export type PlotSnapshot = () => Blob | Promise<Blob>;
const snapshots = new WeakMap<Element, PlotSnapshot>();

export function canvasPng(canvas: HTMLCanvasElement) {
  const plot = canvas.closest('.plot-output');
  const bounds = canvas.getBoundingClientRect();
  const legends = [...plot?.querySelectorAll<HTMLElement>('.scene-legend,.scalar-legend,.field-color-scale,.scene-scale') ?? []]
    .filter(legend => legend.offsetHeight && legend.textContent?.trim());
  if (bounds.width && canvas.width && legends.length) {
    const scale = canvas.width / bounds.width;
    const output = document.createElement('canvas');
    output.width = canvas.width;
    const areas = legends.map(legend => legend.getBoundingClientRect());
    output.height = canvas.height + Math.ceil(scale * areas.reduce((height, rect) => height + rect.height, 0));
    const context = output.getContext('2d');
    if (context) {
      context.drawImage(canvas, 0, 0);
      context.scale(scale, scale);
      context.textBaseline = 'middle';
      let top = canvas.height / scale;
      legends.forEach((legend, index) => {
        const area = areas[index];
        const background = getComputedStyle(plot!).backgroundColor;
        context.fillStyle = background === 'rgba(0, 0, 0, 0)' ? '#ffffff' : background;
        context.fillRect(0, top, bounds.width, area.height);
        const entries = legend.matches('.scene-scale') ? [legend] :
          [...legend.querySelectorAll<HTMLElement>('span,output,i,.scalar-scale')];
        for (const entry of entries) {
          const rect = entry.getBoundingClientRect();
          const style = getComputedStyle(entry);
          const x = rect.left - bounds.left, y = top + rect.top - area.top;
          const colors = style.backgroundImage.match(/rgba?\([^)]+\)/g);
          if (colors && colors.length > 1) {
            const gradient = context.createLinearGradient(x, y, x + rect.width, y);
            colors.forEach((color, i) => gradient.addColorStop(i / (colors.length - 1), color));
            context.fillStyle = gradient;
            context.fillRect(x, y, rect.width, rect.height);
          } else if (entry.tagName === 'I') {
            context.fillStyle = style.backgroundColor;
            context.fillRect(x, y, rect.width, rect.height);
          } else if (entry.textContent?.trim()) {
            const swatch = entry.querySelector('i')?.getBoundingClientRect();
            const left = swatch ? swatch.right - bounds.left + 4 : x + (entry === legend ? 8 : 0);
            context.fillStyle = style.color;
            context.font = `${style.fontSize} ${style.fontFamily}`;
            context.fillText(entry.textContent.trim(), left, y + rect.height / 2, Math.max(1, bounds.width - Math.max(left, 0) - 4));
          }
        }
        top += area.height;
      });
      canvas = output;
    }
  }
  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error(t('无法生成图片'))), 'image/png');
  });
}

export function pngDataBlob(data: string) {
  const comma = data.indexOf(',');
  if (data.slice(0, comma) !== 'data:image/png;base64') throw new Error(t('无法生成图片'));
  return new Blob([Uint8Array.from(atob(data.slice(comma + 1)), c => c.charCodeAt(0))], { type: 'image/png' });
}

export function snapshotPlot(output: Element) {
  const capture = snapshots.get(output);
  if (!capture) throw new Error(t('图形尚未就绪，请稍后再试'));
  return capture();
}

export function PlotImageActions({ title, capture }: { title: string; capture: RefObject<PlotSnapshot | null> }) {
  const anchor = useRef<HTMLButtonElement>(null);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<'copied' | 'saved' | 'error' | null>(null);
  const [error, setError] = useState('');
  useLayoutEffect(() => {
    const output = anchor.current?.closest('.plot-output');
    if (!output) return;
    snapshots.set(output, () => {
      if (!capture.current) throw new Error(t('图形尚未就绪，请稍后再试'));
      return capture.current();
    });
    return () => { snapshots.delete(output); };
  }, [capture]);

  async function act(copy: boolean) {
    setBusy(true);
    setStatus(null);
    try {
      if (!capture.current) throw new Error(t('图形尚未就绪，请稍后再试'));
      const image = Promise.resolve(capture.current());
      if (copy) {
        await Promise.all([image, Promise.resolve().then(() =>
          navigator.clipboard.write([new ClipboardItem({ 'image/png': image })]))]);
        setStatus('copied');
      } else if (await saveExport(await image, title || 'Calix', 'png')) {
        setStatus('saved');
      }
    } catch (cause) {
      setError(String(cause));
      setStatus('error');
    } finally {
      setBusy(false);
    }
  }

  return <>
    {status && <span role="status" title={status === 'error' ? error : undefined}>
      {status === 'copied' ? t('图片已复制') : status === 'saved' ? t('图片已保存') : t('图片操作失败')}
    </span>}
    <button ref={anchor} title={t('复制图片')} aria-label={t('复制图片')} disabled={busy} onClick={() => void act(true)}>
      {status === 'copied' ? <Check size={15} /> : <Copy size={15} />}
    </button>
    <button title={t('保存图片为 PNG')} aria-label={t('保存图片为 PNG')} disabled={busy} onClick={() => void act(false)}>
      <Download size={15} />
    </button>
  </>;
}
