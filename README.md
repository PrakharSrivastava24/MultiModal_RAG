# MultiModal RAG

A multimodal RAG system that allows users to upload and query diverse document types, including **PDF, DOCX, PPTX, and CSV files**. It provides a unified interface to search and retrieve information from unstructured text, structured **tables**, and **visual elements like charts or images**. This ensures that natural language queries receive comprehensive, grounded responses, whether the required evidence is located in a paragraph, a spreadsheet cell, or a presentation slide.

---

# Features

### Multimodal Querying
- Query information across **multiple file formats** including documents, PDFs, images, and structured datasets.
- Supports understanding of **tables, charts, and images**, enabling richer information retrieval from visual and textual sources.

### Hybrid Retrieval System
- Uses a **hybrid retriever** combining:
  - **BM25** for keyword-based search
  - **Vector embeddings** for semantic search  
- Improves retrieval accuracy by capturing both **exact matches and contextual meaning**.

### Cross-Encoder Reranking
- Retrieved results are reranked using a **cross-encoder model**.
- This improves relevance by scoring the relationship between the **query and retrieved chunks** more precisely.

### Small-to-Big Retrieval Strategy
- The system first retrieves **smaller chunks** for higher precision.
- Relevant chunks are then **expanded to larger contextual sections** before being sent to the LLM.
- This ensures **accurate retrieval while preserving full context for reasoning**.

### Intelligent Document Chunking
- Documents are split using **title and section-based chunking**.
- Maintains semantic structure and improves retrieval quality compared to naive chunking.

### CSV Dataset Analysis
- Uses the **Qwen3.5:4b** local model for analyzing and summarizing CSV datasets.
- The model's **long context window** allows it to process larger portions of structured data efficiently.

### Querying
- Uses **Gemini 2.5 Flash** for fast inference when answering user queries.
- Provides strong reasoning and multimodal understanding.


---

# Installation

## 1. Clone the repository

```bash
git clone https://github.com/PrakharSrivastava24/MultiModal_RAG.git
cd MultiModal_RAG
```

## 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

# Document Conversion Setup (Linux)

This project converts various document formats into **PDF** before processing them in the RAG pipeline.

Install the required LibreOffice packages:

```bash
sudo apt-get install -y \
  libreoffice-calc \
  libreoffice-writer \
  libreoffice-impress \
  fonts-dejavu \
  fonts-liberation
```

LibreOffice is used to convert common document formats such as:

- `.docx`
- `.pptx`

into **PDF files**.

---

# Document Conversion Script

The file **`pdfchunks.py`** contains the script responsible for converting documents to PDF.

If you plan to support additional file formats, modify the conversion logic inside `pdfchunks.py` accordingly.

---

# Local Model Setup (Recommended)


## Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Verify installation:

```bash
ollama --version
```

## Install the required model

```bash
ollama pull qwen3.5:4b
```

Test the model:

```bash
ollama run qwen3.5:4b
```

This model is used for **CSV querying and reasoning over structured data**.

---

# Environment Configuration

This project requires a `.env` file to store the **Gemini API key** when using the cloud model and initialization of database (MySQL).

Create a `.env` file in the project root directory.

Example:

```
GEMINI_API_KEY=your_api_key_here
DB_USER=database_user_name
DB_PASSWORD=database_password
DB_HOST="localhost"
DB_NAME=database_name
```
---

# Running the Project
Navigate to main:

```bash
cd main
```
Initialize MySQL database:

```bash
python init_db.py
```

Run the main program:

```bash
fastapi run main.py
```

---

# Example Use Cases

- Dataset analysis
- Financial reports
- Research document querying
- Knowledge base assistants
- Document analytics systems

---
# Tech Stack
- **LangChain**
- **FastAPI**
- **Docling (IBM)** for PDF processing
- **SQLAlchemy**
- **MySQL**

---

# Hardware Recommendations

For running local models:

Minimum:
```
16 GB RAM
GPU with 6GB+ VRAM
Example: RTX 3050
```
---

# Project Structure

```
/
├── frontend/
│   └── index.html
│   └── scriptmain.js
│   └── stylemain.css
│   └── uploadfilescript.js
├── main/
│   └── database.py
│   └── databasemodels.py
│   └── ingest.py
│   └── main.py
│   └── init_db.py
│   └── pdfchunks.py
│   └── preprocesspdf.py
│   └── queryresponse.py
├── requirements.txt
├── .env
├── demo/
│   └── demo.mp4
└── README.md
```

---

# License

MIT License
