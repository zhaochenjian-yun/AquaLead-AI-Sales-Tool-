# 企业文档上传与入库
# 文件名: modules/enterprise_ingest.py

from pathlib import Path
from typing import List

from langchain.docstore.document import Document
from langchain.document_loaders import UnstructuredFileLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from modules.vector_store_utils import save_vector_store, ENTERPRISE_KNOWLEDGE_PATH

# 临时文件存储目录
TEMP_FILES_DIR = Path("data/temp_uploads")

def ingest_enterprise_documents(uploaded_files: List) -> int:
    """
    接收Streamlit上传的企业文档列表，进行加载、切分并存储为向量库。
    返回成功处理的文档块（chunks）数量。
    """
    if not uploaded_files:
        return 0

    docs = []
    TEMP_FILES_DIR.mkdir(parents=True, exist_ok=True)

    for file in uploaded_files:
        try:
            # 保存到临时路径以便加载器读取
            temp_path = TEMP_FILES_DIR / file.name
            with open(temp_path, "wb") as f:
                f.write(file.getvalue())

            # 使用UnstructuredFileLoader加载文件内容
            loader = UnstructuredFileLoader(str(temp_path))
            docs.extend(loader.load())

            # 处理完毕后删除临时文件
            temp_path.unlink()

        except Exception as e:
            print(f"[警告] 文档 {file.name} 加载失败: {e}")
    
    # 清理可能残留的临时目录
    if not any(TEMP_FILES_DIR.iterdir()):
        TEMP_FILES_DIR.rmdir()

    if not docs:
        return 0

    # 切分文本
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)

    # 存储向量库，现在调用的是我们更新后的通用函数
    save_vector_store(chunks, str(ENTERPRISE_KNOWLEDGE_PATH))
    
    return len(chunks)