"""文档检索服务 - 基于 TF-IDF 的关键词检索"""

import os
import re
from pathlib import Path
from collections import defaultdict
import math

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class Document:
    """文档对象"""

    def __init__(self, file_path: str, content: str, title: str = ""):
        self.file_path = file_path
        self.content = content
        self.title = title or Path(file_path).stem


class DocumentService:
    """文档检索服务"""

    def __init__(self):
        self.documents: list[Document] = []
        self.word_doc_freq: dict[str, int] = defaultdict(int)  # 词频统计
        self.doc_word_count: list[dict[str, int]] = []  # 每个文档的词频
        self._loaded = False

    def load_documents(self) -> None:
        """启动时加载所有 Markdown 文档"""
        docs_dir = Path(settings.DOCS_DIR)
        if not docs_dir.exists():
            logger.warning(f"文档目录不存在: {docs_dir}")
            return

        md_files = list(docs_dir.glob("**/*.md"))
        logger.info(f"开始加载文档，共 {len(md_files)} 个文件")

        for md_file in md_files:
            try:
                content = md_file.read_text(encoding="utf-8")
                # 提取标题（第一个 # 标题）
                title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
                title = title_match.group(1) if title_match else md_file.stem

                doc = Document(
                    file_path=str(md_file.relative_to(docs_dir)),
                    content=content,
                    title=title,
                )
                self.documents.append(doc)
                logger.info(f"加载文档: {doc.title} ({doc.file_path})")

            except Exception as e:
                logger.error(f"加载文档失败 {md_file}: {e}")

        # 构建 TF-IDF 索引
        self._build_index()
        self._loaded = True
        logger.info(f"文档加载完成，共 {len(self.documents)} 个文档")

    def _build_index(self) -> None:
        """构建 TF-IDF 索引"""
        for doc in self.documents:
            words = self._tokenize(doc.content)
            word_count = defaultdict(int)
            for word in words:
                word_count[word] += 1
            for word in word_count:
                self.word_doc_freq[word] += 1
            self.doc_word_count.append(dict(word_count))

    def _tokenize(self, text: str) -> list[str]:
        """简单分词：中文按字符，英文按单词"""
        # 移除 Markdown 语法
        text = re.sub(r"```[\s\S]*?```", "", text)  # 代码块
        text = re.sub(r"`[^`]+`", "", text)  # 行内代码
        text = re.sub(r"[#*_\[\]()>-]", " ", text)  # Markdown 符号

        # 提取中文字符和英文单词
        chinese = re.findall(r"[\u4e00-\u9fff]", text)
        english = re.findall(r"[a-zA-Z]+", text.lower())

        return chinese + english

    def search(self, query: str, top_k: int = 3) -> list[Document]:
        """
        检索相关文档

        Args:
            query: 用户查询
            top_k: 返回前 K 个相关文档

        Returns:
            相关文档列表
        """
        if not self._loaded:
            self.load_documents()

        if not self.documents:
            return []

        query_words = self._tokenize(query)
        if not query_words:
            return []

        # 计算每个文档的相关性得分（TF-IDF）
        scores = []
        total_docs = len(self.documents)

        for idx, doc in enumerate(self.documents):
            score = 0.0
            doc_word_count = self.doc_word_count[idx]

            for word in query_words:
                if word in doc_word_count:
                    # TF: 词频 / 文档总词数
                    tf = doc_word_count[word] / sum(doc_word_count.values())
                    # IDF: 加平滑保证始终为正，log((总文档数+1) / (包含该词的文档数+1)) + 1
                    idf = math.log((total_docs + 1) / (self.word_doc_freq[word] + 1)) + 1
                    score += tf * idf

            scores.append((idx, score))

        # 按得分排序，返回 Top-K
        scores.sort(key=lambda x: x[1], reverse=True)
        top_indices = [idx for idx, score in scores[:top_k] if score > 0]

        return [self.documents[idx] for idx in top_indices]

    def get_all_documents(self) -> list[Document]:
        """获取所有文档（用于小规模文档直接拼接）"""
        if not self._loaded:
            self.load_documents()
        return self.documents


# 全局单例
document_service = DocumentService()
