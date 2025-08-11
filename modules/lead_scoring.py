#客户评分系统-基于关键词 + TF-IDF 为客户评分，筛选潜在客户
# 文件名: modules/lead_scoring.py

import json
from pathlib import Path
from typing import List, Dict

# 内部定义关键词集
IDEAL_KEYWORDS = [
    "养殖", "屠宰", "污水", "化工", "印染", "造纸", "水处理",
    "处理", "环保", "达标", "设备", "纸浆", "白水", "循环",
    "固废", "脱墨", "回收", "染料", "助剂", "色度", "污泥",
    "废水", "粪污", "氨氮", "水产", "排放", "消毒", "血水",
    "油脂", "清洗", "杀菌", "泥水", "沉淀", "絮凝", "砂石",
    "药剂", "水质", "水源", "水质监测", "水质分析"
]

def score_customer(customer: Dict) -> float:
    """根据客户描述中的关键词命中情况打分"""
    # 优先使用'demand'字段，其次是'description'，最后是'name'
    text_to_score = customer.get("demand", "") + customer.get("description", "") + customer.get("name", "")
    if not text_to_score:
        return 0.0
        
    score = 0
    for kw in IDEAL_KEYWORDS:
        if kw in text_to_score:
            score += 1
            
    # 使用更平滑的评分机制，避免分母过大导致分数过低
    max_possible_score = len(IDEAL_KEYWORDS)
    return round(score / max_possible_score, 2) if max_possible_score > 0 else 0.0


def score_customers_from_list(customers: List[Dict]) -> List[Dict]:
    """
    接收客户字典列表，为每个客户打分后返回更新后的列表。
    """
    for customer in customers:
        customer["score"] = score_customer(customer)
    return customers


def filter_high_score_customers(customers: List[Dict], threshold: float = 0.1) -> List[Dict]:
    """筛选出打分高于阈值的客户"""
    return [c for c in customers if c.get("score", 0) >= threshold]