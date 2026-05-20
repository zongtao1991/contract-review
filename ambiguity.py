"""模糊表述检测模块

检测范围：
- 模糊词/弹性词语
- 权责不清（主语缺失）
- 时间不明确
- 金额不明确
- 条件不明确
"""

import re
from models import Issue, IssueCategory, Severity


# ── 模糊词库 ──────────────────────────────────────────
# (词语, 严重程度, 说明, 建议)
VAGUE_WORDS: list[tuple[str, Severity, str, str]] = [
    # 程度模糊
    ("适当", Severity.MEDIUM, "「适当」缺乏客观标准", "明确具体标准或数值范围"),
    ("合理", Severity.MEDIUM, "「合理」主观判断空间大", "量化为具体标准"),
    ("一定的", Severity.MEDIUM, "「一定的」程度不确定", "给出明确数值或比例"),
    ("若干", Severity.MEDIUM, "「若干」数量不确定", "明确具体数量"),
    ("适量", Severity.MEDIUM, "「适量」无明确度量", "明确具体数量或重量"),
    ("较大", Severity.LOW, "「较大」缺乏参考基准", "给出具体数值标准"),
    ("较小", Severity.LOW, "「较小」缺乏参考基准", "给出具体数值标准"),
    ("较高", Severity.LOW, "「较高」缺乏参考基准", "给出具体数值标准"),
    ("较低", Severity.LOW, "「较低」缺乏参考基准", "给出具体数值标准"),
    ("相当的", Severity.LOW, "「相当的」标准模糊", "给出具体数值或比例"),
    ("足够的", Severity.LOW, "「足够的」标准模糊", "明确达到「足够」的具体条件"),
    ("必要的", Severity.LOW, "「必要的」判断标准不清", "列明何种情况属于「必要」"),

    # 时间模糊
    ("及时", Severity.HIGH, "「及时」无具体时限", "改为明确期限，如「3个工作日内」"),
    ("尽快", Severity.HIGH, "「尽快」无具体时限", "改为明确期限"),
    ("尽早", Severity.HIGH, "「尽早」无具体时限", "改为明确期限"),
    ("适时", Severity.MEDIUM, "「适时」时间点不确定", "明确具体时间节点"),
    ("定期", Severity.MEDIUM, "「定期」未明确周期", "改为「每月/每季度/每年」等"),
    ("不定期", Severity.MEDIUM, "「不定期」时间完全不确定", "约定最长间隔或触发条件"),
    ("近期", Severity.MEDIUM, "「近期」时间范围模糊", "给出具体日期范围"),
    ("短期内", Severity.MEDIUM, "「短期内」未界定时长", "明确为具体天数"),

    # 范围模糊
    ("有关", Severity.LOW, "「有关」指代范围不清", "明确列举相关事项"),
    ("相关", Severity.LOW, "「相关」指代范围不清", "明确列举相关事项"),
    ("等等", Severity.MEDIUM, "「等等」外延不确定", "穷尽列举或限定「等」的范围"),
    ("以及其他", Severity.MEDIUM, "「以及其他」兜底范围过广", "穷尽列举或加限定条件"),
    ("包括但不限于", Severity.LOW, "「包括但不限于」可能扩大义务范围", "如无必要，改为穷尽式列举"),

    # 决定权模糊
    ("酌情", Severity.HIGH, "「酌情」赋予一方过大裁量权", "明确判断标准和程序"),
    ("视情况而定", Severity.HIGH, "「视情况而定」标准完全不确定", "列明具体情形和对应处理方式"),
    ("另行协商", Severity.HIGH, "「另行协商」相当于未约定", "直接在本合同中约定，或明确协商不成的处理方式"),
    ("另行约定", Severity.MEDIUM, "「另行约定」相当于留白", "尽量在本合同中一并约定"),
    ("届时确定", Severity.HIGH, "「届时确定」等于未确定", "在合同中约定确定的方法和标准"),
    ("由甲方决定", Severity.MEDIUM, "单方决定权条款", "改为双方协商或约定客观标准"),
    ("由乙方决定", Severity.MEDIUM, "单方决定权条款", "改为双方协商或约定客观标准"),
    ("单方决定", Severity.HIGH, "单方决定权过大", "约定双方协商机制或客观标准"),
    ("自行决定", Severity.HIGH, "自行决定权缺乏制约", "约定客观标准或协商程序"),

    # 程度副词（合同中不宜出现）
    ("大约", Severity.MEDIUM, "「大约」不精确", "给出准确数字"),
    ("大概", Severity.MEDIUM, "「大概」不精确", "给出准确数字"),
    ("大致", Severity.MEDIUM, "「大致」不精确", "给出准确描述"),
    ("基本上", Severity.MEDIUM, "「基本上」留有余地", "明确是否完全符合"),
    ("原则上", Severity.HIGH, "「原则上」暗示有例外", "去掉「原则上」或明确例外情形"),
    ("一般情况下", Severity.MEDIUM, "「一般情况下」暗示有例外", "明确例外情形"),
    ("通常", Severity.LOW, "「通常」暗示有例外", "考虑是否需要明确例外处理"),
    ("正常情况下", Severity.MEDIUM, "「正常情况下」暗示异常时不适用", "明确异常情况的处理方式"),
]

# ── 主语缺失检测模式 ──────────────────────────────────────
SUBJECT_MISSING_PATTERNS = [
    (re.compile(r'^[，,]?\s*(应当|应该|须|必须|需要|负责|有权|有义务)'), "条款开头缺少主语"),
    (re.compile(r'[。；;]\s*(应当|应该|须|必须|需要|负责|有权|有义务)'), "分句缺少主语"),
]

