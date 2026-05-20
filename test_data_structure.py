"""测试数据结构"""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from labor_law_check import detect_labor_law_issues

def test_data_structure():
    print("=" * 60)
    print("测试数据结构")
    print("=" * 60)
    
    test_contract = [
        "劳动合同",
        "甲方：某科技公司",
        "乙方：张三",
        "",
        "本合同期限为3年，试用期为2年。",
        "工资5000元，扣10%年底发。",
        "乙方离职后3年内不得从事同行业，不付补偿金。",
        "如乙方提前解除合同，需付违约金10万元。",
        "如乙方怀孕，甲方可随时解除合同。",
        "甲方可随时无条件解除本合同。",
    ]
    
    print("\n[合同内容]")
    for i, line in enumerate(test_contract, 1):
        print(f"  {i}. {line}")
    
    print("\n[开始检测]")
    issues = detect_labor_law_issues(test_contract)
    
    print(f"\n[检测结果: {len(issues)} 个问题]")
    print()
    
    for i, issue in enumerate(issues, 1):
        print(f"{'=' * 60}")
        print(f"问题 {i}: {issue.description}")
        print(f"{'=' * 60}")
        print(f"  - 类型: {issue.issue_type}")
        print(f"  - 严重程度: {issue.severity}")
        print(f"  - 段落: {issue.paragraph_index}")
        print(f"  - code: {issue.code}")
        print(f"\n  [字段检查]")
        print(f"  - legal_interpretation: {'✓ 有' if issue.legal_interpretation else '✗ 无'}")
        print(f"  - legal_basis: {'✓ 有' if issue.legal_basis else '✗ 无'}")
        if issue.legal_basis:
            print(f"    - 条目数: {len(issue.legal_basis)}")
            for lb in issue.legal_basis:
                print(f"      - {lb.law_name} {lb.article_number}")
        print(f"  - evidence_required: {'✓ 有' if issue.evidence_required else '✗ 无'}")
        print(f"  - arbitration_guidance: {'✓ 有' if issue.arbitration_guidance else '✗ 无'}")
        print(f"  - damage_calculation: {'✓ 有' if issue.damage_calculation else '✗ 无'}")
        print(f"  - response_strategy: {'✓ 有' if issue.response_strategy else '✗ 无'}")
        
        print(f"\n  [转换为dict]")
        d = issue.to_dict()
        print(f"  - keys: {list(d.keys())}")
        print(f"  - legal_basis in dict: {'legal_basis' in d}")
        if 'legal_basis' in d:
            print(f"  - legal_basis dict type: {type(d['legal_basis'])}")
            print(f"  - legal_basis dict length: {len(d['legal_basis'] or [])}")
        print()

if __name__ == "__main__":
    test_data_structure()
