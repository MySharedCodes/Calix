import { strToU8, zipSync } from 'fflate';

const w = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main';
const m = 'http://schemas.openxmlformats.org/officeDocument/2006/math';
const r = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
const rel = 'http://schemas.openxmlformats.org/package/2006/relationships';
const drawing = 'http://schemas.openxmlformats.org/drawingml/2006';
const header = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
const xml = (value: string) => value.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]/g, '')
  .replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' })[char]!);

function mathNode(node: Element): string {
  const children = [...node.children].filter(child => !['annotation', 'annotation-xml'].includes(child.localName));
  const value = (i: number) => children[i] ? mathNode(children[i]) : '';
  const slot = (name: string, value: string) => `<m:${name}>${value}</m:${name}>`;
  const sequence = () => children.map(mathNode).join('');
  const text = node.textContent ?? '';
  switch (node.localName) {
    case 'mi':
    case 'mn':
    case 'mo':
    case 'mtext':
    case 'ms': {
      const plain = ['mtext', 'mn', 'ms'].includes(node.localName) || node.getAttribute('mathvariant') === 'normal';
      return `<m:r>${plain ? '<m:rPr><m:nor/></m:rPr>' : ''}<m:t xml:space="preserve">${xml(text)}</m:t></m:r>`;
    }
    case 'mfrac': return `<m:f>${slot('num', value(0))}${slot('den', value(1))}</m:f>`;
    case 'msqrt': return `<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>${slot('e', sequence())}</m:rad>`;
    case 'mroot': return `<m:rad>${slot('deg', value(1))}${slot('e', value(0))}</m:rad>`;
    case 'msub': return `<m:sSub>${slot('e', value(0))}${slot('sub', value(1))}</m:sSub>`;
    case 'msup': return `<m:sSup>${slot('e', value(0))}${slot('sup', value(1))}</m:sSup>`;
    case 'msubsup': return `<m:sSubSup>${slot('e', value(0))}${slot('sub', value(1))}${slot('sup', value(2))}</m:sSubSup>`;
    case 'munder': return `<m:limLow>${slot('e', value(0))}${slot('lim', value(1))}</m:limLow>`;
    case 'mover': return `<m:limUpp>${slot('e', value(0))}${slot('lim', value(1))}</m:limUpp>`;
    case 'munderover': {
      const lower = `<m:limLow>${slot('e', value(0))}${slot('lim', value(1))}</m:limLow>`;
      return `<m:limUpp>${slot('e', lower)}${slot('lim', value(2))}</m:limUpp>`;
    }
    case 'mtable': return slot('m', sequence());
    case 'mtr': return slot('mr', sequence());
    case 'mtd': return slot('e', sequence());
    case 'mspace': return '<m:r><m:t xml:space="preserve"> </m:t></m:r>';
    default: return sequence();
  }
}

type Format = { bold?: boolean; italic?: boolean; underline?: boolean; strike?: boolean; fixed?: boolean; size?: number };
function run(value: string, format: Format = {}) {
  const properties = [
    format.fixed && '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>',
    format.bold && '<w:b/>', format.italic && '<w:i/>', format.strike && '<w:strike/>',
    format.size && `<w:sz w:val="${format.size}"/>`,
    format.underline && '<w:u w:val="single"/>',
  ].filter(Boolean).join('');
  return `<w:r>${properties ? `<w:rPr>${properties}</w:rPr>` : ''}${value.split('\n')
    .map(line => `<w:t xml:space="preserve">${xml(line)}</w:t>`).join('<w:br/>')}</w:r>`;
}

function paragraph(contents: string, style = '') {
  return `<w:p>${style ? `<w:pPr><w:pStyle w:val="${style}"/></w:pPr>` : ''}${contents}</w:p>`;
}

