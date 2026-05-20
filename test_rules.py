"""测试规则引擎的规则检测效果

此脚本用于演示和验证新增的规则引擎检测功能
"""

import sys
import io

# 设置标准输出为 UTF-8 编码（解决 Windows 控制台编码问题）
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from text_errors import check_text_errors
from ambiguity import check_ambiguity
from legal_check import check_legal
from models import Severity, IssueCategory, ReviewSource


def test_typo_detection():
    """测试错别字检测"""
    print("=" * 60)
    print("测试错别字检测")
    print("=" * 60)
    
    test_paragraphs = [
        "本合同签定之日起生效。",
        "甲方应将货款转入乙方指定的帐户。",
        "乙方应当承担连代责任。",
        "双方权利义务如下。",
        "甲方有权行使权力。",
    ]
    
    issues = check_text_errors(test_paragraphs)
    
    for para_idx, para in enumerate(test_paragraphs, 1):
        print(f"\n段落 {para_idx}: {para}")
        para_issues = [i for i in issues if i.paragraph_index == para_idx]
        if para_issues:
            for issue in para_issues:
                print(f"  [问题] {issue.description}")
                print(f"  [建议] {issue.suggestion}")
        else:
            print("  [无问题]")
    
    return issues


def test_legal_rules():
    """测试法律规则检测"""
    print("\n" + "=" * 60)
    print("测试法律规则检测（新增功能）")
    print("=" * 60)
    
    test_cases = [
        {
            "name": "合同有效性检测",
            "paragraphs": [
                "甲方和乙方就货物买卖达成如下协议。",
                "甲方应在签订后30日内交付货物。",
                "乙方应在验收合格后付款。",
            ]
        },
        {
            "name": "付款条款检测",
            "paragraphs": [
                "甲方应支付定金，乙方收到定金后发货。",
                "验收合格后支付尾款。",
            ]
        },
        {
            "name": "交付条款检测",
            "paragraphs": [
                "乙方应尽快交付货物。",
                "货物应送到甲方指定地点。",
            ]
        },
        {
            "name": "保修条款检测",
            "paragraphs": [
                "乙方提供质量保证服务。",
                "保修范围包括主要零部件。",
            ]
        },
        {
            "name": "保证条款检测",
            "paragraphs": [
                "丙方作为保证人，为甲方提供担保。",
                "保证期间按照法律规定执行。",
            ]
        },
    ]
    
    for test_case in test_cases:
        print(f"\n【{test_case['name']}】")
        for idx, para in enumerate(test_case['paragraphs'], 1):
            print(f"  段落 {idx}: {para}")
        
        issues = check_legal(test_case['paragraphs'])
        if issues:
            for issue in issues:
                severity_icon = {"high": "🔴", "medium": "🟡", "low": "🔵"}.get(issue.severity.value, "⚪")
                print(f"  {severity_icon} [{issue.paragraph_index}] {issue.description}")
                print(f"     建议: {issue.suggestion}")
        else:
            print("  [无问题]")


def test_ambiguity_detection():
    """测试模糊表述检测"""
    print("\n" + "=" * 60)
    print("测试模糊表述检测")
    print("=" * 60)
    
    test_paragraphs = [
        "甲方应及时支付货款。",
        "乙方应合理安排生产进度。",
        "双方应视情况协商解决争议。",
        "有关费用由双方另行协商。",
    ]
    
    issues = check_ambiguity(test_paragraphs)
    
    for para_idx, para in enumerate(test_paragraphs, 1):
        print(f"\n段落 {para_idx}: {para}")
        para_issues = [i for i in issues if i.paragraph_index == para_idx]
        if para_issues:
            for issue in para_issues:
                severity_icon = {"high": "🔴", "medium": "🟡", "low": "🔵"}.get(issue.severity.value, "⚪")
                print(f"  {severity_icon} {issue.description}")
                print(f"     建议: {issue.suggestion}")


def main():
    """主测试函数"""
    print("\n" + "#" * 60)
    print("# 合同审查平台 v2.2 - 规则引擎测试")
    print("#" * 60)
    
    # 测试错别字检测
    test_typo_detection()
    
    # 测试模糊表述检测
    test_ambiguity_detection()
    
    # 测试法律规则检测（包括新增功能）
    test_legal_rules()
    
    print("\n" + "#" * 60)
    print("# 测试完成！")
    print("#" * 60)
    print("\n新增的规则检测功能包括：")
    print("✓ 扩展的错别字检测库（60+ 法律术语错别字）")
    print("✓ 合同有效性条款扫描")
    print("✓ 付款条款深度扫描（定金、尾款、验收后付款）")
    print("✓ 交付/履行条款扫描（时间、地点、验收）")
    print("✓ 质量保证/保修条款扫描")
    print("✓ 合同转让/权利义务转移条款扫描")
    print("✓ 保证期间检查")
    print("\n新增的 AI 服务功能：")
    print("✓ OpenAI / Azure OpenAI / 兼容接口支持")
    print("✓ 指数退避重试机制")
    print("✓ 配置管理系统")
    print("✓ 全局异常处理")


if __name__ == "__main__":
    main()
