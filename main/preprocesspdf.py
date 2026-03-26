import base64
import time
import pandas as pd
import uuid
from pathlib import Path
from collections import defaultdict
from dotenv import load_dotenv
from docling.document_converter import DocumentConverter, PdfFormatOption , ImageFormatOption
from docling.datamodel.document import TableItem, PictureItem
from docling.datamodel.pipeline_options import PdfPipelineOptions, EasyOcrOptions
from docling.datamodel.base_models import InputFormat
from docling.chunking import HierarchicalChunker
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
import subprocess
load_dotenv(override=True)
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
IMAGE_RESOLUTION_SCALE = 2.0


child_splitter = RecursiveCharacterTextSplitter(chunk_size = 300,chunk_overlap=50)

def image_to_base64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def pdfprocess(input_doc_path,chat_id):
    all_text = []
    all_metadata = []
    child_text = []
    child_metadata = []

    pipeline_options = PdfPipelineOptions()
    pipeline_options.images_scale = IMAGE_RESOLUTION_SCALE
    pipeline_options.generate_page_images = True
    pipeline_options.generate_picture_images = True
    pipeline_options.do_ocr = True
    pipeline_options.allow_external_plugins=True
    pipeline_options.ocr_options = EasyOcrOptions()

    doc_converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
                        InputFormat.IMAGE: ImageFormatOption(pipeline_options=pipeline_options),
                       }
    )

    conv_res = doc_converter.convert(input_doc_path)
    doc = conv_res.document
    doc_filename = conv_res.input.file.stem

    pages_with_visuals = set()
    headtext = defaultdict(list)
    headmeta = defaultdict(set)

    chunker = HierarchicalChunker()
    chunk_iter = chunker.chunk(dl_doc=doc)

    for chunk in chunk_iter:
        heading = chunk.meta.headings[0] if chunk.meta.headings else "General"
        headtext[heading].append(chunk.text)

        meta = getattr(chunk, "meta", None)
        origin = getattr(meta, "origin", None)
        fname = getattr(origin, "filename", str(input_doc_path.name))

        if meta and hasattr(meta, "doc_items"):
         for item in meta.doc_items:
            if hasattr(item, "prov") and item.prov:
                for p in item.prov:
                    if p.page_no is not None:
                        headmeta[heading].add(p.page_no)

    for heading, texts in headtext.items():
        all_text.append(f"{heading}\n\n" + " ".join(texts))
        all_metadata.append({
            "filename": fname,
            "Section": heading,
            "page_numbers": sorted(list(headmeta[heading]))
        })

    for element, _level in doc.iterate_items():
        if isinstance(element, (TableItem, PictureItem)):
            for prov in element.prov:
                pages_with_visuals.add(prov.page_no)

    output_dir = Path(f"server_storage/{chat_id}/rsc")
    output_dir.mkdir(parents=True, exist_ok=True)

    pages_to_process = sorted(list(pages_with_visuals))
    batch_size = 4

    for i in range(0, len(pages_to_process), batch_size):
        batch = pages_to_process[i : i + batch_size]
        human_pages = [p + 1 for p in batch]

        content_parts = [
            {"type": "text", "text": f"You're an AI Assistant for RAG.Images are from pages {human_pages}. Give a detailed description of any Table or picture content. Ignore those images which don't have any tables/charts/pictures.Description of tables should provide complete information without missing any detail(not a overview).Give heading/title and then continue the description.Give values and be precise.Avoid conversation fillers"}
        ]
        for p_no in batch:
            page = doc.pages[p_no]
            img_path = output_dir / f"{doc_filename}-page-{p_no + 1}.png"
            page.image.pil_image.save(img_path, format="PNG")

            content_parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{image_to_base64(str(img_path))}"}
            })
        try:
            res = llm.invoke([HumanMessage(content=content_parts)])
            
            if res.content.strip():
                all_text.append(res.content)
                all_metadata.append({
                    "filename": fname,
                    "page_numbers": human_pages # List of 1-4 pages
                })  #gemini
            
                time.sleep(5)
        except Exception as e:
            time.sleep(20)
    parent_doc = {}
    for i , full_text in enumerate(all_text):
      parent_id = str(uuid.uuid4())
      parent_doc[parent_id] = {"full_text" : full_text,"metadata":all_metadata[i]}
      subchunks = child_splitter.split_text(full_text)
      for subchunk in subchunks:
            child_text.append(subchunk)
            child_metadata.append({
                "parent_id" : parent_id
            })
    return parent_doc, all_metadata , child_text , child_metadata

import ollama

def csvprocess(input_doc_path):
    df= pd.read_csv(input_doc_path)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_colwidth', None)
    df_clean = df.fillna("")
    prompt = f"""
    Here is a CSV dataset:
    {str(df_clean.to_markdown(index=False))}
    You're an AI Assistant for RAG.Your task is to give a detail comprehension of the dataset.Provide values and be precise.If required give mean,median,maximum,minimum for specific columns only.Structure the answer properly.Avoid conversation fillers."""    
    response = ollama.chat(
        model="qwen3.5:4b",
        messages=[{"role": "user", "content": prompt}],
        think = False,
        options={
        'keep_alive': 0
    },
    )
    subprocess.run(["ollama", "stop", "qwen3.5:4b"])

    full_text = response["message"]["content"]
    parent_doc = {}
    child_text = []
    child_metadata = []
    all_metadata=[{
        "filename":input_doc_path.name
    }]
    parent_id = str(uuid.uuid4())
    parent_doc[parent_id] = {"full_text":full_text,"metadata":all_metadata[0]}
    print(full_text)
    subchunks = child_splitter.split_text(full_text)
    for subchunk in subchunks:
        child_text.append(subchunk)
        child_metadata.append({
            "parent_id": parent_id
        })
    return parent_doc , all_metadata , child_text , child_metadata

    
