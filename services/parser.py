import fitz
import docx
import io


def extract_text_from_pdf(file_bytes):

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        return text

    except Exception as e:
        raise RuntimeError(f"PDF parse error: {e}")


def extract_text_from_docx(file_bytes):

    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        return "\n".join(
            [p.text for p in doc.paragraphs]
        )
    except Exception as e:
        raise RuntimeError(f"DOCX parse error: {e}")


def extract_text(uploaded_file):

    file_name = uploaded_file.name.lower()
    file_bytes = uploaded_file.read()

    if file_name.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)

    if file_name.endswith(".docx"):
        return extract_text_from_docx(file_bytes)

    return file_bytes.decode("utf-8", errors="ignore")
