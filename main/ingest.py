from sentence_transformers import SentenceTransformer
from langchain_community.vectorstores import FAISS
from langchain.embeddings.base import Embeddings
from langchain_community.retrievers import BM25Retriever
import os
import pickle

# Load embedding model
model = SentenceTransformer('all-MiniLM-L6-v2')
def embedding(sen):
    return model.encode(sen)

class Embeddings_custom(Embeddings):
    def embed_documents(self, texts):
        return [embedding(t) for t in texts]

    def embed_query(self, text):
        return embedding(text)
    

my_embeddings = Embeddings_custom()

def save_hybrid_index(parent_docs, child_metadata, child_text, save_dir="hybrid_index"):

    os.makedirs(save_dir, exist_ok=True)

    vec_store = FAISS.from_texts(
        child_text,
        embedding=my_embeddings,
        metadatas=child_metadata
    )
    vec_store.save_local(os.path.join(save_dir, "faiss_index"))

    bm25_retriever = BM25Retriever.from_texts(
        child_text,
        metadatas=child_metadata
    )

    with open(os.path.join(save_dir, "bm25.pkl"), "wb") as f:
        pickle.dump(bm25_retriever, f)

    with open(os.path.join(save_dir, "parents.pkl"), "wb") as f:
        pickle.dump(parent_docs, f)

