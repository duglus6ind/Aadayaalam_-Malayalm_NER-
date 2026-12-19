from io import BytesIO

import pymupdf
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table


def extract_txt(content: bytes) -> str:
    return content.decode("utf-8-sig")


def extract_pdf(content: bytes) -> str:
    pages = []

    with pymupdf.open(
        stream=content,
        filetype="pdf"
    ) as document:

        if document.needs_pass:
            raise ValueError("Password-protected PDF")

        for page in document:
            pages.append(page.get_text(sort=True))

    return "\n\n".join(pages)


def extract_docx(content: bytes) -> str:
    document = Document(BytesIO(content))
    parts = []

    for block in document.iter_inner_content():

        if isinstance(block, Paragraph):
            parts.append(block.text)

        elif isinstance(block, Table):
            for row in block.rows:
                parts.append(
                    " | ".join(cell.text for cell in row.cells)
                )

    return "\n".join(parts)


def extract_text(content: bytes, extension: str) -> str:

    if extension == ".txt":
        return extract_txt(content)

    if extension == ".pdf":
        return extract_pdf(content)

    if extension == ".docx":
        return extract_docx(content)

    raise ValueError("Unsupported file format")