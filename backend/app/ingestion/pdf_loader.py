import pymupdf


class PDFProcessingError(ValueError):
    """Raised when a PDF cannot be opened or decrypted for text extraction."""


def load_pdf(file_path: str):
    """
    Extract text from a PDF while preserving page numbers.

    Returns:
        List of dictionaries containing page number and extracted text.
    """
    pages = []

    try:
        with pymupdf.open(file_path) as pdf:
            if pdf.needs_pass:
                raise PDFProcessingError("The PDF is password-protected.")

            for page_number, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()

                if text:
                    pages.append({
                        "page": page_number,
                        "text": text
                    })
    except PDFProcessingError:
        raise
    except Exception as error:
        raise PDFProcessingError(
            f"Could not read the PDF file: {error}"
        ) from error

    return pages