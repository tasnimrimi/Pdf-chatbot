const mathNS = 'http://www.w3.org/1998/Math/MathML';
const sentenceSegmenter = typeof Intl.Segmenter === 'function'
  ? new Intl.Segmenter('en', {granularity: 'sentence'}) : null;

function mathNode(tag, ...children) {
  const node = document.createElementNS(mathNS, tag);
  node.append(...children);
  return node;
}

// Display the same restricted arithmetic syntax that Python validates and
// evaluates. This parser builds DOM nodes only and never evaluates expressions.
function mathExpression(expression, symbolic = false) {
  const compact = expression.replace(/\s+/g, '');
  if (!compact || compact.length > 240) return null;
  const number = /^(?:\d*\.?\d+|\d+\.)(?:e[+-]?\d+)?$/i;
  const tokens = compact.match(/(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[\p{L}∑][\p{L}_0-9]*|\*\*|<=|>=|[+\-−*/()^·×|,<>≤≥]/giu) || [];
  if (tokens.join('') !== compact) return null;

  let position = 0;
  const operator = value => mathNode('mo', {'-': '−', '*': '×', '<=': '≤', '>=': '≥'}[value] || value);
  function variable(token) {
    const [name, subscript] = token.split('_');
    const base = mathNode('mi', name === 'grad' ? '∇' : /^d[a-z]$/i.test(name) ? '∂' + name[1] : name);
    return subscript ? mathNode('msub', base, mathNode('mi', subscript)) : base;
  }
  function take(value) {
    if (tokens[position] !== value) return false;
    position++;
    return true;
  }
  function group() {
    if (!take('(')) throw new Error('Expected opening parenthesis');
    const parts = [sum()];
    while (symbolic && ['|', ',', '<', '>', '<=', '>=', '≤', '≥'].includes(tokens[position])) {
      parts.push(operator(tokens[position++]), sum());
    }
    if (!take(')')) throw new Error('Expected closing parenthesis');
    return parts.length === 1 ? parts[0] : mathNode('mrow', ...parts);
  }
  function atom() {
    const token = tokens[position];
    if (token === '(') return mathNode('mrow', operator('('), group(), operator(')'));
    position++;
    if (number.test(token || '')) return mathNode('mn', token);
    if (symbolic && /^[\p{L}∑][\p{L}_0-9]*$/u.test(token || '')) {
      if (tokens[position] !== '(') return variable(token);
      if (/^grad_[a-z]+$/i.test(token)) return mathNode('mrow', variable(token), group());
    }
    if (!['abs', 'sqrt', 'exp', 'log', 'log2'].includes(token) &&
        !(symbolic && /^[\p{L}∑][\p{L}_0-9]*$/u.test(token || ''))) throw new Error('Unexpected expression token');
    const content = group();
    if (token === 'sqrt') return mathNode('msqrt', content);
    if (token === 'abs') return mathNode('mrow', operator('|'), content, operator('|'));
    const names = new Map([['log2', 'log'], ['sigmoid', 'σ'], ['sum', '∑']]);
    const name = mathNode('mi', names.get(token) || token);
    name.setAttribute('mathvariant', 'normal');
    const fn = token === 'log2' ? mathNode('msub', name, mathNode('mn', '2')) : name;
    return mathNode('mrow', fn, operator('('), content, operator(')'));
  }
  function factor() {
    if (take('+')) return mathNode('mrow', operator('+'), factor());
    if (take('-') || take('−')) return mathNode('mrow', operator('-'), factor());
    const left = atom();
    return take('**') || (symbolic && take('^')) ? mathNode('msup', left, factor()) : left;
  }
  function product() {
    let left = factor();
    while (['*', '/', '·', '×'].includes(tokens[position])) {
      const op = tokens[position++];
      const right = factor();
      left = op === '/' ? mathNode('mfrac', left, right) :
        mathNode('mrow', left, operator(op), right);
    }
    return left;
  }
  function sum() {
    let left = product();
    while (['+', '-', '−'].includes(tokens[position])) {
      const op = tokens[position++];
      left = mathNode('mrow', left, operator(op), product());
    }
    return left;
  }
  try {
    const tree = sum();
    return position === tokens.length ? tree : null;
  } catch {
    return null;
  }
}

function symbolicEquation(line) {
  const text = line.replace(/^(?:Equation|Formula):\s*/i, '').trim();
  const parts = [];
  let depth = 0;
  let start = 0;
  for (const token of text.matchAll(/[()]|<=|>=|=|≤|≥|<|>|,/g)) {
    if (token[0] === '(') depth++;
    else if (token[0] === ')') depth--;
    else if (depth === 0) {
      parts.push(text.slice(start, token.index), token[0]);
      start = token.index + token[0].length;
    }
  }
  parts.push(text.slice(start));
  const math = mathNode('math');
  math.setAttribute('display', 'block');
  let rendered = parts.length > 1;
  for (let i = 0; rendered && i < parts.length; i++) {
    const node = i % 2 ? mathNode('mo', {'<=': '≤', '>=': '≥'}[parts[i]] || parts[i]) :
      mathExpression(parts[i], true);
    if (node) math.append(node);
    else rendered = false;
  }
  const body = document.createElement('div');
  body.className = 'calculation-body symbolic-equation';
  if (rendered && 'MathMLElement' in window) body.append(math);
  else {
    body.classList.add('calculation-fallback');
    body.textContent = text;
  }
  return body;
}

function calculationLine(line) {
  const equality = line.lastIndexOf(' = ');
  if (equality < 0) return null;
  const left = line.slice(0, equality);
  const match = line.slice(equality + 3).match(/^([+-]?[\d.,]+(?:e[+-]?\d+)?)(.*)$/i);
  if (!match) return null;
  const colon = left.indexOf(':');
  const expression = left.slice(colon + 1).trim();
  const math = mathExpression(expression);
  if (!math) return null;
  const label = colon < 0 ? '' : left.slice(0, colon).trim();
  return {math, label, result: match[1], unit: match[2].trim(),
    original: expression + line.slice(equality)};
}

function calculationBlock(calculation) {
  const figure = document.createElement('figure');
  figure.className = 'calculation';
  if (calculation.label) {
    const caption = document.createElement('figcaption');
    caption.textContent = calculation.label;
    figure.append(caption);
  }
  const body = document.createElement('div');
  body.className = 'calculation-body';
  if ('MathMLElement' in window) {
    const result = mathNode('mn', calculation.result.replace(/^-/, '−'));
    const math = mathNode('math', calculation.math, mathNode('mo', '='), result);
    if (calculation.unit) math.append(mathNode('mtext',
      (calculation.unit === '%' ? '' : '\u00a0') + calculation.unit));
    math.setAttribute('display', 'block');
    body.append(math);
  } else {
    body.classList.add('calculation-fallback');
    body.textContent = calculation.original;
  }
  figure.append(body);
  return figure;
}

function tableBlock(lines, start) {
  const caption = /^Table [\dA][\d.]+ · PDF p\. \d+$/.test(lines[start]) ? lines[start] : '';
  const firstRow = start + (caption ? 1 : 0);
  function cells(line) {
    return line?.startsWith('|') && line.endsWith('|')
      ? line.slice(1, -1).split('|').map(cell => cell.trim()) : [];
  }
  const headers = cells(lines[firstRow]);
  const divider = cells(lines[firstRow + 1]);
  if (!headers.length || divider.length !== headers.length || !divider.every(cell => /^-{3,}$/.test(cell))) {
    return null;
  }
  const rows = [];
  let end = firstRow + 2;
  for (let row = cells(lines[end]); row.length === headers.length; row = cells(lines[++end])) {
    rows.push(row);
  }
  if (!rows.length) return null;

  const container = document.createElement('div');
  container.className = 'answer-table';
  container.tabIndex = 0;
  container.setAttribute('role', 'region');
  container.setAttribute('aria-label', caption || 'Table answer');
  const table = document.createElement('table');
  if (caption) table.createCaption().textContent = caption;
  const headerRow = table.createTHead().insertRow();
  for (const label of headers) {
    const th = document.createElement('th');
    th.scope = 'col';
    th.textContent = label;
    headerRow.append(th);
  }
  const tableBody = table.createTBody();
  for (const row of rows) {
    const tr = tableBody.insertRow();
    for (const value of row) tr.insertCell().textContent = value;
  }
  container.append(table);
  return {container, end};
}

function formatAnswer(text) {
  const body = document.createDocumentFragment();
  const lines = text.trim().split(/\r?\n/).map(line => line.trim());
  let paragraph = [];
  let list = null;

  function flushParagraph() {
    if (!paragraph.length) return;
    const prose = paragraph.join(' ');
    const segments = prose.length > 320 && sentenceSegmenter
      ? Array.from(sentenceSegmenter.segment(prose), part => part.segment.trim()) : [prose];
    let block = '';
    for (const sentence of segments) {
      if (block && block.length + sentence.length > 235) {
        const p = document.createElement('p');
        p.textContent = block;
        body.append(p);
        block = '';
      }
      block = block ? block + ' ' + sentence : sentence;
    }
    if (block) {
      const p = document.createElement('p');
      p.textContent = block;
      body.append(p);
    }
    paragraph = [];
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line) {
      flushParagraph();
      list = null;
      continue;
    }

    if (line.startsWith('|') || line.startsWith('Table ')) {
      const table = tableBlock(lines, i);
      if (table) {
        flushParagraph();
        list = null;
        body.append(table.container);
        i = table.end - 1;
        continue;
      }
    }

    if (/^(?:Equation|Formula):\s*\S/i.test(line)) {
      flushParagraph();
      list = null;
      body.append(symbolicEquation(line));
      continue;
    }

    const nextEquation = line.endsWith(':') && calculationLine(lines[i + 1] || '');
    const equation = nextEquation || calculationLine(line);
    if (equation) {
      flushParagraph();
      list = null;
      if (nextEquation) {
        equation.label = line.slice(0, -1);
        i++;
      }
      body.append(calculationBlock(equation));
      continue;
    }

    const bullet = line.match(/^(?:([-*•])|(\d+)[.)])\s+(.+)$/);
    if (bullet) {
      flushParagraph();
      const type = bullet[2] ? 'ol' : 'ul';
      if (list?.localName !== type) {
        list = document.createElement(type);
        if (bullet[2]) list.start = Number(bullet[2]);
        body.append(list);
      }
      const item = document.createElement('li');
      item.textContent = bullet[3];
      list.append(item);
      continue;
    }

    list = null;
    paragraph.push(line);
  }
  flushParagraph();
  return body;
}
