"""模板库管理模块

功能：
1. 管理标准合同范本
2. 对比目标合同与范本的偏离度
3. 标记不一致的敏感条款
"""

import os
import json
import re
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from datetime import datetime

TEMPLATES_DIR = Path(__file__).parent / "templates_data"
TEMPLATES_INDEX = TEMPLATES_DIR / "index.json"


@dataclass
class TemplateClause:
    """模板条款"""
    clause_name: str
    category: str
    required_text: str
    description: str
    severity: str = "medium"
    examples: List[str] = field(default_factory=list)


@dataclass
class ContractTemplate:
    """合同模板"""
    id: str
    name: str
    description: str
    category: str
    created_at: str
    updated_at: str
    version: str = "1.0"
    clauses: List[TemplateClause] = field(default_factory=list)
    key_clauses: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "version": self.version,
            "clauses": [asdict(c) for c in self.clauses],
            "key_clauses": self.key_clauses
        }


@dataclass
class DeviationResult:
    """偏离度分析结果"""
    clause_name: str
    category: str
    deviation_type: str
    description: str
    confidence: float
    severity: str
    original_clause: str = ""
    target_clause: str = ""
    suggestion: str = ""


class TemplateManager:
    """模板管理器"""
    
    STANDARD_CLAUSES = [
        TemplateClause(
            clause_name="违约责任比例",
            category="违约责任",
            required_text="违约金比例不应超过30%",
            description="违约金比例过高可能被法院调整",
            severity="high",
            examples=["违约金比例", "违约金为合同金额的", "每日违约金"]
        ),
        TemplateClause(
            clause_name="管辖法院约定",
            category="争议解决",
            required_text="管辖法院应明确约定",
            description="管辖法院约定应明确，避免模糊",
            severity="medium",
            examples=["向有管辖权的法院", "任何法院", "各方所在地法院"]
        ),
        TemplateClause(
            clause_name="免责条款范围",
            category="免责条款",
            required_text="免责条款不应过于宽泛",
            description="免责条款过于宽泛可能被认定无效",
            severity="high",
            examples=["概不负责", "不予赔偿", "免除一切责任"]
        ),
        TemplateClause(
            clause_name="试用期期限",
            category="劳动合同",
            required_text="试用期不得超过法定上限",
            description="试用期超过法定期限无效",
            severity="high",
            examples=["试用期", "试用期限", "试工期"]
        ),
        TemplateClause(
            clause_name="竞业限制期限",
            category="劳动合同",
            required_text="竞业限制不得超过2年",
            description="竞业限制期限超过2年无效",
            severity="high",
            examples=["竞业限制", "竞业禁止", "不竞争义务"]
        ),
        TemplateClause(
            clause_name="定金比例",
            category="担保",
            required_text="定金不得超过合同金额的20%",
            description="定金超过合同金额20%的部分无效",
            severity="high",
            examples=["定金", "订金"]
        ),
        TemplateClause(
            clause_name="最终解释权",
            category="格式条款",
            required_text="不得约定最终解释权",
            description="「最终解释权」条款无效",
            severity="high",
            examples=["最终解释权", "享有解释权"]
        ),
        TemplateClause(
            clause_name="限制诉权",
            category="格式条款",
            required_text="不得限制诉权",
            description="限制起诉、仲裁的条款无效",
            severity="high",
            examples=["不得起诉", "不得仲裁", "不得通过法律途径"]
        ),
        TemplateClause(
            clause_name="单方解除权",
            category="合同解除",
            required_text="单方解除权应公平约定",
            description="仅赋予一方单方解除权可能不公平",
            severity="medium",
            examples=["单方解除", "有权解除", "随时解除"]
        ),
        TemplateClause(
            clause_name="保密期限",
            category="保密条款",
            required_text="保密期限应合理",
            description="保密期限过长不合理",
            severity="medium",
            examples=["永久保密", "终身保密", "无限期保密"]
        ),
        TemplateClause(
            clause_name="质量异议期",
            category="质量条款",
            required_text="质量异议期应明确约定",
            description="质量异议期约定不明确可能产生争议",
            severity="low",
            examples=["质量异议", "提出异议", "验收期限"]
        ),
        TemplateClause(
            clause_name="通知方式",
            category="合同履行",
            required_text="通知方式应明确约定",
            description="通知方式不明确可能影响合同履行",
            severity="low",
            examples=["书面通知", "以书面形式", "送达地址"]
        ),
    ]
    
    def __init__(self):
        TEMPLATES_DIR.mkdir(exist_ok=True)
        self._load_index()
    
    def _load_index(self):
        """加载模板索引"""
        if TEMPLATES_INDEX.exists():
            try:
                with open(TEMPLATES_INDEX, "r", encoding="utf-8") as f:
                    self._index = json.load(f)
            except Exception:
                self._index = {"templates": []}
        else:
            self._index = {"templates": []}
    
    def _save_index(self):
        """保存模板索引"""
        with open(TEMPLATES_INDEX, "w", encoding="utf-8") as f:
            json.dump(self._index, f, ensure_ascii=False, indent=2)
    
    def list_templates(self) -> List[Dict]:
        """列出所有模板"""
        return self._index.get("templates", [])
    
    def get_template(self, template_id: str) -> Optional[ContractTemplate]:
        """获取指定模板"""
        for t in self._index.get("templates", []):
            if t.get("id") == template_id:
                clauses = []
                for c in t.get("clauses", []):
                    clauses.append(TemplateClause(**c))
                
                return ContractTemplate(
                    id=t["id"],
                    name=t["name"],
                    description=t.get("description", ""),
                    category=t.get("category", ""),
                    created_at=t.get("created_at", ""),
                    updated_at=t.get("updated_at", ""),
                    version=t.get("version", "1.0"),
                    clauses=clauses,
                    key_clauses=t.get("key_clauses", [])
                )
        return None
    
    def add_template(self, name: str, description: str, category: str = "通用",
                     clauses: List[Dict] = None, key_clauses: List[str] = None) -> str:
        """添加新模板"""
        template_id = f"template_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        template_clauses = []
        if clauses:
            for c in clauses:
                template_clauses.append(TemplateClause(**c))
        
        template = ContractTemplate(
            id=template_id,
            name=name,
            description=description,
            category=category,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            clauses=template_clauses,
            key_clauses=key_clauses or []
        )
        
        self._index["templates"].append(template.to_dict())
        self._save_index()
        
        return template_id
    
    def delete_template(self, template_id: str) -> bool:
        """删除模板"""
        templates = self._index.get("templates", [])
        for i, t in enumerate(templates):
            if t.get("id") == template_id:
                del templates[i]
                self._save_index()
                return True
        return False
    
    def analyze_deviation(self, paragraphs: List[str], template_id: str = None) -> Dict[str, Any]:
        """分析合同与模板的偏离度
        
        返回偏离分析结果
        """
        deviations = []
        full_text = "\n".join(paragraphs)
        
        template_clauses = self.STANDARD_CLAUSES
        
        if template_id:
            template = self.get_template(template_id)
            if template and template.clauses:
                template_clauses = template.clauses
        
        patterns = {
            "违约金过高": [
                (r'违约金.*?(\d+)\s*%', lambda m: int(m.group(1)) > 30, "违约金比例超过30%，可能被法院调整（根据《民法典》第585条）"),
                (r'每日.*?(千分之|百分之)(\d+)', 
                 lambda m: (int(m.group(2)) * (365 if m.group(1) == '百分之' else 36.5)) > 24, 
                 "每日违约金年化超过24%，可能过高"),
            ],
            "定金过高": [
                (r'定金.*?(\d+)\s*%', lambda m: int(m.group(1)) > 20, "定金比例超过20%，超出部分无效（根据《民法典》第586条）"),
            ],
            "试用期过长": [
                (r'试用期.*?(\d+)\s*个月', lambda m: int(m.group(1)) > 6, "试用期超过6个月，违反《劳动合同法》第19条"),
            ],
            "竞业限制过长": [
                (r'竞业限制.*?(\d+)\s*年', lambda m: int(m.group(1)) > 2, "竞业限制超过2年，超出部分无效（根据《劳动合同法》第24条）"),
            ],
            "无效格式条款": [
                (r'最终解释权', lambda m: True, "「最终解释权」条款无效（根据《民法典》第497条）"),
                (r'不得.*?(起诉|诉讼|仲裁)', lambda m: True, "限制诉权条款无效（根据《民法典》第507条）"),
            ],
            "不公平免责条款": [
                (r'(概不负责|不予赔偿|免除一切责任)', lambda m: True, "免责条款过于宽泛，可能被认定无效（根据《民法典》第506条）"),
                (r'甲方.*?(有权|可以).*?(单方|自行).*?(解除|变更)', lambda m: True, "仅赋予一方单方解除权，可能构成不公平格式条款"),
            ],
            "约定不明确": [
                (r'向.*?(任何|任意|各方).*?(法院|仲裁)', lambda m: True, "管辖法院约定不明确"),
                (r'(永久|终身|无限期).*?保密', lambda m: True, "保密期限过长不合理"),
            ],
        }
        
        for para_idx, para in enumerate(paragraphs, 1):
            for dev_type, pattern_list in patterns.items():
                for pattern, check_func, suggestion in pattern_list:
                    matches = list(re.finditer(pattern, para))
                    for match in matches:
                        if check_func(match):
                            deviation = DeviationResult(
                                clause_name=dev_type,
                                category="条款偏差",
                                deviation_type="content_mismatch",
                                description=f"在第 {para_idx} 段发现潜在问题：{match.group(0)}",
                                confidence=0.85,
                                severity="high" if dev_type in ["违约金过高", "定金过高", "试用期过长", "竞业限制过长", "无效格式条款"] else "medium",
                                target_clause=match.group(0),
                                suggestion=suggestion
                            )
                            deviations.append(deviation)
        
        seen = set()
        unique_deviations = []
        for dev in deviations:
            key = (dev.clause_name, dev.description[:50])
            if key not in seen:
                seen.add(key)
                unique_deviations.append(dev)
        
        score = 100.0
        for dev in unique_deviations:
            if dev.severity == "high":
                score -= 15
            elif dev.severity == "medium":
                score -= 8
            else:
                score -= 3
        
        score = max(0.0, score)
        
        return {
            "deviations": [
                {
                    "clause_name": d.clause_name,
                    "category": d.category,
                    "deviation_type": d.deviation_type,
                    "description": d.description,
                    "confidence": d.confidence,
                    "severity": d.severity,
                    "target_clause": d.target_clause,
                    "suggestion": d.suggestion
                }
                for d in unique_deviations
            ],
            "deviation_count": len(unique_deviations),
            "template_score": score,
            "used_template": template_id or "标准条款库",
            "high_risk_count": sum(1 for d in unique_deviations if d.severity == "high"),
            "medium_risk_count": sum(1 for d in unique_deviations if d.severity == "medium"),
            "low_risk_count": sum(1 for d in unique_deviations if d.severity == "low"),
        }
    
    def get_standard_clauses(self) -> List[Dict]:
        """获取标准条款列表"""
        return [asdict(c) for c in self.STANDARD_CLAUSES]


def get_template_manager() -> TemplateManager:
    """获取模板管理器单例"""
    return TemplateManager()