export function wordDocument(article: HTMLElement) {
  const entries: Record<string, Uint8Array> = {};
  const add = (name: string, content: string) => { entries[name] = strToU8(header + content); };
  const relationships = [`<Relationship Id="styles" Type="${r}/styles" Target="styles.xml"/>`];
  let imageId = 0;

  function image(node: HTMLImageElement) {
    const match = node.src.match(/^data:image\/(png|jpeg|webp);base64,(.*)$/);
    if (!match || !node.naturalWidth || !node.naturalHeight) return run(node.alt);
    const id = ++imageId;
    const name = `image${id}.${match[1]}`;
    entries['word/media/' + name] = Uint8Array.from(atob(match[2]), c => c.charCodeAt(0));
    relationships.push(`<Relationship Id="img${id}" Type="${r}/image" Target="media/${name}"/>`);
    const scale = Math.min(6350000 / node.naturalWidth, 5250000 / node.naturalHeight, 9525);
    const width = Math.round(node.naturalWidth * scale), height = Math.round(node.naturalHeight * scale);
    const nameAttr = xml(node.alt || name);
    return `<w:r><w:drawing><wp:inline><wp:extent cx="${width}" cy="${height}"/><wp:docPr id="${id}" name="${nameAttr}"/>
      <a:graphic><a:graphicData uri="${drawing}/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="${id}" name="${nameAttr}"/><pic:cNvPicPr/></pic:nvPicPr>
      <pic:blipFill><a:blip r:embed="img${id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm>
      <a:off x="0" y="0"/><a:ext cx="${width}" cy="${height}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
      </pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>`;
  }

  function inline(node: Node, format: Format = {}): string {
    if (node.nodeType === Node.TEXT_NODE) return node.textContent ? run(node.textContent, format) : '';
    if (!(node instanceof HTMLElement)) return '';
    if (node.classList.contains('export-inline-math')) {
      const equation = node.querySelector('math');
      return equation ? `<m:oMath>${mathNode(equation)}</m:oMath>` : run(node.textContent ?? '', format);
    }
    if (node instanceof HTMLImageElement) return image(node);
    if (node.tagName === 'BR') return '<w:r><w:br/></w:r>';
    const size = parseFloat(node.style.fontSize);
    const next = { bold: format.bold || ['B', 'STRONG'].includes(node.tagName),
      italic: format.italic || ['I', 'EM'].includes(node.tagName), underline: format.underline || node.tagName === 'U',
      strike: format.strike || ['S', 'DEL'].includes(node.tagName), fixed: format.fixed || node.tagName === 'CODE',
      size: Number.isFinite(size) ? Math.round(size * 1.5) : format.size };
    return [...node.childNodes].map(child => inline(child, next)).join('');
  }

  function block(node: Node): string {
    if (!(node instanceof HTMLElement)) return node.textContent?.trim() ? paragraph(inline(node)) : '';
    if (node.classList.contains('export-math')) {
      const equation = node.querySelector('math');
      if (equation) return paragraph(`<m:oMathPara><m:oMath>${mathNode(equation)}</m:oMath></m:oMathPara>`);
    }
    if (/^H[1-6]$/.test(node.tagName)) {
      return paragraph(inline(node), node.classList.contains('export-document-title') ? 'Title' : 'Heading' + node.tagName[1]);
    }
    if (node.tagName === 'TABLE') {
      const rows = [...(node as HTMLTableElement).rows];
      const columns = Math.max(0, ...rows.map(row => row.cells.length));
      if (!columns) return '';
      return `<w:tbl><w:tblPr><w:tblBorders>${['top', 'left', 'bottom', 'right', 'insideH', 'insideV'].map(side =>
        `<w:${side} w:val="single" w:sz="4" w:color="B3B3B3"/>`).join('')}</w:tblBorders></w:tblPr>
        <w:tblGrid>${'<w:gridCol/>'.repeat(columns)}</w:tblGrid>${rows.map(row => '<w:tr>' +
        [...row.cells].map(cell => '<w:tc>' + paragraph(inline(cell, { bold: cell.tagName === 'TH' })) + '</w:tc>').join('') +
        '</w:tr>').join('')}</w:tbl>`;
    }
    if (node.tagName === 'UL' || node.tagName === 'OL') {
      const start = node instanceof HTMLOListElement ? node.start : 1;
      return [...node.children].map((child, i) => {
        const prefix = run(node.tagName === 'UL' ? '•  ' : `${start + i}.  `);
        const sublist = (item: Node) => item instanceof HTMLElement && ['UL', 'OL'].includes(item.tagName);
        const body = [...child.childNodes].filter(item => !sublist(item)).map(item => inline(item)).join('');
        return paragraph(prefix + body) + [...child.childNodes].filter(sublist).map(block).join('');
      }).join('');
    }
    if (['FIGURE', 'BLOCKQUOTE', 'DIV', 'SECTION'].includes(node.tagName)) return [...node.childNodes].map(block).join('');
    if (node.tagName === 'PRE') return paragraph(run(node.textContent ?? '', { fixed: true }), 'Code');
    if (node.tagName === 'HR') return paragraph(run('―'));
    return paragraph(inline(node), node.tagName === 'FIGCAPTION' ? 'Caption' : '');
  }

  add('[Content_Types].xml', `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
    <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>
    <Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/><Default Extension="webp" ContentType="image/webp"/>
    <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
    <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>`);
  add('_rels/.rels', `<Relationships xmlns="${rel}"><Relationship Id="document" Type="${r}/officeDocument" Target="word/document.xml"/></Relationships>`);
  const contents = [...article.childNodes].map(block).join('');
  add('word/_rels/document.xml.rels', `<Relationships xmlns="${rel}">${relationships.join('')}</Relationships>`);
  add('word/document.xml', `<w:document xmlns:w="${w}" xmlns:m="${m}" xmlns:r="${r}"
    xmlns:wp="${drawing}/wordprocessingDrawing" xmlns:a="${drawing}/main" xmlns:pic="${drawing}/picture">
    <w:body>${contents}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>`);
  add('word/styles.xml', `<w:styles xmlns:w="${w}">
    <w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Cambria" w:hAnsi="Cambria" w:eastAsia="Microsoft YaHei"/><w:sz w:val="22"/></w:rPr></w:rPrDefault>
    <w:pPrDefault><w:pPr><w:spacing w:after="130" w:line="315" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
    <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:b/><w:sz w:val="44"/></w:rPr></w:style>
    ${Array.from({ length: 6 }, (_, i) => `<w:style w:type="paragraph" w:styleId="Heading${i + 1}"><w:name w:val="heading ${i + 1}"/>
      <w:pPr><w:keepNext/><w:spacing w:before="220" w:after="90"/><w:outlineLvl w:val="${i}"/></w:pPr>
      <w:rPr><w:b/><w:sz w:val="${Math.max(22, 34 - i * 3)}"/></w:rPr></w:style>`).join('')}
    <w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="caption"/><w:rPr><w:i/><w:sz w:val="20"/></w:rPr></w:style>
    <w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Source code"/><w:pPr><w:shd w:fill="F3F5F7"/></w:pPr></w:style></w:styles>`);
  return new Blob([zipSync(entries)], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
}
