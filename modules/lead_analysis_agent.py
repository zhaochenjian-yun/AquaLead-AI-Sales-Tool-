#客户分析链-构建 LCEL 链分析客户背景并生成策略建议
# 文件名: modules/lead_analysis_agent.py

from typing import Dict, Optional
from langchain.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from modules.llm_provider import llm
from modules.vector_store_utils import load_vector_store, ENTERPRISE_KNOWLEDGE_PATH

TEMPLATE = """
你是一名B2B销售策略专家，正在为净水材料公司的销售人员分析一个潜在客户，并制定个性化销售策略。

[客户基本信息]
公司名：{name}
核心需求/相关动态：{demand}

[背景资料]
{context}

请基于以上所有内容，给出一份简洁、可执行的分析报告，包含如下几点：
1. **核心痛点分析**：推测该客户在净水、环保方面可能遇到的核心问题。
2. **潜在商机判断**：这对我们的产品（如聚合氯化铝）意味着什么商业价值？
3. **建议销售策略**：我们应该如何切入？优先展示哪些产品或服务？
4. **沟通开场白建议**：可以参考的话术开场白。

要求内容真实可靠、言简意赅，适合业务人员快速参考。
"""

prompt = PromptTemplate.from_template(TEMPLATE)

def analyze_customer_lead(customer: Dict, context: Optional[str] = None) -> str:
    """
    分析单个客户，结合企业知识库或外部信息，输出销售建议。
    """
    print(f"[分析模块] 正在分析客户：{customer.get('name', '未知客户')}...")

    # 如果没有外部传入的上下文，则从企业知识库中检索
    if context is None:
        try:
            vector_store = load_vector_store(str(ENTERPRISE_KNOWLEDGE_PATH))
            retriever = vector_store.as_retriever()
            # 使用客户需求或名称作为检索查询
            query = customer.get("demand") or customer.get("name")
            context = "\n\n".join(doc.page_content for doc in retriever.invoke(query))
            if not context:
                context = "无相关的企业内部知识库信息。"
        except FileNotFoundError:
            context = "企业知识库未建立，无法获取内部参考信息。"

    chain = (
        RunnablePassthrough.assign(context=lambda x: context)
        | prompt
        | llm
        | StrOutputParser()
    )
    
    return chain.invoke(customer)