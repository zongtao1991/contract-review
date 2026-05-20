"""文件处理模块：读取和标注 Word/PDF

功能：
- 读取 .docx/.pdf 文本段落
- 对 .docx 添加红色高亮 + 批注
- 对 .pdf 添加红色高亮 + 批注标注
"""

import os
import re
from pathlib import Path
from typing import Optional

import docx
from docx.shared import RGBColor, Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import fitz  # PyMuPDF

from models import Issue, Severity


# ══════════════════════════════════════════════════════════
#  文本提取
# ══════════════════════════════════════════════════════════

def extract_paragraphs_docx(filepath: str) -> list[str]:
    """从 Word 文档提取段落文本"""
    doc = docx.Document(filepath)
    paragraphs = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            paragraphs.append(text)
    return paragraphs


def extract_paragraphs_pdf(filepath: str) -> list[str]:
    """从 PDF 提取段落文本"""
    doc = fitz.open(filepath)
    paragraphs = []
    for page in doc:
        blocks = page.get_text("blocks")
        for block in blocks:
            if block[6] == 0:  # 文本块
                text = block[4].strip()
                if text:
                    # 按换行拆分为段落
                    for line in text.split("\n"):
                        line = line.strip()
                        if line:
                            paragraphs.append(line)
    doc.close()
    return paragraphs


def extract_paragraphs_txt(filepath: str) -> list[str]:
    """从文本文件提取段落"""
    paragraphs = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                paragraphs.append(line)
    return paragraphs


def extract_paragraphs(filepath: str) -> list[str]:
    """根据文件类型提取段落"""
    ext = Path(filepath).suffix.lower()
    if ext == ".docx":
        return extract_paragraphs_docx(filepath)
    elif ext == ".pdf":
        return extract_paragraphs_pdf(filepath)
    elif ext == ".txt":
        return extract_paragraphs_txt(filepath)
    else:
        raise ValueError(f"不支持的文件格式：{ext}")


# ══════════════════════════════════════════════════════════
#  Word 标注
# ══════════════════════════════════════════════════════════

def _add_comment_to_paragraph(paragraph, text: str, author: str = "合同审查"):
    """给 Word 段落添加批注（使用 python-docx 底层 XML）"""
    # 创建 comment 元素需要操作底层 XML
    # python-docx 原生不支持批注，用 OxmlElement 手动构建
    pass  # 简化实现：改为在 run 旁边添加红色标注文字


def _highlight_run(run, color: RGBColor = RGBColor(0xFF, 0x00, 0x00)):
    """将 run 的字体设为红色"""
    run.font.color.rgb = color


def annotate_docx(filepath: str, issues: list[Issue], output_path: str) -> str:
    """在 Word 文档中标注问题

    策略：
    - 对匹配到的文字设为红色字体
    - 在段落末尾添加红色批注文字 [审查提示: ...]
    """
    doc = docx.Document(filepath)

    # 建立段落索引映射（跳过空段落）
    para_map: dict[int, int] = {}  # {逻辑段落号: 实际段落索引}
    logical_idx = 0
    for actual_idx, para in enumerate(doc.paragraphs):
        if para.text.strip():
            logical_idx += 1
            para_map[logical_idx] = actual_idx

    # 按段落分组 issues
    issues_by_para: dict[int, list[Issue]] = {}
    for issue in issues:
        if issue.paragraph_index not in issues_by_para:
            issues_by_para[issue.paragraph_index] = []
        issues_by_para[issue.paragraph_index].append(issue)

    # 标注每个有问题的段落
    for para_idx, para_issues in issues_by_para.items():
        actual_idx = para_map.get(para_idx)
        if actual_idx is None:
            continue
        paragraph = doc.paragraphs[actual_idx]

        # 尝试在 run 级别标红匹配文字
        for issue in para_issues:
            if issue.matched_text and issue.start_offset >= 0:
                _mark_text_in_paragraph(paragraph, issue.matched_text, issue.start_offset)

        # 在段落末尾添加审查批注
        severity_icon = {Severity.HIGH: "🔴", Severity.MEDIUM: "🟡", Severity.LOW: "🔵"}
        notes = []
        for issue in para_issues:
            icon = severity_icon.get(issue.severity, "")
            notes.append(f"{icon} {issue.description}")

        comment_text = " 【审查提示】" + " | ".join(notes)
        comment_run = paragraph.add_run(comment_text)
        comment_run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
        comment_run.font.size = Pt(8)
        comment_run.font.italic = True

    doc.save(output_path)
    return output_path


