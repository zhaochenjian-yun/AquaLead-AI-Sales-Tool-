#向量库读写工具-统一封装向量库的加载与保存（企业、客户）
# 文件名: modules/vector_store_utils.py

import os
from pathlib import Path
from typing import List

from langchain.docstore.document import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

# 统一模型名称
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
# FAISS索引文件名
INDEX_NAME = "index"

# 基础路径定义
BASE_VECTOR_STORE_DIR = Path("data/vector_store")
ENTERPRISE_KNOWLEDGE_PATH = BASE_VECTOR_STORE_DIR / "enterprise_knowledge"
CUSTOMER_KNOWLEDGE_PATH = BASE_VECTOR_STORE_DIR / "customer_knowledge"

# 单例模式，避免重复加载模型
_embedding_model = None

def get_embedding_model():
    """获取全局唯一的嵌入模型实例"""
    global _embedding_model
    if _embedding_model is None:
        print("[信息] 正在加载嵌入模型 (HuggingFace)...")
        _embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
        print("[信息] 嵌入模型加载完毕。")
    return _embedding_model

def save_vector_store(docs: List[Document], db_path: str):
    """
    将文档向量化并保存到指定的路径。
    :param docs: LangChain的文档对象列表。
    :param db_path: 向量数据库的保存目录路径。
    """
    if not docs:
        print("[警告] 尝试保存空的文档列表，操作已跳过。")
        return
        
    embedding_model = get_embedding_model()
    # 从文档创建FAISS索引
    vectorstore = FAISS.from_documents(docs, embedding_model)
    # 保存到本地
    Path(db_path).mkdir(parents=True, exist_ok=True)
    vectorstore.save_local(folder_path=db_path, index_name=INDEX_NAME)
    print(f"[成功] 向量数据库已保存至: {db_path}")

def load_vector_store(db_path: str) -> FAISS:
    """
    从指定路径加载一个FAISS向量数据库。
    :param db_path: 向量数据库所在的目录路径。
    :return: FAISS向量存储对象。
    """
    if not Path(db_path).exists():
        raise FileNotFoundError(f"向量数据库路径不存在: {db_path}")

    embedding_model = get_embedding_model()
    print(f"[信息] 正在从 {db_path} 加载向量数据库...")
    vectorstore = FAISS.load_local(
        folder_path=db_path,
        embeddings=embedding_model,
        index_name=INDEX_NAME,
        allow_dangerous_deserialization=True  # FAISS需要此项授权
    )
    print("[信息] 向量数据库加载完毕。")
    return vectorstore