"""法律法规合规检测模块

检测范围：
- 违约金条款（民法典585条）
- 格式条款提示义务
- 管辖权条款
- 合同期限
- 劳动合同特殊条款
- 担保/保证金条款
- 常见违法条款模式
- 新增：争议解决深度扫描
- 新增：知识产权归属深度扫描
- 新增：不可抗力深度扫描
"""

import re
from models import Issue, IssueCategory, Severity, ReviewSource


def _check_penalty_clause(paragraphs: list[str]) -> list[Issue]:
    """违约金条款检查"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        pct_match = re.search(r'违约金.{0,20}(\d+)\s*%', para)
        if pct_match:
            pct = int(pct_match.group(1))
            if pct > 30:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description=f"违约金比例 {pct}% 可能过高。根据《民法典》第585条，约定的违约金过分高于造成的损失的，人民法院或仲裁机构可以根据当事人请求予以适当减少",
                    suggestion="违约金一般不超过实际损失的30%，建议调整比例",
                    start_offset=pct_match.start(),
                    end_offset=pct_match.end(),
                    matched_text=pct_match.group(0),
                    confidence_score=0.95,
                    source=ReviewSource.RULE_ENGINE,
                ))
            elif pct > 20:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description=f"违约金比例 {pct}%，接近司法调整上限（30%）",
                    suggestion="建议评估是否与可能的实际损失相当",
                    start_offset=pct_match.start(),
                    end_offset=pct_match.end(),
                    matched_text=pct_match.group(0),
                    confidence_score=0.80,
                    source=ReviewSource.RULE_ENGINE,
                ))

        daily_match = re.search(r'每日.{0,5}(千分之|百分之|‰|%)(\d+)', para)
        if daily_match:
            unit = daily_match.group(1)
            num = int(daily_match.group(2))
            if '千分之' in unit or '‰' in unit:
                annual = num * 365 / 10
            else:
                annual = num * 365
            if annual > 24:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description=f"每日违约金年化约 {annual:.1f}%，可能超过司法保护上限",
                    suggestion="参考LPR四倍标准，调整每日违约金费率",
                    start_offset=daily_match.start(),
                    end_offset=daily_match.end(),
                    matched_text=daily_match.group(0),
                    confidence_score=0.90,
                    source=ReviewSource.RULE_ENGINE,
                ))

    return issues


def _check_format_clause(paragraphs: list[str]) -> list[Issue]:
    """格式条款（免责/限责条款）检查"""
    issues = []
    exempt_keywords = [
        "不承担任何责任", "免除.*责任", "不负.*责任",
        "概不负责", "一概不予", "不予赔偿",
        "不承担.*损失", "免除一切", "不负任何",
        "风险自担", "后果自负", "责任自负",
    ]
    for idx, para in enumerate(paragraphs, 1):
        for kw in exempt_keywords:
            m = re.search(kw, para)
            if m:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description=f"疑似格式条款中的免责/限责条款：「{m.group(0)}」。根据《民法典》第496条，提供格式条款的一方应以合理方式提示对方注意免除或减轻其责任等与对方有重大利害关系的条款",
                    suggestion="1. 以加粗、下划线等方式提示；2. 对该条款进行充分说明；3. 评估免责范围是否合理",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                    confidence_score=0.90,
                    source=ReviewSource.RULE_ENGINE,
                ))

        if re.search(r'(甲方|乙方|一方).{0,10}(有权|可以).{0,10}(单方|自行).{0,10}(修改|变更|调整)', para):
            m = re.search(r'(甲方|乙方|一方).{0,30}(单方|自行).{0,10}(修改|变更|调整)', para)
            if m:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description="单方修改合同条款的权利可能构成不公平格式条款",
                    suggestion="合同变更应经双方协商一致（《民法典》第543条）",
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                    confidence_score=0.95,
                    source=ReviewSource.RULE_ENGINE,
                ))

    return issues


def _check_jurisdiction(paragraphs: list[str]) -> list[Issue]:
    """管辖权条款检查"""
    issues = []
    found_jurisdiction = False
    for idx, para in enumerate(paragraphs, 1):
        if re.search(r'(管辖|受理|诉讼|仲裁)', para):
            found_jurisdiction = True

            has_arb = bool(re.search(r'仲裁', para))
            has_lit = bool(re.search(r'(法院|诉讼)', para))
            if has_arb and has_lit:
                if re.search(r'(仲裁|诉讼).{0,10}(或|/).{0,10}(仲裁|诉讼)', para):
                    issues.append(Issue(
                        category=IssueCategory.LEGAL_RISK,
                        severity=Severity.HIGH,
                        paragraph_index=idx,
                        text_snippet=para[:80] + "…" if len(para) > 80 else para,
                        description="同时约定仲裁和诉讼，仲裁条款可能无效。仲裁和诉讼只能选择其一",
                        suggestion="明确选择仲裁或诉讼管辖，不可并列",
                        matched_text="",
                        confidence_score=0.95,
                        source=ReviewSource.RULE_ENGINE,
                    ))

            if has_arb and not re.search(r'(仲裁委员会|仲裁中心|仲裁院|CIETAC|ICC|HKIAC|SIAC)', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description="仲裁条款未指定明确的仲裁机构，可能导致仲裁条款无效",
                    suggestion="指定具体仲裁机构名称，如「中国国际经济贸易仲裁委员会」",
                    matched_text="",
                    confidence_score=0.95,
                    source=ReviewSource.RULE_ENGINE,
                ))

            if has_lit and re.search(r'(甲方|乙方).{0,5}所在地', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.LOW,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description="约定由一方所在地法院管辖，注意是否符合《民事诉讼法》第35条协议管辖的范围",
                    suggestion="协议管辖可选：被告住所地、合同履行地、合同签订地、原告住所地、标的物所在地",
                    matched_text="",
                    confidence_score=0.70,
                    source=ReviewSource.RULE_ENGINE,
                ))

    if not found_jurisdiction and len(paragraphs) > 5:
        issues.append(Issue(
            category=IssueCategory.LEGAL_RISK,
            severity=Severity.MEDIUM,
            paragraph_index=0,
            text_snippet="（全文）",
            description="未发现争议解决/管辖权条款",
            suggestion="建议增加争议解决条款，明确仲裁或诉讼管辖",
            matched_text="",
            confidence_score=0.80,
            source=ReviewSource.RULE_ENGINE,
        ))

    return issues


def _check_dispute_resolution_deep(paragraphs: list[str]) -> list[Issue]:
    """争议解决条款深度扫描 - 新增维度"""
    issues = []
    
    for idx, para in enumerate(paragraphs, 1):
        if re.search(r'(仲裁|诉讼|管辖|争议解决)', para):
            if re.search(r'(甲方|乙方).*?(指定|选择|有权).*?(仲裁|法院|管辖)', para):
                m = re.search(r'(甲方|乙方).*?(指定|选择|有权).*?(仲裁|法院|管辖)', para)
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description=f"争议解决条款可能存在「管辖权陷阱」：约定由{m.group(1)}单方选择管辖机构，明显失衡",
                    suggestion="建议改为双方共同选择，或约定由合同签订地/履行地法院管辖",
                    start_offset=m.start() if m else 0,
                    end_offset=m.end() if m else 0,
                    matched_text=m.group(0) if m else "",
                    confidence_score=0.90,
                    source=ReviewSource.RULE_ENGINE,
                ))
            
            if re.search(r'(不服.*?仲裁.*?起诉|对仲裁裁决.*?起诉)', para):
                m = re.search(r'(不服.*?仲裁.*?起诉|对仲裁裁决.*?起诉)', para)
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="仲裁条款表述不清晰：一裁终局是仲裁基本原则，对仲裁裁决不服一般只能申请撤销，不能直接起诉",
                    suggestion="明确仲裁为「一裁终局」，或直接选择诉讼管辖",
                    start_offset=m.start() if m else 0,
                    end_offset=m.end() if m else 0,
                    matched_text=m.group(0) if m else "",
                    confidence_score=0.85,
                    source=ReviewSource.RULE_ENGINE,
                ))
            
            if re.search(r'向(任何|任意|各方).*?(法院|仲裁)', para):
                m = re.search(r'向(任何|任意|各方).*?(法院|仲裁)', para)
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="争议解决条款约定不明确：「任何法院」等表述可能导致管辖约定无效",
                    suggestion="明确约定具体的管辖法院或仲裁机构",
                    start_offset=m.start() if m else 0,
                    end_offset=m.end() if m else 0,
                    matched_text=m.group(0) if m else "",
                    confidence_score=0.80,
                    source=ReviewSource.RULE_ENGINE,
                ))
    
    return issues


def _check_intellectual_property(paragraphs: list[str]) -> list[Issue]:
    """知识产权归属深度扫描 - 新增维度"""
    issues = []
    
    ip_keywords = [
        ("知识产权", "Intellectual Property"),
        ("著作权", "Copyright"),
        ("版权", "Copyright"),
        ("专利", "Patent"),
        ("商标", "Trademark"),
        ("技术秘密", "Trade Secret"),
        ("商业秘密", "Trade Secret"),
        ("技术成果", "Technical Achievement"),
        ("研发成果", "R&D Achievement"),
        ("创意", "Creative Work"),
        ("设计", "Design"),
    ]
    
    for idx, para in enumerate(paragraphs, 1):
        for keyword, _ in ip_keywords:
            if keyword in para:
                if re.search(r'(全部|所有|一切).*?(归|属于).*?(甲方|乙方)', para):
                    m = re.search(r'(全部|所有|一切).*?(归|属于).*?(甲方|乙方)', para)
                    if m:
                        issues.append(Issue(
                            category=IssueCategory.LEGAL_RISK,
                            severity=Severity.MEDIUM,
                            paragraph_index=idx,
                            text_snippet=para[:100] + "…" if len(para) > 100 else para,
                            description=f"知识产权归属约定过于绝对：{m.group(0)}。应根据双方实际贡献合理分配",
                            suggestion="建议根据双方投入和贡献约定知识产权归属，或约定共有",
                            start_offset=m.start(),
                            end_offset=m.end(),
                            matched_text=m.group(0),
                            confidence_score=0.75,
                            source=ReviewSource.RULE_ENGINE,
                        ))
                
                if re.search(r'(甲方|乙方).*?(提供|提交|交付).*?(资料|文档|设计|创意)', para):
                    if not re.search(r'(知识产权|权属|归属|版权)', para):
                        m = re.search(r'(甲方|乙方).*?(提供|提交|交付).*?(资料|文档|设计|创意)', para)
                        issues.append(Issue(
                            category=IssueCategory.LEGAL_RISK,
                            severity=Severity.LOW,
                            paragraph_index=idx,
                            text_snippet=para[:100] + "…" if len(para) > 100 else para,
                            description=f"涉及资料/设计交付，但未明确约定交付后的知识产权归属",
                            suggestion="建议明确约定交付资料的知识产权归属及使用范围",
                            start_offset=m.start() if m else 0,
                            end_offset=m.end() if m else 0,
                            matched_text=m.group(0) if m else "",
                            confidence_score=0.70,
                            source=ReviewSource.RULE_ENGINE,
                        ))
                
                if re.search(r'(授权|许可).*?(使用|利用)', para):
                    if not re.search(r'(期限|范围|地域|终止)', para):
                        m = re.search(r'(授权|许可).*?(使用|利用)', para)
                        issues.append(Issue(
                            category=IssueCategory.LEGAL_RISK,
                            severity=Severity.MEDIUM,
                            paragraph_index=idx,
                            text_snippet=para[:100] + "…" if len(para) > 100 else para,
                            description="知识产权许可条款不完整：未明确许可期限、使用范围或地域限制",
                            suggestion="建议明确：1. 许可期限；2. 使用范围；3. 地域限制；4. 是否可转许可",
                            start_offset=m.start() if m else 0,
                            end_offset=m.end() if m else 0,
                            matched_text=m.group(0) if m else "",
                            confidence_score=0.80,
                            source=ReviewSource.RULE_ENGINE,
                        ))
    
    full_text = "\n".join(paragraphs)
    has_ip_clause = any(kw[0] in full_text for kw in ip_keywords)
    has_work_product = bool(re.search(r'(工作成果|交付成果|服务成果)', full_text))
    
    if has_work_product and not has_ip_clause:
        issues.append(Issue(
            category=IssueCategory.LEGAL_RISK,
            severity=Severity.MEDIUM,
            paragraph_index=0,
            text_snippet="（全文）",
            description="合同涉及工作成果交付，但未明确约定知识产权归属条款",
            suggestion="建议增加知识产权条款，明确工作成果的知识产权归属、使用范围和许可方式",
            matched_text="",
            confidence_score=0.85,
            source=ReviewSource.RULE_ENGINE,
        ))
    
    return issues


def _check_force_majeure(paragraphs: list[str]) -> list[Issue]:
    """不可抗力条款深度扫描 - 新增维度"""
    issues = []
    
    found_force_majeure = False
    
    for idx, para in enumerate(paragraphs, 1):
        if re.search(r'(不可抗力|意外事件|不能预见|不能避免)', para):
            found_force_majeure = True
            
            if re.search(r'((?<!不)可抗力|不可抗力.*?免责.*?全部|全部.*?免责.*?不可抗力)', para):
                m = re.search(r'(不可抗力.*?免责.*?全部|全部.*?免责.*?不可抗力)', para)
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="不可抗力免责范围可能过大：约定全部免责未考虑当事人的减损义务",
                    suggestion="建议明确：1. 不可抗力的具体情形；2. 免责范围（部分或全部）；3. 通知和证明义务；4. 减损义务",
                    start_offset=m.start() if m else 0,
                    end_offset=m.end() if m else 0,
                    matched_text=m.group(0) if m else "",
                    confidence_score=0.75,
                    source=ReviewSource.RULE_ENGINE,
                ))
            
            if re.search(r'不可抗力.*?(不承担|免除).*?(责任|义务)', para):
                if not re.search(r'(通知|告知|证明|提供证据)', para):
                    m = re.search(r'不可抗力.*?(不承担|免除).*?(责任|义务)', para)
                    issues.append(Issue(
                        category=IssueCategory.LEGAL_RISK,
                        severity=Severity.LOW,
                        paragraph_index=idx,
                        text_snippet=para[:100] + "…" if len(para) > 100 else para,
                        description="不可抗力条款不完整：约定了免责但未约定通知义务和证明义务",
                        suggestion="根据《民法典》第590条，建议增加：1. 及时通知义务；2. 提供证明的义务；3. 未及时通知的责任",
                        start_offset=m.start() if m else 0,
                        end_offset=m.end() if m else 0,
                        matched_text=m.group(0) if m else "",
                        confidence_score=0.80,
                        source=ReviewSource.RULE_ENGINE,
                    ))
            
            if re.search(r'((疫情|瘟疫|传染病|地震|洪水|台风|战争|暴乱|罢工).*?属于.*?不可抗力|不可抗力.*?包括.*?(疫情|瘟疫|传染病|地震|洪水|台风|战争|暴乱|罢工))', para):
                pass
            else:
                m = re.search(r'不可抗力', para)
                if m and not re.search(r'(包括|如|例如|：|具体情形)', para):
                    issues.append(Issue(
                        category=IssueCategory.LEGAL_RISK,
                        severity=Severity.LOW,
                        paragraph_index=idx,
                        text_snippet=para[:100] + "…" if len(para) > 100 else para,
                        description="不可抗力条款过于笼统：仅提及不可抗力但未列举具体情形",
                        suggestion="建议列举典型的不可抗力情形，如：地震、洪水、台风等自然灾害，战争、暴乱等社会事件，政府行为等",
                        start_offset=m.start(),
                        end_offset=m.end(),
                        matched_text=m.group(0),
                        confidence_score=0.65,
                        source=ReviewSource.RULE_ENGINE,
                    ))
            
            if re.search(r'((延期|迟延|逾期).*?不可抗力|不可抗力.*?(延期|迟延|逾期))', para):
                if not re.search(r'(期限|多久|多长时间|合理期限)', para):
                    pass
    
    if not found_force_majeure and len(paragraphs) > 10:
        issues.append(Issue(
            category=IssueCategory.LEGAL_RISK,
            severity=Severity.MEDIUM,
            paragraph_index=0,
            text_snippet="（全文）",
            description="合同中未发现不可抗力条款",
            suggestion="根据《民法典》第590条，建议增加不可抗力条款，约定：1. 不可抗力的定义和范围；2. 通知义务；3. 证明义务；4. 责任承担方式",
            matched_text="",
            confidence_score=0.80,
            source=ReviewSource.RULE_ENGINE,
        ))
    
    return issues


def _check_labor_contract(paragraphs: list[str]) -> list[Issue]:
    """劳动合同特殊条款检查"""
    issues = []
    full_text = "\n".join(paragraphs)

    is_labor = bool(re.search(r'(劳动合同|劳动协议|用工合同|聘用合同|雇佣合同|入职)', full_text))
    if not is_labor:
        return issues

    for idx, para in enumerate(paragraphs, 1):
        trial_match = re.search(r'试用期.{0,10}(\d+)\s*(个月|月)', para)
        if trial_match:
            months = int(trial_match.group(1))
            if months > 6:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description=f"试用期 {months} 个月超过法定上限。《劳动合同法》规定：合同期1-3年试用期≤2月，3年以上≤6月",
                    suggestion="根据合同期限调整试用期，最长不超过6个月",
                    start_offset=trial_match.start(),
                    end_offset=trial_match.end(),
                    matched_text=trial_match.group(0),
                    confidence_score=0.95,
                    source=ReviewSource.RULE_ENGINE,
                ))

        if re.search(r'竞业限制|竞业禁止', para):
            if not re.search(r'(补偿|补偿金|经济补偿)', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description="竞业限制条款未约定经济补偿。《劳动合同法》第23条规定，竞业限制应约定经济补偿",
                    suggestion="明确竞业限制期间的经济补偿标准（不低于月工资30%且不低于当地最低工资）",
                    matched_text="",
                    confidence_score=0.95,
                    source=ReviewSource.RULE_ENGINE,
                ))

            period_match = re.search(r'竞业限制.{0,20}(\d+)\s*(年|个月|月)', para)
            if period_match:
                num = int(period_match.group(1))
                unit = period_match.group(2)
                months_val = num * 12 if '年' in unit else num
                if months_val > 24:
                    issues.append(Issue(
                        category=IssueCategory.LEGAL_RISK,
                        severity=Severity.HIGH,
                        paragraph_index=idx,
                        text_snippet=para[:80] + "…" if len(para) > 80 else para,
                        description=f"竞业限制期限超过2年（{num}{unit}），违反《劳动合同法》第24条",
                        suggestion="竞业限制期限最长不超过2年",
                        matched_text=period_match.group(0),
                        confidence_score=0.95,
                        source=ReviewSource.RULE_ENGINE,
                    ))

        if re.search(r'试用期.{0,10}(工资|薪酬|报酬).{0,10}(\d+)\s*%', para):
            m = re.search(r'试用期.{0,10}(工资|薪酬|报酬).{0,10}(\d+)\s*%', para)
            if m:
                pct = int(m.group(2))
                if pct < 80:
                    issues.append(Issue(
                        category=IssueCategory.LEGAL_RISK,
                        severity=Severity.HIGH,
                        paragraph_index=idx,
                        text_snippet=para[:80] + "…" if len(para) > 80 else para,
                        description=f"试用期工资为正式工资的{pct}%，低于法定下限。《劳动合同法》第20条：试用期工资不得低于本单位相同岗位最低档工资或劳动合同约定工资的80%",
                        suggestion="试用期工资至少为约定工资的80%",
                        matched_text=m.group(0),
                        confidence_score=0.95,
                        source=ReviewSource.RULE_ENGINE,
                    ))

        if re.search(r'(怀孕|孕期|产期|哺乳期).{0,10}(解除|终止|辞退)', para):
            issues.append(Issue(
                category=IssueCategory.LEGAL_RISK,
                severity=Severity.HIGH,
                paragraph_index=idx,
                text_snippet=para[:80] + "…" if len(para) > 80 else para,
                description="涉及「三期」（孕期、产期、哺乳期）女职工解除劳动合同，可能违反《劳动合同法》第42条",
                suggestion="「三期」女职工受法律特殊保护，不得以此为由解除劳动合同",
                matched_text="",
                confidence_score=0.90,
                source=ReviewSource.RULE_ENGINE,
            ))

    return issues


def _check_guarantee(paragraphs: list[str]) -> list[Issue]:
    """担保/保证金条款检查"""
    issues = []
    for idx, para in enumerate(paragraphs, 1):
        deposit_match = re.search(r'定金.{0,20}(\d[\d,.]*)\s*(万|元)', para)
        if deposit_match:
            issues.append(Issue(
                category=IssueCategory.LEGAL_RISK,
                severity=Severity.MEDIUM,
                paragraph_index=idx,
                text_snippet=para[:80] + "…" if len(para) > 80 else para,
                description="请核实定金数额是否超过合同标的额的20%。《民法典》第586条：定金不得超过主合同标的额的20%，超出部分不产生定金效力",
                suggestion="确保定金≤合同标的额的20%",
                start_offset=deposit_match.start(),
                end_offset=deposit_match.end(),
                matched_text=deposit_match.group(0),
                confidence_score=0.80,
                source=ReviewSource.RULE_ENGINE,
            ))

        if re.search(r'(保证人|担保人|保证方)', para) and not re.search(r'(连带|一般).*保证', para):
            issues.append(Issue(
                category=IssueCategory.LEGAL_RISK,
                severity=Severity.MEDIUM,
                paragraph_index=idx,
                text_snippet=para[:80] + "…" if len(para) > 80 else para,
                description="未明确保证方式。《民法典》第686条：未约定保证方式的，按一般保证处理",
                suggestion="明确约定是「一般保证」还是「连带责任保证」",
                matched_text="",
                confidence_score=0.85,
                source=ReviewSource.RULE_ENGINE,
            ))
        
        if re.search(r'保证期间', para) and not re.search(r'(\d+\s*(个?月|年))', para):
            issues.append(Issue(
                category=IssueCategory.LEGAL_RISK,
                severity=Severity.MEDIUM,
                paragraph_index=idx,
                text_snippet=para[:80] + "…" if len(para) > 80 else para,
                description="保证期间约定不明确。《民法典》第692条：约定不明的保证期间为主债务履行期限届满之日起6个月",
                suggestion="明确约定保证期间，如「保证期间为主债务履行期限届满之日起二年」",
                matched_text="",
                confidence_score=0.75,
                source=ReviewSource.RULE_ENGINE,
            ))

    return issues


def _check_contract_validity(paragraphs: list[str]) -> list[Issue]:
    """合同有效性条款深度扫描 - 新增"""
    issues = []
    
    full_text = "\n".join(paragraphs)
    
    if not re.search(r'(生效|签署|签订|盖章|签字)', full_text):
        issues.append(Issue(
            category=IssueCategory.LEGAL_RISK,
            severity=Severity.MEDIUM,
            paragraph_index=0,
            text_snippet="（全文）",
            description="未发现合同生效条款",
            suggestion="建议增加合同生效条款，如「本合同自双方签字盖章之日起生效」",
            matched_text="",
            confidence_score=0.70,
            source=ReviewSource.RULE_ENGINE,
        ))
    
    for idx, para in enumerate(paragraphs, 1):
        if re.search(r'(签字.*盖章|盖章.*签字)', para):
            if not re.search(r'(双方|各方)', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.LOW,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description="签字盖章条款建议明确是「双方」还是「各方」",
                    suggestion="改为「本合同自双方签字盖章之日起生效」",
                    matched_text="",
                    confidence_score=0.60,
                    source=ReviewSource.RULE_ENGINE,
                ))
    
    return issues


def _check_payment_terms(paragraphs: list[str]) -> list[Issue]:
    """付款条款深度扫描 - 新增"""
    issues = []
    
    payment_keywords = [
        "付款", "支付", "价款", "货款", "费用", "报酬", "租金", "服务费", "工程款"
    ]
    
    for idx, para in enumerate(paragraphs, 1):
        has_payment = any(kw in para for kw in payment_keywords)
        
        if has_payment:
            if re.search(r'(定金|预付款|首付|首期)', para) and not re.search(r'(\d+%|\d+\s*(元|万))', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.HIGH,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="定金/预付款金额未明确",
                    suggestion="明确约定定金或预付款的具体金额或比例",
                    matched_text="",
                    confidence_score=0.90,
                    source=ReviewSource.RULE_ENGINE,
                ))
            
            if re.search(r'(尾款|余款|剩余款项)', para) and not re.search(r'(条件|时间|期限)', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="尾款/余款支付条件或时间不明确",
                    suggestion="明确尾款支付的条件和时间节点",
                    matched_text="",
                    confidence_score=0.80,
                    source=ReviewSource.RULE_ENGINE,
                ))
            
            if re.search(r'(验收|验收合格)', para) and re.search(r'付款|支付', para):
                if not re.search(r'(期限|时间|多少|几|若干)天', para):
                    issues.append(Issue(
                        category=IssueCategory.LEGAL_RISK,
                        severity=Severity.LOW,
                        paragraph_index=idx,
                        text_snippet=para[:100] + "…" if len(para) > 100 else para,
                        description="验收后付款的期限建议明确",
                        suggestion="明确验收合格后多少天内付款，如「验收合格后15个工作日内支付」",
                        matched_text="",
                        confidence_score=0.70,
                        source=ReviewSource.RULE_ENGINE,
                    ))
    
    return issues


def _check_delivery_terms(paragraphs: list[str]) -> list[Issue]:
    """交付/履行条款深度扫描 - 新增"""
    issues = []
    
    for idx, para in enumerate(paragraphs, 1):
        if re.search(r'(交付|交货|发货|送货|安装)', para):
            if not re.search(r'(\d+.*?(天|日|月)|具体日期|签订后|合同签订后)', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="交付时间约定不明确",
                    suggestion="明确交付时间，如「合同签订后30日内交付」或「2024年12月31日前交付」",
                    matched_text="",
                    confidence_score=0.75,
                    source=ReviewSource.RULE_ENGINE,
                ))
            
            if not re.search(r'(地点|地址|地点)', para):
                if not re.search(r'(乙方.*?指定|甲方.*?指定|指定.*?地点)', para):
                    issues.append(Issue(
                        category=IssueCategory.LEGAL_RISK,
                        severity=Severity.LOW,
                        paragraph_index=idx,
                        text_snippet=para[:100] + "…" if len(para) > 100 else para,
                        description="交付地点约定不明确",
                        suggestion="明确交付地点，如「甲方指定地点」或具体地址",
                        matched_text="",
                        confidence_score=0.65,
                        source=ReviewSource.RULE_ENGINE,
                    ))
    
    full_text = "\n".join(paragraphs)
    if re.search(r'(货物|产品|设备|标的物)', full_text) and not re.search(r'(验收|检验|检查)', full_text):
        issues.append(Issue(
            category=IssueCategory.LEGAL_RISK,
            severity=Severity.MEDIUM,
            paragraph_index=0,
            text_snippet="（全文）",
            description="未发现验收条款",
            suggestion="建议增加验收条款，明确验收标准、验收期限和异议处理方式",
            matched_text="",
            confidence_score=0.70,
            source=ReviewSource.RULE_ENGINE,
        ))
    
    return issues


def _check_warranty_terms(paragraphs: list[str]) -> list[Issue]:
    """质量保证/保修条款深度扫描 - 新增"""
    issues = []
    
    warranty_keywords = ["保修", "质保", "质量保证", "质量保修期"]
    
    for idx, para in enumerate(paragraphs, 1):
        if any(kw in para for kw in warranty_keywords):
            if not re.search(r'(\d+\s*(个?月|年))', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.MEDIUM,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="质量保证/保修期限未明确",
                    suggestion="明确保修期限，如「质量保修期为一年」",
                    matched_text="",
                    confidence_score=0.80,
                    source=ReviewSource.RULE_ENGINE,
                ))
            
            if not re.search(r'(范围|内容|项目)', para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=Severity.LOW,
                    paragraph_index=idx,
                    text_snippet=para[:100] + "…" if len(para) > 100 else para,
                    description="保修范围建议明确",
                    suggestion="明确保修范围，如「免费保修范围包括...」",
                    matched_text="",
                    confidence_score=0.60,
                    source=ReviewSource.RULE_ENGINE,
                ))
    
    return issues


def _check_assignment_terms(paragraphs: list[str]) -> list[Issue]:
    """合同转让/权利义务转移条款扫描 - 新增"""
    issues = []
    
    assignment_patterns = [
        (r'(转让|转移|受让).*?(权利|义务|合同)', Severity.MEDIUM,
         "合同权利义务转让条款需明确限制条件",
         "建议明确：1. 是否允许转让；2. 转让是否需要对方同意；3. 违约责任"),
        (r'不得.*?(转让|转移)', Severity.LOW,
         "禁止转让条款已约定，建议明确违约责任",
         "建议增加违反禁止转让条款的违约责任"),
    ]
    
    for idx, para in enumerate(paragraphs, 1):
        for pattern, sev, desc, sug in assignment_patterns:
            if re.search(pattern, para):
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=sev,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description=desc,
                    suggestion=sug,
                    matched_text="",
                    confidence_score=0.65,
                    source=ReviewSource.RULE_ENGINE,
                ))
    
    return issues


def _check_illegal_patterns(paragraphs: list[str]) -> list[Issue]:
    """常见违法条款模式"""
    issues = []
    patterns = [
        (r'(押金|保证金).{0,10}不予退还', Severity.HIGH, 0.90,
         "扣押押金/保证金可能违法", "应明确退还条件和扣除标准"),
        (r'(自动|无条件)\s*放弃.{0,10}(权利|权益|索赔)', Severity.HIGH, 0.90,
         "预先放弃权利条款可能无效", "当事人依法享有的权利不能预先放弃"),
        (r'(永久|永远|无期限).{0,5}(保密|竞业|限制)', Severity.HIGH, 0.85,
         "无期限限制条款可能被认定无效", "约定合理的期限"),
        (r'(最终解释权|最终裁量权)', Severity.HIGH, 0.95,
         "「最终解释权」条款无效。合同解释权属于司法机关",
         "删除此条款，合同争议由双方协商或司法裁决"),
        (r'不得.{0,10}(起诉|诉讼|仲裁|维权)', Severity.HIGH, 0.95,
         "限制诉权条款无效。诉权是法定权利，不可通过合同排除",
         "删除此条款"),
        (r'(一经签署|合同签订后).{0,10}不得.{0,10}(撤销|反悔|解除)', Severity.MEDIUM, 0.80,
         "完全排除合同法定解除权可能无效",
         "法定解除权（《民法典》第563条）不可通过约定排除"),
        (r'(罚款|罚金)', Severity.MEDIUM, 0.75,
         "民事合同中不宜使用「罚款」「罚金」，这是行政/刑事术语",
         "改为「违约金」"),
        (r'(服从|无条件服从|绝对服从).{0,10}(安排|管理|指挥)', Severity.MEDIUM, 0.70,
         "「无条件服从」可能侵害人格尊严和合法权益",
         "改为合理的管理条款"),
    ]

    for idx, para in enumerate(paragraphs, 1):
        for pattern, sev, conf, desc, sug in patterns:
            m = re.search(pattern, para)
            if m:
                issues.append(Issue(
                    category=IssueCategory.LEGAL_RISK,
                    severity=sev,
                    paragraph_index=idx,
                    text_snippet=para[:80] + "…" if len(para) > 80 else para,
                    description=desc,
                    suggestion=sug,
                    start_offset=m.start(),
                    end_offset=m.end(),
                    matched_text=m.group(0),
                    confidence_score=conf,
                    source=ReviewSource.RULE_ENGINE,
                ))

    return issues


def check_legal(paragraphs: list[str]) -> list[Issue]:
    """运行所有法律合规检测"""
    issues = []
    issues.extend(_check_penalty_clause(paragraphs))
    issues.extend(_check_format_clause(paragraphs))
    issues.extend(_check_jurisdiction(paragraphs))
    issues.extend(_check_dispute_resolution_deep(paragraphs))
    issues.extend(_check_intellectual_property(paragraphs))
    issues.extend(_check_force_majeure(paragraphs))
    issues.extend(_check_labor_contract(paragraphs))
    issues.extend(_check_guarantee(paragraphs))
    issues.extend(_check_contract_validity(paragraphs))
    issues.extend(_check_payment_terms(paragraphs))
    issues.extend(_check_delivery_terms(paragraphs))
    issues.extend(_check_warranty_terms(paragraphs))
    issues.extend(_check_assignment_terms(paragraphs))
    issues.extend(_check_illegal_patterns(paragraphs))
    
    seen = set()
    unique_issues = []
    for issue in issues:
        key = (issue.paragraph_index, issue.category.value, issue.description[:50])
        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)
    
    return unique_issues
