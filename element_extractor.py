"""要素自动提取模块

功能：
1. 自动提取合同关键要素：
   - 合同金额
   - 履行期限
   - 双方当事人（甲方/乙方）
   - 争议解决地
   - 其他关键条款
"""

import re
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from datetime import datetime


@dataclass
class ContractElement:
    """合同要素"""
    key: str
    value: str
    confidence: float
    source_paragraph: int = -1
    matched_text: str = ""


@dataclass
class ContractElements:
    """提取的全部合同要素"""
    party_a: Optional[ContractElement] = None
    party_b: Optional[ContractElement] = None
    contract_amount: Optional[ContractElement] = None
    start_date: Optional[ContractElement] = None
    end_date: Optional[ContractElement] = None
    contract_term: Optional[ContractElement] = None
    dispute_resolution: Optional[ContractElement] = None
    governing_law: Optional[ContractElement] = None
    contract_type: Optional[ContractElement] = None
    project_name: Optional[ContractElement] = None
    other_elements: List[ContractElement] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        result = {}
        
        def element_to_dict(elem: Optional[ContractElement]) -> Optional[Dict]:
            if not elem:
                return None
            return {
                "key": elem.key,
                "value": elem.value,
                "confidence": elem.confidence,
                "source_paragraph": elem.source_paragraph,
                "matched_text": elem.matched_text
            }
        
        result["party_a"] = element_to_dict(self.party_a)
        result["party_b"] = element_to_dict(self.party_b)
        result["contract_amount"] = element_to_dict(self.contract_amount)
        result["start_date"] = element_to_dict(self.start_date)
        result["end_date"] = element_to_dict(self.end_date)
        result["contract_term"] = element_to_dict(self.contract_term)
        result["dispute_resolution"] = element_to_dict(self.dispute_resolution)
        result["governing_law"] = element_to_dict(self.governing_law)
        result["contract_type"] = element_to_dict(self.contract_type)
        result["project_name"] = element_to_dict(self.project_name)
        result["other_elements"] = [element_to_dict(e) for e in self.other_elements]
        
        return result
    
    def to_table_format(self) -> List[Dict]:
        """转换为表格格式，供前端显示"""
        rows = []
        
        def add_row(label: str, elem: Optional[ContractElement]):
            if elem and elem.value:
                rows.append({
                    "label": label,
                    "value": elem.value,
                    "confidence": elem.confidence,
                    "source_paragraph": elem.source_paragraph
                })
        
        add_row("甲方（出卖人/服务提供方）", self.party_a)
        add_row("乙方（买受人/服务接受方）", self.party_b)
        add_row("合同金额", self.contract_amount)
        add_row("合同开始日期", self.start_date)
        add_row("合同结束日期", self.end_date)
        add_row("合同期限", self.contract_term)
        add_row("争议解决方式", self.dispute_resolution)
        add_row("适用法律", self.governing_law)
        add_row("合同类型", self.contract_type)
        add_row("项目名称", self.project_name)
        
        return rows


