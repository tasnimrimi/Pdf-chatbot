"""Render a local PDF page and show the selected citation regions."""

from functools import lru_cache
from html import escape
from io import BytesIO
from string import Template
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Path, Query, Request
from fastapi.responses import HTMLResponse, Response
import pdfplumber
from pdfplumber.utils.exceptions import PdfminerException

from index_book import PDF, ROOT

router = APIRouter(include_in_schema=False)
PageNumber = Annotated[int, Path(ge=1, le=48)]
SourceKind = Literal['text', 'table', 'figure', 'formula']


@lru_cache(maxsize=8)
def render_page(filename, modified_at, number):
    with pdfplumber.open(filename) as book:
        page = book.pages[number - 1]
        image = page.to_image(width=1250, antialias=True).original
        stream = BytesIO()
        image.save(stream, format='PNG')
        return image.width, image.height, stream.getvalue()


def page_image(number):
    try:
        info = PDF.stat()
    except FileNotFoundError as exc:
        raise HTTPException(404, 'Place the original textbook in the data folder to preview sources.') from exc
    try:
        return render_page(str(PDF), info.st_mtime_ns, number)
    except (OSError, ValueError, IndexError, PdfminerException) as exc:
        raise HTTPException(422, 'Could not render this PDF page.') from exc


@router.get('/source-page/{page}.png')
def source_page(page: PageNumber):
    _, _, image = page_image(page)
    return Response(image, media_type='image/png', headers={'Cache-Control': 'private, max-age=300'})


@router.get('/source/{page}', response_class=HTMLResponse)
def source_preview(
    page: PageNumber,
    request: Request,
    kind: SourceKind | None = None,
    section: Annotated[str, Query(max_length=180)] = '',
    label: Annotated[str, Query(max_length=80)] = '',
    regions: Annotated[str, Query(max_length=200)] = '',
):
    source_index = request.app.state.book
    candidates = [] if source_index is None else [
        c for c in source_index.chunks if c.bounds and c.page == page
        and (kind is None or c.type == kind) and (not section or c.section == section)
        and (not label or c.label == label)
    ]
    requested = set(regions.split(',')) if regions else set()
    precise = [chunk for chunk in candidates if chunk.region_id in requested]
    selected = precise or (candidates if section or label else [])
    boxes = sorted({box for chunk in selected for box in chunk.bounds}, key=lambda box: box[1])
    highlights = []
    for i, (left, top, right, bottom) in enumerate(boxes):
        anchor = ' id="evidence"' if i == 0 else ''
        style = (f'left:{left:.4%};top:{top:.4%};width:{right-left:.4%};'
                 f'height:{bottom-top:.4%}')
        highlights.append(f'<div class="highlight"{anchor} style="{style}" aria-hidden="true"></div>')

    width, height, _ = page_image(page)
    title = label or section or 'Textbook source'
    if boxes and kind == 'formula':
        note = 'The highlight marks the textbook passage supporting the formula.'
    elif boxes and kind == 'table':
        note = 'The highlight marks the cited table and its caption.'
    elif boxes and kind == 'figure':
        note = 'The highlight marks the cited figure and its caption.'
    elif boxes:
        note = 'The highlights mark the matching text on this page.'
    else:
        note = 'This citation has no positioned highlight. You can still view the source page.'
    text = ''
    if selected:
        text = ('<details class="excerpt"><summary>Read the indexed evidence</summary>'
                f'<p>{escape(chr(10).join(chunk.text for chunk in selected))}</p></details>')
    template = Template((ROOT / 'static' / 'source.html').read_text(encoding='utf-8'))
    image_url = quote(request.url_for('source_page', page=page).path, safe='/')
    pdf = quote(request.url_for('textbook').path, safe='/')
    return HTMLResponse(template.substitute(
        title=escape(title), section=escape(section) if label else '', page=page,
        note=escape(note), image=image_url, pdf=f'{pdf}#page={page}', highlights=''.join(highlights),
        width=width, height=height, excerpt=text,
    ))
