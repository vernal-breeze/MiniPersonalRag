"""
MiniRAG CLI 入口

用法：
    python main.py --build              # 构建知识库索引
    python main.py --query "你的问题"     # 单次提问
    python main.py --chat                # 交互式问答
"""

import argparse
import sys
from pathlib import Path

import yaml


def load_config(config_path: str = "config.yaml") -> dict:
    path = Path(__file__).parent / config_path
    if not path.exists():
        print(f"❌ 配置文件不存在: {path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_knowledge_base(config: dict):
    from rag.loader import DocumentLoader
    from rag.vectorstore import VectorStore

    kb_config = config["knowledge_base"]
    directory = kb_config["directory"]

    print("=" * 50)
    print("  📚 MiniRAG — 构建知识库索引")
    print("=" * 50)

    print("\n📂 扫描知识库目录...")
    loader = DocumentLoader(
        chunk_size=kb_config.get("chunk_size", 500),
        chunk_overlap=kb_config.get("chunk_overlap", 100),
    )
    documents = loader.load_directory(directory)

    if not documents:
        print("❌ 未找到任何支持的文档文件")
        sys.exit(1)

    print(f"\n✅ 共加载 {len(documents)} 个文本块")

    print("\n🔢 构建向量索引...")
    vectorstore = VectorStore(
        config=config["chroma"],
        embedding_config=config["embedding"],
    )
    vectorstore.build_index(documents)

    print("\n🎉 知识库构建完成！")
    print("\n现在可以运行以下命令开始提问：")
    print("  uvicorn backend.main:app --reload --port 8080")


def query_once(config: dict, question: str):
    from rag.vectorstore import VectorStore
    from rag.engine import RAGEngine

    vectorstore = VectorStore(
        config=config["chroma"],
        embedding_config=config["embedding"],
    )

    llm_config = dict(config["llm"])
    llm_config["top_k"] = config.get("retrieval", {}).get("top_k", 3)

    engine = RAGEngine(llm_config=llm_config, vectorstore=vectorstore)

    result = engine.query(question)

    print(f"\n🤖 回复:\n{result['answer']}\n")

    if result["sources"]:
        print("📎 参考来源:")
        for i, src in enumerate(result["sources"], 1):
            page_info = f"，第{src['page']}页" if src.get("page") else ""
            print(f"  {i}. {src['source']}{page_info}")


def chat_mode(config: dict):
    from rag.vectorstore import VectorStore
    from rag.engine import RAGEngine

    vectorstore = VectorStore(
        config=config["chroma"],
        embedding_config=config["embedding"],
    )

    llm_config = dict(config["llm"])
    llm_config["top_k"] = config.get("retrieval", {}).get("top_k", 3)

    engine = RAGEngine(llm_config=llm_config, vectorstore=vectorstore)
    engine.chat_loop()


def main():
    parser = argparse.ArgumentParser(description="MiniRAG — 个人知识库问答系统")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build", action="store_true", help="构建/重建知识库索引")
    group.add_argument("--query", type=str, help="单次提问")
    group.add_argument("--chat", action="store_true", help="交互式问答模式")
    parser.add_argument("--config", type=str, default="config.yaml")

    args = parser.parse_args()
    config = load_config(args.config)

    if args.build:
        build_knowledge_base(config)
    elif args.query:
        query_once(config, args.query)
    elif args.chat:
        chat_mode(config)


if __name__ == "__main__":
    main()
