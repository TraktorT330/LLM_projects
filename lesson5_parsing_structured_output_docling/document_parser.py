import logging
from io import BytesIO

from docling.datamodel.base_models import DocumentStream
from docling.document_converter import DocumentConverter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentParser:
    """Parses incoming CV documents and extracts plain text.

    Also validates MIME type and file extension (PDF/DOCX). For unsupported
    files, raises ``ValueError``; for conversion issues, returns empty string.
    """

    def extract_text(self, file_name: str, mime_type: str, file_bytes: bytes) -> str:
        # Basic validation of supported types moved from bot layer
        normalized_mime = (mime_type or "").lower()
        normalized_name = (file_name or "document").lower()

        allowed_mimes = {
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }

        has_allowed_extension = normalized_name.endswith(
            ".pdf"
        ) or normalized_name.endswith(".docx")
        if normalized_mime not in allowed_mimes and not has_allowed_extension:
            raise ValueError("Unsupported file type. Only PDF or DOCX are supported.")

        buffer = BytesIO(file_bytes)
        doc_stream = DocumentStream(name=file_name, stream=buffer)
        converter = DocumentConverter()
        parsed_doc = converter.convert(doc_stream)

        text = ""
        try:
            doc_obj = parsed_doc.document
            if hasattr(doc_obj, "name"):
                text = doc_obj.name + "\n"
            if hasattr(doc_obj, "export_to_markdown"):
                text += doc_obj.export_to_markdown()
            elif hasattr(doc_obj, "export_to_text"):
                text += doc_obj.export_to_text()


        except Exception:
            text = ""
        return text