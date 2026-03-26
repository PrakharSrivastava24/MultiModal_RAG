import pickle
import ollama
import os
from langchain_community.vectorstores import FAISS
from langchain_classic.retrievers import EnsembleRetriever
from sentence_transformers import SentenceTransformer
from langchain.embeddings.base import Embeddings
from sentence_transformers import CrossEncoder
from langchain_classic.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import GoogleGenerativeAI
from database import sessionlocal
from databasemodels import Message
import os
from dotenv import load_dotenv

load_dotenv(override=True)
# Load models
model = SentenceTransformer('all-MiniLM-L6-v2')
llm = GoogleGenerativeAI(model='gemini-2.5-flash')

reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')

def embedding(sen):
    return model.encode(sen)


class Embeddings_custom(Embeddings):
    def embed_documents(self, texts):
        return [embedding(t) for t in texts]

    def embed_query(self, text):
        return embedding(text)
    


my_embeddings = Embeddings_custom()

def load_retriever(save_dir:str):
    vectorstore = FAISS.load_local(
        os.path.join(save_dir, "faiss_index"), 
        my_embeddings, 
        allow_dangerous_deserialization=True 
    )
    faiss_retriever = vectorstore.as_retriever(search_kwargs={"k": 30},search_type="mmr")
    
    with open(os.path.join(save_dir, "bm25.pkl"), "rb") as f:
        bm25_retriever = pickle.load(f)
        bm25_retriever.k = 30        
    return EnsembleRetriever(
        retrievers=[bm25_retriever, faiss_retriever],
        weights=[0.4, 0.6]
    )

from sqlalchemy import select
def chatmemory(chat_id):
    with sessionlocal() as session:
        stmt = (
            select(Message)
            .where(Message.chat_id == chat_id)
            .order_by(Message.created_at.desc())
            .limit(5)
        )

        rows = session.execute(stmt).scalars().all()
        rows.reverse()

        return [
            {
                "sender": m.sender.value,
                "content": m.content,
                "time": m.created_at
            }
            for m in rows
        ]
def format_memory(mem):
    return "\n".join(
        f"{m['sender']}: {m['content']}"
        for m in mem
    )

def format_metadata(meta):
    filename = meta.get("filename", "Unknown File")
    pages = meta.get("page_numbers", [])
    heading = meta.get("Section", None)

    page_str = f"Pages {min(pages)}-{max(pages)}" if len(pages) > 1 else f"Page {pages[0]}" if pages else ""

    if heading:
        return f"Source: {filename} | Section: {heading} | {page_str}"
    else:
        return f"Source: {filename} | {page_str}"

def query(chatid:int,query:str):
    with open(f"server_storage/{chatid}/hybrid_index/parents.pkl", "rb") as f:
        parent_doc = pickle.load(f)
    retriever = load_retriever(f"server_storage/{chatid}/hybrid_index")
    retrieved_docs = retriever.invoke(query)
    pairs = [(query, d.page_content) for d in retrieved_docs]
    scores = reranker.predict(pairs)
    # Re-rank docs by reranker score
    reranked = [d for _, d in sorted(zip(scores, retrieved_docs), key=lambda x: x[0], reverse=True)]
    final_context = []
    seen_indices = set()
    
    for d in reranked:
        parent_idx = d.metadata["parent_id"]        
        if parent_idx not in seen_indices:
            meta_text = format_metadata(parent_doc[parent_idx]["metadata"])
            final_context.append(parent_doc[parent_idx]["full_text"] +"\n\n" + meta_text)
            seen_indices.add(parent_idx)

        if len(final_context) >= 6: 
            break
    prompt = PromptTemplate(
    input_variables=["query", "chunks", "memory"],
    template="""
You are an AI assistant operating in a Retrieval-Augmented Generation (RAG) system.
You are provided with:
- A user query
- Retrieved context chunks
- Optional chat history chunks
- Source metadata embedded within the chunks

INSTRUCTIONS:
1. Answer the query using ONLY the provided chunks(retreived+chat history).
2. Do not use external knowledge.
3. If the answer cannot be derived from the chunks(0 information), respond exactly:
   "Couldn't fetch answer".If and only if there is some information give a partial answer.

4. After the answer, add a new section titled:

## Source

5. Under "Source", list ONLY the metadata corresponding to the chunks actually used in the answer.

6. Extract and display metadata fields intelligently, including:
   - Filename
   - Page number(s)
   - Section / Heading (if available)
   - Any other relevant metadata present
   - Group them if same files

7. Do NOT:
   - Invent sources
   - Guess missing metadata
   - Output raw dictionaries
   - Include unused sources
   - Repeat the answer inside the source section
   - Add conversational fillers

8. Format sources cleanly. Example:

Filename: myfile.pdf  
Page numbers: 7–10  
Section: Billing  

---

User Query:
{query}

Retrieved Chunks:
{chunks}

Chat History Chunks:
{memory}
""")
    chains = prompt | llm | StrOutputParser()
    mem = chatmemory(chat_id=chatid) or []
    memory_text = format_memory(mem)
    context_text = "\n\n".join(final_context)
    res = chains.invoke({"query":query,"chunks":context_text,"memory":memory_text})
    return res