# ── 时间不明确 ──────────────────────────────────────
TIME_VAGUE_PATTERNS = [
    (re.compile(r'在.{0,4}(一段时间|某个时间|适当时候|合适时机)'), Severity.HIGH, "时间约定不具体"),
    (re.compile(r'(合同期限|服务期限|租赁期限|保密期限)为.{0,5}(待定|另议|协商确定)'), Severity.HIGH, "合同期限未确定"),
    (re.compile(r'(\d+)\s*(天|日|个月|年)\s*(左右|上下|前后)'), Severity.MEDIUM, "期限使用约数"),
]

# ── 金额不明确 ──────────────────────────────────────
AMOUNT_VAGUE_PATTERNS = [
    (re.compile(r'(价格|费用|金额|报酬|租金|工资|薪酬).{0,5}(待定|另议|面议|协商确定)'), Severity.HIGH, "金额未确定"),
    (re.compile(r'(价格|费用|金额|报酬|租金).{0,5}(左右|上下|大约|约)'), Severity.MEDIUM, "金额使用约数"),
    (re.compile(r'(市场价|行情价|参考价|合理价格)'), Severity.MEDIUM, "引用模糊价格标准"),
]

# ── 条件不明确 ──────────────────────────────────────
CONDITION_VAGUE_PATTERNS = [
    (re.compile(r'如有必要'), Severity.HIGH, "「如有必要」由谁判断？标准是什么？"),
    (re.compile(r'如果需要'), Severity.MEDIUM, "「如果需要」触发条件不明确"),
    (re.compile(r'在必要时'), Severity.HIGH, "「在必要时」标准不明确"),
    (re.compile(r'经双方同意'), Severity.LOW, "「经双方同意」——未约定一方不同意时的处理"),
    (re.compile(r'如无异议'), Severity.LOW, "「如无异议」——应明确异议提出方式和期限"),
    (re.compile(r'除非另有约定'), Severity.MEDIUM, "「除非另有约定」——当前条款效力不确定"),
    (re.compile(r'以实际情况为准'), Severity.HIGH, "「以实际情况为准」架空了合同约定"),
    (re.compile(r'以.*为准'), Severity.LOW, "引用外部标准，注意标准变更风险"),
    (re.compile(r'根据实际(情况|需要)'), Severity.MEDIUM, "「根据实际」标准模糊"),
]


def _check_vague_words(paragraphs: list[str]) -> list[Issue]:
    """检测模糊词"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        for word, sev, desc, sug in VAGUE_WORDS:
            start = 0
            while True:
                pos = para.find(word, start)
                if pos == -1:
                    break
                snippet = para[max(0, pos - 15):pos + len(word) + 15]
                issues.append(Issue(
                    category=IssueCategory.AMBIGUITY,
                    severity=sev,
                    paragraph_index=idx,
                    text_snippet=f"…{snippet}…",
                    description=desc,
                    suggestion=sug,
                    start_offset=pos,
                    end_offset=pos + len(word),
                    matched_text=word,
                ))
                start = pos + len(word)
    return issues


def _check_subject_missing(paragraphs: list[str]) -> list[Issue]:
    """检测主语缺失"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        for pattern, desc in SUBJECT_MISSING_PATTERNS:
            for m in pattern.finditer(para):
                snippet = para[max(0, m.start() - 10):m.end() + 20]
                issues.append(Issue(
                    category=IssueCategory.AMBIGUITY,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=f"…{snippet}…",
                    description=desc + f"——「{m.group(1)}」前无明确主体",
                    suggestion="在义务/权利条款前明确主语（甲方/乙方/双方）",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                ))
    return issues


def _check_time_vague(paragraphs: list[str]) -> list[Issue]:
    """检测时间不明确"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        for pattern, sev, desc in TIME_VAGUE_PATTERNS:
            for m in pattern.finditer(para):
                snippet = para[max(0, m.start() - 10):m.end() + 10]
                issues.append(Issue(
                    category=IssueCategory.AMBIGUITY,
                    severity=sev,
                    paragraph_index=idx,
                    text_snippet=f"…{snippet}…",
                    description=desc,
                    suggestion="约定具体日期或明确期限",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                ))
    return issues


def _check_amount_vague(paragraphs: list[str]) -> list[Issue]:
    """检测金额不明确"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        for pattern, sev, desc in AMOUNT_VAGUE_PATTERNS:
            for m in pattern.finditer(para):
                snippet = para[max(0, m.start() - 10):m.end() + 10]
                issues.append(Issue(
                    category=IssueCategory.AMBIGUITY,
                    severity=sev,
                    paragraph_index=idx,
                    text_snippet=f"…{snippet}…",
                    description=desc,
                    suggestion="写明确切金额或计算公式",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                ))
    return issues


def _check_condition_vague(paragraphs: list[str]) -> list[Issue]:
    """检测条件不明确"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        for pattern, sev, desc in CONDITION_VAGUE_PATTERNS:
            for m in pattern.finditer(para):
                snippet = para[max(0, m.start() - 10):m.end() + 10]
                issues.append(Issue(
                    category=IssueCategory.AMBIGUITY,
                    severity=sev,
                    paragraph_index=idx,
                    text_snippet=f"…{snippet}…",
                    description=desc,
                    suggestion="明确具体条件和判断标准",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                ))
    return issues


def check_ambiguity(paragraphs: list[str]) -> list[Issue]:
    """运行所有模糊表述检测"""
    issues = []
    issues.extend(_check_vague_words(paragraphs))
    issues.extend(_check_subject_missing(paragraphs))
    issues.extend(_check_time_vague(paragraphs))
    issues.extend(_check_amount_vague(paragraphs))
    issues.extend(_check_condition_vague(paragraphs))
    return issues
