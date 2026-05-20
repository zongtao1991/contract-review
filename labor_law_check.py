"""劳动合同法律审查模块 - 增强版 v2.2

核心功能：
1. 试用期规则检测（违法/过长试用期）
2. 竞业限制规则检测
3. 违约金规则检测（专项培训、竞业限制）
4. 服务期规则检测
5. 三期女职工保护（孕期、产期、哺乳期）
6. 加班规则检测
7. 工资支付规则检测
8. 劳动合同解除规则检测

每个检测都包含：
- 法律依据（民法典、劳动合同法等）
- 法律解读
- 证据要求
- 应对建议
- 仲裁/诉讼指南
"""

import re
from typing import List, Optional, Pattern
from models import (
    Issue, IssueCategory, IssueType, Severity,
    LegalBasis, EvidenceRequirement, ArbitrationGuidance
)


class LaborLawDetector:
    """劳动法规则检测器"""

    PROBATION_RULES = [
        {
            "pattern": re.compile(r"试用期\s*(?:为|是)?\s*(\d+)\s*年", re.IGNORECASE),
            "check": "超过2年试用期",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-001",
            "description": "试用期约定过长",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第19条",
                    article_title="试用期",
                    content="劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。"
                )
            ],
            "legal_interpretation": "试用期最长不得超过6个月，且同一用人单位与同一劳动者只能约定一次试用期。",
            "suggestion": "修改试用期约定，根据劳动合同期限确定合法试用期。",
            "response_strategy": "如已履行违法试用期，可主张赔偿金（已履行的超过法定试用期期间，按试用期满月工资标准支付赔偿金）。",
            "evidence_required": [
                EvidenceRequirement(
                    description="劳动合同原件",
                    importance="核心证据",
                    examples=["劳动合同、聘用协议等书面协议"]
                ),
                EvidenceRequirement(
                    description="试用期履行证明",
                    importance="重要证据",
                    examples=["工资发放记录、考勤记录、试用期考核记录"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="向用人单位所在地或劳动合同履行地劳动人事争议仲裁委员会申请仲裁。",
                winning_strategy="重点证明：1) 试用期超过法定标准；2) 已实际履行违法试用期；3) 试用期满后的工资标准。",
                common_pitfalls=[
                    "只主张差额工资，忘记主张赔偿金",
                    "未注意仲裁时效（从知道或应当知道权利被侵害之日起1年）"
                ],
                evidence_checklist=[
                    "劳动合同（证明试用期约定）",
                    "工资条/银行流水（证明试用期工资）",
                    "考勤记录（证明实际工作时间）"
                ]
            ),
            "damage_calculation": "赔偿金 = 试用期满月工资 × 已履行的超过法定试用期的期间"
        },
        {
            "pattern": re.compile(r"多次\s*约定\s*试用期", re.IGNORECASE),
            "check": "多次约定试用期",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-002",
            "description": "同一用人单位与同一劳动者约定多次试用期",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第19条第2款",
                    article_title="试用期次数限制",
                    content="同一用人单位与同一劳动者只能约定一次试用期。"
                )
            ],
            "legal_interpretation": "无论岗位是否调整，同一用人单位与同一劳动者只能约定一次试用期。",
            "suggestion": "删除多次约定试用期的条款。",
            "response_strategy": "已履行的违法试用期可主张赔偿金。",
            "evidence_required": [
                EvidenceRequirement(
                    description="多次约定试用期的证明",
                    importance="核心证据",
                    examples=["多份劳动合同、岗位调整通知、试用期考核记录"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="申请仲裁主张第二次及以后的试用期违法。",
                winning_strategy="证明是同一用人单位、同一劳动者，且约定了多次试用期。",
                common_pitfalls=["误认为岗位调整可以重新约定试用期"],
                evidence_checklist=["历次劳动合同、岗位调整文件、工资发放记录"]
            ),
            "damage_calculation": "赔偿金 = 试用期满月工资 × 已履行的第二次及以后的试用期期间"
        }
    ]

    NON_COMPETE_RULES = [
        {
            "pattern": re.compile(r"竞业限制\s*期限\s*(?:为|是)?\s*(\d+)\s*年", re.IGNORECASE),
            "check": "超过2年竞业限制",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-010",
            "description": "竞业限制期限超过2年",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第24条",
                    article_title="竞业限制",
                    content="竞业限制的人员限于用人单位的高级管理人员、高级技术人员和其他负有保密义务的人员。在解除或者终止劳动合同后，竞业限制期限不得超过二年。"
                )
            ],
            "legal_interpretation": "竞业限制期限不得超过2年，且仅适用于高级管理人员、高级技术人员和其他负有保密义务的人员。",
            "suggestion": "竞业限制期限不得超过2年，并按月支付经济补偿。",
            "response_strategy": "超过2年的部分无效；如用人单位连续3个月不支付经济补偿，劳动者可解除竞业限制协议。",
            "evidence_required": [
                EvidenceRequirement(
                    description="竞业限制协议",
                    importance="核心证据",
                    examples=["劳动合同中的竞业限制条款、单独的竞业限制协议"]
                ),
                EvidenceRequirement(
                    description="经济补偿支付情况",
                    importance="重要证据",
                    examples=["银行流水、工资条、支付凭证"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张超过2年的竞业限制期限无效。",
                winning_strategy="证明竞业限制期限超过2年或用人单位未按约定支付经济补偿。",
                common_pitfalls=["自己违反竞业限制被反诉、未保留用人单位不支付补偿的证据"],
                evidence_checklist=["竞业限制协议、离职证明、工资流水、新单位入职证明"]
            ),
            "damage_calculation": "如劳动者违约，违约金需合理，过高可请求减少"
        },
        {
            "pattern": re.compile(r"竞业限制.*无.*补偿|竞业限制.*不.*支付.*补偿", re.IGNORECASE),
            "check": "无补偿竞业限制",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-011",
            "description": "约定竞业限制但不支付经济补偿",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第23条",
                    article_title="保密义务和竞业限制",
                    content="对负有保密义务的劳动者，用人单位可以在劳动合同或者保密协议中与劳动者约定竞业限制条款，并约定在解除或者终止劳动合同后，在竞业限制期限内按月给予劳动者经济补偿。"
                )
            ],
            "legal_interpretation": "竞业限制必须按月支付经济补偿，否则劳动者可以不履行竞业限制义务或请求解除。",
            "suggestion": "补充竞业限制经济补偿条款，标准一般不低于劳动合同履行地最低工资标准或劳动者离职前12个月平均工资的30%。",
            "response_strategy": "如用人单位连续3个月不支付经济补偿，可请求法院解除竞业限制协议。",
            "evidence_required": [
                EvidenceRequirement(
                    description="竞业限制协议",
                    importance="核心证据",
                    examples=["协议条款"]
                ),
                EvidenceRequirement(
                    description="未支付补偿证明",
                    importance="重要证据",
                    examples=["银行流水、工资记录"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="连续3个月不支付经济补偿后，可请求解除竞业限制协议并要求支付已履行期间的补偿。",
                winning_strategy="证明用人单位连续3个月未支付经济补偿。",
                common_pitfalls=["在未通知解除的情况下直接入职竞争单位"],
                evidence_checklist=["竞业限制协议、银行流水（证明未支付补偿）、离职证明"]
            ),
            "damage_calculation": "已履行竞业限制期间的经济补偿 + 额外3个月补偿（解除时）"
        }
    ]

    PENALTY_RULES = [
        {
            "pattern": re.compile(r"提前\s*解除\s*合同.*违约金|违约\s*金.*提前\s*离职", re.IGNORECASE),
            "check": "违法违约金",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-020",
            "description": "约定劳动者提前解除合同需支付违约金（非专项培训或竞业限制）",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第25条",
                    article_title="违约金限制",
                    content="除本法第二十二条（专项培训服务期）和第二十三条（竞业限制）规定的情形外，用人单位不得与劳动者约定由劳动者承担违约金。"
                )
            ],
            "legal_interpretation": "只有两种情况可以约定劳动者承担违约金：1) 专项培训服务期；2) 竞业限制。其他违约金约定无效。",
            "suggestion": "删除违法的违约金条款。如确需约束，考虑使用其他合法方式。",
            "response_strategy": "该条款无效，劳动者无需支付违约金。如已支付，可要求返还。",
            "evidence_required": [
                EvidenceRequirement(
                    description="违约金条款",
                    importance="核心证据",
                    examples=["劳动合同中的违约金条款"]
                ),
                EvidenceRequirement(
                    description="非专项培训证明",
                    importance="辅助证据",
                    examples=["证明该违约金不属于专项培训或竞业限制"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张违约金条款无效，已支付的可要求返还。",
                winning_strategy="证明该违约金不属于专项培训服务期或竞业限制违约金。",
                common_pitfalls=["误认为签字就必须遵守、未保留已支付违约金的证据"],
                evidence_checklist=["劳动合同（违约金条款）、支付凭证（如已支付）"]
            ),
            "damage_calculation": "已支付的违约金全额返还（如已支付）"
        },
        {
            "pattern": re.compile(r"违约金.*(\d+)\s*万", re.IGNORECASE),
            "check": "过高违约金",
            "issue_type": IssueType.UNREASONABLE_CLAUSE,
            "severity": Severity.MEDIUM,
            "code": "UNR-020",
            "description": "违约金金额可能过高",
            "legal_basis": [
                LegalBasis(
                    law_name="《民法典》",
                    article_number="第585条",
                    article_title="违约金",
                    content="约定的违约金过分高于造成的损失的，人民法院或者仲裁机构可以根据当事人的请求予以适当减少。"
                ),
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第22条",
                    article_title="服务期",
                    content="劳动者违反服务期约定的，应当按照约定向用人单位支付违约金。违约金的数额不得超过用人单位提供的培训费用。"
                )
            ],
            "legal_interpretation": "即使是合法的违约金（专项培训或竞业限制），金额也不得过高。专项培训违约金不得超过实际培训费用。",
            "suggestion": "违约金金额应与实际损失相当，专项培训违约金不得超过实际培训费用。",
            "response_strategy": "如违约金过高，可在仲裁/诉讼中请求减少。",
            "evidence_required": [
                EvidenceRequirement(
                    description="违约金条款",
                    importance="核心证据",
                    examples=["协议条款"]
                ),
                EvidenceRequirement(
                    description="实际损失证明",
                    importance="对抗证据",
                    examples=["用人单位实际支出的培训费用凭证等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张违约金过高，请求适当减少。",
                winning_strategy="证明违约金与实际损失相比过高，或专项培训违约金超过实际培训费用。",
                common_pitfalls=["未主动请求减少、法官可能只调整但不撤销"],
                evidence_checklist=["违约金条款、培训费用凭证（如有）、实际损失证据"]
            ),
            "damage_calculation": "违约金 = 实际培训费用（专项培训）或合理金额（竞业限制）"
        }
    ]

    SERVICE_PERIOD_RULES = [
        {
            "pattern": re.compile(r"服务期|服务\s*期限", re.IGNORECASE),
            "check": "服务期条款",
            "issue_type": IssueType.RISK_REMINDER,
            "severity": Severity.MEDIUM,
            "code": "RSK-030",
            "description": "存在服务期条款，需确认是否有专项培训",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第22条",
                    article_title="服务期",
                    content="用人单位为劳动者提供专项培训费用，对其进行专业技术培训的，可以与该劳动者订立协议，约定服务期。"
                )
            ],
            "legal_interpretation": "只有用人单位提供专项培训费用并进行专业技术培训时，才能约定服务期。岗前培训不算。",
            "suggestion": "要求提供培训费用的具体凭证，确认是否属于专项培训。",
            "response_strategy": "如无真实专项培训，服务期及违约金条款无效。",
            "evidence_required": [
                EvidenceRequirement(
                    description="服务期协议",
                    importance="核心证据",
                    examples=["服务期协议条款"]
                ),
                EvidenceRequirement(
                    description="培训费用凭证",
                    importance="关键证据",
                    examples=["发票、支付凭证、培训协议等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="如无专项培训费用凭证，可主张服务期条款无效。",
                winning_strategy="重点证明：1) 用人单位未实际支出专项培训费用；2) 培训属于普通入职/岗前培训。",
                common_pitfalls=[
                    "未要求用人单位提供培训费用凭证",
                    "误认为有培训协议就必须遵守"
                ],
                evidence_checklist=[
                    "服务期协议",
                    "培训内容证明（证明是普通培训还是专项培训）",
                    "用人单位支出培训费用的凭证（发票、银行流水等）"
                ]
            ),
            "damage_calculation": "如有违约金，违约金 = 实际培训费用 × 未履行服务期比例"
        }
    ]

    MATERNITY_RULES = [
        {
            "pattern": re.compile(r"孕期.*解除|怀孕.*辞退|哺乳.*解除|产期.*辞退", re.IGNORECASE),
            "check": "三期解除",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-040",
            "description": "约定孕期、产期、哺乳期可以解除劳动合同",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第42条",
                    article_title="用人单位不得解除劳动合同的情形",
                    content="女职工在孕期、产期、哺乳期的，用人单位不得依照本法第四十条、第四十一条的规定解除劳动合同。"
                ),
                LegalBasis(
                    law_name="《妇女权益保障法》",
                    article_number="第27条",
                    article_title="女职工权益保护",
                    content="任何单位不得因结婚、怀孕、产假、哺乳等情形，降低女职工的工资，辞退女职工，单方解除劳动（聘用）合同或者服务协议。"
                )
            ],
            "legal_interpretation": "女职工在孕期、产期、哺乳期（三期）内，用人单位不得单方解除劳动合同（除非劳动者有严重违纪等法定情形）。",
            "suggestion": "删除该条款。三期女职工的劳动合同应顺延至哺乳期满。",
            "response_strategy": "如被违法解除，可主张继续履行合同或要求双倍赔偿金。",
            "evidence_required": [
                EvidenceRequirement(
                    description="怀孕/产期/哺乳期证明",
                    importance="核心证据",
                    examples=["医院诊断证明、出生证明、产假证明等"]
                ),
                EvidenceRequirement(
                    description="解除劳动合同证明",
                    importance="核心证据",
                    examples=["辞退通知、解除劳动合同通知书等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张用人单位违法解除，要求继续履行或双倍赔偿金。",
                winning_strategy="证明：1) 处于三期内；2) 用人单位单方解除；3) 无《劳动合同法》第39条情形。",
                common_pitfalls=[
                    "未及时收集怀孕/产期/哺乳期证明",
                    "接受了不合理的补偿后签字放弃权利"
                ],
                evidence_checklist=[
                    "怀孕/产期/哺乳期医疗证明",
                    "解除劳动合同通知书",
                    "劳动合同",
                    "工资流水"
                ]
            ),
            "damage_calculation": "继续履行合同，或赔偿金 = 工作年限 × 月工资 × 2"
        }
    ]

    OVERTIME_RULES = [
        {
            "pattern": re.compile(r"加班.*无.*报酬|无偿.*加班|加班.*不计.*工资", re.IGNORECASE),
            "check": "无偿加班",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-050",
            "description": "约定加班不支付加班费",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动法》",
                    article_number="第44条",
                    article_title="延长工作时间的工资报酬",
                    content="有下列情形之一的，用人单位应当按照下列标准支付高于劳动者正常工作时间工资的工资报酬：（一）安排劳动者延长工作时间的，支付不低于工资的百分之一百五十的工资报酬；（二）休息日安排劳动者工作又不能安排补休的，支付不低于工资的百分之二百的工资报酬；（三）法定休假日安排劳动者工作的，支付不低于工资的百分之三百的工资报酬。"
                )
            ],
            "legal_interpretation": "加班必须支付加班费或安排补休（仅休息日可补休）。法定节假日加班必须支付3倍工资。",
            "suggestion": "删除该条款，按法律规定支付加班费。",
            "response_strategy": "可主张加班费差额，注意保留加班证据。",
            "evidence_required": [
                EvidenceRequirement(
                    description="加班记录",
                    importance="核心证据",
                    examples=["考勤记录、加班审批、工作记录、邮件往来等"]
                ),
                EvidenceRequirement(
                    description="工资记录",
                    importance="重要证据",
                    examples=["工资条、银行流水等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张加班费差额。注意仲裁时效1年。",
                winning_strategy="证明加班事实和加班时间。劳动者主张加班费的，应就加班事实的存在承担举证责任。",
                common_pitfalls=[
                    "未保留加班证据",
                    "误以为工资中已包含加班费",
                    "超过仲裁时效"
                ],
                evidence_checklist=[
                    "考勤记录",
                    "加班审批单",
                    "工作邮件/聊天记录",
                    "工资条/银行流水"
                ]
            ),
            "damage_calculation": "工作日加班费 = 时薪 × 1.5 × 加班小时数；休息日 = 2倍；法定节假日 = 3倍"
        }
    ]

    WAGE_RULES = [
        {
            "pattern": re.compile(r"工资.*年底.*发放|工资.*年终.*一并|扣押.*工资|工资.*暂扣", re.IGNORECASE),
            "check": "拖欠工资",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-060",
            "description": "约定工资延迟发放或克扣工资",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动法》",
                    article_number="第50条",
                    article_title="工资支付",
                    content="工资应当以货币形式按月支付给劳动者本人。不得克扣或者无故拖欠劳动者的工资。"
                ),
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第38条",
                    article_title="劳动者单方解除劳动合同",
                    content="用人单位有下列情形之一的，劳动者可以解除劳动合同：（二）未及时足额支付劳动报酬的；"
                )
            ],
            "legal_interpretation": "工资必须按月支付，不得克扣或无故拖欠。如拖欠，劳动者可解除合同并要求经济补偿。",
            "suggestion": "删除该条款，工资应按月足额支付。",
            "response_strategy": "如拖欠工资，可被迫解除劳动合同并主张经济补偿。",
            "evidence_required": [
                EvidenceRequirement(
                    description="工资支付约定",
                    importance="核心证据",
                    examples=["劳动合同中的工资条款"]
                ),
                EvidenceRequirement(
                    description="拖欠证明",
                    importance="核心证据",
                    examples=["工资流水、银行记录等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="可申请支付令或仲裁，主张拖欠工资+经济补偿。",
                winning_strategy="证明用人单位未按时足额支付工资。",
                common_pitfalls=[
                    "被迫解除时未书面通知并说明理由",
                    "未保留拖欠工资的证据"
                ],
                evidence_checklist=[
                    "劳动合同",
                    "工资条/银行流水",
                    "被迫解除通知书（如有）"
                ]
            ),
            "damage_calculation": "拖欠工资金额 + 经济补偿（工作年限 × 月工资）"
        }
    ]

    TERMINATION_RULES = [
        {
            "pattern": re.compile(r"随时.*解除|无条件.*解除|随时.*辞退", re.IGNORECASE),
            "check": "随意解除",
            "issue_type": IssueType.ILLEGAL_CLAUSE,
            "severity": Severity.HIGH,
            "code": "ILL-070",
            "description": "约定用人单位可随时无条件解除劳动合同",
            "legal_basis": [
                LegalBasis(
                    law_name="《劳动合同法》",
                    article_number="第36-42条",
                    article_title="劳动合同解除",
                    content="用人单位解除劳动合同必须符合法定条件和程序，不得随意解除。违法解除需支付双倍赔偿金。"
                )
            ],
            "legal_interpretation": "用人单位解除劳动合同必须有法定理由，违法解除需支付双倍赔偿金（2N）。",
            "suggestion": "删除该条款。用人单位解除劳动合同必须符合法定条件。",
            "response_strategy": "如被违法解除，可主张继续履行合同或双倍赔偿金。",
            "evidence_required": [
                EvidenceRequirement(
                    description="解除证明",
                    importance="核心证据",
                    examples=["辞退通知、解除劳动合同书等"]
                )
            ],
            "arbitration_guidance": ArbitrationGuidance(
                guidance="主张违法解除，要求继续履行或双倍赔偿金。",
                winning_strategy="由用人单位证明解除合法，劳动者只需证明被解除。",
                common_pitfalls=[
                    "主动辞职后再主张违法解除",
                    "接受N或N+1补偿后签字放弃权利"
                ],
                evidence_checklist=[
                    "解除劳动合同通知书",
                    "劳动合同",
                    "工资流水"
                ]
            ),
            "damage_calculation": "继续履行合同，或赔偿金 = 工作年限 × 月工资 × 2"
        }
    ]


def detect_labor_law_issues(paragraphs: List[str]) -> List[Issue]:
    """
    检测劳动合同中的法律问题

    Args:
        paragraphs: 合同段落列表

    Returns:
        Issue列表，包含法律依据、解读、证据要求、仲裁指南等
    """
    issues = []
    detector = LaborLawDetector()

    all_rules = [
        ("试用期", detector.PROBATION_RULES),
        ("竞业限制", detector.NON_COMPETE_RULES),
        ("违约金", detector.PENALTY_RULES),
        ("服务期", detector.SERVICE_PERIOD_RULES),
        ("三期保护", detector.MATERNITY_RULES),
        ("加班", detector.OVERTIME_RULES),
        ("工资", detector.WAGE_RULES),
        ("解除", detector.TERMINATION_RULES),
    ]

    for para_idx, para in enumerate(paragraphs):
        for category_name, rules in all_rules:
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
