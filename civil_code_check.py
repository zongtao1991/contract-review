"""民法典合同编审查模块 - 增强版 v2.2

检测范围：
1. 合同效力问题（无效、可撤销、效力待定）
2. 格式条款问题（不合理免除责任等）
3. 违约责任问题（违约金过高、不可抗力）
4. 合同解除问题
5. 争议解决条款（管辖权陷阱）
"""

import re
from typing import List
from models import (
    Issue, IssueCategory, IssueType, Severity,
    LegalBasis, EvidenceRequirement, ArbitrationGuidance
)


def detect_civil_code_issues(paragraphs: List[str]) -> List[Issue]:
    """
    检测民法典合同编相关问题

    Args:
        paragraphs: 合同段落列表

    Returns:
        Issue列表，包含详细的法律分析
    """
    issues = []

    rules = [
        {
            "code": "CC-001",
            "pattern": re.compile(r"最终解释权.*归.*甲方|解释权.*属于.*甲方", re.IGNORECASE),
            "check": "最终解释权条款",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "description": "约定\"最终解释权归甲方所有\"",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第498条",
                    article_title="格式条款的解释",
                    content="对格式条款的理解发生争议的，应当按照通常理解予以解释。对格式条款有两种以上解释的，应当作出不利于提供格式条款一方的解释。格式条款和非格式条款不一致的，应当采用非格式条款。"
                ),
                LegalBasis(
                    law_name="《合同违法行为监督处理办法》",
                    article_number="第11条",
                    article_title="最终解释权条款",
                    content="经营者不得在格式条款中排除消费者解释格式条款的权利，如\"最终解释权归本公司所有\"等。"
                )
            ],
            "legal_interpretation": "\"最终解释权\"条款是典型的霸王条款，违反了法律关于格式条款解释的规则，该约定无效。",
            "suggestion": "删除该条款。如发生争议，应按照通常理解解释，有多种解释时应作出不利于提供格式条款一方的解释。",
            "response_strategy": "该条款无效，争议发生时可主张按通常理解或不利于提供方的解释。",
            "evidence_required": [
                EvidenceRequirement(
                    description="格式条款证明",
                    importance="核心证据",
                    examples=["合同原件、是一方提供的格式文本证明"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张该格式条款无效或按照不利于提供方的方式解释。",
                winning_strategy="证明这是格式条款且存在多种合理解释。",
                common_pitfalls=["误以为约定了就必须遵守"],
                evidence_checklist=["合同原件、格式条款证明"]
            ),
            "damage_calculation": "按通常理解或不利于提供方的解释执行"
        },
        {
            "code": "CC-002",
            "pattern": re.compile(r"不可抗力.*免除.*全部责任|不可抗力.*不承担.*责任", re.IGNORECASE),
            "check": "不可抗力免责过宽",
            "issue_type": IssueType.UNREASONABLE_CLAUSE,
            "severity": Severity.MEDIUM,
            "description": "将不可抗力的免责范围扩大到全部责任",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第180条",
                    article_title="不可抗力",
                    content="因不可抗力不能履行民事义务的，不承担民事责任。法律另有规定的，依照其规定。不可抗力是不能预见、不能避免且不能克服的客观情况。"
                ),
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第590条",
                    article_title="不可抗力",
                    content="当事人一方因不可抗力不能履行合同的，根据不可抗力的影响，部分或者全部免除责任，但是法律另有规定的除外。因不可抗力不能履行合同的，应当及时通知对方，以减轻可能给对方造成的损失，并应当在合理期限内提供证明。"
                )
            ],
            "legal_interpretation": "不可抗力并非免责的万能钥匙，应根据其影响部分或全部免除责任，且需履行通知和举证义务。",
            "suggestion": "明确不可抗力的免责范围与不可抗力的影响程度相匹配，并约定通知义务和举证责任。",
            "response_strategy": "如因不可抗力违约，需及时通知并提供证明，否则不能全部免责。",
            "evidence_required": [
                EvidenceRequirement(
                    description="不可抗力发生证明",
                    importance="核心证据",
                    examples=["政府公告、自然灾害证明、疫情防控通知等"]
                ),
                EvidenceRequirement(
                    description="通知义务履行证明",
                    importance="重要证据",
                    examples=["邮件、函件、聊天记录等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="根据不可抗力的实际影响程度确定免责范围。",
                winning_strategy="证明已履行通知义务，或证明对方未及时通知导致损失扩大。",
                common_pitfalls=["未及时通知、未提供证明"],
                evidence_checklist=["不可抗力证明、通知记录、损失证据"]
            ),
            "damage_calculation": "根据不可抗力影响范围部分或全部免除"
        },
        {
            "code": "CC-003",
            "pattern": re.compile(r"违约金.*\d+%|违约金.*日.*千|违约金.*日.*万", re.IGNORECASE),
            "check": "违约金约定",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "存在违约金约定，需注意是否过高",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第585条",
                    article_title="违约金",
                    content="当事人可以约定一方违约时应当根据违约情况向对方支付一定数额的违约金，也可以约定因违约产生的损失赔偿额的计算方法。约定的违约金低于造成的损失的，人民法院或者仲裁机构可以根据当事人的请求予以增加；约定的违约金过分高于造成的损失的，人民法院或者仲裁机构可以根据当事人的请求予以适当减少。"
                )
            ],
            "legal_interpretation": "违约金并非约定多少就必须付多少，过分高于损失的（一般指超过损失30%），可以请求减少。",
            "suggestion": "违约金金额应与可能造成的损失相当。如违约金过高，可在诉讼中请求适当减少。",
            "response_strategy": "如违约金过分高于实际损失，可请求法院或仲裁机构适当减少。",
            "evidence_required": [
                EvidenceRequirement(
                    description="违约金条款",
                    importance="核心证据",
                    examples=["合同中的违约金条款"]
                ),
                EvidenceRequirement(
                    description="实际损失证明",
                    importance="对抗证据",
                    examples=["损失计算依据、相关凭证"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张违约金过高并请求减少。",
                winning_strategy="证明违约金超过损失的30%（一般标准）。",
                common_pitfalls=["未主动请求减少、无法证明实际损失"],
                evidence_checklist=["违约金条款、损失计算依据"]
            ),
            "damage_calculation": "违约金一般不超过损失的30%"
        },
        {
            "code": "CC-004",
            "pattern": re.compile(r"甲方所在地.*法院|甲方住所地.*管辖", re.IGNORECASE),
            "check": "管辖权约定",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.MEDIUM,
            "description": "约定在甲方所在地法院管辖，增加维权成本",
            "legal_basis": [
                LegalBasis(
                    law_name="《民事诉讼法》",
                    article_number="第35条",
                    article_title="协议管辖",
                    content="合同或者其他财产权益纠纷的当事人可以书面协议选择被告住所地、合同履行地、合同签订地、原告住所地、标的物所在地等与争议有实际联系的地点的人民法院管辖，但不得违反本法对级别管辖和专属管辖的规定。"
                )
            ],
            "legal_interpretation": "约定甲方所在地法院管辖本身是合法的，但对乙方来说会增加维权的时间和经济成本。",
            "suggestion": "考虑约定对自己更有利的管辖地，如合同履行地、原告住所地，或仲裁条款。",
            "response_strategy": "如已签订，可在诉讼中尝试提出管辖权异议（但协议管辖一般有效）。",
            "evidence_required": [
                EvidenceRequirement(
                    description="管辖协议",
                    importance="核心证据",
                    examples=["合同中的管辖条款"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="按约定法院起诉。如约定不明，可按法定管辖。",
                winning_strategy="如管辖条款无效（如约定了两个以上法院且无法确定），可主张按法定管辖。",
                common_pitfalls=["约定与争议无实际联系的地点"],
                evidence_checklist=["合同（管辖条款）"]
            ),
            "damage_calculation": "增加维权成本（差旅费、时间成本等）"
        },
        {
            "code": "CC-005",
            "pattern": re.compile(r"发生争议.*协商.*不成.*起诉", re.IGNORECASE),
            "check": "协商前置无效",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "约定\"协商不成再起诉\"可能无法阻止直接起诉",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第233条",
                    article_title="物权保护争议解决",
                    content="物权受到侵害的，权利人可以通过和解、调解、仲裁、诉讼等途径解决。"
                )
            ],
            "legal_interpretation": "\"协商不成再起诉\"的约定一般不能阻止当事人直接向法院起诉，法院通常会受理。",
            "suggestion": "该条款实际意义有限，如想真正设置前置程序，可约定明确的仲裁条款。",
            "response_strategy": "对方可能直接起诉，建议提前准备诉讼材料。",
            "evidence_required": [],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="可直接向有管辖权的法院起诉。",
                winning_strategy="法院一般会受理，协商前置不是强制性的。",
                common_pitfalls=["误认为必须先协商才能起诉"],
                evidence_checklist=["合同、争议证明材料"]
            ),
            "damage_calculation": "无直接赔偿，可能延长争议解决时间"
        },
        {
            "code": "CC-006",
            "pattern": re.compile(r"本合同.*签订地.*[^\s]+|签订地.*[^\s]+", re.IGNORECASE),
            "check": "签订地",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "合同约定了签订地，注意与实际签订地是否一致",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第493条",
                    article_title="合同书订立时间地点",
                    content="当事人采用合同书形式订立合同的，最后签名、盖章或者按指印的地点为合同成立的地点，但是当事人另有约定的除外。"
                )
            ],
            "legal_interpretation": "合同约定的签订地与实际签名盖章地点不一致的，以约定的签订地为准。签订地可能影响法院管辖。",
            "suggestion": "如约定的签订地对己方不利，可尝试协商修改。",
            "response_strategy": "如发生争议，注意管辖法院可能是约定的签订地法院。",
            "evidence_required": [
                EvidenceRequirement(
                    description="实际签订地证明",
                    importance="辅助证据",
                    examples=["交通记录、住宿记录、聊天记录等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="一般以约定的签订地为准。",
                winning_strategy="如约定的签订地与争议无实际联系，可尝试主张管辖约定无效。",
                common_pitfalls=["忽略签订地的管辖意义"],
                evidence_checklist=["合同、实际签订地证明"]
            ),
            "damage_calculation": "可能影响管辖法院选择"
        },
        {
            "code": "CC-007",
            "pattern": re.compile(r"一方.*不履行.*不承担.*责任|不履行.*免责", re.IGNORECASE),
            "check": "免除违约责任",
            "issue_type": IssueType.UNREASONABLE_CLAUSE,
            "severity": Severity.HIGH,
            "description": "格式条款不合理地免除一方违约责任",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第497条",
                    article_title="格式条款无效情形",
                    content="有下列情形之一的，该格式条款无效：（一）具有本法第一编第六章第三节和本法第五百零六条规定的无效情形；（二）提供格式条款一方不合理地免除或者减轻其责任、加重对方责任、限制对方主要权利；（三）提供格式条款一方排除对方主要权利。"
                )
            ],
            "legal_interpretation": "格式条款如不合理免除提供方责任、加重对方责任或限制对方主要权利，该条款无效。",
            "suggestion": "如为格式条款，该约定可能无效。建议公平分配违约责任。",
            "response_strategy": "可主张该格式条款无效。",
            "evidence_required": [
                EvidenceRequirement(
                    description="格式条款证明",
                    importance="核心证据",
                    examples=["证明是一方预先拟定并重复使用的合同文本"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张该格式条款无效。",
                winning_strategy="证明这是格式条款且不合理免除责任。",
                common_pitfalls=["无法证明是格式条款"],
                evidence_checklist=["合同、格式文本证明"]
            ),
            "damage_calculation": "条款无效，按法定承担责任"
        },
        {
            "code": "CC-008",
            "pattern": re.compile(r"不得.*解除.*合同|无权.*解除", re.IGNORECASE),
            "check": "限制解除权",
            "issue_type": IssueType.UNREASONABLE_CLAUSE,
            "severity": Severity.MEDIUM,
            "description": "排除或不合理限制一方解除合同的权利",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第562条",
                    article_title="协议解除",
                    content="当事人协商一致，可以解除合同。当事人可以约定一方解除合同的事由。解除合同的事由发生时，解除权人可以解除合同。"
                ),
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第563条",
                    article_title="法定解除",
                    content="有下列情形之一的，当事人可以解除合同：（一）因不可抗力致使不能实现合同目的；（二）在履行期限届满前，当事人一方明确表示或者以自己的行为表明不履行主要债务；（三）当事人一方迟延履行主要债务，经催告后在合理期限内仍未履行；（四）当事人一方迟延履行债务或者有其他违约行为致使不能实现合同目的；（五）法律规定的其他情形。"
                )
            ],
            "legal_interpretation": "法定解除权不得通过约定排除。对方根本违约时，另一方仍可依法解除合同。",
            "suggestion": "不得约定排除法定解除权。建议合理约定解除条件。",
            "response_strategy": "如对方根本违约，可依法解除合同并主张违约责任。",
            "evidence_required": [
                EvidenceRequirement(
                    description="违约证明",
                    importance="核心证据",
                    examples=["对方违约的事实证据、催告记录等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="法定解除权不受约定限制。",
                winning_strategy="证明对方构成根本违约（《民法典》第563条情形）。",
                common_pitfalls=["未进行催告、过早解除"],
                evidence_checklist=["违约证明、催告记录、合同目的无法实现证明"]
            ),
            "damage_calculation": "可解除合同并主张违约责任（如违约金、损失赔偿等）"
        },
        {
            "code": "CC-009",
            "pattern": re.compile(r"合同签订.*起.*日内.*可撤销|签订.*起.*日内.*可解除", re.IGNORECASE),
            "check": "撤销/解除期限",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "注意撤销权和解除权的行使期限",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第152条",
                    article_title="撤销权消灭",
                    content="有下列情形之一的，撤销权消灭：（一）当事人自知道或者应当知道撤销事由之日起一年内、重大误解的当事人自知道或者应当知道撤销事由之日起九十日内没有行使撤销权；（二）当事人受胁迫，自胁迫行为终止之日起一年内没有行使撤销权；（三）当事人知道撤销事由后明确表示或者以自己的行为表明放弃撤销权。当事人自民事法律行为发生之日起五年内没有行使撤销权的，撤销权消灭。"
                )
            ],
            "legal_interpretation": "撤销权有除斥期间，经过期间权利消灭。注意区别于诉讼时效。",
            "suggestion": "如存在可撤销事由（欺诈、胁迫、重大误解、显失公平），应及时行使撤销权。",
            "response_strategy": "注意除斥期间，超过期间撤销权消灭。",
            "evidence_required": [
                EvidenceRequirement(
                    description="撤销事由证明",
                    importance="核心证据",
                    examples=["欺诈、胁迫、重大误解、显失公平的证据"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="在除斥期间内行使撤销权。",
                winning_strategy="证明存在撤销事由且在期限内行使。",
                common_pitfalls=["超过除斥期间、混淆除斥期间与诉讼时效"],
                evidence_checklist=["撤销事由证据、期限内行使证明"]
            ),
            "damage_calculation": "撤销后双方返还，有过错方赔偿损失"
        },
        {
            "code": "CC-010",
            "pattern": re.compile(r"争议.*提交.*仲裁|仲裁.*解决.*争议", re.IGNORECASE),
            "check": "仲裁条款",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "存在仲裁条款，注意仲裁机构约定是否明确",
            "legal_basis": [
                LegalBasis(
                    law_name="《仲裁法》",
                    article_number="第18条",
                    article_title="仲裁协议无效",
                    content="仲裁协议对仲裁事项或者仲裁委员会没有约定或者约定不明确的，当事人可以补充协议；达不成补充协议的，仲裁协议无效。"
                )
            ],
            "legal_interpretation": "仲裁协议必须明确约定具体的仲裁机构，否则可能无效。",
            "suggestion": "仲裁协议应明确：1) 请求仲裁的意思表示；2) 仲裁事项；3) 选定的仲裁委员会。",
            "response_strategy": "如仲裁协议无效，可向法院起诉。",
            "evidence_required": [
                EvidenceRequirement(
                    description="仲裁条款",
                    importance="核心证据",
                    examples=["合同中的仲裁条款"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="如仲裁协议有效，应向约定的仲裁机构申请仲裁。",
                winning_strategy="仲裁协议有效的，法院不予受理；无效的，法院可以受理。",
                common_pitfalls=["约定了两个仲裁机构、仲裁机构名称不准确"],
                evidence_checklist=["仲裁条款（检查是否明确约定仲裁机构）"]
            ),
            "damage_calculation": "按仲裁裁决执行"
        },
    ]

    for para_idx, para in enumerate(paragraphs):
        for rule in rules:
            match = rule["pattern"].search(para)
            if match:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    issue_type=rule["issue_type"],
                    severity=rule["severity"],
                    paragraph_index=para_idx + 1,
                    text_snippet=para[:200],
                    description=f"{rule['description']}（检测到: {match.group(0)}）",
                    suggestion=rule["suggestion"],
                    code=rule["code"],
                    matched_text=match.group(0),
                    confidence_score=0.95,
                    legal_interpretation=rule["legal_interpretation"],
                    legal_basis=rule["legal_basis"],
                    damage_calculation=rule.get("damage_calculation"),
                    evidence_required=rule.get("evidence_required"),
                    arbitration_guidance=rule.get("arbitration_guidance"),
                    response_strategy=rule.get("response_strategy"),
                ))

    return issues