class ElementExtractor:
    """合同要素提取器"""
    
    PATTERNS = {
        "party_a": [
            (r'(?:甲方|出卖人|卖方|转让方|出租方|出借方|委托人|服务提供方|发包方)[：:]+\s*([^，。；\n\r]{3,50}?)(?=\s*(?:和|与|及|以及|签订|签署|订立|[，。；]|$))', 0.9),
        ],
        "party_b": [
            (r'(?:乙方|买受人|买方|受让方|承租方|借入方|受托人|服务接受方|承包方)[：:]+\s*([^，。；\n\r]{3,50}?)(?=\s*(?:和|与|及|以及|签订|签署|订立|[，。；]|$))', 0.9),
        ],
        "contract_amount": [
            (r'(?:(?:合同|协议)?(?:总)?金额|价款|报酬|总价|价格)[：:]?\s*([￥¥]?\s*\d[\d,，.]*\s*(?:元|万元|亿元|人民币|美元|美[金元]|EUR|GBP))', 0.9),
            (r'([￥¥]\s*\d[\d,，.]*\s*(?:元|万元|亿元))', 0.85),
            (r'(?:合同总金额|总额)[为是]+\s*(\d[\d,，.]*\s*(?:万|亿)?\s*元)', 0.95),
        ],
        "start_date": [
            (r'(?:本合同|合同|本协议)[从自于]?\s*(\d{4}[\s\-/.年][01]?\d[\s\-/.月][0-3]?\d[日号]?)', 0.9),
            (r'(?:生效日|开始日|起始日|履行开始日)[：:]?\s*(\d{4}[\s\-/.年][01]?\d[\s\-/.月][0-3]?\d[日号]?)', 0.85),
            (r'自(\d{4}年\d{1,2}月\d{1,2}日)', 0.9),
        ],
        "end_date": [
            (r'(?:至|到|结束于|终止于|截至)\s*(\d{4}[\s\-/.年][01]?\d[\s\-/.月][0-3]?\d[日号]?)', 0.9),
            (r'(?:到期日|结束日|终止日)[：:]?\s*(\d{4}[\s\-/.年][01]?\d[\s\-/.月][0-3]?\d[日号]?)', 0.85),
        ],
        "contract_term": [
            (r'(?:有效期|合同期限|合作期限|服务期限|租赁期限)[为是]+\s*(\d+\s*(?:月|年|天|日))', 0.9),
            (r'期限[为是]+\s*(\d+\s*[月年天日])', 0.8),
        ],
        "dispute_resolution": [
            (r'(?:争议|纠纷)(?:解决|管辖)[：:]?\s*([^。；\n\r]{20,120})', 0.9),
            (r'(?:协商不成|协商不能|未能协商一致)[，的]?\s*(?:任何|双方|一方|各方)[可应得]\s*(?:向|提交|申请|通过)\s*([^。；\n\r]{15,80})', 0.85),
            (r'(?:向|由|提交)\s*([^，。；\n\r]*?(?:法院|仲裁委|仲裁委员会|诉讼|仲裁))', 0.8),
        ],
        "governing_law": [
            (r'(?:适用法律|准据法|法律适用)[：:]?\s*([^。；\n\r]{10,60})', 0.9),
            (r'(?:本合同|本协议)[的]?\s*(?:适用|受|根据)\s*([^。；\n\r]{10,60}(?:法律|法规))', 0.85),
        ],
        "contract_type": [
            (r'^([^，。；\n\r]{2,25}(?:合同|协议))', 0.8),
            (r'(?:签订|签署|订立)\s*([^，。；\n\r]{2,20}(?:合同|协议))', 0.85),
            (r'本([^，。；\n\r]{2,20}(?:合同|协议))', 0.9),
        ],
        "project_name": [
            (r'(?:项目名称|工程名称)[：:]+\s*([^，。；\n\r]{3,50})', 0.9),
        ],
    }
    
    CONTRACT_TYPE_KEYWORDS = {
        "买卖": "买卖合同",
        "购销": "购销合同",
        "服务": "服务合同",
        "咨询": "咨询合同",
        "技术服务": "技术服务合同",
        "技术咨询": "技术咨询合同",
        "技术转让": "技术转让合同",
        "技术开发": "技术开发合同",
        "租赁": "租赁合同",
        "借款": "借款合同",
        "贷款": "借款合同",
        "担保": "担保合同",
        "保证": "保证合同",
        "抵押": "抵押合同",
        "质押": "质押合同",
        "承揽": "承揽合同",
        "建设工程": "建设工程合同",
        "工程": "建设工程合同",
        "运输": "运输合同",
        "保管": "保管合同",
        "仓储": "仓储合同",
        "委托": "委托合同",
        "行纪": "行纪合同",
        "居间": "居间合同",
        "中介": "中介合同",
        "合伙": "合伙合同",
        "合作": "合作合同",
        "劳动合同": "劳动合同",
        "聘用": "聘用合同",
        "特许经营": "特许经营合同",
        "加盟": "加盟合同",
        "股权转让": "股权转让协议",
        "资产转让": "资产转让协议",
        "出资": "出资协议",
        "投资": "投资协议",
    }
    
    def __init__(self):
        pass
    
    def extract(self, paragraphs: List[str]) -> ContractElements:
        """从合同段落中提取要素"""
        elements = ContractElements()
        
        full_text = "\n".join(paragraphs)
        
        detected_parties = self._detect_parties(paragraphs)
        if len(detected_parties) >= 1:
            elements.party_a = detected_parties[0]
        if len(detected_parties) >= 2:
            elements.party_b = detected_parties[1]
        
        for para_idx, para in enumerate(paragraphs, 1):
            self._extract_from_paragraph(para, para_idx, elements)
        
        if not elements.contract_type:
            elements.contract_type = self._detect_contract_type(full_text)
        
        if elements.start_date and elements.end_date:
            elements.contract_term = self._calculate_term(elements.start_date, elements.end_date)
        
        return elements
    
    def _detect_parties(self, paragraphs: List[str]) -> List[ContractElement]:
        """检测合同双方当事人"""
        parties = []
        seen_names = set()
        
        patterns = [
            (r'(?:甲方|出卖人|卖方|转让方|出租方|出借方|委托人|服务提供方|发包方)[：:：]\s*([^，。；\n\r]{3,50})', 0.9, "party_a"),
            (r'(?:乙方|买受人|买方|受让方|承租方|借入方|受托人|服务接受方|承包方)[：:：]\s*([^，。；\n\r]{3,50})', 0.9, "party_b"),
            (r'([^，。；\n\r]{3,30})\s*[与和同同]([^，。；\n\r]{3,30})\s*(?:签订|签署|订立|[共共双两]?双方)', 0.7, "both"),
        ]
        
        for para_idx, para in enumerate(paragraphs, 1):
            if para_idx > 10:
                break
            
            for pattern, confidence, ptype in patterns:
                matches = re.findall(pattern, para)
                for match in matches:
                    if isinstance(match, tuple):
                        for name in match:
                            name = name.strip()
                            if len(name) >= 3 and name not in seen_names:
                                if not any(keyword in name for keyword in ["甲方", "乙方", "双方", "本合同", "签订", "签署"]):
                                    seen_names.add(name)
                                    parties.append(ContractElement(
                                        key=ptype if ptype in ["party_a", "party_b"] else "party",
                                        value=name,
                                        confidence=confidence,
                                        source_paragraph=para_idx,
                                        matched_text=name
                                    ))
                    else:
                        name = match.strip()
                        if len(name) >= 3 and name not in seen_names:
                            if not any(keyword in name for keyword in ["甲方", "乙方", "双方", "本合同", "签订", "签署"]):
                                seen_names.add(name)
                                parties.append(ContractElement(
                                    key=ptype if ptype in ["party_a", "party_b"] else "party",
                                    value=name,
                                    confidence=confidence,
                                    source_paragraph=para_idx,
                                    matched_text=name
                                ))
        
        return parties
    
    def _extract_from_paragraph(self, para: str, para_idx: int, elements: ContractElements):
        """从单个段落中提取要素"""
        
        extracted_keys = set()
        
        if elements.contract_amount is None:
            elem = self._extract_single(para, para_idx, "contract_amount")
            if elem:
                elements.contract_amount = elem
        
        if elements.dispute_resolution is None:
            elem = self._extract_single(para, para_idx, "dispute_resolution")
            if elem:
                elements.dispute_resolution = elem
        
        if elements.governing_law is None:
            elem = self._extract_single(para, para_idx, "governing_law")
            if elem:
                elements.governing_law = elem
        
        if elements.start_date is None:
            elem = self._extract_single(para, para_idx, "start_date")
            if elem:
                elements.start_date = elem
        
        if elements.end_date is None:
            elem = self._extract_single(para, para_idx, "end_date")
            if elem:
                elements.end_date = elem
        
        if elements.contract_term is None:
            elem = self._extract_single(para, para_idx, "contract_term")
            if elem:
                elements.contract_term = elem
        
        if elements.project_name is None:
            elem = self._extract_single(para, para_idx, "project_name")
            if elem:
                elements.project_name = elem
    
    def _extract_single(self, para: str, para_idx: int, key: str) -> Optional[ContractElement]:
        """提取单个要素"""
        patterns = self.PATTERNS.get(key, [])
        for pattern, confidence in patterns:
            match = re.search(pattern, para)
            if match:
                value = match.group(1).strip() if match.lastindex else match.group(0).strip()
                value = re.sub(r'\s+', ' ', value)
                
                if len(value) < 2:
                    continue
                
                if key in ["start_date", "end_date"]:
                    value = self._format_date(value)
                
                return ContractElement(
                    key=key,
                    value=value,
                    confidence=confidence,
                    source_paragraph=para_idx,
                    matched_text=match.group(0)
                )
        return None
    
    def _format_date(self, date_str: str) -> str:
        """格式化日期字符串"""
        date_str = re.sub(r'[\.\-\s/年]', '-', date_str)
        date_str = re.sub(r'[月日号]', '', date_str)
        date_str = re.sub(r'-+', '-', date_str)
        date_str = date_str.strip('-')
        return date_str
    
    def _detect_contract_type(self, full_text: str) -> Optional[ContractElement]:
        """检测合同类型"""
        for keyword, contract_type in self.CONTRACT_TYPE_KEYWORDS.items():
            if keyword in full_text:
                return ContractElement(
                    key="contract_type",
                    value=contract_type,
                    confidence=0.85,
                    source_paragraph=1,
                    matched_text=keyword
                )
        
        for pattern, conf in [
            (r'^([^，。；\n\r]{3,20}(?:合同|协议))', 0.75),
            (r'本([^，。；\n\r]{3,20}(?:合同|协议))', 0.8),
        ]:
            match = re.search(pattern, full_text)
            if match:
                value = match.group(1).strip()
                if len(value) <= 30:
                    return ContractElement(
                        key="contract_type",
                        value=value,
                        confidence=conf,
                        source_paragraph=1,
                        matched_text=value
                    )
        
        return None
    
    def _calculate_term(self, start_date: ContractElement, end_date: ContractElement) -> Optional[ContractElement]:
        """根据起止日期计算合同期限"""
        try:
            start_str = re.sub(r'[^\d\-]', '', start_date.value)
            end_str = re.sub(r'[^\d\-]', '', end_date.value)
            
            if start_str and end_str:
                try:
                    parts = start_str.split('-')
                    if len(parts) >= 3:
                        start = datetime(int(parts[0]), int(parts[1]), int(parts[2]))
                    else:
                        return None
                    
                    parts = end_str.split('-')
                    if len(parts) >= 3:
                        end = datetime(int(parts[0]), int(parts[1]), int(parts[2]))
                    else:
                        return None
                    
                    delta = end - start
                    months = (end.year - start.year) * 12 + (end.month - start.month)
                    days = delta.days
                    
                    if months >= 12:
                        years = months // 12
                        remaining_months = months % 12
                        if remaining_months > 0:
                            value = f"{years}年{remaining_months}个月"
                        else:
                            value = f"{years}年"
                    elif months >= 1:
                        value = f"{months}个月"
                    else:
                        value = f"{days}天"
                    
                    return ContractElement(
                        key="contract_term",
                        value=value,
                        confidence=0.9,
                        source_paragraph=-1,
                        matched_text=f"{start_date.value} 至 {end_date.value}"
                    )
                except (ValueError, IndexError):
                    pass
        except Exception:
            pass
        
        return None


def extract_elements(paragraphs: List[str]) -> ContractElements:
    """提取合同要素的便捷函数"""
    extractor = ElementExtractor()
    return extractor.extract(paragraphs)
