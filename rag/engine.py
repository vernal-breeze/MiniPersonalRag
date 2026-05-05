"""
RAG 核心引擎

检索相关文档 → 组装 Prompt → 调用 LLM → 返回结果
支持单轮问答和多轮对话
"""

from openai import OpenAI
from rag.vectorstore import VectorStore
from rag.prompts import SYSTEM_PROMPT, RAG_PROMPT_TEMPLATE


class RAGEngine:
    """RAG 引擎：检索 + 生成"""

    def __init__(self, llm_config: dict, vectorstore: VectorStore, store=None):
        self.vectorstore = vectorstore
        self.store = store
        self.top_k = llm_config.get("top_k", 3)

        self.client = OpenAI(
            api_key=llm_config.get("api_key"),
            base_url=llm_config.get("base_url", "https://api.openai.com/v1"),
        )
        self.model = llm_config.get("model", "gpt-3.5-turbo")
        self.temperature = llm_config.get("temperature", 0.7)
        self.max_tokens = llm_config.get("max_tokens", 2000)

    def query(self, question: str, show_sources: bool = True) -> dict:
        """单轮问答（CLI 用）"""
        search_results = self.vectorstore.search(question, top_k=self.top_k)

        context_parts = []
        sources = []
        for i, result in enumerate(search_results, 1):
            source_info = f"[来源{i}: {result['source']}"
            if result.get("page"):
                source_info += f", 第{result['page']}页"
            source_info += "]"
            context_parts.append(f"{source_info}\n{result['content']}")
            sources.append({
                "source": result["source"],
                "page": result.get("page", 0),
                "content": result["content"][:200] + "..." if len(result["content"]) > 200 else result["content"],
                "distance": result.get("distance", 0),
            })

        context = "\n\n".join(context_parts)
        user_prompt = RAG_PROMPT_TEMPLATE.format(context=context, question=question)

        print("  🤖 正在生成回复...")
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )

        return {
            "answer": response.choices[0].message.content,
            "sources": sources if show_sources else [],
        }

    def query_with_history(self, question: str, history: list[dict] = None) -> dict:
        """带历史上下文的多轮对话（Web 用）"""
        search_results = self.vectorstore.search(question, top_k=self.top_k)

        context_parts = []
        sources = []
        for i, result in enumerate(search_results, 1):
            source_info = f"[来源{i}: {result['source']}"
            if result.get("page"):
                source_info += f", 第{result['page']}页"
            source_info += "]"
            context_parts.append(f"{source_info}\n{result['content']}")
            sources.append({
                "source": result["source"],
                "page": result.get("page", 0),
                "content": result["content"][:200] + "..." if len(result["content"]) > 200 else result["content"],
                "distance": result.get("distance", 0),
            })

        context = "\n\n".join(context_parts)

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        if history:
            recent_history = history[-20:]
            for msg in recent_history:
                messages.append({"role": msg["role"], "content": msg["content"]})

        user_prompt = RAG_PROMPT_TEMPLATE.format(context=context, question=question)
        messages.append({"role": "user", "content": user_prompt})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )

        return {
            "answer": response.choices[0].message.content,
            "sources": sources,
        }

    def chat_loop(self):
        """CLI 交互循环"""
        print("\n" + "=" * 50)
        print("  📚 MiniRAG 知识库问答系统")
        print("  输入问题开始提问，输入 'quit' 退出")
        print("=" * 50 + "\n")

        while True:
            try:
                question = input("👤 你: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n👋 再见！")
                break

            if not question:
                continue
            if question.lower() in ("quit", "exit", "q"):
                print("👋 再见！")
                break

            result = self.query(question)
            print(f"\n🤖 助手: {result['answer']}\n")

            if result["sources"]:
                print("📎 参考来源:")
                for i, src in enumerate(result["sources"], 1):
                    page_info = f"，第{src['page']}页" if src.get("page") else ""
                    print(f"  {i}. {src['source']}{page_info}")
                print()
