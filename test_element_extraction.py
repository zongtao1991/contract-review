"""测试要素提取功能"""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from element_extractor import extract_elements

def test_element_extraction():
    print("=" * 60)
    print("要素提取功能测试")
    print("=" * 60)
    
    test_contract = [
        "劳动合同",
        "甲方：某科技公司",
        "乙方：张三",
        "",
        "一、合同期限：本合同期限为3年，自2024年1月1日至2026年12月31日，试用期为2年。试用期内可多次约定试用期。",
        "二、工资待遇：月薪5000元，扣押10%工资年底一并发放。如乙方加班，视为自愿，不计加班费。",
        "三、竞业限制：乙方离职后3年内不得从事同行业工作，竞业限制期间不支付经济补偿。",
        "四、服务期：甲方为乙方提供岗前培训，约定服务期5年。如乙方提前解除合同，需支付违约金50万元。",
        "五、违约金：乙方如提前解除合同，需向甲方支付违约金10万元，如对甲方造成经济损失，另行赔偿。",
        "六、女职工特别约定：乙方如怀孕，甲方可随时解除合同。",
        "七、合同解除：甲方可随时无条件解除本合同，无需支付经济补偿。",
    ]
    
    print("\n[合同内容]")
    for i, line in enumerate(test_contract, 1):
        print(f"  {i}. {line}")
    
    print("\n[要素提取结果]")
    result = extract_elements(test_contract)
    
    # 直接打印对象属性
    print(f"\n  party_a: {result.party_a.value if result.party_a else None}")
    print(f"  party_b: {result.party_b.value if result.party_b else None}")
    print(f"  contract_amount: {result.contract_amount.value if result.contract_amount else None}")
    print(f"  start_date: {result.start_date.value if result.start_date else None}")
    print(f"  end_date: {result.end_date.value if result.end_date else None}")
    print(f"  contract_term: {result.contract_term.value if result.contract_term else None}")
    print(f"  dispute_resolution: {result.dispute_resolution.value if result.dispute_resolution else None}")
    print(f"  governing_law: {result.governing_law.value if result.governing_law else None}")
    print(f"  contract_type: {result.contract_type.value if result.contract_type else None}")
    print(f"  project_name: {result.project_name.value if result.project_name else None}")
    
    # 打印表格格式
    print("\n[表格格式]")
    table = result.to_table_format()
    for row in table:
        print(f"  {row['label']}: {row['value']}")
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)

if __name__ == "__main__":
    test_element_extraction()
