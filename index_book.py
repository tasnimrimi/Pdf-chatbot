"""Build and query a small on-disk sparse vector index for the supplied book."""

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import json
from math import log, sqrt
from pathlib import Path
import re
import unicodedata

import pdfplumber

from book_data import CONFUSION_MATRIX, FIGURES, FORMULAS, TABLES

ROOT = Path(__file__).resolve().parent
PDF = ROOT / 'data' / 'Machine_Learning_Essentials.pdf'
INDEX = ROOT / 'data' / 'index.json'
CAPTION = re.compile(r'^(Table|Figure) ((?:\d+|A)\.\d+\.\d+)\. (.+)')
HEADING = re.compile(r'^((?:\d+|A)\.\d+) ([A-Zk].+)$')
STOP = set('a an and are as at be by can do does for from give how i in is it its me of on or should that the their them then there this to use was were what when where which who will with would you your'.split())
CHAPTERS = {
    1: 'Cover', 2: 'Preface', 3: 'Contents', 4: 'Contents',
    5: '1 What Is Machine Learning?', 10: '2 Foundations: Data, Probability and Optimisation',
    15: '3 Linear Models for Regression', 20: '4 Linear Models for Classification',
    24: '5 Model Evaluation and Selection', 29: '6 Nearest Neighbours and Naïve Bayes',
    33: '7 Trees, Ensembles and Support Vector Machines', 38: '8 Neural Networks',
    43: '9 Unsupervised Learning', 47: 'A Practical Guide and Further Reading',
}


@dataclass(frozen=True)
class Chunk:
    page: int
    section: str
    type: str
    label: str
    text: str
    supporting_source: tuple[str, int, str] | None = None


def join_wrap(parts):
    text = ' '.join(parts).strip()
    for compound in ('two-dimensional', 'high-dimensional', 'long-term', 'seventy-five'):
        text = text.replace(compound.replace('-', '- '), compound)
    return re.sub(r'(?<=\w)-\s+(?=[a-z])', '', text)


def table_text(page, number, top, bottom, boundaries):
    if number == 25:
        return CONFUSION_MATRIX
    table = page.crop((0, top, page.width, bottom))
    rows = []
    edges = (0, *boundaries, page.width)
    for line in table.extract_text_lines(x_tolerance=1):
        # Use character centres to assign cells, leaving wrap lines blank in
        # the key column. Label columns are left aligned in the supplied PDF.
        cells = []
        for left, right in zip(edges, edges[1:]):
            # The line helper repeats ligature glyphs in its character list.
            # Read the page's original characters once for each cell.
            chars = [c for c in table.chars if line['top'] - 0.1 <= c['top'] < line['bottom']
                     and left <= (c['x0'] + c['x1']) / 2 < right]
            cells.append(pdfplumber.utils.extract_text(chars, x_tolerance=1).strip() if chars else '')
        if not rows or (cells[0] and not rows[-1][0].endswith('-')):
            rows.append(cells)
        else:
            rows[-1] = [join_wrap([before, after]) if after else before for before, after in zip(rows[-1], cells)]
    return '\n'.join(' | '.join(row) for row in rows)


def extract_book(path):
    chunks = []
    figure_ids = set()
    table_pages = set()
    section_names = {}
    section = 'Cover'
    with pdfplumber.open(path) as book:
        if len(book.pages) != 48:
            raise ValueError('Expected the 48-page Machine Learning Essentials PDF.')
        for number, page in enumerate(book.pages, 1):
            section = CHAPTERS.get(number, section)
            lines = page.extract_text_lines(x_tolerance=1)
            if not lines:
                raise ValueError(f'PDF page {number} has no extractable text.')
            if number < 5:
                chunks.append(Chunk(number, section, 'text', '', '\n'.join(l['text'] for l in lines)))
                continue
            sections = []
            for line in lines:
                value = line['text']
                match = HEADING.match(value)
                if match and not value.isupper() and line['top'] > 42 and max(c['size'] for c in line['chars']) > 12:
                    section = value
                    section_names[match[1]] = value
                elif value in ('Exercises', 'Chapter Summary'):
                    section = f'{section.split(" ")[0]} {value}'
                sections.append(section)

            excluded = []
            for i, line in enumerate(lines):
                if line['text'].startswith('Worked Example:'):
                    boxes = [r for r in page.rects if r['top'] <= line['top'] < r['top'] + 6 and r['height'] > 20]
                    if boxes:
                        bottom = max(r['bottom'] for r in boxes)
                        example = join_wrap([l['text'] for l in lines[i:] if l['top'] < bottom])
                        excluded.append((line['top'], bottom))
                        chunks.append(Chunk(number, sections[i], 'text', '', example))
                match = CAPTION.match(line['text'])
                if not match:
                    continue
                kind, label, caption = match.groups()
                owner = section_names.get(label.rsplit('.', 1)[0], sections[i])
                if kind == 'Figure' and label in FIGURES:
                    top, count, description = FIGURES[label]
                    caption = join_wrap([caption] + [l['text'] for l in lines[i+1:i+count]])
                    excluded.append((top, lines[i+count-1]['bottom']))
                    chunks.append(Chunk(number, owner, 'figure', f'Figure {label}', f'{caption}\n{description}'))
                    figure_ids.add(label)
                if kind == 'Table' and number in TABLES:
                    bottom, boundaries = TABLES[number]
                    grid = table_text(page, number, line['bottom'] + 2, bottom, boundaries)
                    excluded.append((line['top'], bottom))
                    chunks.append(Chunk(number, owner, 'table', f'Table {label}', f'{caption}\n{grid}'))
                    table_pages.add(number)

            # First assemble complete paragraphs and boxed examples. Pack whole
            # paragraphs to about 175 words, flushing on sections and visuals.
            paragraphs = []
            buffer = []
            previous = None
            for current, line in zip(sections, lines):
                top, value = line['top'], line['text']
                skip = top < 41 or top > page.height - 42 or any(a <= top <= b + 0.25 for a, b in excluded)
                paragraph_break = previous is None or current != previous[0] or top - previous[1] > 17
                if buffer and (skip or paragraph_break):
                    paragraphs.append((previous[0], join_wrap(buffer)))
                    buffer = []
                if not skip:
                    buffer.append(value)
                    previous = (current, top)
                else:
                    previous = None
            if buffer:
                paragraphs.append((previous[0], join_wrap(buffer)))

            group = []
            group_section = ''
            word_count = 0
            for current, paragraph in paragraphs:
                count = len(paragraph.split())
                if group and (current != group_section or word_count + count > 175):
                    chunks.append(Chunk(number, group_section, 'text', '', '\n\n'.join(group)))
                    group, word_count = [], 0
                group_section = current
                group.append(paragraph)
                word_count += count
            if group:
                chunks.append(Chunk(number, group_section, 'text', '', '\n\n'.join(group)))
            for owner, formula, *support in FORMULAS.get(number, []):
                chunks.append(Chunk(number, owner, 'formula', '', formula, support[0] if support else None))
    if figure_ids != FIGURES.keys() or table_pages != TABLES.keys():
        raise ValueError('Table/figure captions do not match the supplied edition.')
    return chunks


