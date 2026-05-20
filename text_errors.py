"""文字错误检测模块

检测范围：
- 法律术语错别字
- 标点符号错误（中英文混用、配对缺失）
- 数字/金额格式问题
- 日期格式问题
- 重复文字/句子
"""

import re
from models import Issue, IssueCategory, Severity, ReviewSource


TYPO_DICT: dict[str, tuple[str, str]] = {
    "合同签定": ("合同签订", "「签定」应为「签订」"),
    "签定合同": ("签订合同", "「签定」应为「签订」"),
    "签定日": ("签订日", "「签定」应为「签订」"),
    "定立合同": ("订立合同", "「定立」应为「订立」"),
    "合同定立": ("合同订立", "「定立」应为「订立」"),
    "违约金额": ("违约金额", "请确认是「违约金额」还是「违约金 额」（多余空格）"),
    "座落": ("坐落", "不动产用「坐落」"),
    "座落于": ("坐落于", "不动产用「坐落」"),
    "帐户": ("账户", "金融术语应用「账」"),
    "帐号": ("账号", "金融术语应用「账」"),
    "帐款": ("账款", "金融术语应用「账」"),
    "应收帐款": ("应收账款", "金融术语应用「账」"),
    "帐目": ("账目", "金融术语应用「账」"),
    "结帐": ("结账", "金融术语应用「账」"),
    "入帐": ("入账", "金融术语应用「账」"),
    "台帐": ("台账", "金融术语应用「账」"),
    "做出判决": ("作出判决", "法律文书用「作出」"),
    "做出裁定": ("作出裁定", "法律文书用「作出」"),
    "做出裁决": ("作出裁决", "法律文书用「作出」"),
    "做出决定": ("作出决定", "法律文书用「作出」"),
    "做出处罚": ("作出处罚", "法律文书用「作出」"),
    "权力义务": ("权利义务", "权利（right）≠权力（power）"),
    "权力和义务": ("权利和义务", "权利（right）≠权力（power）"),
    "权力与义务": ("权利与义务", "权利（right）≠权力（power）"),
    "行使权力": ("行使权利", "合同中通常是「权利」而非「权力」"),
    "义务和权力": ("义务和权利", "权利（right）≠权力（power）"),
    "标地": ("标的", "「标地」应为「标的」"),
    "标地物": ("标的物", "「标地」应为「标的」"),
    "合同标地": ("合同标的", "「标地」应为「标的」"),
    "定金罚则": ("定金罚则", "确认非「订金罚则」——订金可退，定金适用罚则"),
    "订金罚则": ("定金罚则", "「订金」无罚则效力，应为「定金」"),
    "必需品": ("必需品", ""),
    "必须品": ("必需品", "「必须」是副词，名词搭配用「必需」"),
    "权益侵害": ("权益侵害", ""),
    "权意": ("权益", "「权意」应为「权益」"),
    "合同履行完必": ("合同履行完毕", "「完必」应为「完毕」"),
    "履行完必": ("履行完毕", "「完必」应为「完毕」"),
    "自动续期": ("自动续期", ""),
    "自动绪期": ("自动续期", "「绪期」应为「续期」"),
    "滞纳金": ("滞纳金", "民事合同中一般不宜使用「滞纳金」，建议改为「违约金」"),
    "仲栽": ("仲裁", "「仲栽」应为「仲裁」"),
    "仲材": ("仲裁", "「仲材」应为「仲裁」"),
    "管辖权异义": ("管辖权异议", "「异义」应为「异议」"),
    "提出异义": ("提出异议", "「异义」应为「异议」"),
    "不可抗力": ("不可抗力", ""),
    "不可抗利": ("不可抗力", "「抗利」应为「抗力」"),
    "不可抗立": ("不可抗力", "「抗立」应为「抗力」"),
    "损害陪偿": ("损害赔偿", "「陪偿」应为「赔偿」"),
    "陪偿责任": ("赔偿责任", "「陪偿」应为「赔偿」"),
    "陪偿损失": ("赔偿损失", "「陪偿」应为「赔偿」"),
    "连代责任": ("连带责任", "「连代」应为「连带」"),
    "连带责认": ("连带责任", "「责认」应为「责任」"),
    "法定代表人": ("法定代表人", ""),
    "法人代表": ("法定代表人", "法律术语应为「法定代表人」而非「法人代表」"),
    "合同中指": ("合同终止", "可能为「终止」笔误"),
    "合同解触": ("合同解除", "「解触」应为「解除」"),
    "解触合同": ("解除合同", "「解触」应为「解除」"),
    "知识产权": ("知识产权", ""),
    "知识产全": ("知识产权", "「产全」应为「产权」"),
    "保密条款": ("保密条款", ""),
    "保秘条款": ("保密条款", "「保秘」应为「保密」"),
    "保秘义务": ("保密义务", "「保秘」应为「保密」"),
    "保秘协议": ("保密协议", "「保秘」应为「保密」"),
    "竞业限制": ("竞业限制", ""),
    "竟业限制": ("竞业限制", "「竟业」应为「竞业」"),
    "竟业禁止": ("竞业限制", "「竟业禁止」应为「竞业限制」（劳动合同法用语）"),
    "经济补偿金": ("经济补偿金", ""),
    "经济赔偿金": ("经济补偿金", "劳动法中通常为「经济补偿金」，「赔偿金」另有含义"),
    "申请仲载": ("申请仲裁", "「仲载」应为「仲裁」"),
    "裁决生效": ("裁决生效", ""),
    "裁绝生效": ("裁决生效", "「裁绝」应为「裁决」"),
    "质押登记": ("质押登记", ""),
    "质压登记": ("质押登记", "「质压」应为「质押」"),
    "抵押登记": ("抵押登记", ""),
    "抵压登记": ("抵押登记", "「抵压」应为「抵押」"),
    "诉讼实效": ("诉讼时效", "「实效」应为「时效」"),
    "诉讼时效": ("诉讼时效", ""),
    "保证期限": ("保证期间", "法律术语为「保证期间」"),
    "受权委托书": ("授权委托书", "「受权」应为「授权」"),
    "授权受权书": ("授权委托书", "「受权」应为「授权」"),
    "委拖": ("委托", "「委拖」应为「委托」"),
    "委拖书": ("委托书", "「委拖书」应为「委托书」"),
    "买卖合合": ("买卖合同", "「买卖合合」应为「买卖合同」"),
    "租凭": ("租赁", "「租凭」应为「租赁」"),
    "租凭合同": ("租赁合同", "「租凭」应为「租赁」"),
    "租凭期": ("租赁期", "「租凭」应为「租赁」"),
    "承若": ("承诺", "「承若」应为「承诺」"),
    "承若书": ("承诺书", "「承若书」应为「承诺书」"),
    "要约邀请": ("要约邀请", ""),
    "要约会": ("要约", "「要约会」可能为「要约」笔误"),
    "不安抗辨权": ("不安抗辩权", "「抗辨」应为「抗辩」"),
    "先履行抗辨权": ("先履行抗辩权", "「抗辨」应为「抗辩」"),
    "同时履行抗辨权": ("同时履行抗辩权", "「抗辨」应为「抗辩」"),
    "抗辨权": ("抗辩权", "「抗辨」应为「抗辩权」"),
    "代位全": ("代位权", "「代位全」应为「代位权」"),
    "撤消权": ("撤销权", "「撤消」应为「撤销」"),
    "撤消合同": ("撤销合同", "「撤消」应为「撤销」"),
    "撤消": ("撤销", "「撤消」应为「撤销」"),
    "提存物": ("提存物", ""),
    "提村": ("提存", "「提村」应为「提存」"),
    "抵销": ("抵销", "法律术语为「抵销」"),
    "抵消": ("抵销", "法律术语为「抵销」"),
    "混同": ("混同", ""),
    "免出": ("免除", "「免出」应为「免除」"),
    "免除责": ("免除责任", "「免除责」应为「免除责任」"),
    "违约方": ("违约方", ""),
    "违约放": ("违约方", "「违约放」应为「违约方」"),
    "守约方": ("守约方", ""),
    "守约放": ("守约方", "「守约放」应为「守约方」"),
    "违定金": ("违约金", "「违定金」应为「违约金」"),
    "违约金": ("违约金", "「违约金」应为「违约金」"),
    "赔偿金": ("赔偿金", ""),
    "陪偿金": ("赔偿金", "「陪偿金」应为「赔偿金」"),
    "损失陪偿": ("损失赔偿", "「陪偿」应为「赔偿」"),
    "标的物": ("标的物", ""),
    "标底物": ("标的物", "「标底物」应为「标的物」"),
    "标地额": ("标的额", "「标地额」应为「标的额」"),
    "缔约过失": ("缔约过失", ""),
    "缔约过失": ("缔约过失", "「缔约」应为「缔约」"),
    "格式条款": ("格式条款", ""),
    "格式条": ("格式条款", "「格式条」可能为「格式条款」笔误"),
    "争议解决": ("争议解决", ""),
    "争义解决": ("争议解决", "「争义」应为「争议」"),
    "合同生效": ("合同生效", ""),
    "合同生校": ("合同生效", "「生校」应为「生效」"),
    "附条件": ("附条件", ""),
    "负条件": ("附条件", "「负条件」应为「附条件」"),
    "附期限": ("附期限", ""),
    "负期限": ("附期限", "「负期限」应为「附期限」"),
    "表见代理": ("表见代理", ""),
    "表现代理": ("表见代理", "「表现代理」应为「表见代理」"),
    "无权代理": ("无权代理", ""),
    "无全代理": ("无权代理", "「无全代理」应为「无权代理」"),
    "越权代理": ("越权代理", ""),
    "月权代理": ("越权代理", "「月权代理」应为「越权代理」"),
    "效力待定": ("效力待定", ""),
    "效力代定": ("效力待定", "「代定」应为「待定」"),
    "可撤销": ("可撤销", ""),
    "可撤消": ("可撤销", "「可撤消」应为「可撤销」"),
    "无效合同": ("无效合同", ""),
    "无校合同": ("无效合同", "「无校」应为「无效」"),
    "部份无效": ("部分无效", "「部份」应为「部分」"),
    "部份履行": ("部分履行", "「部份」应为「部分」"),
    "部份违约": ("部分违约", "「部份」应为「部分」"),
}

