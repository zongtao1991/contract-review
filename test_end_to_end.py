"""端到端测试：验证整个流程"""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from checker import review_contract
from pathlib import Path
import tempfile
import os

def test_end_to_end():
    print("=" * 60)
    print("合同审查平台 - 端到端测试")
    print("=" * 60)
    
    # 创建测试合同文件
    test_content = """劳动合同
甲方：某科技公司
乙方：张三

一、合同期限：本合同期限为3年，试用期为2年。试用期内可多次约定试用期。
二、工资待遇：月薪5000元，扣押10%工资年底一并发放。如乙方加班，视为自愿，不计加班费。
三、竞业限制：乙方离职后3年内不得从事同行业工作，竞业限制期间不支付经济补偿。
四、服务期：甲方为乙方提供岗前培训，约定服务期5年。如乙方提前解除合同，需支付违约金50万元。
五、违约金：乙方如提前解除合同，需向甲方支付违约金10万元，如对甲方造成经济损失，另行赔偿。
六、女职工特别约定：乙方如怀孕，甲方可随时解除合同。
七、合同解除：甲方可随时无条件解除本合同，无需支付经济补偿。
"""
    
    # 创建临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write(test_content)
        temp_file = f.name
    
    try:
        print(f"\n[1] 正在分析文件: {temp_file}")
        
        # 创建输出目录
        output_dir = Path(tempfile.mkdtemp())
        
        print("\n[2] 开始审查...")
        
        # 审查合同
        result = review_contract(temp_file, str(output_dir), use_ai=False, progress_callback=lambda p, m: print(f"  {p}% - {m}"))
        
        print("\n[3] 审查结果:")
        print(f"  文件名: {result.filename}")
        print(f"  段落数: {result.total_paragraphs}")
        print(f"  问题数: {len(result.issues)}")
        
        if result.issues:
            print(f"\n[4] 问题列表:")
            for i, issue in enumerate(result.issues, 1):
                print(f"  {i}. [{issue.severity.value}] {issue.description}")
                print(f"     - 段落: {issue.paragraph_index}")
                print(f"     - 类型: {issue.issue_type.value}")
                print(f"     - 法律依据: {'是' if issue.legal_basis else '否'}")
                print(f"     - 证据要求: {'是' if issue.evidence_required else '否'}")
                print(f"     - 仲裁指南: {'是' if issue.arbitration_guidance else '否'}")
        
        print("\n[5] 检查段落数据:")
        print(f"  paragraphs 字段: {'存在' if result.paragraphs else '缺失'}")
        if result.paragraphs:
            print(f"  段落数量: {len(result.paragraphs)}")
        
        print("\n" + "=" * 60)
        print("测试完成！")
        print("=" * 60)
        
        return result
        
    finally:
        # 清理
        try:
            os.unlink(temp_file)
            try:
                import shutil
                shutil.rmtree(output_dir)
            except:
                pass
        except:
            pass

if __name__ == "__main__":
    test_end_to_end()
