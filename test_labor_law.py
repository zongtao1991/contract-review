"""测试增强版劳动法审查模块

演示如何检测违法条款、不合理条款和风险提示，
并提供法律依据、证据要求、仲裁指南等详细信息
"""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from labor_law_check import detect_labor_law_issues
from models import IssueType, ISSUE_TYPE_LABEL


def print_issue_details(issue, index: int):
    """打印问题的详细信息"""
    type_label = ISSUE_TYPE_LABEL.get(issue.issue_type, "未知类型")
    
    print(f"\n{'=' * 60}")
    print(f"#{index} {type_label}")
    print(f"{'=' * 60}")
    print(f"【问题代码】{issue.code}")
    print(f"【问题描述】{issue.description}")
    print(f"【匹配文本】{issue.matched_text}")
    print(f"【所在段落】第 {issue.paragraph_index} 段")
    print(f"【严重程度】{'🔴 高风险' if issue.severity.value == 'high' else '🟡 中风险' if issue.severity.value == 'medium' else '🔵 低风险'}")
    
    print(f"\n【法律依据】")
    if issue.legal_basis:
        for lb in issue.legal_basis:
            print(f"  - {lb.law_name} {lb.article_number}（{lb.article_title}）")
            print(f"    {lb.content}")
    
    print(f"\n【法律解读】")
    print(f"  {issue.legal_interpretation}")
    
    print(f"\n【应对建议】")
    print(f"  {issue.suggestion}")
    
    if issue.response_strategy:
        print(f"\n【应对策略】")
        print(f"  {issue.response_strategy}")
    
    if issue.evidence_required:
        print(f"\n【需要收集的证据】")
        for er in issue.evidence_required:
            print(f"  - {er.description}（{er.importance}）")
            print(f"    示例: {', '.join(er.examples)}")
    
    if issue.arbitration_guidance:
        print(f"\n【仲裁/诉讼指南】")
        print(f"  【仲裁建议】{issue.arbitration_guidance.guidance}")
        print(f"  【胜诉策略】{issue.arbitration_guidance.winning_strategy}")
        print(f"  【常见陷阱】{', '.join(issue.arbitration_guidance.common_pitfalls)}")
        print(f"  【证据清单】{', '.join(issue.arbitration_guidance.evidence_checklist)}")
    
    if issue.damage_calculation:
        print(f"\n【赔偿金额计算方式】")
        print(f"  {issue.damage_calculation}")


def main():
    print("#" * 60)
    print("# 合同审查平台 v2.2 - 劳动法审查演示")
    print("#" * 60)
    
    test_contract = [
        "劳动合同",
        "甲方：某科技公司",
        "乙方：张三",
        "",
        "一、合同期限：本合同期限为3年，试用期为2年。试用期内可多次约定试用期。",
        "二、工资待遇：月薪5000元，扣押10%工资年底一并发放。如乙方加班，视为自愿，不计加班费。",
        "三、竞业限制：乙方离职后3年内不得从事同行业工作，竞业限制期间不支付经济补偿。",
        "四、服务期：甲方为乙方提供岗前培训，约定服务期5年。如乙方提前解除合同，需支付违约金50万元。",
        "五、违约金：乙方如提前解除合同，需向甲方支付违约金10万元，如对甲方造成经济损失，另行赔偿。",
        "六、女职工特别约定：乙方如怀孕，甲方可随时解除合同。",
        "七、合同解除：甲方可随时无条件解除本合同，无需支付经济补偿。",
    ]
    
    print("\n【待审查合同】")
    for i, para in enumerate(test_contract, 1):
        if para.strip():
            print(f"  {i}. {para}")
    
    print("\n" + "#" * 60)
    print("# 开始审查...")
    print("#" * 60)
    
    issues = detect_labor_law_issues(test_contract)
    
    if not issues:
        print("\n【审查结果】未检测到问题")
        return
    
    illegal = [i for i in issues if i.issue_type == IssueType.ILLEGAL_CLAUSE]
    unreasonable = [i for i in issues if i.issue_type == IssueType.UNREASONABLE_CLAUSE]
    risk = [i for i in issues if i.issue_type == IssueType.RISK_REMINDER]
    
    print(f"\n【审查统计】")
    print(f"  ❌ 违法条款：{len(illegal)} 条")
    print(f"  ⚠️  不合理条款：{len(unreasonable)} 条")
    print(f"  💡 风险提示：{len(risk)} 条")
    print(f"  合计：{len(issues)} 条")
    
    for idx, issue in enumerate(issues, 1):
        print_issue_details(issue, idx)
    
    print("\n" + "#" * 60)
    print("# 审查完成！")
    print("#" * 60)
    print("\n【新增功能概览】")
    print("✓ 违法条款检测（试用期、竞业限制、违约金等）")
    print("✓ 不合理条款检测（违约金过高）")
    print("✓ 风险提示（服务期确认）")
    print("✓ 详细法律依据（引用具体法条）")
    print("✓ 法律解读")
    print("✓ 证据要求清单")
    print("✓ 仲裁/诉讼指南")
    print("✓ 赔偿金额计算方式")
    print("✓ 应对策略建议")


if __name__ == "__main__":
    main()
