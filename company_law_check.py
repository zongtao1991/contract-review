"""公司法审查模块 - 增强版 v2.2

检测范围：
1. 公司担保问题（对外担保、关联担保）
2. 股东会/董事会决议
3. 股权转让问题
4. 股东权益问题
5. 公司解散清算问题
"""

import re
from typing import List
from models import (
    Issue, IssueCategory, IssueType, Severity,
    LegalBasis, EvidenceRequirement, ArbitrationGuidance
)


def detect_company_law_issues(paragraphs: List[str]) -> List[Issue]:
    """
    检测公司法相关问题

    Args:
        paragraphs: 合同段落列表

    Returns:
        Issue列表，包含详细的法律分析
    """
    issues = []

    rules = [
        {
            "code": "CL-001",
            "pattern": re.compile(r"对外.*担保|公司.*提供.*担保|连带责任.*保证", re.IGNORECASE),
            "check": "对外担保",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.MEDIUM,
            "description": "存在对外担保约定，需确认是否有股东会/董事会决议",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第16条",
                    article_title="公司担保",
                    content="公司向其他企业投资或者为他人提供担保，依照公司章程的规定，由董事会或者股东会、股东大会决议；公司章程对投资或者担保的总额及单项投资或者担保的数额有限额规定的，不得超过规定的限额。公司为公司股东或者实际控制人提供担保的，必须经股东会或者股东大会决议。"
                )
            ],
            "legal_interpretation": "公司对外担保必须依照公司章程规定，由董事会或股东会决议。为股东或实际控制人担保的，必须经股东会决议，且关联股东需回避。",
            "suggestion": "要求对方提供股东会或董事会决议，确认担保已履行法定程序。",
            "response_strategy": "如无决议，担保合同可能无效或被撤销。",
            "evidence_required": [
                EvidenceRequirement(
                    description="公司章程",
                    importance="核心证据",
                    examples=["公司章程关于担保权限的规定"]
                ),
                EvidenceRequirement(
                    description="股东会/董事会决议",
                    importance="核心证据",
                    examples=["决议文件、会议记录、表决票等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="如无决议，可主张担保合同无效或撤销。",
                winning_strategy="证明担保未履行法定程序（无股东会/董事会决议）。",
                common_pitfalls=["未审查章程和决议就接受担保"],
                evidence_checklist=["公司章程、股东会/董事会决议、担保合同"]
            ),
            "damage_calculation": "担保无效的，根据过错承担相应赔偿责任"
        },
        {
            "code": "CL-002",
            "pattern": re.compile(r"股权.*转让|转让.*股权", re.IGNORECASE),
            "check": "股权转让",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.MEDIUM,
            "description": "涉及股权转让，需注意优先购买权和其他程序要求",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第71条",
                    article_title="股权转让",
                    content="有限责任公司的股东之间可以相互转让其全部或者部分股权。股东向股东以外的人转让股权，应当经其他股东过半数同意。股东应就其股权转让事项书面通知其他股东征求同意，其他股东自接到书面通知之日起满三十日未答复的，视为同意转让。其他股东半数以上不同意转让的，不同意的股东应当购买该转让的股权；不购买的，视为同意转让。经股东同意转让的股权，在同等条件下，其他股东有优先购买权。"
                )
            ],
            "legal_interpretation": "有限责任公司股权对外转让需经其他股东过半数同意，且其他股东享有同等条件下的优先购买权。",
            "suggestion": "1) 确认已履行通知程序；2) 确认其他股东已放弃优先购买权；3) 查看公司章程是否有特别规定。",
            "response_strategy": "如侵犯其他股东优先购买权，股权转让可能被撤销。",
            "evidence_required": [
                EvidenceRequirement(
                    description="股权转让协议",
                    importance="核心证据",
                    examples=["股权转让合同"]
                ),
                EvidenceRequirement(
                    description="其他股东同意证明",
                    importance="重要证据",
                    examples=["股东会决议、放弃优先购买权声明、通知函等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="如侵犯优先购买权，股东可起诉撤销股权转让。",
                winning_strategy="证明未履行通知程序或剥夺了优先购买权。",
                common_pitfalls=["未审查其他股东意见就签订转让协议"],
                evidence_checklist=["股权转让协议、通知记录、其他股东意见"]
            ),
            "damage_calculation": "合同撤销后双方返还，过错方赔偿损失"
        },
        {
            "code": "CL-003",
            "pattern": re.compile(r"表决权.*委托|委托.*投票|代持.*股权|股权.*代持", re.IGNORECASE),
            "check": "表决权委托/股权代持",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.MEDIUM,
            "description": "涉及表决权委托或股权代持，注意权利边界和法律风险",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第106条",
                    article_title="表决权代理",
                    content="股东可以委托代理人出席股东大会会议，代理人应当向公司提交股东授权委托书，并在授权范围内行使表决权。"
                ),
                LegalBasis(
                    law_name="《最高人民法院关于适用<公司法>若干问题的规定（三）》",
                    article_number="第24条",
                    article_title="股权代持",
                    content="有限责任公司的实际出资人与名义出资人订立合同，约定由实际出资人出资并享有投资权益，以名义出资人为名义股东，实际出资人与名义股东对该合同效力发生争议的，如无法律规定的无效情形，人民法院应当认定该合同有效。"
                )
            ],
            "legal_interpretation": "表决权委托需明确授权范围和期限。股权代持协议在内部有效，但对外不得对抗善意第三人。",
            "suggestion": "1) 表决权委托应明确授权范围和期限；2) 股权代持应签订书面协议并保留出资证据；3) 注意隐名股东身份确认的条件。",
            "response_strategy": "隐名股东如需显名，需经公司其他股东半数以上同意。",
            "evidence_required": [
                EvidenceRequirement(
                    description="代持/委托协议",
                    importance="核心证据",
                    examples=["表决权委托书、股权代持协议"]
                ),
                EvidenceRequirement(
                    description="出资证明",
                    importance="重要证据",
                    examples=["出资凭证、转账记录、分红记录等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="隐名股东可主张投资权益，但显名需其他股东同意。",
                winning_strategy="证明存在代持合意且已实际出资。",
                common_pitfalls=["代持协议不完善、出资证据不足"],
                evidence_checklist=["代持协议、出资凭证、分红记录"]
            ),
            "damage_calculation": "按代持协议约定或实际出资情况主张权益"
        },
        {
            "code": "CL-004",
            "pattern": re.compile(r"分红.*不按.*出资|利润.*分配.*不按|约定.*不分红", re.IGNORECASE),
            "check": "利润分配",
            "issue_type": IssueType.UNREASONABLE_CLAUSE,
            "severity": Severity.MEDIUM,
            "description": "利润分配方式可能不合理",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第34条",
                    article_title="分红权",
                    content="股东按照实缴的出资比例分取红利；公司新增资本时，股东有权优先按照实缴的出资比例认缴出资。但是，全体股东约定不按照出资比例分取红利或者不按照出资比例优先认缴出资的除外。"
                )
            ],
            "legal_interpretation": "一般按实缴出资比例分红，但全体股东可以约定不按出资比例分红。注意是\"全体股东\"同意。",
            "suggestion": "如约定不按出资比例分红，需确保全体股东一致同意。",
            "response_strategy": "如未经全体股东同意，可主张按实缴出资比例分红。",
            "evidence_required": [
                EvidenceRequirement(
                    description="公司章程",
                    importance="核心证据",
                    examples=["公司章程关于利润分配的规定"]
                ),
                EvidenceRequirement(
                    description="股东会决议",
                    importance="核心证据",
                    examples=["利润分配方案的股东会决议"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="如未经全体股东同意，可主张按法定比例分红。",
                winning_strategy="证明利润分配决议违反法律或章程。",
                common_pitfalls=["未关注实缴出资比例"],
                evidence_checklist=["公司章程、股东会决议、出资证明"]
            ),
            "damage_calculation": "按实缴出资比例或约定比例分配"
        },
        {
            "code": "CL-005",
            "pattern": re.compile(r"股东会.*决议|董事会.*决议|股东大会.*决议", re.IGNORECASE),
            "check": "公司决议",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "涉及公司决议，注意召集程序、表决方式和内容合法性",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第22条",
                    article_title="决议无效或撤销",
                    content="公司股东会或者股东大会、董事会的决议内容违反法律、行政法规的无效。股东会或者股东大会、董事会的会议召集程序、表决方式违反法律、行政法规或者公司章程，或者决议内容违反公司章程的，股东可以自决议作出之日起六十日内，请求人民法院撤销。"
                )
            ],
            "legal_interpretation": "决议内容违法则无效；程序违法或内容违反章程则可撤销（60日内）。",
            "suggestion": "审查决议时注意：1) 召集程序是否合法；2) 表决方式是否符合法律和章程；3) 内容是否合法且不违反章程。",
            "response_strategy": "如决议有瑕疵，可在60日内起诉撤销。",
            "evidence_required": [
                EvidenceRequirement(
                    description="会议召集通知",
                    importance="重要证据",
                    examples=["通知函、邮件、短信等"]
                ),
                EvidenceRequirement(
                    description="会议记录",
                    importance="核心证据",
                    examples=["会议纪要、签到表、表决票等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="注意60日除斥期间，及时行使撤销权。",
                winning_strategy="证明召集程序或表决方式违法，或内容违反章程。",
                common_pitfalls=["超过60日期限、无法证明程序违法"],
                evidence_checklist=["会议通知、会议记录、决议文本"]
            ),
            "damage_calculation": "撤销后决议自始无效，恢复原状"
        },
        {
            "code": "CL-006",
            "pattern": re.compile(r"董事.*竞业禁止|高管.*竞业|竞业.*义务", re.IGNORECASE),
            "check": "董监高忠实义务",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "涉及董事、监事、高管的忠实义务",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第148条",
                    article_title="忠实义务",
                    content="董事、高级管理人员不得有下列行为：（一）挪用公司资金；（二）将公司资金以其个人名义或者以其他个人名义开立账户存储；（三）违反公司章程的规定，未经股东会、股东大会或者董事会同意，将公司资金借贷给他人或者以公司财产为他人提供担保；（四）违反公司章程的规定或者未经股东会、股东大会同意，与本公司订立合同或者进行交易；（五）未经股东会或者股东大会同意，利用职务便利为自己或者他人谋取属于公司的商业机会，自营或者为他人经营与所任职公司同类的业务；（六）接受他人与公司交易的佣金归为己有；（七）擅自披露公司秘密；（八）违反对公司忠实义务的其他行为。"
                )
            ],
            "legal_interpretation": "董事和高管的竞业禁止是法定义务，违反的收入归公司所有。监事不适用竞业禁止，但对公司也负有忠实和勤勉义务。",
            "suggestion": "如为董事或高管，注意不得：1) 自我交易（除非股东会同意）；2) 篡夺公司商业机会；3) 经营同类业务（除非股东会同意）。",
            "response_strategy": "如违反忠实义务，公司可主张归入权（收入归公司）。",
            "evidence_required": [
                EvidenceRequirement(
                    description="身份证明",
                    importance="核心证据",
                    examples=["董事/高管任命文件、工商登记等"]
                ),
                EvidenceRequirement(
                    description="违反义务证明",
                    importance="核心证据",
                    examples=["交易合同、经营同类业务证明、收入证明等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="公司可起诉主张归入权。",
                winning_strategy="证明行为人是董事/高管且违反了忠实义务。",
                common_pitfalls=["无法证明收入金额"],
                evidence_checklist=["身份证明、违反义务证据、收入证明"]
            ),
            "damage_calculation": "违反忠实义务所得收入归公司所有"
        },
        {
            "code": "CL-007",
            "pattern": re.compile(r"公司.*解散|清算.*组|强制.*清算", re.IGNORECASE),
            "check": "公司解散清算",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.MEDIUM,
            "description": "涉及公司解散或清算，注意法定程序",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第180条",
                    article_title="公司解散",
                    content="公司因下列原因解散：（一）公司章程规定的营业期限届满或者公司章程规定的其他解散事由出现；（二）股东会或者股东大会决议解散；（三）因公司合并或者分立需要解散；（四）依法被吊销营业执照、责令关闭或者被撤销；（五）人民法院依照本法第一百八十二条的规定予以解散。"
                ),
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第183条",
                    article_title="清算组",
                    content="公司因本法第一百八十条第（一）项、第（二）项、第（四）项、第（五）项规定而解散的，应当在解散事由出现之日起十五日内成立清算组，开始清算。"
                )
            ],
            "legal_interpretation": "公司解散事由出现后15日内应成立清算组。清算期间，公司存续但不得开展与清算无关的经营活动。",
            "suggestion": "1) 注意解散事由和程序；2) 及时成立清算组；3) 清算期间不得开展与清算无关的经营活动。",
            "response_strategy": "如公司逾期不成立清算组，债权人可申请法院指定清算组。",
            "evidence_required": [
                EvidenceRequirement(
                    description="解散证明",
                    importance="核心证据",
                    examples=["股东会决议、吊销通知、法院判决等"]
                ),
                EvidenceRequirement(
                    description="清算程序证明",
                    importance="重要证据",
                    examples=["清算组成立文件、清算报告、公告等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="股东可起诉请求解散公司（僵局情况下）。",
                winning_strategy="证明公司经营管理发生严重困难且无法通过其他途径解决。",
                common_pitfalls=["股东之间有矛盾不等同于公司僵局"],
                evidence_checklist=["解散证明、公司僵局证据"]
            ),
            "damage_calculation": "按清算程序分配剩余财产"
        },
        {
            "code": "CL-008",
            "pattern": re.compile(r"股东.*知情权|查阅.*账簿|查阅.*财务", re.IGNORECASE),
            "check": "股东知情权",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.LOW,
            "description": "涉及股东知情权，注意权利范围和行使方式",
            "legal_basis": [
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第33条",
                    article_title="股东知情权",
                    content="股东有权查阅、复制公司章程、股东会会议记录、董事会会议决议、监事会会议决议和财务会计报告。股东可以要求查阅公司会计账簿。股东要求查阅公司会计账簿的，应当向公司提出书面请求，说明目的。公司有合理根据认为股东查阅会计账簿有不正当目的，可能损害公司合法利益的，可以拒绝提供查阅，并应当自股东提出书面请求之日起十五日内书面答复股东并说明理由。"
                ),
                LegalBasis(
                    law_name="《公司法》",
                    article_number="第97条",
                    article_title="股份公司股东知情权",
                    content="股东有权查阅公司章程、股东名册、公司债券存根、股东大会会议记录、董事会会议决议、监事会会议决议、财务会计报告，对公司的经营提出建议或者质询。"
                )
            ],
            "legal_interpretation": "股东知情权是法定权利：1) 章程、三会决议、财务会计报告可查阅复制；2) 会计账簿需书面请求且说明正当目的。",
            "suggestion": "行使知情权时：1) 查阅会计账簿需书面请求；2) 说明查阅目的；3) 如遭拒绝可起诉。",
            "response_strategy": "如公司无正当理由拒绝，可向法院起诉。",
            "evidence_required": [
                EvidenceRequirement(
                    description="股东资格证明",
                    importance="核心证据",
                    examples=["股东名册、工商登记、出资证明等"]
                ),
                EvidenceRequirement(
                    description="请求被拒绝证明",
                    importance="辅助证据",
                    examples=["书面请求、公司拒绝函件等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="股东可起诉要求行使知情权。",
                winning_strategy="证明具有股东资格且已履行书面请求程序。",
                common_pitfalls=["未书面请求查阅会计账簿"],
                evidence_checklist=["股东资格证明、书面请求、拒绝证明"]
            ),
            "damage_calculation": "判决公司提供查阅（无直接赔偿，除非有损失）"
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
