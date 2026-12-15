import { desktop } from './api';

export async function chooseExportPath(title: string, extension: 'png' | 'docx' | 'pdf') {
  const { save } = await import('@tauri-apps/plugin-dialog');
  return save({ defaultPath: exportFilename(title, extension), filters: [{ name: extension.toUpperCase(), extensions: [extension] }] });
}

function exportFilename(title: string, extension: string) {
  const base = title.replace(/[<>:"/\\|?*\u0000-\u001f]/g, '_').replace(/[. ]+$/g, '').trim() || 'Calix';
  return `${base.slice(0, 100)}.${extension}`;
}

export async function saveExport(blob: Blob, title: string, extension: 'png' | 'docx') {
  if (desktop) {
    const path = await chooseExportPath(title, extension);
    if (!path) return false;
    const { invoke } = await import('@tauri-apps/api/core');
    const header = JSON.stringify(path)
      .replace(/[^\x20-\x7e]/g, character => '\\u' + character.charCodeAt(0).toString(16).padStart(4, '0'));
    await invoke('write_export', await blob.arrayBuffer(), { headers: { 'Calix-Export-Path': header } });
  } else {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = exportFilename(title, extension);
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return true;
}
