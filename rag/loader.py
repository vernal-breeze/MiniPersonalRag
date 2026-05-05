"""
文档加载与解析模块

支持格式：TXT、Markdown、PDF、Word/DOCX
功能：扫描目录 → 解析文档 → 切分文本块
"""

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Document:
    """表示一个文档片段"""
    content: str       # 文本内容
    source: str        # 来源文件名
    page: int = 0      # 所在页码（PDF 用）


class DocumentLoader:
    """文档加载器：解析多种格式并切分为文本块"""

    SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def load_directory(self, directory: str) -> list[Document]:
        """加载目录下所有支持的文档"""
        all_documents = []
        dir_path = Path(directory)

        if not dir_path.exists():
            raise FileNotFoundError(f"知识库目录不存在: {directory}")

        files = sorted(dir_path.rglob("*"))
        for file_path in files:
            if file_path.is_file() and file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                print(f"  📄 加载: {file_path.name}")
                docs = self.load_file(str(file_path))
                all_documents.extend(docs)

        return all_documents

    def load_file(self, file_path: str) -> list[Document]:
        """加载单个文件并切分为文本块"""
        suffix = Path(file_path).suffix.lower()

        if suffix in (".txt", ".md"):
            text = self._load_text(file_path)
            chunks = self._split_text(text)
            return [Document(content=chunk, source=Path(file_path).name) for chunk in chunks]

        elif suffix == ".pdf":
            return self._load_pdf(file_path)

        elif suffix == ".docx":
            text = self._load_docx(file_path)
            chunks = self._split_text(text)
            return [Document(content=chunk, source=Path(file_path).name) for chunk in chunks]

        else:
            print(f"  ⚠️  不支持的格式: {suffix}")
            return []

    def _load_text(self, file_path: str) -> str:
        """加载纯文本/Markdown 文件（多编码兼容）"""
        encodings = ["utf-8", "gbk", "gb2312", "latin-1"]
        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    return f.read()
            except (UnicodeDecodeError, UnicodeError):
                continue
        raise ValueError(f"无法解码文件: {file_path}")

    def _load_pdf(self, file_path: str) -> list[Document]:
        """加载 PDF 文件（按页切分）"""
        import fitz  # PyMuPDF

        documents = []
        doc = fitz.open(file_path)
        source_name = Path(file_path).name

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text").strip()
            if text:
                chunks = self._split_text(text)
                for chunk in chunks:
                    documents.append(Document(
                        content=chunk,
                        source=source_name,
                        page=page_num + 1
                    ))

        doc.close()
        return documents

    def _load_docx(self, file_path: str) -> str:
        """加载 Word/DOCX 文件"""
        from docx import Document

        doc = Document(file_path)
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        return "\n\n".join(paragraphs)

    def _split_text(self, text: str) -> list[str]:
        """将文本切分为固定大小的块，保留段落完整性"""
        if not text.strip():
            return []

        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            if len(current_chunk) + len(para) + 2 <= self.chunk_size:
                current_chunk = f"{current_chunk}\n\n{para}" if current_chunk else para
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())

                if len(para) > self.chunk_size:
                    sub_chunks = self._force_split(para)
                    chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1] if sub_chunks else ""
                else:
                    if current_chunk and self.chunk_overlap > 0:
                        overlap_text = current_chunk[-self.chunk_overlap:]
                        current_chunk = f"{overlap_text}\n\n{para}"
                    else:
                        current_chunk = para

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks

    def _force_split(self, text: str) -> list[str]:
        """强制按固定长度切分长文本"""
        chunks = []
        start = 0
        step = max(self.chunk_size - self.chunk_overlap, 1)
        while start < len(text):
            end = start + self.chunk_size
            chunks.append(text[start:end])
            start += step
        return chunks
