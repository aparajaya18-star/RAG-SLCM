"""Build a paginated, text-only reader copy of a Word document or slide deck."""
from html import escape
from io import BytesIO
from posixpath import normpath
from zipfile import BadZipFile, ZipFile

from lxml import etree
import pymupdf

from app.ingestion.pdf_loader import PDFProcessingError


def office_preview(data: bytes, extension: str) -> bytes:
    try:
        with ZipFile(BytesIO(data)) as archive, pymupdf.open() as preview:
            if sum(entry.file_size for entry in archive.infolist()) > 80 * 1024 * 1024:
                raise PDFProcessingError("The expanded document exceeds 80 MB.")

            def xml(path):
                parser = etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True)
                return etree.fromstring(archive.read(path), parser)

            parts = ["word/document.xml"]
            if extension == ".pptx":
                relations = {r.get("Id"): r.get("Target") for r in xml("ppt/_rels/presentation.xml.rels")
                             if r.get("Type", "").endswith("/slide") and r.get("TargetMode") != "External"}
                parts = []
                for slide in xml("ppt/presentation.xml").findall("{*}sldIdLst/{*}sldId"):
                    rel = next(v for k, v in slide.attrib.items() if k.endswith("}id"))
                    target = relations[rel]
                    parts.append(normpath(target.lstrip("/") if target.startswith("/") else "ppt/" + target))

            for number, part in enumerate(parts, 1):
                paragraphs = ["".join(p.itertext(tag="{*}t")).strip() for p in xml(part).iter("{*}p")]
                content = "".join("<p>" + escape(line) + "</p>" for line in paragraphs if line)
                if not content:
                    continue
                if extension == ".pptx":
                    content = f"<h2>Slide {number}</h2>" + content
                story = pymupdf.Story(html=content)
                page = pymupdf.paper_rect("a4")
                def layout(*_):
                    return page, page + (44, 44, -44, -44), None
                with story.write_with_links(layout) as section:
                    preview.insert_pdf(section)
            if not preview.page_count:
                raise PDFProcessingError("This source contains no readable text.")
            return preview.tobytes(deflate=True)
    except (BadZipFile, KeyError, ValueError, StopIteration, RuntimeError, etree.XMLSyntaxError) as exc:
        if isinstance(exc, PDFProcessingError):
            raise
        raise PDFProcessingError("Could not read this Office document.") from exc
