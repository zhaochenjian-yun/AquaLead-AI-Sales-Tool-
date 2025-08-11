# 原始客户数据初步筛选与清洗
# 文件名: modules/enterprise_filter.py

from typing import List, Dict

# 目标行业（可拓展）
TARGET_INDUSTRIES = ["污水处理", "造纸", "印染", "养殖", "屠宰", "化工", "水处理", "环保"]

# 黑名单关键词（如：培训公司、食品零售等非目标客户）
BLACKLIST_KEYWORDS = ["培训", "超市", "中介", "人力资源", "教育", "咨询"]

def is_target_customer(customer: Dict) -> bool:
    """判断是否为目标客户"""
    # 将所有相关文本字段合并，统一检查
    full_text = (
        customer.get("industry", "") +
        customer.get("name", "") +
        customer.get("website", "") +
        customer.get("description", "") +
        customer.get("demand", "")
    )
    
    # 命中黑名单关键词，直接排除
    if any(kw in full_text for kw in BLACKLIST_KEYWORDS):
        return False
        
    # 必须包含至少一个目标行业关键词
    if not any(ind in full_text for ind in TARGET_INDUSTRIES):
        return False

    # 无联系方式或官网信息，价值较低，可选择性排除
    # if not customer.get("website") and not customer.get("contact"):
    #     return False

    return True

def deduplicate(customers: List[Dict]) -> List[Dict]:
    """根据客户名称进行去重"""
    seen_names = set()
    unique_customers = []
    for customer in customers:
        name = customer.get("name")
        if name and name not in seen_names:
            seen_names.add(name)
            unique_customers.append(customer)
    return unique_customers


def filter_customers_from_list(customers: List[Dict]) -> List[Dict]:
    """
    接收客户列表，进行去重和规则筛选。
    """
    print(f"[信息] 原始客户数：{len(customers)}")
    unique_customers = deduplicate(customers)
    print(f"[信息] 去重后客户数：{len(unique_customers)}")

    filtered = [c for c in unique_customers if is_target_customer(c)]
    print(f"[结果] 规则筛选后目标客户数：{len(filtered)}")

    return filtered