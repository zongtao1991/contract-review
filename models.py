"""数据模型定义

v2.2 增强版：
- 新增 IssueType：区分违法条款、不合理条款、风险提示
- 增强 Issue 模型：添加法律依据、解读、证据要求、仲裁指南等详细字段
- 支持更专业的法律审查报告
"""

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional, List
from datetime import datetime


class IssueCategory(str, Enum):
    """问题分类（大分类）"""
    TEXT_ERROR = "text_error"
    AMBIGUITY = "ambiguity"
    LEGAL_RISK = "legal_risk"
    AI_RISK = "ai_risk"
    COMPARISON = "comparison"


class IssueType(str, Enum):
    """问题类型（更精细的分类，对应用户提供的截图）"""
    ILLEGAL_CLAUSE = "illegal"
    UNREASONABLE_CLAUSE = "unreasonable"
    RISK_REMINDER = "risk"
    TEXT_ERROR = "text_error"
    AMBIGUITY = "ambiguity"


class Severity(str, Enum):
    """严重程度"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ReviewSource(str, Enum):
    """审查来源"""
    RULE_ENGINE = "rule_engine"
    AI = "ai"
    HYBRID = "hybrid"


class TaskStatus(str, Enum):
    """异步任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


SEVERITY_LABEL = {
    Severity.HIGH: "🔴 高风险",
    Severity.MEDIUM: "🟡 中风险",
    Severity.LOW: "🔵 低风险",
}

CATEGORY_LABEL = {
    IssueCategory.TEXT_ERROR: "文字错误",
    IssueCategory.AMBIGUITY: "模糊表述",
    IssueCategory.LEGAL_RISK: "法律风险",
    IssueCategory.AI_RISK: "AI语义风险",
    IssueCategory.COMPARISON: "对比差异",
}

ISSUE_TYPE_LABEL = {
    IssueType.ILLEGAL_CLAUSE: "❌ 违法条款",
    IssueType.UNREASONABLE_CLAUSE: "⚠️ 不合理条款",
    IssueType.RISK_REMINDER: "💡 风险提示",
    IssueType.TEXT_ERROR: "📝 文字错误",
    IssueType.AMBIGUITY: "❓ 模糊表述",
}


@dataclass
class LegalBasis:
    """法律依据"""
    law_name: str
    article_number: str
    article_title: str
    content: str
    
    def to_dict(self) -> dict:
        return {
            "law_name": self.law_name,
            "article_number": self.article_number,
            "article_title": self.article_title,
            "content": self.content,
        }


@dataclass
class EvidenceRequirement:
    """证据要求"""
    description: str
    importance: str
    examples: List[str]
    
    def to_dict(self) -> dict:
        return {
            "description": self.description,
            "importance": self.importance,
            "examples": self.examples,
        }


@dataclass
class ArbitrationGuidance:
    """仲裁/诉讼指南"""
    guidance: str
    winning_strategy: str
    common_pitfalls: List[str]
    evidence_checklist: List[str]
    
    def to_dict(self) -> dict:
        return {
            "guidance": self.guidance,
            "winning_strategy": self.winning_strategy,
            "common_pitfalls": self.common_pitfalls,
            "evidence_checklist": self.evidence_checklist,
        }


@dataclass
class Issue:
    """检测到的单个问题
    
    v2.2 增强版：
    - 添加了法律依据、解读、证据要求、仲裁指南等专业字段
    - 支持更精细的问题类型分类（违法/不合理/风险提示）
    - 每个问题都有完整的法律分析
    """
    category: IssueCategory
    severity: Severity
    paragraph_index: int
    text_snippet: str
    description: str
    suggestion: str
    issue_type: IssueType = IssueType.RISK_REMINDER
    code: str = ""
    
    start_offset: int = -1
    end_offset: int = -1
    matched_text: str = ""
    confidence_score: float = 1.0
    source: ReviewSource = ReviewSource.RULE_ENGINE
    ai_analysis: Optional[str] = None
    
    legal_interpretation: Optional[str] = None
    legal_basis: Optional[List[LegalBasis]] = None
    damage_calculation: Optional[str] = None
    evidence_required: Optional[List[EvidenceRequirement]] = None
    arbitration_guidance: Optional[ArbitrationGuidance] = None
    response_strategy: Optional[str] = None
    
    def __post_init__(self):
        """初始化后自动设置 issue_type（向后兼容）"""
        if self.category == IssueCategory.TEXT_ERROR:
            self.issue_type = IssueType.TEXT_ERROR
        elif self.category == IssueCategory.AMBIGUITY:
            self.issue_type = IssueType.AMBIGUITY
    
    def to_dict(self) -> dict:
        d = asdict(self)
        d["category"] = self.category.value
        d["category_label"] = CATEGORY_LABEL[self.category]
        d["issue_type"] = self.issue_type.value
        d["issue_type_label"] = ISSUE_TYPE_LABEL[self.issue_type]
        d["severity"] = self.severity.value
        d["severity_label"] = SEVERITY_LABEL[self.severity]
        d["source"] = self.source.value
        
        if self.legal_basis:
            d["legal_basis"] = [lb.to_dict() for lb in self.legal_basis]
        if self.evidence_required:
            d["evidence_required"] = [er.to_dict() for er in self.evidence_required]
        if self.arbitration_guidance:
            d["arbitration_guidance"] = self.arbitration_guidance.to_dict()
        
        return d


