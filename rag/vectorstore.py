"""
向量化与存储模块

功能：
1. 将文本块通过 Embedding 模型转为向量
2. 存入 ChromaDB 向量数据库
3. 支持相似度检索
"""

import os
import chromadb
from pathlib import Path
from rag.loader import Document


class EmbeddingProvider:
    """Embedding 提供者：支持本地模型和 OpenAI API"""

    def __init__(self, config: dict):
        self.provider = config.get("provider", "local")
        self.model_name = config.get("model_name", "BAAI/bge-m3")
        self._model = None
        self._client = None

    def _init_local_model(self):
        """初始化本地 sentence-transformers 模型"""
        if self._model is None:
            os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
            from sentence_transformers import SentenceTransformer
            print(f"  🔄 加载本地 Embedding 模型: {self.model_name}")
            print("  ⏳ 首次运行需要下载模型，请稍候...")
            self._model = SentenceTransformer(self.model_name)
            print("  ✅ 模型加载完成")

    def _init_openai_client(self):
        """初始化 OpenAI Embedding 客户端"""
        if self._client is None:
            from openai import OpenAI
            import yaml

            config_path = Path(__file__).parent.parent / "config.yaml"
            api_key = None
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    full_config = yaml.safe_load(f)
                    api_key = full_config.get("embedding", {}).get("api_key") or \
                              full_config.get("llm", {}).get("api_key")
            except Exception:
                pass

            self._client = OpenAI(api_key=api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """将文本列表转为向量列表"""
        if self.provider == "local":
            self._init_local_model()
            embeddings = self._model.encode(texts, show_progress_bar=False)
            return [e.tolist() for e in embeddings]

        elif self.provider == "openai":
            self._init_openai_client()
            response = self._client.embeddings.create(
                model=self.model_name,
                input=texts
            )
            return [item.embedding for item in response.data]

        else:
            raise ValueError(f"不支持的 Embedding 提供者: {self.provider}")

    def embed_query(self, text: str) -> list[float]:
        """将单条查询文本转为向量"""
        return self.embed_texts([text])[0]


class VectorStore:
    """向量存储：基于 ChromaDB"""

    def __init__(self, config: dict, embedding_config: dict):
        self.persist_directory = config.get("persist_directory", "./chroma_db")
        self.collection_name = config.get("collection_name", "knowledge")
        self.embedding_provider = EmbeddingProvider(embedding_config)
        self._collection = None

    def _get_collection(self) -> chromadb.Collection:
        """获取或创建 ChromaDB 集合"""
        if self._collection is None:
            client = chromadb.PersistentClient(path=self.persist_directory)
            self._collection = client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        return self._collection

    def build_index(self, documents: list[Document], batch_size: int = 100):
        """将文档列表向量化并存入 ChromaDB"""
        collection = self._get_collection()

        existing = collection.count()
        if existing > 0:
            print(f"  🗑️  清除已有索引（{existing} 条记录）")
            client = chromadb.PersistentClient(path=self.persist_directory)
            client.delete_collection(self.collection_name)
            self._collection = None
            collection = self._get_collection()

        total = len(documents)
        print(f"  📊 共 {total} 个文本块，开始向量化...")

        for i in range(0, total, batch_size):
            batch = documents[i:i + batch_size]
            texts = [doc.content for doc in batch]
            ids = [f"doc_{i + j}" for j in range(len(batch))]
            metadatas = [
                {"source": doc.source, "page": doc.page}
                for doc in batch
            ]

            embeddings = self.embedding_provider.embed_texts(texts)

            collection.add(
                documents=texts,
                embeddings=embeddings,
                ids=ids,
                metadatas=metadatas
            )

            print(f"  ✅ 已索引 {min(i + batch_size, total)}/{total}")

        print(f"  🎉 索引构建完成！共 {collection.count()} 条记录")

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """检索与查询最相关的文档片段"""
        collection = self._get_collection()

        if collection.count() == 0:
            raise ValueError("知识库为空，请先运行 --build 构建索引")

        query_embedding = self.embedding_provider.embed_query(query)

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )

        search_results = []
        for i in range(len(results["documents"][0])):
            search_results.append({
                "content": results["documents"][0][i],
                "source": results["metadatas"][0][i].get("source", "未知"),
                "page": results["metadatas"][0][i].get("page", 0),
                "distance": results["distances"][0][i],
            })

        return search_results