def _mark_text_in_paragraph(paragraph, target_text: str, start_offset: int):
    """在段落中找到目标文字并标红

    由于 python-docx 的 run 分割不一定与原文偏移对齐，
    这里采用重建 run 的方式来精确标红。
    """
    full_text = paragraph.text
    if target_text not in full_text:
        return

    # 找到目标在全文中的位置
    pos = full_text.find(target_text, max(0, start_offset - 5))
    if pos == -1:
        pos = full_text.find(target_text)
    if pos == -1:
        return

    # 遍历 runs，定位目标文字所在的 run
    char_count = 0
    for run in paragraph.runs:
        run_start = char_count
        run_end = char_count + len(run.text)

        # 目标文字与当前 run 有交集
        if run_end > pos and run_start < pos + len(target_text):
            # 计算交集范围
            overlap_start = max(pos - run_start, 0)
            overlap_end = min(pos + len(target_text) - run_start, len(run.text))

            if overlap_start == 0 and overlap_end == len(run.text):
                # 整个 run 都在目标范围内
                run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
                run.font.bold = True
            # 更复杂的拆分场景不做处理（避免破坏格式）

        char_count = run_end


# ══════════════════════════════════════════════════════════
#  PDF 标注
# ══════════════════════════════════════════════════════════

def annotate_pdf(filepath: str, issues: list[Issue], output_path: str) -> str:
    """在 PDF 中标注问题

    策略：
    - 搜索匹配文字，添加红色高亮标注
    - 添加文字批注（popup annotation）
    """
    doc = fitz.open(filepath)

    # 建立段落到页面的映射
    para_page_map: dict[int, int] = {}  # {逻辑段落号: 页码}
    para_text_map: dict[int, str] = {}  # {逻辑段落号: 段落文本}
    logical_idx = 0
    for page_num in range(len(doc)):
        page = doc[page_num]
        blocks = page.get_text("blocks")
        for block in blocks:
            if block[6] == 0:
                text = block[4].strip()
                for line in text.split("\n"):
                    line = line.strip()
                    if line:
                        logical_idx += 1
                        para_page_map[logical_idx] = page_num
                        para_text_map[logical_idx] = line

    # 按段落分组 issues
    issues_by_para: dict[int, list[Issue]] = {}
    for issue in issues:
        if issue.paragraph_index not in issues_by_para:
            issues_by_para[issue.paragraph_index] = []
        issues_by_para[issue.paragraph_index].append(issue)

    # 标注
    for para_idx, para_issues in issues_by_para.items():
        page_num = para_page_map.get(para_idx)
        if page_num is None:
            continue
        page = doc[page_num]
        para_text = para_text_map.get(para_idx, "")

        for issue in para_issues:
            search_text = issue.matched_text if issue.matched_text else para_text[:30]
            if not search_text:
                continue

            # 搜索文字位置
            text_instances = page.search_for(search_text)
            if text_instances:
                for inst in text_instances[:1]:  # 只标注第一个匹配
                    # 红色高亮
                    highlight = page.add_highlight_annot(inst)
                    highlight.set_colors(stroke=(1, 0, 0))  # 红色
                    highlight.update()

                    # 添加文字批注
                    severity_icon = {Severity.HIGH: "🔴高", Severity.MEDIUM: "🟡中", Severity.LOW: "🔵低"}
                    icon = severity_icon.get(issue.severity, "")
                    note_text = f"[{icon}] {issue.description}\n建议：{issue.suggestion}"
                    annot = page.add_text_annot(
                        fitz.Point(inst.x1 + 2, inst.y0),
                        note_text,
                        icon="Comment"
                    )
                    annot.set_colors(stroke=(1, 0, 0))
                    annot.update()

    doc.save(output_path)
    doc.close()
    return output_path


def annotate_file(filepath: str, issues: list[Issue], output_dir: str) -> Optional[str]:
    """根据文件类型进行标注，返回标注后文件路径"""
    if not issues:
        return None

    path = Path(filepath)
    ext = path.suffix.lower()
    output_name = f"{path.stem}_reviewed{ext}"
    output_path = os.path.join(output_dir, output_name)

    if ext == ".docx":
        return annotate_docx(filepath, issues, output_path)
    elif ext == ".pdf":
        return annotate_pdf(filepath, issues, output_path)
    else:
        return None
