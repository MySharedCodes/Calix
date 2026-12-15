import katex from 'katex';
import type { Element, ElementContent } from 'hast';
import { documentFormulas, type DocumentFormula } from './api';
import { t } from './i18n';
import { snapshotPlot } from './PlotImageActions';
import { parseTextDocument, safeFontSize } from './text-document';
import type { Cell, Result } from './types';
import './notebook-export.css';

const wolframLanguages = ['language-wolfram', 'language-wl', 'language-mathematica'];
const options = { trust: false, strict: 'ignore', maxExpand: 1000 } as const;
const math = (latex: string, displayMode: boolean) => katex.renderToString(latex, { ...options, displayMode });
const apparentSymbol = /^(?:\$([A-Za-zα-ωΑ-Ω](?:_\{?\d+\}?)?)\$|([A-Za-zα-ωΑ-Ω](?:_\d+)?))\s*(?:(?:可(?:以)?计算为|计算为|可(?:以)?表示为|表示为|可(?:以)?求得|等于)\s*[:：]?|(?:can be (?:calculated|computed|expressed) as|is given by|equals)\s*:?|=)\s*$/i;

function node<K extends keyof HTMLElementTagNameMap>(tag: K, value?: string) {
  const item = document.createElement(tag);
  if (value !== undefined) item.textContent = value;
  return item;
}

function formula(latex: string, display = true) {
  const element = display ? node('div') : node('span');
  element.className = display ? 'export-math' : 'export-inline-math';
  element.innerHTML = math(latex, display);
  return element;
}

function sourceBlock(source: string) {
  const pre = node('pre');
  pre.append(node('code', source));
  return pre;
}

function transcribe(source: string, formulas: Map<string, DocumentFormula[] | null>, previous?: ChildNode | null) {
  const statements = formulas.get(source);
  if (!statements?.length) return [sourceBlock(source)];
  const phrase = previous instanceof HTMLParagraphElement && previous.dataset.binding;
  try {
    if (phrase && statements.length === 1 && statements[0].can_bind) {
      const equation = formula(phrase + ' = ' + statements[0].latex);
      previous.remove();
      return [equation];
    }
    return statements.map(statement => formula(statement.latex));
  } catch {
    return [sourceBlock(source)];
  }
}

function classes(item: Element): string[] {
  return (item.properties.className ?? []) as string[];
}

function textOf(item: Element): string {
  return item.children.map(part => part.type === 'text' ? part.value : part.type === 'element' ? textOf(part) : '').join('');
}

function bindingOf(item: ElementContent | undefined) {
  if (item?.type !== 'element' || item.tagName !== 'p') return;
  const match = textOf(item).trim().match(apparentSymbol);
  if (!match) return;
  const name = match[1] || match[2];
  const first = name[0];
  const greek: Record<string, string> = { α: 'alpha', β: 'beta', γ: 'gamma', θ: 'theta', λ: 'lambda', μ: 'mu', π: 'pi', σ: 'sigma', φ: 'phi', ω: 'omega' };
  if (/^[A-Za-z]$/.test(first) || greek[first]) return (greek[first] ? '\\' + greek[first] : first) + name.slice(1);
}

function element(child: ElementContent, formulas: Map<string, DocumentFormula[] | null>): Node | undefined {
  if (child.type === 'text') return document.createTextNode(child.value);
  if (child.type !== 'element') return undefined;
  const block = child.tagName === 'pre' ? child.children[0] : undefined;
  if (block?.type === 'element' && block.tagName === 'code' &&
      classes(block).some(name => name === 'language-math' || name === 'math-display')) {
    try { return formula(textOf(block)); } catch { return sourceBlock(textOf(block)); }
  }
  if (child.tagName === 'code' && classes(child).some(name => name === 'language-math' || name === 'math-inline')) {
    try { return formula(textOf(child), false); } catch { return node('code', textOf(child)); }
  }
  const result = document.createElement(child.tagName);
  if (child.tagName === 'img') {
    // Only local data images are included in portable documents.
    const url = String(child.properties.src ?? '');
    if (!/^data:image\/(?:png|jpeg|webp);base64,/i.test(url)) return document.createTextNode(String(child.properties.alt ?? ''));
    result.setAttribute('src', url);
    result.setAttribute('alt', String(child.properties.alt ?? ''));
  }
  if (child.tagName === 'a' && child.properties.href) result.setAttribute('href', String(child.properties.href));
  if (child.tagName === 'ol' && child.properties.start) result.setAttribute('start', String(child.properties.start));
  if (child.tagName === 'span') {
    const size = safeFontSize(child.properties.dataCixSize);
    if (size) result.style.fontSize = `${size}px`;
  }
  appendText(result, child.children, formulas);
  // Restrict merging to standalone lead-ins; preserve surrounding prose and headings.
  const binding = bindingOf(child);
  if (binding) result.dataset.binding = binding;
  return result;
}

function wolframBlock(item: ElementContent, leadIn = false) {
  if (item.type !== 'element' || item.tagName !== 'pre') return;
  const code = item.children[0];
  if (code?.type !== 'element' || code.tagName !== 'code') return;
  const roles = classes(code);
  if (roles.some(name => wolframLanguages.includes(name)) || (leadIn && roles.length === 0)) return textOf(code).trim();
}

