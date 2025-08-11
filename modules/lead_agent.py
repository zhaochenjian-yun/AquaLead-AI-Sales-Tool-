#批量分析与报告生成-批量分析高分客户并生成 Markdown 格式策略报告
# 文件名: modules/lead_agent.py

import os
import json
from pathlib import Path
from typing import List, Dict

# 导入我们修改后的新函数
from modules.lead_scoring import score_customers_from_list, filter_high_score_customers
from modules.enterprise_filter import filter_customers_from_list
from modules.lead_analysis_agent import analyze_customer_lead
# from modules.lead_judgment_agent import analyze_lead # 暂时不使用此模块

# 定义输出路径
OUTPUTS_DIR = Path("data/outputs")
REPORTS_DIR = OUTPUTS_DIR / "lead_reports"
SCORED_JSON_PATH = OUTPUTS_DIR / "customer_db_scored.json"


def analyze_and_generate_reports(customers: List[Dict]) -> List[Dict]:
    """
    对客户列表进行筛选、打分、生成销售建议报告。
    这是一个完整的处理流水线。
    """
    # 确保输出目录存在
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # 第一步：初步筛选（根据行业、黑名单等规则）
    pre_filtered_customers = filter_customers_from_list(customers)

    # 第二步：对筛选后的客户进行打分
    scored_customers = score_customers_from_list(pre_filtered_customers)
    
    # 将所有经过打分的客户数据保存到文件，供“总览与导出”模块使用
    try:
        with open(SCORED_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(scored_customers, f, ensure_ascii=False, indent=2)
        print(f"[信息] 已将 {len(scored_customers)} 条打分记录保存至 {SCORED_JSON_PATH}")
    except Exception as e:
        print(f"[错误] 保存打分结果失败：{e}")


    # 第三步：筛选出高分客户用于深度分析
    high_score_customers = filter_high_score_customers(scored_customers, threshold=0.1)
    print(f"[结果] 筛选出高分客户数：{len(high_score_customers)}")

    # 第四步：为每个高分客户生成分析报告
    # 注意：我们暂时跳过了 lead_judgment_agent，因为它用于增强单个线索，而不是过滤列表
    
    final_results_with_reports = []
    for customer in high_score_customers:
        try:
            print(f"\n[系统] 开始为客户 '{customer.get('name')}' 生成分析报告...")
            # 调用分析模块生成报告
            report_content = analyze_customer_lead(customer)
            
            # 将报告内容添加到客户字典中
            customer_with_report = customer.copy()
            customer_with_report["report"] = report_content
            final_results_with_reports.append(customer_with_report)

            # 将单个客户的报告保存为独立的 Markdown 文件
            # 替换掉文件名中可能存在的非法字符
            safe_filename = "".join(c for c in customer['name'] if c.isalnum() or c in (' ', '_')).rstrip()
            report_filename = f"{safe_filename}_report.md"
            report_path = REPORTS_DIR / report_filename
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(f"# {customer['name']} - 销售策略报告\n\n")
                f.write(report_content)
            print(f"[成功] 已保存报告至 {report_path}")

        except Exception as e:
            print(f"[警告] 为客户 {customer.get('name')} 生成报告时失败：{e}")

    return final_results_with_reports