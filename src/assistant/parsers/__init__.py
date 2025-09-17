from .pdf_parser import parse_pdf
from .docx_parser import parse_docx
from .pptx_parser import parse_pptx
from .txt_parser import parse_txt

PARSERS = {
    ".pdf": parse_pdf,
    ".docx": parse_docx,
    ".pptx": parse_pptx,
    ".txt": parse_txt,
}


def parse_file(path: str) -> str:
    import os
    _, ext = os.path.splitext(path.lower())
    parser = PARSERS.get(ext)
    if parser is None:
        # Try PDF as exported default for Google Docs/Slides
        if os.path.exists(path + ".pdf"):
            return parse_pdf(path + ".pdf")
        raise ValueError(f"Unsupported file type: {ext}")
    return parser(path)
