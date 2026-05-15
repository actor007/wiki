"""
RAG问答服务 - 核心业务逻辑
基于LangChain + Chroma + 阿里千问大模型实现检索增强生成
包括文档向量化、相似检索、流式生成等核心功能
"""
import logging
import uuid
from typing import List, Dict, Generator
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.llms import Tongyi
import chromadb
from chromadb.config import Settings

from config import Config
from models.document import DocumentModel, DocumentChunkModel
from models.chat_history import ChatHistoryModel

logger = logging.getLogger(__name__)


class RAGService:
    """
    RAG问答服务类
    封装文档向量化、向量检索、LLM流式生成等核心功能
    """

    def __init__(self):
        """初始化RAG服务，创建嵌入模型和LLM实例"""
        # 初始化DashScope嵌入模型
        self.embeddings = DashScopeEmbeddings(
            dashscope_api_key=Config.DASHSCOPE_API_KEY,
            model=Config.EMBEDDING_MODEL_NAME
        )
        # 初始化阿里千问LLM（用于流式输出）
        self.llm = Tongyi(
            dashscope_api_key=Config.DASHSCOPE_API_KEY,
            model_name=Config.LLM_MODEL_NAME,
            temperature=Config.LLM_TEMPERATURE,
            max_tokens=Config.LLM_MAX_TOKENS,
            streaming=True  # 启用流式输出
        )
        # 初始化Chroma持久化客户端
        self.chroma_client = chromadb.PersistentClient(
            path=Config.CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        # 检查已有集合维度，若与当前嵌入模型不匹配则删除旧集合
        collection_name = Config.CHROMA_COLLECTION_NAME
        self._ensure_collection_compatible(collection_name)
        # 创建LangChain Chroma向量存储（内部 get_or_create_collection）
        self.vectorstore = Chroma(
            client=self.chroma_client,
            collection_name=collection_name,
            embedding_function=self.embeddings
        )
        # 同步 self.collection，确保与 vectorstore 使用同一个底层集合
        self.collection = self.vectorstore._collection
        logger.info("RAG服务初始化完成")
        logger.info(f"  - 嵌入模型: {Config.EMBEDDING_MODEL_NAME}")
        logger.info(f"  - LLM模型: {Config.LLM_MODEL_NAME}")
        logger.info(f"  - Chroma集合: {collection_name}")

    def _ensure_collection_compatible(self, collection_name: str):
        """
        检查已有集合的向量维度是否与当前嵌入模型兼容
        若不兼容则删除旧集合，后续由 Chroma wrapper 重新创建

        Args:
            collection_name: 集合名称
        """
        try:
            existing = self.chroma_client.get_collection(collection_name)
            count = existing.count()
            if count > 0:
                # 用当前嵌入模型生成一个测试向量，获取维度
                test_embedding = self.embeddings.embed_query("dimension check")
                current_dim = len(test_embedding)
                # 从现有集合取一个向量，获取旧维度
                sample = existing.get(limit=1, include=["embeddings"])
                if sample and sample.get("embeddings") and len(sample["embeddings"]) > 0:
                    existing_dim = len(sample["embeddings"][0])
                    if current_dim != existing_dim:
                        logger.warning(
                            f"嵌入维度不匹配: 当前模型={current_dim}维, "
                            f"已有集合={existing_dim}维 → 删除旧集合"
                        )
                        self.chroma_client.delete_collection(collection_name)
                        logger.info(f"已删除旧集合: {collection_name}")
        except Exception:
            # 集合不存在，无需处理
            pass

    def split_document(self, content: str) -> List[str]:
        """
        使用LangChain文本分割器将文档内容分块

        Args:
            content: 文档原始内容

        Returns:
            list[str]: 分块后的文本列表
        """
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=Config.CHUNK_SIZE,
            chunk_overlap=Config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
            length_function=len
        )
        chunks = text_splitter.split_text(content)
        logger.info(f"文档分块完成，共 {len(chunks)} 个块")
        return chunks

    def vectorize_document(self, doc_id: int) -> bool:
        """
        对指定文档进行向量化处理
        1. 读取文档内容
        2. 分块
        3. 向量化并存入Chroma
        4. 更新文档状态

        Args:
            doc_id: 文档ID

        Returns:
            bool: 是否向量化成功
        """
        try:
            # 1. 获取文档详情
            doc = DocumentModel.get_by_id(doc_id)
            if not doc:
                logger.error(f"文档不存在, ID={doc_id}")
                return False
            logger.info(f"开始向量化文档: {doc['title']}, ID={doc_id}")
            # 2. 更新状态为processing
            DocumentModel.update_document_status(doc_id, 'processing')
            # 3. 分块
            chunks = self.split_document(doc['content'])
            if not chunks:
                logger.warning(f"文档内容为空，无法分块, ID={doc_id}")
                DocumentModel.update_document_status(doc_id, 'failed')
                return False
            # 4. 清除旧的分块记录
            DocumentChunkModel.delete_chunks_by_document_id(doc_id)
            # 5. 批量向量化并存入Chroma和MySQL
            # 用嵌入模型一次性计算所有分块的向量（比逐条调用高效）
            chunk_embeddings = self.embeddings.embed_documents(chunks)
            for idx, chunk_text in enumerate(chunks):
                # 生成唯一的向量ID
                vector_id = f"doc_{doc_id}_chunk_{idx}_{uuid.uuid4().hex[:8]}"
                # 写入Chroma，手动传入嵌入向量
                self.collection.add(
                    ids=[vector_id],
                    embeddings=[chunk_embeddings[idx]],
                    documents=[chunk_text],
                    metadatas=[{
                        "document_id": doc_id,
                        "chunk_index": idx,
                        "title": doc['title'],
                        "category_id": doc.get('category_id', 0)
                    }]
                )
                # 保存分块记录到MySQL
                DocumentChunkModel.create_chunk(doc_id, idx, chunk_text, vector_id)
                logger.debug(f"  分块 {idx}/{len(chunks)} 向量化完成, vector_id={vector_id}")
            # 6. 更新文档状态为completed
            DocumentModel.update_document_status(doc_id, 'completed', len(chunks))
            logger.info(f"文档向量化完成: {doc['title']}, ID={doc_id}, 共{len(chunks)}个块")
            return True
        except Exception as e:
            logger.error(f"文档向量化失败, ID={doc_id}: {e}")
            DocumentModel.update_document_status(doc_id, 'failed')
            return False

    def delete_document_vectors(self, doc_id: int) -> bool:
        """
        从Chroma中删除指定文档的所有向量

        Args:
            doc_id: 文档ID

        Returns:
            bool: 是否删除成功
        """
        try:
            # 查找该文档的所有向量ID
            results = self.collection.get(
                where={"document_id": doc_id}
            )
            if results and results['ids']:
                self.collection.delete(ids=results['ids'])
                logger.info(f"从Chroma删除文档向量, doc_id={doc_id}, 共{len(results['ids'])}条")
            return True
        except Exception as e:
            logger.error(f"删除Chroma向量失败: {e}")
            return False

    def search_similar_chunks(self, query: str, top_k: int = None) -> List[Dict]:
        """
        向量相似度检索：在知识库中搜索与查询最相关的文档块

        Args:
            query: 用户查询文本
            top_k: 返回结果数量，默认取配置中的值

        Returns:
            list: 相关文档块列表，每项包含content, metadata, score
        """
        if top_k is None:
            top_k = Config.RETRIEVAL_TOP_K
        try:
            # 使用LangChain的similarity_search_with_score获取带相似度分数的结果
            docs_with_scores = self.vectorstore.similarity_search_with_score(query, k=top_k)
            results = []
            for doc, score in docs_with_scores:
                results.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata,
                    'score': float(score)
                })
            logger.info(f"向量检索完成: query='{query[:30]}...', 返回{len(results)}条结果")
            return results
        except Exception as e:
            logger.error(f"向量检索失败: {e}")
            return []

    def build_rag_prompt(self) -> ChatPromptTemplate:
        """
        构建RAG问答的Prompt模板

        Returns:
            ChatPromptTemplate: LangChain Prompt模板
        """
        template = """你是一个专业的企业内部知识库助手。请根据以下知识库中的内容回答用户的问题。

要求：
1. 只根据提供的知识库内容回答，不要编造信息。
2. 如果知识库中没有相关信息，请明确告知用户。
3. 回答要简洁、准确、专业。
4. 引用知识库中的具体信息时，可以提及文档来源。

知识库内容：
{context}

用户问题：{question}

助手回答："""
        return ChatPromptTemplate.from_template(template)

    def generate_stream_response(self, question: str, context_docs: List[Dict]) -> Generator[str, None, None]:
        """
        使用千问LLM流式生成回答

        Args:
            question: 用户问题
            context_docs: 检索到的相关文档列表

        Yields:
            str: 逐字/逐token流式输出的文本
        """
        try:
            # 构建上下文文本
            context_parts = []
            for i, doc in enumerate(context_docs):
                title = doc.get('metadata', {}).get('title', '未知文档')
                content = doc.get('content', '')
                context_parts.append(f"[文档{i + 1}: {title}]\n{content}")
            context_text = "\n\n".join(context_parts)
            # 构建Prompt
            prompt = self.build_rag_prompt()
            # 链式调用：Prompt -> LLM(流式) -> 输出
            chain = prompt | self.llm | StrOutputParser()
            # 流式生成
            logger.info(f"开始流式生成: question='{question[:50]}...'")
            for chunk in chain.stream({
                "context": context_text,
                "question": question
            }):
                yield chunk
            logger.info("流式生成完成")
        except Exception as e:
            logger.error(f"流式生成失败: {e}")
            yield f"\n[生成回答时出现异常: {str(e)}]"

    def answer_with_stream(self, user_id: int, question: str,
                           session_id: str = '') -> Generator[str, None, None]:
        """
        完整的RAG问答流程（流式）：
        1. 向量检索相关文档
        2. 流式生成回答
        3. 保存对话历史

        Args:
            user_id: 用户ID
            question: 用户问题
            session_id: 会话ID

        Yields:
            str: 流式输出的回答文本
        """
        # 1. 向量检索
        retrieved_docs = self.search_similar_chunks(question)
        # 收集回答的完整文本（用于保存）
        full_answer = ""
        sources = []
        # 构建来源信息
        seen_titles = set()
        for doc in retrieved_docs:
            title = doc.get('metadata', {}).get('title', '')
            if title and title not in seen_titles:
                sources.append({
                    'title': title,
                    'chunk_index': doc.get('metadata', {}).get('chunk_index', 0)
                })
                seen_titles.add(title)
        try:
            # 2. 流式生成
            if not retrieved_docs:
                no_result_msg = "抱歉，我在知识库中没有找到与您问题相关的信息。请您换个方式提问，或者联系管理员补充相关知识。"
                full_answer = no_result_msg
                yield no_result_msg
            else:
                for chunk in self.generate_stream_response(question, retrieved_docs):
                    full_answer += chunk
                    yield chunk
        finally:
            # 3. 保存对话历史
            ChatHistoryModel.save_chat(
                user_id=user_id,
                question=question,
                answer=full_answer,
                session_id=session_id,
                sources=sources
            )

    def get_collection_stats(self) -> Dict:
        """
        获取Chroma向量库的统计信息

        Returns:
            dict: 向量库统计信息
        """
        try:
            count = self.collection.count()
            return {
                'total_vectors': count,
                'collection_name': Config.CHROMA_COLLECTION_NAME
            }
        except Exception as e:
            logger.error(f"获取向量库统计失败: {e}")
            return {'total_vectors': 0}