@dataclass
class ReviewSummary:
    """审查摘要"""
    total_issues: int = 0
    high_risk_count: int = 0
    medium_risk_count: int = 0
    low_risk_count: int = 0
    rule_engine_issues: int = 0
    ai_issues: int = 0
    compliance_index: float = 100.0
    risk_rating: str = "无明显风险"
    ai_summary: Optional[str] = None


@dataclass
class ReviewResult:
    """审查结果"""
    filename: str
    total_paragraphs: int
    issues: list = field(default_factory=list)
    annotated_file: Optional[str] = None
    paragraphs: list = field(default_factory=list)
    review_summary: ReviewSummary = field(default_factory=ReviewSummary)
    source: ReviewSource = ReviewSource.HYBRID

    @property
    def text_errors(self) -> list:
        return [i for i in self.issues if i.category == IssueCategory.TEXT_ERROR]

    @property
    def ambiguities(self) -> list:
        return [i for i in self.issues if i.category == IssueCategory.AMBIGUITY]

    @property
    def legal_risks(self) -> list:
        return [i for i in self.issues if i.category in (IssueCategory.LEGAL_RISK, IssueCategory.AI_RISK)]

    @property
    def ai_risks(self) -> list:
        return [i for i in self.issues if i.category == IssueCategory.AI_RISK]

    def _calculate_compliance_index(self) -> float:
        """计算合规指数 (0-100)"""
        if not self.issues:
            return 100.0
        
        score = 100.0
        for issue in self.issues:
            confidence_factor = issue.confidence_score
            if issue.severity == Severity.HIGH:
                score -= 15 * confidence_factor
            elif issue.severity == Severity.MEDIUM:
                score -= 8 * confidence_factor
            else:
                score -= 3 * confidence_factor
        
        return max(0.0, round(score, 1))

    def _calculate_risk_rating(self) -> str:
        """计算总体风险评级"""
        high_count = sum(1 for i in self.issues if i.severity == Severity.HIGH)
        med_count = sum(1 for i in self.issues if i.severity == Severity.MEDIUM)
        
        if high_count >= 3:
            return "高风险"
        elif high_count >= 1 or med_count >= 5:
            return "中风险"
        elif len(self.issues) > 0:
            return "低风险"
        return "无明显风险"

    def build_summary(self):
        """构建审查摘要"""
        self.review_summary.total_issues = len(self.issues)
        self.review_summary.high_risk_count = sum(1 for i in self.issues if i.severity == Severity.HIGH)
        self.review_summary.medium_risk_count = sum(1 for i in self.issues if i.severity == Severity.MEDIUM)
        self.review_summary.low_risk_count = sum(1 for i in self.issues if i.severity == Severity.LOW)
        self.review_summary.rule_engine_issues = sum(1 for i in self.issues if i.source == ReviewSource.RULE_ENGINE)
        self.review_summary.ai_issues = sum(1 for i in self.issues if i.source == ReviewSource.AI)
        self.review_summary.compliance_index = self._calculate_compliance_index()
        self.review_summary.risk_rating = self._calculate_risk_rating()

    @property
    def risk_rating(self) -> str:
        return self.review_summary.risk_rating

    @property
    def compliance_index(self) -> float:
        return self.review_summary.compliance_index

    def to_dict(self) -> dict:
        self.build_summary()
        return {
            "filename": self.filename,
            "total_paragraphs": self.total_paragraphs,
            "issues": [i.to_dict() for i in self.issues],
            "annotated_file": self.annotated_file,
            "paragraphs": self.paragraphs,
            "source": self.source.value,
            "summary": {
                "total": len(self.issues),
                "text_errors": len(self.text_errors),
                "ambiguities": len(self.ambiguities),
                "legal_risks": len(self.legal_risks),
                "ai_risks": len(self.ai_risks),
                "high": self.review_summary.high_risk_count,
                "medium": self.review_summary.medium_risk_count,
                "low": self.review_summary.low_risk_count,
                "risk_rating": self.review_summary.risk_rating,
                "compliance_index": self.review_summary.compliance_index,
                "rule_engine_issues": self.review_summary.rule_engine_issues,
                "ai_issues": self.review_summary.ai_issues,
                "ai_summary": self.review_summary.ai_summary,
            }
        }


@dataclass
class DiffChange:
    """单个变更项"""
    change_type: str
    paragraph_index: int
    original_text: str
    modified_text: str
    description: str
    severity: Severity = Severity.LOW
    confidence_score: float = 0.9


@dataclass
class CompareResult:
    """文件比对结果"""
    filename1: str
    filename2: str
    total_paragraphs1: int
    total_paragraphs2: int
    changes: list = field(default_factory=list)
    added_count: int = 0
    removed_count: int = 0
    modified_count: int = 0
    summary: str = ""

    def to_dict(self) -> dict:
        return {
            "filename1": self.filename1,
            "filename2": self.filename2,
            "total_paragraphs1": self.total_paragraphs1,
            "total_paragraphs2": self.total_paragraphs2,
            "changes": [asdict(c) for c in self.changes],
            "added_count": self.added_count,
            "removed_count": self.removed_count,
            "modified_count": self.modified_count,
            "summary": self.summary,
        }


@dataclass
class TaskInfo:
    """异步任务信息"""
    task_id: str
    status: TaskStatus
    progress: int = 0
    message: str = ""
    result: Optional[dict] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "status": self.status.value,
            "progress": self.progress,
            "message": self.message,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