EN_PUNCT_MAP = {
    ",": "，",
    ";": "；",
    ":": "：",
    "?": "？",
    "!": "！",
    "(": "（",
    ")": "）",
}


def _check_typos(paragraphs: list[str]) -> list[Issue]:
    """检测错别字"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        for wrong, (correct, note) in TYPO_DICT.items():
            if wrong == correct:
                continue
            start = 0
            while True:
                pos = para.find(wrong, start)
                if pos == -1:
                    break
                snippet = para[max(0, pos - 15):pos + len(wrong) + 15]
                issues.append(Issue(
                    category=IssueCategory.TEXT_ERROR,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=f"…{snippet}…",
                    description=f"疑似错别字：「{wrong}」→「{correct}」。{note}",
                    suggestion=f"将「{wrong}」改为「{correct}」",
                    start_offset=pos,
                    end_offset=pos + len(wrong),
                    matched_text=wrong,
                    confidence_score=0.95,
                    source=ReviewSource.RULE_ENGINE,
                ))
                start = pos + len(wrong)
    return issues


def _check_punctuation(paragraphs: list[str]) -> list[Issue]:
    """检测标点符号问题"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        for en, zh in EN_PUNCT_MAP.items():
            for m in re.finditer(re.escape(en), para):
                pos = m.start()
                before = para[pos - 1] if pos > 0 else ""
                after = para[pos + 1] if pos + 1 < len(para) else ""
                if re.search(r'[\u4e00-\u9fff]', before + after):
                    snippet = para[max(0, pos - 10):pos + 10]
                    issues.append(Issue(
                        category=IssueCategory.TEXT_ERROR,
                        severity=Severity.LOW,
                        paragraph_index=idx,
                        text_snippet=f"…{snippet}…",
                        description=f"中文语境下使用了英文标点「{en}」，应为「{zh}」",
                        suggestion=f"将「{en}」改为「{zh}」",
                        start_offset=pos,
                        end_offset=pos + 1,
                        matched_text=en,
                        confidence_score=0.85,
                        source=ReviewSource.RULE_ENGINE,
                    ))

        bracket_pairs = [("（", "）", "中文括号"), ("《", "》", "书名号"), ("\u201c", "\u201d", "中文引号")]
        for open_b, close_b, name in bracket_pairs:
            if para.count(open_b) != para.count(close_b):
                issues.append(Issue(
                    category=IssueCategory.TEXT_ERROR,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:60] + "…" if len(para) > 60 else para,
                    description=f"{name}不配对：「{open_b}」出现{para.count(open_b)}次，「{close_b}」出现{para.count(close_b)}次",
                    suggestion=f"检查{name}是否正确配对",
                    matched_text=open_b,
                    confidence_score=0.90,
                    source=ReviewSource.RULE_ENGINE,
                ))
    return issues