function appendText(parent: HTMLElement, children: ElementContent[], formulas: Map<string, DocumentFormula[] | null>) {
  for (const child of children) {
    const previous = parent.lastElementChild;
    const code = wolframBlock(child, previous instanceof HTMLParagraphElement && !!previous.dataset.binding);
    if (code && formulas.has(code)) {
      parent.append(...transcribe(code, formulas, previous));
    } else {
      const item = element(child, formulas);
      if (item) parent.append(item);
    }
  }
}

function collectSources(children: ElementContent[], sources: Set<string>) {
  let previous: ElementContent | undefined;
  for (const child of children) {
    const code = wolframBlock(child, !!bindingOf(previous));
    if (code) sources.add(code);
    if (child.type === 'element') collectSources(child.children, sources);
    if (child.type !== 'text' || child.value.trim()) previous = child;
  }
}

function fileImage(blob: Blob) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = reject;
    reader.onload = () => {
      const image = node('img');
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error(t('无法生成图片')));
      image.src = String(reader.result);
    };
    reader.readAsDataURL(blob);
  });
}

async function plotImage(plot: HTMLElement) {
  const figure = node('figure');
  const title = plot.querySelector('.plot-tools > span')?.textContent ?? '';
  const image = await fileImage(await snapshotPlot(plot));
  image.alt = title;
  figure.append(image);
  const animation = plot.querySelector('.animation-controls output')?.textContent ??
    plot.closest('.animation-output')?.querySelector('.animation-controls output')?.textContent;
  const caption = [title, animation].filter(Boolean).join(' · ');
  if (caption) figure.append(node('figcaption', caption));
  return figure;
}

export async function buildNotebookDocument(title: string, cells: readonly Cell[], keepSource: boolean) {
  const text = new Map(cells.filter(cell => cell.mode === 'markdown').map(cell =>
    [cell.id, parseTextDocument(cell.code).children.filter((child): child is ElementContent => child.type !== 'doctype')]));
  const pending = new Set<string>();
  if (!keepSource) {
    for (const cell of cells) {
      const children = text.get(cell.id);
      if (children) collectSources(children, pending);
      else if (cell.code.trim()) pending.add(cell.code);
    }
  }
  const formulas = new Map<string, DocumentFormula[] | null>();
  let fallbackCount = 0;
  const sources = [...pending].filter(source => source.length <= 24000);
  for (let i = 0; i < sources.length; i += 200) {
    const batch = sources.slice(i, i + 200);
    const values = await documentFormulas(batch);
    batch.forEach((source, offset) => formulas.set(source, values[offset]));
  }
  fallbackCount = [...pending].filter(source => !formulas.get(source)).length;
  const article = node('article');
  article.className = 'export-document';
  const heading = node('h1', title);
  heading.className = 'export-document-title';
  article.append(heading);
  let omittedImages = 0;

  const appendResult = async (result: Result, plots: { remaining: HTMLElement[] }) => {
    if (result.label) article.append(node('p', result.label));
    switch (result.kind) {
      case 'group':
        for (const item of result.items) await appendResult(item, plots);
        break;
      case 'expression':
        try { article.append(formula(result.latex)); } catch { article.append(node('p', result.text)); }
        break;
      default: {
        const plot = plots.remaining.shift();
        try {
          if (!plot) throw new Error('Missing plot');
          article.append(await plotImage(plot));
        } catch {
          omittedImages++;
          article.append(node('p', t('图形暂不可用')));
        }
      }
    }
  };

  for (const cell of cells) {
    const children = text.get(cell.id);
    if (children) appendText(article, children, formulas);
    else {
      if (cell.code.trim()) article.append(...transcribe(cell.code, formulas, article.lastElementChild));
      const section = document.getElementById(cell.id);
      if (cell.result && cell.stale) article.append(node('p', t('待重新计算')));
      if (cell.result) await appendResult(cell.result, { remaining: [...section?.querySelectorAll<HTMLElement>('.plot-output') ?? []] });
      if (cell.error) article.append(node('p', cell.error));
    }
  }
  return { article, fallbackCount, omittedImages };
}

export async function printNotebook(article: HTMLElement, title: string, path?: string) {
  if (document.querySelector('.export-print-root')) throw new Error(t('已有文档正在打印'));
  const printable = node('div');
  printable.className = 'export-print-root';
  printable.append(article);
  document.body.append(printable);
  const oldTitle = document.title;
  const cleanup = () => {
    printable.remove();
    document.title = oldTitle;
    window.removeEventListener('afterprint', cleanup);
  };
  try {
    document.title = title;
    // Lay out the print view early so local KaTeX fonts are loaded before preview.
    printable.getBoundingClientRect();
    await document.fonts.ready;
    if (path) {
      const { invoke } = await import('@tauri-apps/api/core');
      try { await invoke('export_pdf', { path }); } finally { cleanup(); }
    } else {
      window.addEventListener('afterprint', cleanup, { once: true });
      window.print();
    }
  } catch (error) {
    cleanup();
    throw error;
  }
}
