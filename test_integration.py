# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from checker import _run_rule_engine

test_text = """
劳动合同
甲方：某某科技有限公司
乙方：张三

试用期为6个月
试用期工资为合同工资的60%
乙方不得提前解除合同，否则需支付违约金50万元

竞业限制期限为5年
竞业限制期间不支付经济补偿

乙方孕期、产期、哺乳期内，甲方可以解除合同
甲方可以随时无理由解除合同
"""

paragraphs = [p.strip() for p in test_text.split('\n') if p.strip()]
print(f"段落数: {len(paragraphs)}")
print("=" * 60)

issues = _run_rule_engine(paragraphs)
print(f"总问题数: {len(issues)}")
print("=" * 60)

for idx, issue in enumerate(issues):
    print(f"\n#{idx+1} type={issue.issue_type}")
    print(f"  问题代码: {issue.code}")
    print(f"  类别: {issue.category}")
    print(f"  严重程度: {issue.severity}")
    print(f"  描述: {issue.description}")
    if issue.legal_basis:
        print(f"  法律依据数量: {len(issue.legal_basis)}")
    if issue.arbitration_guidance:
        print(f"  有仲裁指南")
    if issue.evidence_required:
        print(f"  证据要求数量: {len(issue.evidence_required)}")
