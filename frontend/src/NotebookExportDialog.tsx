import { useRef, useState } from 'react';
import { FileDown, LoaderCircle, Printer, X } from 'lucide-react';
import { t } from './i18n';
import { chooseExportPath, saveExport } from './export-file';
import { desktop } from './api';
import { buildNotebookDocument, printNotebook } from './notebook-export';
import type { Cell } from './types';

export default function NotebookExportDialog({ title, cells, onClose, toast }:
  { title: string; cells: readonly Cell[]; onClose: () => void; toast: (message: string) => void }) {
  const [keepSource, setKeepSource] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const running = useRef(false);
  const nativePdf = desktop && /Windows/i.test(navigator.userAgent);

  async function run(extension: 'docx' | 'pdf') {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setError('');
    try {
      const { article, fallbackCount, omittedImages } = await buildNotebookDocument(title, cells, keepSource);
      const notices = [
        fallbackCount && t('部分计算单元保留了源码'),
        omittedImages && t('部分图形暂不可用'),
      ].filter(Boolean);
      if (extension === 'docx') {
        const { wordDocument } = await import('./notebook-word');
        if (!await saveExport(wordDocument(article), title, 'docx')) return;
        toast([t('Word 文档已保存'), ...notices].join(' · '));
      } else {
        const path = nativePdf ? await chooseExportPath(title, 'pdf') : undefined;
        if (nativePdf && !path) return;
        await printNotebook(article, title, path || undefined);
        if (nativePdf) toast([t('PDF 文档已保存'), ...notices].join(' · '));
        else if (notices.length) toast(notices.join(' · '));
      }
      onClose();
    } catch (cause) {
      setError(String(cause));
    } finally {
      running.current = false;
      setBusy(false);
    }
  }

  return <div className="modal-backdrop" onClick={() => { if (!busy) onClose(); }}>
    <section className="settings-modal notebook-export-dialog" role="dialog" aria-modal="true"
      aria-label={t('导出笔记本')} onClick={event => event.stopPropagation()}
      onKeyDown={event => { if (event.key === 'Escape' && !busy) onClose(); }}>
      <div className="panel-heading">
        <strong>{t('导出笔记本')}</strong>
        <button className="icon-button" title={t('关闭设置')} disabled={busy} onClick={onClose}><X size={18} /></button>
      </div>
      <label><input autoFocus type="checkbox" checked={keepSource} disabled={busy}
        onChange={event => setKeepSource(event.target.checked)} />{t('保留 Wolfram 源码')}</label>
      <p>{t('动画和交互图导出当前画面。')}{!nativePdf && <> {t('PDF 请在打印窗口选择“另存为 PDF”。')}</>}</p>
      {error && <div role="alert" className="error-message">{error}</div>}
      <div className="notebook-export-buttons">
        {busy && <span role="status" aria-label={t('正在导出')}><LoaderCircle size={18} className="spin" /></span>}
        <button className="subtle-button" disabled={busy} onClick={() => void run('pdf')}><Printer size={16} />{t('导出 PDF')}</button>
        <button className="primary-button" disabled={busy} onClick={() => void run('docx')}><FileDown size={16} />{t('导出 Word')}</button>
      </div>
    </section>
  </div>;
}
