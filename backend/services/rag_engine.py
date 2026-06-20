from dotenv import load_dotenv
import os

# 必须在导入 chromadb/sentence-transformers 之前加载环境变量
# 确保 TRANSFORMERS_OFFLINE=1 在模型初始化前生效
load_dotenv()

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from typing import List

CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_data")

# 使用sentence-transformers的中文多语言模型
_embedding_fn = SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)

_client = chromadb.PersistentClient(path=CHROMA_PATH)


def get_collection(collection_name: str):
    return _client.get_or_create_collection(
        name=collection_name,
        embedding_function=_embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )


def index_chunks(collection_name: str, chunks: List[str], paper_id: int):
    """将文本块向量化并存入ChromaDB"""
    collection = get_collection(collection_name)
    ids = [f"paper_{paper_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"paper_id": paper_id, "chunk_index": i} for i in range(len(chunks))]
    collection.add(documents=chunks, ids=ids, metadatas=metadatas)


def retrieve_relevant_chunks(collection_name: str, query: str, top_k: int = 5) -> List[str]:
    """根据问题检索最相关的文本块"""
    collection = get_collection(collection_name)
    results = collection.query(
        query_texts=[query],
        n_results=min(top_k, collection.count()),
    )
    if results and results["documents"]:
        return results["documents"][0]
    return []


def delete_collection(collection_name: str):
    """删除文献对应的向量集合"""
    try:
        _client.delete_collection(collection_name)
    except Exception:
        pass
