"""文件比对模块 - Smart Diff 功能

实现两个合同版本的智能比对，识别：
- 新增条款
- 删除条款
- 修改条款
- 生成比对摘要
"""

import difflib
from typing import List, Tuple, Dict, Any
from dataclasses import asdict

from models import CompareResult, DiffChange, Severity
from file_handler import extract_paragraphs


class ChangeType:
    """变更类型"""
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    UNCHANGED = "unchanged"


class SmartDiff:
    """智能比对器"""
    
    def __init__(self):
        self.similarity_threshold = 0.6
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """计算两个文本的相似度"""
        if not text1 or not text2:
            return 0.0
        
        seq = difflib.SequenceMatcher(None, text1, text2)
        return seq.ratio()
    
    def find_best_match(self, para: str, candidates: List[Tuple[int, str]], 
                        used_indices: set) -> Tuple[int, float]:
        """在候选段落中找到最佳匹配"""
        best_idx = -1
        best_score = 0.0
        
        for idx, candidate in candidates:
            if idx in used_indices:
                continue
            
            score = self.calculate_similarity(para, candidate)
            if score > best_score and score >= self.similarity_threshold:
                best_score = score
                best_idx = idx
        
        return best_idx, best_score
    
    def align_paragraphs(self, paras1: List[str], paras2: List[str]) -> List[Dict[str, Any]]:
        """对齐两个段落列表"""
        changes = []
        
        candidates2 = list(enumerate(paras2))
        used_indices2 = set()
        
        for idx1, para1 in enumerate(paras1):
            best_idx2, score = self.find_best_match(para1, candidates2, used_indices2)
            
            if best_idx2 == -1:
                changes.append({
                    "type": ChangeType.REMOVED,
                    "index1": idx1 + 1,
                    "index2": None,
                    "text1": para1,
                    "text2": "",
                    "similarity": 0.0,
                })
            else:
                used_indices2.add(best_idx2)
                para2 = paras2[best_idx2]
                
                if score >= 0.99:
                    changes.append({
                        "type": ChangeType.UNCHANGED,
                        "index1": idx1 + 1,
                        "index2": best_idx2 + 1,
                        "text1": para1,
                        "text2": para2,
                        "similarity": score,
                    })
                else:
                    changes.append({
                        "type": ChangeType.MODIFIED,
                        "index1": idx1 + 1,
                        "index2": best_idx2 + 1,
                        "text1": para1,
                        "text2": para2,
                        "similarity": score,
                    })
        
        for idx2, para2 in enumerate(paras2):
            if idx2 not in used_indices2:
                changes.append({
                    "type": ChangeType.ADDED,
                    "index1": None,
                    "index2": idx2 + 1,
                    "text1": "",
                    "text2": para2,
                    "similarity": 0.0,
                })
        
        return sorted(changes, key=lambda x: x["index1"] if x["index1"] else (x["index2"] or 0))
    
    def generate_inline_diff(self, text1: str, text2: str) -> Dict[str, str]:
        """生成行内差异标记"""
        seq = difflib.SequenceMatcher(None, text1, text2)
        result1 = []
        result2 = []
        
        for opcode, i1, i2, j1, j2 in seq.get_opcodes():
            if opcode == 'equal':
                result1.append(text1[i1:i2])
                result2.append(text2[j1:j2])
            elif opcode == 'delete':
                result1.append(f"<del style='color:#ff4d6a;text-decoration:line-through;'>{text1[i1:i2]}</del>")
            elif opcode == 'insert':
                result2.append(f"<ins style='color:#26de81;text-decoration:underline;'>{text2[j1:j2]}</ins>")
            elif opcode == 'replace':
                result1.append(f"<del style='color:#ff4d6a;text-decoration:line-through;'>{text1[i1:i2]}</del>")
                result2.append(f"<ins style='color:#26de81;text-decoration:underline;'>{text2[j1:j2]}</ins>")
        
        return {
            "text1_marked": "".join(result1),
            "text2_marked": "".join(result2),
        }
    
    def analyze_change_importance(self, change: Dict[str, Any]) -> Tuple[Severity, str]:
        """分析变更的重要程度"""
        text = (change.get("text1", "") or "") + (change.get("text2", "") or "")
        
        high_risk_keywords = [
            "违约金", "赔偿", "责任", "解除", "终止", "管辖", "仲裁", "法院",
            "定金", "保证金", "知识产权", "归属", "所有", "独家", "竞业",
            "保密", "期限", "试用期", "工资", "薪酬", "解除合同", "终止合同",
        ]
        
        medium_risk_keywords = [
            "价格", "金额", "数量", "时间", "日期", "交付", "验收", "质量",
            "付款", "结算", "方式", "地点", "运输", "包装", "保险",
        ]
        
        for kw in high_risk_keywords:
            if kw in text:
                return Severity.HIGH, f"涉及核心条款变更：{kw}"
        
        for kw in medium_risk_keywords:
            if kw in text:
                return Severity.MEDIUM, f"涉及重要条款变更：{kw}"
        
        return Severity.LOW, "一般条款变更"
    
    def compare_files(self, filepath1: str, filepath2: str) -> CompareResult:
        """比对两个文件"""
        paras1 = extract_paragraphs(filepath1)
        paras2 = extract_paragraphs(filepath2)
        
        changes = self.align_paragraphs(paras1, paras2)
        
        diff_changes = []
        added_count = 0
        removed_count = 0
        modified_count = 0
        
        for change in changes:
            if change["type"] == ChangeType.UNCHANGED:
                continue
            
            severity, description = self.analyze_change_importance(change)
            
            if change["type"] == ChangeType.ADDED:
                added_count += 1
                desc = f"新增条款：{description}"
            elif change["type"] == ChangeType.REMOVED:
                removed_count += 1
                desc = f"删除条款：{description}"
            else:
                modified_count += 1
                desc = f"修改条款：{description}"
            
            inline_diff = self.generate_inline_diff(
                change.get("text1", ""),
                change.get("text2", "")
            )
            
            diff_change = DiffChange(
                change_type=change["type"],
                paragraph_index=change["index2"] or change["index1"] or 0,
                original_text=change.get("text1", ""),
                modified_text=change.get("text2", ""),
                description=desc,
                severity=severity,
                confidence_score=change.get("similarity", 0.8) if change["type"] == ChangeType.MODIFIED else 0.95,
            )
            diff_changes.append(diff_change)
        
        summary = self._generate_summary(
            added_count, removed_count, modified_count, diff_changes, paras1, paras2
        )
        
        return CompareResult(
            filename1=filepath1.split("/")[-1].split("\\")[-1],
            filename2=filepath2.split("/")[-1].split("\\")[-1],
            total_paragraphs1=len(paras1),
            total_paragraphs2=len(paras2),
            changes=diff_changes,
            added_count=added_count,
            removed_count=removed_count,
            modified_count=modified_count,
            summary=summary,
        )
    
    def _generate_summary(self, added: int, removed: int, modified: int,
                          changes: List[DiffChange],
                          paras1: List[str], paras2: List[str]) -> str:
        """生成比对摘要"""
        parts = []
        
        parts.append(f"共比对 {len(paras1)} → {len(paras2)} 个段落。")
        parts.append(f"新增 {added} 条，删除 {removed} 条，修改 {modified} 条。")
        
        high_count = sum(1 for c in changes if c.severity == Severity.HIGH)
        if high_count > 0:
            parts.append(f"⚠️ 发现 {high_count} 项高风险变更，请重点关注。")
        
        high_changes = [c for c in changes if c.severity == Severity.HIGH]
        if high_changes:
            sample = high_changes[:3]
            sample_descs = "; ".join(c.description for c in sample)
            parts.append(f"高风险变更包括：{sample_descs}")
        
        return " ".join(parts)


def compare_contracts(filepath1: str, filepath2: str) -> CompareResult:
    """比对两个合同文件的便捷函数"""
    diff = SmartDiff()
    return diff.compare_files(filepath1, filepath2)
