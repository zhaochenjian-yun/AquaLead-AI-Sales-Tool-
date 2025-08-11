#企业问答链-用于结合向量库进行企业知识问答的 LCEL 链
# 文件名: modules/enterprise_qa_chain.py

from langchain.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from modules.llm_provider import llm
from modules.vector_store_utils import load_vector_store, ENTERPRISE_KNOWLEDGE_PATH

# 提问模板
QA_TEMPLATE = """
你是一位净水材料领域的资深企业顾问。请严格根据下面提供的企业背景资料来回答问题。如果资料中没有相关信息，就直接说“缺乏相关资料，我无法回答这个问题”。

[企业背景资料]
{context}

[用户问题]
{question}
"""

qa_prompt = PromptTemplate(
    input_variables=["question", "context"],
    template=QA_TEMPLATE,
)

def get_enterprise_answer(question: str) -> str:
    """
    构建并执行企业知识问答链。
    """
    try:
        # 调用我们新的、通用的加载函数
        vector_store = load_vector_store(str(ENTERPRISE_KNOWLEDGE_PATH))
        retriever = vector_store.as_retriever()

        # 构建LCEL链
        chain = (
            RunnablePassthrough.assign(
                context=RunnableLambda(
                    lambda x: retriever.invoke(x["question"])
                ) | (lambda docs: "\n\n".join(doc.page_content for doc in docs))
            )
            | qa_prompt
            | llm
            | StrOutputParser()
        )

        result = chain.invoke({"question": question})
        return result
    
    except FileNotFoundError:
        return "错误：企业知识库尚未建立。请先在“企业知识”页面上传文档并构建知识库。"
    except Exception as e:
        print(f"问答链执行出错: {e}")
        return "抱歉，回答问题时发生了一个内部错误。"