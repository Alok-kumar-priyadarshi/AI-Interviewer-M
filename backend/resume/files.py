"""Checks resume files, reads their text, and splits it into parts."""

import io
import re
import zipfile

from docx import Document
from docx.table import Table
from pypdf import PdfReader

MAX_FILE_SIZE = 4 * 1024 * 1024
MAX_PAGES = 10
MAX_TEXT_LENGTH = 40_000
MIN_TEXT_LENGTH = 200
MAX_UNPACKED_SIZE = 50 * 1024 * 1024
CHUNK_LENGTH = 900

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

_EMAIL = re.compile(r"\S+@\S+\.\w+")
_LINK = re.compile(r"(?:https?://|www\.)\S+|\b(?:linkedin|github)\.com\S*", re.IGNORECASE)
_PHONE = re.compile(r"\+?\(?\d[\d ().-]{8,}\d")
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class FileProblem(Exception):
    """The file cannot be used. The message is shown to the user."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def read_resume(data: bytes) -> tuple[str, str]:
    """Returns the file type and the text without contact details."""
    if len(data) > MAX_FILE_SIZE:
        raise FileProblem(413, "The file is larger than 4 MB.")
    # The name of a file can be wrong, so its content decides what it is.
    if data.startswith(b"%PDF-"):
        file_type, read = PDF, _read_pdf
    elif data.startswith(b"PK"):
        file_type, read = DOCX, _read_docx
    else:
        raise FileProblem(415, "Please upload a PDF or DOCX file.")
    try:
        text = read(data)
    except FileProblem:
        raise
    except Exception as error:  # A damaged file can cause almost any error in the reading libraries.
        raise FileProblem(422, "The file is damaged and cannot be read.") from error

    text = clean_text(text)
    if len(text) < MIN_TEXT_LENGTH:
        raise FileProblem(
            422, "No text was found. A scanned resume does not work, please upload a text file."
        )
    if len(text) > MAX_TEXT_LENGTH:
        raise FileProblem(422, "The resume is too long. The maximum is 10 pages.")
    return file_type, text


def _read_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted and not reader.decrypt(""):
        raise FileProblem(422, "The file is protected with a password.")
    if len(reader.pages) > MAX_PAGES:
        raise FileProblem(422, "The resume is too long. The maximum is 10 pages.")
    return "\n".join(page.extract_text() for page in reader.pages)


def _read_docx(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if "word/document.xml" not in archive.namelist():
            raise FileProblem(415, "Please upload a PDF or DOCX file.")
        # A small file can unpack to a huge size and fill the memory.
        if sum(item.file_size for item in archive.infolist()) > MAX_UNPACKED_SIZE:
            raise FileProblem(413, "The file is too large when unpacked.")
    lines: list[str] = []
    for block in Document(io.BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            lines += [" | ".join(cell.text for cell in row.cells) for row in block.rows]
        else:
            lines.append(block.text)
    return "\n".join(lines)


def clean_text(text: str) -> str:
    """Remove contact details, because the AI does not need them."""
    text = _CONTROL_CHARACTERS.sub(" ", text)
    text = _LINK.sub(" ", _EMAIL.sub(" ", text))
    text = _PHONE.sub(_remove_if_phone, text)
    lines = (" ".join(line.split()) for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def _remove_if_phone(match: re.Match[str]) -> str:
    # Years such as "2019 - 2023" have 8 digits. Phone numbers have 10 to 15.
    digits = sum(character.isdigit() for character in match[0])
    return " " if 10 <= digits <= 15 else match[0]


def split_into_chunks(text: str) -> list[str]:
    """Join lines until a part is long enough, so lines that belong together stay together."""
    chunks: list[str] = []
    current = ""
    for line in text.splitlines():
        for start in range(0, len(line), CHUNK_LENGTH):
            piece = line[start : start + CHUNK_LENGTH]
            if current and len(current) + len(piece) > CHUNK_LENGTH:
                chunks.append(current)
                current = ""
            current += piece + "\n"
    return [*chunks, current] if current else chunks
