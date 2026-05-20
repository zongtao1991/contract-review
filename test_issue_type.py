# -*- coding: utf-8 -*-
import sys
import io
import json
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
issues = _run_rule_engine(paragraphs)

print(f"总问题数: {len(issues)}")
print("\n前 5 个问题的 issue_type 和 to_dict():")
for i, issue in enumerate(issues[:5]):
    print(f"\n#{i+1}")
    print(f"  issue.issue_type = {issue.issue_type}")
    d = issue.to_dict()
    print(f"  to_dict()['issue_type'] = {d.get('issue_type')}")
    print(f"  to_dict()['category'] = {d.get('category')}")
