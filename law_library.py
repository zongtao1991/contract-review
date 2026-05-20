"""法条库工具类

功能：
1. 加载 laws.json 中的法条数据
2. 根据关键词匹配相关法条
3. 生成带法条引用的审查建议
"""

import json
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass


LAWS_JSON_PATH = Path(__file__).parent / "laws.json"


@dataclass
class LawReference:
    """法条引用信息"""
    law_name: str
    short_name: str
    article_number: str
    title: str
    content: str
    keywords: List[str]
    context: str


class LawLibrary:
    """法条库类"""
    
    _instance: Optional['LawLibrary'] = None
    _laws_data: Optional[Dict] = None
    
    @classmethod
    def get_instance(cls) -> 'LawLibrary':
        """获取单例"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def __init__(self):
        self._load_laws()
    
    def _load_laws(self):
        """加载法条数据"""
        if not LAWS_JSON_PATH.exists():
            self._laws_data = {"categories": {}}
            return
        
        try:
            with open(LAWS_JSON_PATH, "r", encoding="utf-8") as f:
                self._laws_data = json.load(f)
        except Exception:
            self._laws_data = {"categories": {}}
    
    def get_law_by_keywords(self, keywords: List[str], limit: int = 3) -> List[LawReference]:
        """根据关键词查找相关法条"""
        results = []
        if not self._laws_data or "categories" not in self._laws_data:
            return results
        
        for category_name, category in self._laws_data["categories"].items():
            articles = category.get("articles", [])
            for article in articles:
                article_keywords = article.get("keywords", [])
                match_score = 0
                for kw in keywords:
                    kw_lower = kw.lower()
                    if any(kw_lower in ak.lower() for ak in article_keywords):
                        match_score += 1
                    if kw_lower in article.get("content", "").lower():
                        match_score += 1
                    if kw_lower in article.get("title", "").lower():
                        match_score += 1
                
                if match_score > 0:
                    results.append({
                        "ref": LawReference(
                            law_name=category.get("name", ""),
                            short_name=category.get("short_name", ""),
                            article_number=article.get("article_number", ""),
                            title=article.get("title", ""),
                            content=article.get("content", ""),
                            keywords=article_keywords,
                            context=article.get("context", ""),
                        ),
                        "score": match_score
                    })
        
        results.sort(key=lambda x: x["score"], reverse=True)
        return [r["ref"] for r in results[:limit]]
    
    def get_law_for_issue(self, issue_type: str, issue_content: str = "") -> Optional[LawReference]:
        """根据问题类型查找法条"""
        keyword_mapping = {
            "违约金": ["违约金", "第585条"],
            "定金": ["定金", "第586条", "第587条"],
            "免责条款": ["免责条款", "第506条", "第497条"],
            "格式条款": ["格式条款", "第496条", "第497条", "第498条"],
            "管辖权": ["管辖", "仲裁", "争议解决", "第507条"],
            "不可抗力": ["不可抗力", "第590条"],
            "解除合同": ["合同解除", "第562条", "第563条", "第566条"],
            "违约": ["违约责任", "第577条", "第584条"],
            "试用期": ["试用期", "第19条", "第20条"],
            "竞业限制": ["竞业限制", "第23条", "第24条"],
            "服务期": ["服务期", "第22条"],
            "劳动": ["劳动合同", "试用期", "经济补偿"],
            "担保": ["保证", "担保", "第686条", "第687条"],
            "保密": ["保密", "商业秘密", "第501条"],
            "转让": ["债权转让", "债务转移", "第545条", "第551条"],
            "风险": ["风险承担", "第604条"],
            "质量": ["质量", "质量标准", "第615条", "第617条"],
            "期限": ["期限", "履行期限", "第511条"],
            "仲裁": ["仲裁", "仲裁协议", "仲裁法"],
            "诉讼": ["诉讼", "管辖法院"],
            "解除权": ["解除权", "第564条"],
            "提存": ["提存", "第570条"],
            "抵销": ["抵销", "第568条"],
            "情势变更": ["情势变更", "第533条"],
            "不安抗辩": ["不安抗辩权", "第527条"],
            "先履行抗辩": ["先履行抗辩权", "第526条"],
            "代位权": ["代位权", "第535条"],
            "撤销权": ["撤销权", "第538条", "第541条"],
        }
        
        keywords = []
        for key, kws in keyword_mapping.items():
            if key in issue_type or key in issue_content:
                keywords.extend(kws)
        
        if not keywords:
            if "法律风险" in issue_type:
                keywords = ["违约责任", "第577条", "第585条"]
            elif "文字错误" in issue_type:
                keywords = ["合同", "定义", "第470条"]
            else:
                return None
        
        results = self.get_law_by_keywords(keywords, limit=1)
        return results[0] if results else None
    
    def format_reference(self, ref: LawReference) -> str:
        """格式化法条引用"""
        if not ref:
            return ""
        return f"（根据《{ref.short_name}》{ref.article_number}条）"
    
    def enhance_suggestion(self, suggestion: str, issue_type: str, issue_content: str = "") -> str:
        """增强建议，添加法条引用"""
        ref = self.get_law_for_issue(issue_type, issue_content)
        if ref:
            ref_text = self.format_reference(ref)
            if ref_text:
                return f"{suggestion} {ref_text}"
        return suggestion


def get_law_library() -> LawLibrary:
    """获取法条库单例"""
    return LawLibrary.get_instance()
