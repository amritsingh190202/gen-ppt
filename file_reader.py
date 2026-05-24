"""File reader module — extracts text from PDF, DOCX, TXT, and MD files."""

import os

# ---------------------------------------------------------------------------
# Supported file extensions
# ---------------------------------------------------------------------------
SUPPORTED_FORMATS = [".txt", ".md", ".pdf", ".docx"]


# ---------------------------------------------------------------------------
# Individual readers
# ---------------------------------------------------------------------------

def read_txt(file_path: str) -> str:
    """Read a plain-text file and return its contents.

    Args:
        file_path: Absolute or relative path to a ``.txt`` file.

    Returns:
        The full text content of the file.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
    """
    with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def read_markdown(file_path: str) -> str:
    """Read a Markdown file and return its raw text content.

    Markdown is plain text, so this delegates directly to :func:`read_txt`.

    Args:
        file_path: Absolute or relative path to a ``.md`` file.

    Returns:
        The full text content of the file.
    """
    return read_txt(file_path)


def read_pdf(file_path: str) -> str:
    """Extract text from every page of a PDF document.

    Uses **PyPDF2** under the hood. Encrypted or corrupted pages are
    skipped with a warning printed to *stdout*.

    Args:
        file_path: Absolute or relative path to a ``.pdf`` file.

    Returns:
        All extracted text, with pages separated by double newlines.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
    """
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        raise ImportError(
            "PyPDF2 is required to read PDF files. "
            "Install it with:  pip install PyPDF2"
        )

    try:
        reader = PdfReader(file_path)
    except Exception as exc:
        print(f"[file_reader] [!]  Could not open PDF '{file_path}': {exc}")
        return ""

    # Attempt to decrypt if the PDF is encrypted
    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception as exc:
            print(
                f"[file_reader] [!]  PDF '{file_path}' is encrypted and could "
                f"not be decrypted: {exc}"
            )
            return ""

    pages: list[str] = []
    for page_num, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text()
            if text:
                pages.append(text)
        except Exception as exc:
            print(
                f"[file_reader] [!]  Error reading page {page_num} of "
                f"'{file_path}': {exc}"
            )

    return "\n\n".join(pages)


def read_docx(file_path: str) -> str:
    """Extract paragraph text from a Word (``.docx``) document.

    Uses **python-docx** under the hood.

    Args:
        file_path: Absolute or relative path to a ``.docx`` file.

    Returns:
        All paragraph text joined by newlines.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
    """
    try:
        from docx import Document
    except ImportError:
        raise ImportError(
            "python-docx is required to read DOCX files. "
            "Install it with:  pip install python-docx"
        )

    try:
        doc = Document(file_path)
    except Exception as exc:
        print(f"[file_reader] [!]  Could not open DOCX '{file_path}': {exc}")
        return ""

    paragraphs = [para.text for para in doc.paragraphs]
    return "\n".join(paragraphs)


# ---------------------------------------------------------------------------
# Unified reader
# ---------------------------------------------------------------------------

# Map extensions -> reader functions
_READERS = {
    ".txt": read_txt,
    ".md": read_markdown,
    ".pdf": read_pdf,
    ".docx": read_docx,
}


def read_document(file_path: str) -> str:
    """Auto-detect a document's format and return its text content.

    The format is determined by the file extension.  Supported extensions
    are listed in :data:`SUPPORTED_FORMATS`.

    Args:
        file_path: Absolute or relative path to the document.

    Returns:
        The extracted text content.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
        ValueError: If the file extension is not in :data:`SUPPORTED_FORMATS`.
    """
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    _, ext = os.path.splitext(file_path)
    ext = ext.lower()

    reader = _READERS.get(ext)
    if reader is None:
        raise ValueError(
            f"Unsupported file format '{ext}'. "
            f"Supported formats: {', '.join(SUPPORTED_FORMATS)}"
        )

    print(f"[file_reader] ℹ  Reading {ext.upper().lstrip('.')} file: {file_path}")
    return reader(file_path)
