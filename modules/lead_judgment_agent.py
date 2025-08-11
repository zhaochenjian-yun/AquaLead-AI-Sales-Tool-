#基于搜索结果判断客户是否近期有采购意向(与search_tool配合)

import os
from dotenv import load_dotenv
from modules.search_agent import search_serper

load_dotenv()

def analyze_lead(company_name: str, location: str = "") -> str:
    """
    分析潜在客户的采购意向，调用搜索工具辅助判断。
    """
    query = f"{company_name} 净水处理 {location} 环保 招标"
    search_results = search_serper(query)

    # 模拟简单分析逻辑
    if "招标" in search_results or "采购" in search_results:
        judgment = f"根据搜索结果，{company_name} 近期可能有净水处理相关的需求。\n\n搜索结果：\n{search_results}"
    else:
        judgment = f"暂无明确迹象表明 {company_name} 当前有采购意向。\n\n搜索结果：\n{search_results}"
    
    return judgment


if __name__ == "__main__":
    # 示例调用
    company = "浙江某化工有限公司"
    region = "杭州"
    result = analyze_lead(company, region)
    print(result)