def features(value):
    normal = unicodedata.normalize('NFKD', value.lower())
    plain = ''.join(c for c in normal if not unicodedata.combining(c))
    words = re.findall(r'[a-z]+|\d+(?:\.\d+)*', plain)
    words = [word for word in words if word not in STOP]
    grams = (f'{a} {b}' for a, b in zip(words, words[1:]))
    return Counter([*words, *grams])


def vector(counts, idf):
    weights = {term: (1 + log(count)) * idf[term] for term, count in counts.items() if term in idf}
    norm = sqrt(sum(weight**2 for weight in weights.values())) or 1
    return {term: weight / norm for term, weight in weights.items()}


class BookIndex:
    def __init__(self, path):
        self.data = json.loads(path.read_text(encoding='utf-8'))
        if (self.data.get('version') != 1 or not self.data['chunks']
                or not isinstance(self.data['idf'], dict)
                or len(self.data['vectors']) != len(self.data['chunks'])):
            raise ValueError('Invalid index. Rebuild it with python index_book.py.')
        self.chunks = []
        for item in self.data['chunks']:
            support = item.get('supporting_source')
            self.chunks.append(Chunk(**{**item, 'supporting_source': tuple(support) if support else None}))

    def search(self, question, limit=10):
        query = vector(features(question), self.data['idf'])
        q = question.lower()
        reference = re.search(r'\b(?:table|figure)\s+(?:[aA]|\d+)\.\d+\.\d+\b', q)
        asked_page = re.search(r'\b(?:pdf\s+)?page\s+(\d+)\b', q)
        numeric = bool(re.search(r'\b(calculate|compute|price|probability|gradient|odds|distance|how much|how many|percent)\b', q))
        ranked = []
        for i, (chunk, embedding) in enumerate(zip(self.chunks, self.data['vectors'])):
            score = sum(weight * embedding.get(term, 0) for term, weight in query.items())
            if reference and chunk.label.lower() == reference[0]:
                score += 1
            if asked_page and chunk.page == int(asked_page[1]):
                score += 0.18
            if score == 0:
                continue
            if (chunk.type == 'formula' and numeric) or (chunk.type == 'table' and 'table' in q) or (chunk.type == 'figure' and 'figure' in q):
                score *= 1.35
            ranked.append((score, i))
        ranked.sort(reverse=True)
        return [self.chunks[i] for _, i in ranked[:limit]]


def build(path, index_path):
    pdf_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    if pdf_hash != '0ad5b52fa4b2788ce6e1d288882eab3b000ba5b307be7e7d0881de3834ab954e':
        raise ValueError('Use the original Machine_Learning_Essentials.pdf supplied with this task.')
    chunks = extract_book(path)
    docs = [features(f'{c.section} {c.label} {c.text}') for c in chunks]
    frequency = Counter(term for doc in docs for term in doc)
    idf = {term: log((len(docs) + 1) / (count + 1)) + 1 for term, count in frequency.items()}
    data = {
        'version': 1,
        'pdf_sha256': pdf_hash,
        'chunks': [asdict(chunk) for chunk in chunks],
        'idf': idf,
        'vectors': [vector(doc, idf) for doc in docs],
    }
    index_path.parent.mkdir(parents=True, exist_ok=True)
    temp = index_path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    temp.replace(index_path)
    return Counter(c.type for c in chunks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path, default=PDF)
    parser.add_argument('--index', type=Path, default=INDEX)
    args = parser.parse_args()
    try:
        print(dict(build(args.pdf, args.index)))
    except (OSError, ValueError, pdfplumber.utils.exceptions.PdfminerException) as exc:
        parser.exit(1, f'Unable to index the textbook: {exc}\n')
