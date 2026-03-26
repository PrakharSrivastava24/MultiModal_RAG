import subprocess
from pathlib import Path
from preprocesspdf import pdfprocess,csvprocess

def convert_doc_to_pdf(input_file: Path, outdir: Path) -> Path:
    input_file = Path(input_file).resolve()
    outdir = Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    suffix = input_file.suffix.lower()
    if suffix == ".pptx":
        export = "pdf:impress_pdf_Export"
    elif suffix == ".docx":
        export = "pdf:writer_pdf_Export"
    else:
        export = "pdf"
    subprocess.run(
        [
            'soffice', '--headless',
            '--convert-to', export,
            '--outdir', str(outdir),
            str(input_file)
        ],
        check=True
    )
    return outdir / input_file.with_suffix('.pdf').name


ocrbased = {
    ".pdf",
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"
    }


def get_chunks(input_doc_path, chat_id):

    parent_docs = {}
    all_metadata = []
    child_text = []
    child_metadata = []

    suffix = input_doc_path.suffix.lower()

    try:

        if suffix in ocrbased:
            docs, mt, ctxt, cmt = pdfprocess(input_doc_path, chat_id)

        elif suffix in [".docx", ".pptx"]:
            input_doc_path = convert_doc_to_pdf(input_doc_path, input_doc_path.parent)
            docs, mt, ctxt, cmt = pdfprocess(input_doc_path, chat_id)

        elif suffix == ".csv":
             docs, mt, ctxt, cmt = csvprocess(input_doc_path)

        else:
            return parent_docs, all_metadata, child_text, child_metadata

        parent_docs.update(docs)
        all_metadata.extend(mt)
        child_text.extend(ctxt)
        child_metadata.extend(cmt)

    except Exception:
        raise

    return parent_docs, all_metadata, child_text, child_metadata