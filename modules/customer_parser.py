# 客户管理-客户解析器(前端上传的客户资料)
# 文件名: modules/customer_parser.py

import json
from typing import List, Dict, Any
from pathlib import Path
from langchain.document_loaders import UnstructuredFileLoader
from modules.llm_provider import llm

def _parse_text_with_llm(text_content: str) -> List[Dict]:
    """
    使用LLM从纯文本中提取结构化的客户信息。
    """
    prompt = f"""
    你是一个非常专业的B2B客户资料信息提取助手。
    你的任务是仔细阅读下面提供的[原始文本]，并从中识别出所有独立的客户信息。

    你需要严格遵守以下规则：
    1.  为每一个识别出的客户，提取以下字段：'name', 'industry', 'location', 'contact', 'demand'。
    2.  **提取逻辑**：
        - 'name': 客户的公司或工厂全名。
        - 'industry': 客户所属的行业。
        - 'location': 客户所在的地理位置（省、市等）。
        - 'contact': 文本中提到的联系人、电话或邮箱等。
        - 'demand': 客户的潜在需求、痛点或相关动态描述。
    3.  **格式要求**：你的输出必须是一个严格的JSON格式的列表，列表中的每个对象代表一个客户。
    4.  **空值处理**：如果在文本中找不到某个字段的信息，请使用空字符串 "" 作为该字段的值。
    5.  **空文本处理**：如果[原始文本]中不包含任何有效的客户信息，你必须返回一个空列表 []。
    6.  **无多余解释**：除了JSON列表本身，不要返回任何其他文字。

    [原始文本]
    {text_content}
    """
    try:
        response = llm.invoke(prompt)
        # 尝试清理和加载JSON
        clean_response = response.strip().strip("```json").strip("```")
        customer_list = json.loads(clean_response)
        if isinstance(customer_list, list):
            return customer_list
        return []
    except Exception as e:
        print(f"[错误] LLM解析文本失败: {e}")
        # 可以选择抛出更具体的错误给前端
        raise ValueError(f"AI解析文本失败，请检查文本内容是否清晰或稍后重试。AI原始返回: {response}")

def parse_customer_file(uploaded_file: Any) -> List[Dict]:
    """
    智能解析上传的客户文件，自动判断文件类型并选择相应解析方式。
    """
    if uploaded_file is None:
        return []

    file_name = uploaded_file.name
    file_type = uploaded_file.type

    print(f"[信息] 正在解析文件: {file_name}, 类型: {file_type}")

    if file_type == "application/json":
        try:
            file_content = uploaded_file.read().decode("utf-8")
            return json.loads(file_content)
        except Exception as e:
            raise ValueError(f"解析JSON文件失败: {e}")
    
    # 对于txt, docx等非结构化文件
    elif file_type.startswith("text/") or "document" in file_type:
        # 为了使用LangChain的加载器，需要先将文件临时保存到本地
        temp_dir = Path("data/temp_uploads")
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / file_name
        
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getvalue())
        
        try:
            # 使用UnstructuredFileLoader读取文本内容
            loader = UnstructuredFileLoader(str(temp_path))
            docs = loader.load()
            text_content = "\n".join([doc.page_content for doc in docs])
            
            # 清理临时文件
            temp_path.unlink()
            
            # 调用LLM进行智能解析
            return _parse_text_with_llm(text_content)
        
        except Exception as e:
            # 确保即使出错也清理临时文件
            if temp_path.exists():
                temp_path.unlink()
            raise e
    else:
        raise ValueError(f"不支持的文件类型: {file_type}")