# 文件名: modules/search_agent.py (最终修正版)

import os
import requests
import json
import re
from typing import List, Dict
from bs4 import BeautifulSoup
from dotenv import load_dotenv  # <-- 【关键修正】重新导入这个库

from modules.llm_provider import llm

# --- 【关键修正】重新调用 load_dotenv() ---
load_dotenv()

# --- 配置区域 ---
SERPER_API_KEY = os.getenv("SERPER_API_KEY")
SERPER_API_URL = "https://google.serper.dev/search"


# --- 核心功能 ---
def search_for_company_leads(user_query: str) -> List[Dict]:
    """
    接收用户意图，生成一个包含公司名称和核心摘要的潜在客户列表。
    采用“分而治之”策略，确保流程的稳定性。
    """
    print(f"\n[Agent] 收到任务，查询: {user_query}")
    print("[Agent] 步骤 1/3: 生成搜索指令...")
    lead_gen_query = _generate_lead_gen_query(user_query)
    print(f"[Agent] 已生成最终用于搜索的指令: '{lead_gen_query}'")
    print(f"[Agent] 步骤 2/3: 执行搜索并抓取内容...")
    context = _run_search_and_scrape(lead_gen_query)
    if not context:
        print("[Agent] 未抓取到有效内容。")
        return []
    print("[Agent] 步骤 3/3: 精准提取客户信息...")
    company_names = _extract_company_names_only(user_query, context)
    if not company_names:
        return []
    company_info_list = []
    for name in company_names:
        summary = _generate_summary_for_company(name, context)
        company_info_list.append({"name": name, "summary": summary})
    return company_info_list


# --- 内部辅助函数 ---
def _generate_lead_gen_query(user_query: str) -> str:
    prompt = f"""
    你是一个将用户意图转换为精确Google搜索查询的工具。
    你的回答必须只包含优化后的搜索查询字符串，绝对不能包含任何解释、说明或多余的文字。

    [范例1]
    用户输入: "河南 印染行业"
    你的输出: "河南省印染企业名录"

    [范例2]
    用户输入: "河北 污水处理 招标"
    你的输出: "河北省政府采购网 污水处理 招标公告"

    [当前任务]
    用户输入: "{user_query}"
    你的输出:
    """
    try:
        response = llm.invoke(prompt)
        cleaned_response = re.sub(r'```[\w\s]*', '', response).strip()
        lines = [line.strip() for line in cleaned_response.split('\n') if line.strip()]
        if lines:
            return lines[0].strip("'\"")
        return f"{user_query} 公司名单"
    except Exception as e:
        print(f"[警告] 生成搜索指令失败，使用基础模式: {e}")
        return f"{user_query} 公司名单"

def _run_search_and_scrape(query: str) -> str:
    all_content = ""
    try:
        headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}
        payload = {"q": query}
        response = requests.post(SERPER_API_URL, headers=headers, json=payload, timeout=10)
        search_results = response.json().get("organic", [])
        for result in search_results[:3]:
            link = result.get("link")
            if link:
                content = _scrape_website(link)
                if content:
                    all_content += f"--- 网页内容 ---\n{content}\n\n"
    except Exception as e:
        print(f"[警告] 搜索或抓取失败: {e}")
    return all_content

def _scrape_website(url: str) -> str:
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.content, 'html.parser')
        for elem in soup(['script', 'style', 'nav', 'footer', 'aside']):
            elem.decompose()
        return ' '.join(soup.get_text(separator='\n', strip=True).split())[:4000]
    except:
        return None

def _extract_company_names_only(user_query: str, context: str) -> List[str]:
    region_match = re.match(r'(\S+)\s', user_query)
    region = region_match.group(1) if region_match else ""

    prompt = f"""
    你的唯一任务是从下面的文本中，提取出所有公司或机构的完整名称。
    你需要严格遵守以下规则：
    1.  地理位置约束：如果文本中提到了“{region}”，请优先提取与“{region}”相关的公司。对于名称中明显包含其他省份或远距离城市的公司，请予以忽略。
    2.  目标关键词：名称通常以‘公司’、‘有限公司’、‘集团’、‘厂’、‘设计院’、‘水务’等结尾。
    3.  排除项：必须排除所有网站名称，例如以‘网’、‘.com’、‘.cn’结尾的词，以及像“企业名录”这样的通用词。
    4.  格式要求：以简单的JSON字符串列表格式返回，例如：["公司A", "公司B"]。
    5.  空结果：如果找不到任何符合条件的公司，必须返回一个空列表 []。
    6.  无多余解释：除了JSON列表本身，不要返回任何其他文字。

    [待提取文本]
    {context}
    """
    try:
        response = llm.invoke(prompt)
        company_list = json.loads(response)
        if isinstance(company_list, list):
            unique_list = sorted(list(set(company_list)), key=company_list.index)
            return unique_list
        return []
    except Exception as e:
        print(f"[警告] 仅提取公司名失败: {e}")
        return []

def _generate_summary_for_company(company_name: str, context: str) -> str:
    prompt = f"""
    你的唯一任务是分析下面的[上下文文本]，并专门找到关于“{company_name}”的信息。

    你需要遵守以下规则：
    1.  根据文本中与“{company_name}”直接相关的内容，生成一句简短的核心摘要（不超过50字）。
    2.  如果在这段文本中找不到任何关于“{company_name}”的具体信息，你必须回答且只回答：“未在当前资料中找到该公司的具体信息。”
    3.  不要请求更多信息，也不要说其他任何话。

    [上下文文本]
    {context}
    """
    try:
        return llm.invoke(prompt).strip()
    except Exception as e:
        print(f"[警告] 为 {company_name} 生成摘要失败: {e}")
        return "摘要生成时发生错误。"