def _check_number_format(paragraphs: list[str]) -> list[Issue]:
    """检测数字/金额格式问题"""
    issues = []

    amount_pattern = re.compile(
        r'(人民币|金额|价款|费用|租金|报酬)[^\d零壹贰叁肆伍陆柒捌玖拾佰仟万亿]{0,5}'
        r'([零壹贰叁肆伍陆柒捌玖拾佰仟万亿元角分整]+)'
    )
    digit_amount = re.compile(
        r'(人民币|金额|价款|费用|租金).[^\d]{0,5}(\d[\d,，.]*\d*)\s*元'
    )

    for idx, para in enumerate(paragraphs, 1):
        for m in amount_pattern.finditer(para):
            full = m.group(0)
            if "整" not in full and "元" in full:
                issues.append(Issue(
                    category=IssueCategory.TEXT_ERROR,
                    severity=Severity.LOW,
                    paragraph_index=idx,
                    text_snippet=f"…{para[max(0, m.start()-10):m.end()+10]}…",
                    description="大写金额缺少「整」字结尾",
                    suggestion="大写金额末尾应加「整」字，如「壹万元整」",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(2),
                    confidence_score=0.75,
                    source=ReviewSource.RULE_ENGINE,
                ))

        has_upper = bool(amount_pattern.search(para))
        has_digit = bool(digit_amount.search(para))
        if has_upper and has_digit:
            issues.append(Issue(
                category=IssueCategory.TEXT_ERROR,
                severity=Severity.MEDIUM,
                paragraph_index=idx,
                text_snippet=para[:80] + "…" if len(para) > 80 else para,
                description="同时出现大写金额和小写金额，请核对两者是否一致",
                suggestion="确认大小写金额数值一致",
                matched_text="",
                confidence_score=0.80,
                source=ReviewSource.RULE_ENGINE,
            ))

    return issues


