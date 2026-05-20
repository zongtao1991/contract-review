"""检测调度器：协调多个检测模块

v2.2 增强版：
- 集成劳动法深度检测
- 集成民法典合同编检测
- 集成公司法检测
- 提供完整的法律分析（法律依据、解读、证据要求、仲裁指南）
"""

from models import ReviewResult
from text_errors import check_text_errors
from ambiguity import check_ambiguity
from legal_check import check_legal
from labor_law_check import detect_labor_law_issues
from civil_code_check import detect_civil_code_issues
from company_law_check import detect_company_law_issues
from llm_suggest import enrich_suggestions
from file_handler import extract_paragraphs, annotate_file


def review_contract(filepath: str, output_dir: str, use_ai: bool = True, progress_callback=None) -> ReviewResult:
    """执行完整合同审查流程

    1. 提取段落文本
    2. 运行多类检测（文字错误、模糊表述、法律合规、劳动法、民法典、公司法）
    3. 生成标注文件
    4. 返回结果
    """
    if progress_callback:
        progress_callback(15, "正在提取文本段落...")
    
    paragraphs = extract_paragraphs(filepath)

    result = ReviewResult(
        filename=filepath.split("/")[-1].split("\\")[-1],
        total_paragraphs=len(paragraphs),
        paragraphs=paragraphs,
    )

    if not paragraphs:
        return result

    if progress_callback:
        progress_callback(25, "规则引擎正在扫描文字错误...")
    result.issues.extend(check_text_errors(paragraphs))
    
    if progress_callback:
        progress_callback(35, "规则引擎正在检测模糊表述...")
    result.issues.extend(check_ambiguity(paragraphs))
    
    if progress_callback:
        progress_callback(45, "规则引擎正在检测法律风险...")
    result.issues.extend(check_legal(paragraphs))
    
    if progress_callback:
        progress_callback(55, "正在进行劳动法深度检测...")
    result.issues.extend(detect_labor_law_issues(paragraphs))
    
    if progress_callback:
        progress_callback(65, "正在进行民法典合同编检测...")
    result.issues.extend(detect_civil_code_issues(paragraphs))
    
    if progress_callback:
        progress_callback(70, "正在进行公司法检测...")
    result.issues.extend(detect_company_law_issues(paragraphs))
    
    if progress_callback:
        progress_callback(75, "正在去重和排序...")
    
    seen = set()
    unique_issues = []
    for issue in result.issues:
        key = (issue.paragraph_index, issue.category.value, issue.description[:80])
        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)
    result.issues = unique_issues

    if use_ai:
        if progress_callback:
            progress_callback(85, "AI 正在深度研读法律条文...")
        result.issues = enrich_suggestions(result.issues)

    severity_order = {"high": 0, "medium": 1, "low": 2}
    result.issues.sort(key=lambda i: (severity_order.get(i.severity.value, 9), i.paragraph_index))

    if progress_callback:
        progress_callback(95, "正在生成标注文件...")
    
    annotated = annotate_file(filepath, result.issues, output_dir)
    if annotated:
        result.annotated_file = annotated

    return result
