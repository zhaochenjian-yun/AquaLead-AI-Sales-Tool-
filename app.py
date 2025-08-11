# 文件名: app.py (支持多种文件上传版)

import streamlit as st
import pandas as pd
from pathlib import Path
import json
import traceback
import re

# 导入新的智能解析函数
from modules.customer_parser import parse_customer_file
from modules.enterprise_ingest import ingest_enterprise_documents
from modules.enterprise_qa_chain import get_enterprise_answer
from modules.lead_agent import analyze_and_generate_reports
from modules.search_agent import search_for_company_leads
from modules.lead_analysis_agent import analyze_customer_lead

# --- 页面配置 ---
st.set_page_config(page_title="AquaLead 销售智能系统", layout="wide", initial_sidebar_state="expanded")
st.markdown("<h1 style='text-align: center; color: #2C3E50;'>AquaLead 销售智能系统</h1>", unsafe_allow_html=True)

# --- Session State 初始化 ---
if "leads" not in st.session_state:
    st.session_state.leads = []
if "analysis_cache" not in st.session_state:
    st.session_state.analysis_cache = {}
if "current_query" not in st.session_state:
    st.session_state.current_query = ""

# --- 侧边栏导航 ---
with st.sidebar:
    st.header("AquaLead")
    page = st.radio(
        "功能模块", 
        ["智能搜索", "客户管理", "数据导出", "企业知识库"],
        label_visibility="collapsed"
    )

# --- 页面内容路由 ---
# ... (智能搜索部分代码不变，为简洁省略)

# 客户管理模块 (【核心优化处】)
if page == "客户管理":
    st.header("🚀 手动客户分析")
    st.write("上传客户资料文件（支持JSON, TXT, Word），系统将自动解析并为您生成一对一的销售策略报告。")

    # 【1. 修改】接受更多文件类型
    uploaded_file = st.file_uploader(
        "上传客户数据文件", 
        type=["json", "txt", "docx"] 
    )
    
    if uploaded_file:
        try:
            with st.spinner("AI正在智能解析文件内容..."):
                # 【2. 修改】调用新的智能解析函数
                customer_list = parse_customer_file(uploaded_file)
            
            st.success(f"文件解析成功！共识别出 {len(customer_list)} 条客户记录。")
            
            # 将解析出的结果展示出来，供用户确认
            st.dataframe(pd.DataFrame(customer_list))

            if st.button("开始批量生成策略报告", use_container_width=True):
                with st.spinner("系统正在进行分析与报告生成..."):
                    results_with_reports = analyze_and_generate_reports(customer_list)
                
                st.success("✅ 所有高分客户的分析报告已生成！")
                st.markdown("---")
                st.subheader("分析报告概览")
                if results_with_reports:
                    for item in results_with_reports:
                        with st.expander(f"**客户：{item['name']}** (评分: {item.get('score', 'N/A')}) - 点击查看"):
                            st.markdown(item["report"])
                else:
                    st.info("根据筛选和评分规则，本次上传的客户中未发现需要生成报告的高价值线索。")

        except Exception as e:
            st.error(f"处理失败：{e}")
            st.code(traceback.format_exc())

# ... (数据导出、企业知识库部分代码不变，为简洁省略)
# 为了确保您能直接使用，下面提供完整的 app.py 代码
elif page == "智能搜索":
    st.header("🔍 智能线索发现")
    st.write("输入一个查询意图，AI助理将为您生成一份高度相关的潜在客户公司名单，您可以按需对名单中的客户进行深度分析。")
    query = st.text_input("输入查询关键词", placeholder="例如：河南（位置）屠宰（行业）招标（意图）")
    if st.button("发现潜在客户", use_container_width=True):
        if query:
            st.session_state.current_query = query
            st.session_state.leads = []
            st.session_state.analysis_cache = {}
            with st.spinner("AI助理正在执行市场扫描与公司信息提取..."):
                st.session_state.leads = search_for_company_leads(query)
        else:
            st.warning("请输入查询内容。")
    if st.session_state.leads:
        st.markdown("---")
        st.subheader(f"“{st.session_state.current_query}”的潜在客户列表")
        for lead in st.session_state.leads:
            company_name = lead.get("name")
            company_summary = lead.get("summary")
            st.markdown(f"#### {company_name}")
            if company_summary:
                st.caption(f"关键信息: {company_summary}")
            if st.button("深度分析", key=f"analyze_{company_name}", type="secondary"):
                with st.spinner(f"正在为“{company_name}”生成销售策略报告..."):
                    customer_data = {"name": company_name, "demand": f"{st.session_state.current_query} - {company_summary}"}
                    report = analyze_customer_lead(customer_data)
                    st.session_state.analysis_cache[company_name] = report
                    try:
                        REPORTS_DIR = Path("data/outputs/lead_reports")
                        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
                        safe_filename = re.sub(r'[\\/*?:"<>|]', "", company_name)
                        report_path = REPORTS_DIR / f"{safe_filename}_report.md"
                        with open(report_path, "w", encoding="utf-8") as f:
                            f.write(f"# {company_name} - 销售策略报告\n\n{report}")
                    except Exception as e:
                        print(f"[警告] 保存报告文件失败: {e}")
            if company_name in st.session_state.analysis_cache:
                with st.expander("查看销售策略报告", expanded=True):
                    st.markdown(st.session_state.analysis_cache[company_name], unsafe_allow_html=True)
            st.markdown("---")
    elif st.session_state.current_query:
        st.error("根据当前查询，未能发现明确的潜在客户名单。请尝试调整或具体化您的关键词。")

elif page == "数据导出":
    st.header("📥 数据导出")
    st.write("在这里，您可以下载所有通过“智能搜索”或“手动客户分析”生成的销售策略报告。")
    reports_dir = Path("data/outputs/lead_reports")
    if reports_dir.exists():
        reports = list(reports_dir.glob("*.md"))
        if reports:
            st.subheader("可下载的分析报告")
            for r_path in sorted(reports, key=lambda p: p.stat().st_mtime, reverse=True):
                with r_path.open("r", encoding="utf-8") as f:
                    st.download_button(label=f"📄 {r_path.stem}", data=f.read(), file_name=r_path.name, use_container_width=True)
        else:
            st.info("尚未生成任何客户报告。")
    else:
        st.info("报告目录不存在，请先生成至少一份报告。")
            
elif page == "企业知识库":
    st.header("📚 企业知识库")
    st.write("上传企业内部资料，构建专属知识库，随时通过问答获取信息。")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("上传企业资料")
        enterprise_files = st.file_uploader("上传文件", type=["pdf", "docx", "txt"], accept_multiple_files=True)
        if st.button("📘 构建/更新知识库", use_container_width=True) and enterprise_files:
            with st.spinner("处理中..."):
                ingest_enterprise_documents(enterprise_files)
            st.success("知识库已更新！")
    with col2:
        st.subheader("💬 知识库问答")
        user_question = st.text_input("请输入问题")
        if user_question:
            with st.spinner("检索中..."):
                answer = get_enterprise_answer(user_question)
            st.markdown(answer)