def _check_date_format(paragraphs: list[str]) -> list[Issue]:
    """检测日期格式问题"""
    issues = []
    partial_date = re.compile(r'(\d{4})\s*年\s*(\d{1,2})\s*月(?!\s*\d{1,2}\s*日)')
    blank_date = re.compile(r'_{2,}\s*年\s*_{2,}\s*月\s*_{2,}\s*日')

    for idx, para in enumerate(paragraphs, 1):
        for m in partial_date.finditer(para):
            after = para[m.end():m.end() + 5]
            if not re.match(r'\s*日', after):
                issues.append(Issue(
                    category=IssueCategory.TEXT_ERROR,
                    severity=Severity.LOW,
                    paragraph_index=idx,
                    text_snippet=f"…{para[max(0,m.start()-5):m.end()+10]}…",
                    description="日期缺少「日」，可能不完整",
                    suggestion="补全日期格式：X年X月X日",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                    confidence_score=0.85,
                    source=ReviewSource.RULE_ENGINE,
                ))

        for m in blank_date.finditer(para):
            issues.append(Issue(
                category=IssueCategory.TEXT_ERROR,
                severity=Severity.MEDIUM,
                paragraph_index=idx,
                text_snippet=f"…{para[max(0,m.start()-5):m.end()+5]}…",
                description="日期留空未填写",
                suggestion="请填写具体日期",
                start_offset=m.start(),
                end_offset=m.end(),
                matched_text=m.group(0),
                confidence_score=0.95,
                source=ReviewSource.RULE_ENGINE,
            ))

    return issues


def _check_duplicates(paragraphs: list[str]) -> list[Issue]:
    """检测重复文字"""
    issues = []
    dup_pattern = re.compile(r'([\u4e00-\u9fff]{2,6})\1')

    for idx, para in enumerate(paragraphs, 1):
        for m in dup_pattern.finditer(para):
            word = m.group(1)
            if len(word) <= 1:
                continue
            issues.append(Issue(
                category=IssueCategory.TEXT_ERROR,
                severity=Severity.LOW,
                paragraph_index=idx,
                text_snippet=f"…{para[max(0,m.start()-10):m.end()+10]}…",
                description=f"疑似重复文字：「{word}」连续出现两次",
                suggestion=f"检查是否误重复了「{word}」",
                start_offset=m.start(),
                end_offset=m.end(),
                matched_text=m.group(0),
                confidence_score=0.80,
                source=ReviewSource.RULE_ENGINE,
            ))

    for idx in range(len(paragraphs) - 1):
        p1 = paragraphs[idx].strip()
        p2 = paragraphs[idx + 1].strip()
        if p1 and p2 and p1 == p2 and len(p1) > 10:
            issues.append(Issue(
                category=IssueCategory.TEXT_ERROR,
                severity=Severity.MEDIUM,
                paragraph_index=idx + 2,
                text_snippet=p2[:60] + "…" if len(p2) > 60 else p2,
                description="本段与上一段完全相同，疑似重复",
                suggestion="删除重复段落",
                matched_text="",
                confidence_score=0.90,
                source=ReviewSource.RULE_ENGINE,
            ))

    return issues


def check_text_errors(paragraphs: list[str]) -> list[Issue]:
    """运行所有文字错误检测，返回问题列表"""
    issues = []
    issues.extend(_check_typos(paragraphs))
    issues.extend(_check_punctuation(paragraphs))
    issues.extend(_check_number_format(paragraphs))
    issues.extend(_check_date_format(paragraphs))
    issues.extend(_check_duplicates(paragraphs))
    return issues
