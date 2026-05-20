"""报告导出模块

功能：
1. 将审查结果导出为 PDF 格式
2. 将审查结果导出为 DOCX 格式
3. 包含：审查摘要、风险列表、关键要素表格
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any, List

import docx
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


class ReportExporter:
    """报告导出器"""
    
    def __init__(self):
        pass
    
    def export_docx(self, result_data: Dict, output_path: str) -> str:
        """导出为 DOCX 格式报告"""
        doc = docx.Document()
        
        title = doc.add_heading('合同审查报告', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        doc.add_paragraph()
        info_para = doc.add_paragraph()
        info_para.add_run(f'文件名：').bold = True
        info_para.add_run(result_data.get('filename', '未知'))
        info_para.add_run('    ')
        info_para.add_run(f'审查时间：').bold = True
        from datetime import datetime
        info_para.add_run(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        
        summary = result_data.get('summary', {})
        
        doc.add_heading('审查摘要', level=1)
        
        risk_badge = summary.get('risk_rating', '无明显风险')
        compliance_index = summary.get('compliance_index', 100)
        
        table = doc.add_table(rows=3, cols=4)
        table.style = 'Table Grid'
        
        headers = ['风险评级', '合规指数', '高风险', '中风险']
        values = [
            risk_badge,
            f'{compliance_index:.1f}',
            str(summary.get('high', 0)),
            str(summary.get('medium', 0)),
        ]
        for i, h in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = h
            for para in cell.paragraphs:
                for run in para.runs:
                    run.bold = True
        
        for i, v in enumerate(values):
            table.rows[1].cells[i].text = str(v)
        
        more_headers = ['低风险', '文字错误', '模糊表述', '法律风险']
        more_values = [
            str(summary.get('low', 0)),
            str(summary.get('text_errors', 0)),
            str(summary.get('ambiguities', 0)),
            str(summary.get('legal_risks', 0)),
        ]
        for i, h in enumerate(more_headers):
            cell = table.rows[2].cells[i]
            cell.text = h
            for para in cell.paragraphs:
                for run in para.runs:
                    run.bold = True
        
        for i, v in enumerate(more_values):
            table.rows[2].cells[i].text = str(v)
        
        ai_summary = summary.get('ai_summary')
        if ai_summary:
            doc.add_heading('AI 分析摘要', level=2)
            ai_para = doc.add_paragraph(ai_summary)
        
        elements = result_data.get('elements', {})
        if elements:
            doc.add_heading('关键要素摘要', level=2)
            self._add_elements_table(doc, elements)
        
        issues = result_data.get('issues', [])
        if issues:
            doc.add_heading('问题列表', level=1)
            
            issues_by_severity = {
                'high': [],
                'medium': [],
                'low': []
            }
            for issue in issues:
                sev = issue.get('severity', 'low')
                issues_by_severity[sev].append(issue)
            
            for sev_name, sev_label in [('high', '高风险'), ('medium', '中风险'), ('low', '低风险')]:
                sev_issues = issues_by_severity[sev_name]
                if sev_issues:
                    doc.add_heading(f'{sev_label}问题 ({len(sev_issues)} 项)', level=2)
                    for i, issue in enumerate(sev_issues, 1):
                        self._add_issue_to_doc(doc, i, issue)
        
        template_info = result_data.get('template_info', {})
        if template_info:
            doc.add_heading('范本比对结果', level=1)
            deviations = template_info.get('deviations', [])
            if deviations:
                doc.add_paragraph(f'与标准范本比对，共发现 {len(deviations)} 处偏离：')
                for j, dev in enumerate(deviations, 1):
                    dev_para = doc.add_paragraph()
                    dev_para.add_run(f'{j}. {dev.get("clause_name", "")}：').bold = True
                    dev_para.add_run(dev.get('description', ''))
            else:
                doc.add_paragraph('未发现与标准范本的重大偏离。')
        
        doc.add_paragraph()
        footer_para = doc.add_paragraph()
        footer_para.add_run('本报告由合同审查平台自动生成，仅供参考，不构成法律意见。')
        footer_para.runs[0].font.size = Pt(9)
        footer_para.runs[0].font.color.rgb = RGBColor(0x80, 0x80, 0x80)
        
        doc.save(output_path)
        return output_path
    
    def _add_elements_table(self, doc, elements: Dict):
        """添加要素表格"""
        rows = []
        
        mapping = {
            'party_a': '甲方',
            'party_b': '乙方',
            'contract_amount': '合同金额',
            'start_date': '开始日期',
            'end_date': '结束日期',
            'contract_term': '合同期限',
            'dispute_resolution': '争议解决',
            'governing_law': '适用法律',
            'contract_type': '合同类型',
            'project_name': '项目名称',
        }
        
        for key, label in mapping.items():
            elem = elements.get(key)
            if elem and isinstance(elem, dict) and elem.get('value'):
                rows.append((label, elem.get('value', '')))
        
        if rows:
            table = doc.add_table(rows=len(rows), cols=2)
            table.style = 'Table Grid'
            
            for i, (label, value) in enumerate(rows):
                cell = table.rows[i].cells[0]
                cell.text = label
                for para in cell.paragraphs:
                    for run in para.runs:
                        run.bold = True
                table.rows[i].cells[1].text = str(value)
    
    def _add_issue_to_doc(self, doc, index: int, issue: Dict):
        """添加单个问题到文档"""
        para = doc.add_paragraph()
        para.add_run(f'【问题 {index}】').bold = True
        
        location = issue.get('paragraph_index', 0)
        if location > 0:
            para.add_run(f' (第 {location} 段)')
        
        category = issue.get('category_label', issue.get('category', ''))
        if category:
            para.add_run(f' [{category}]')
        
        source = issue.get('source', '')
        if source == 'ai':
            para.add_run(' [AI分析]')
        elif source == 'rule_engine':
            para.add_run(' [规则引擎]')
        
        confidence = issue.get('confidence_score')
        if confidence is not None:
            para.add_run(f' (置信度: {confidence:.0%})')
        
        snippet = issue.get('text_snippet', '')
        if snippet:
            snippet_para = doc.add_paragraph()
            snippet_para.add_run('原文片段：').italic = True
            snippet_para.add_run(snippet)
        
        desc = issue.get('description', '')
        if desc:
            desc_para = doc.add_paragraph()
            desc_para.add_run('问题描述：').bold = True
            desc_para.add_run(desc)
        
        suggestion = issue.get('suggestion', '')
        if suggestion:
            sugg_para = doc.add_paragraph()
            sugg_para.add_run('修改建议：').bold = True
            sugg_para.add_run(suggestion)
        
        doc.add_paragraph()
    
    def export_pdf(self, result_data: Dict, output_path: str) -> str:
        """导出为 PDF 格式报告
        
        先导出为 DOCX，然后转换为 PDF（需要系统支持）
        """
        temp_docx = output_path.replace('.pdf', '_temp.docx')
        self.export_docx(result_data, temp_docx)
        
        try:
            try:
                import subprocess
                import platform
                
                if platform.system() == 'Windows':
                    try:
                        import comtypes.client
                        
                        word = comtypes.client.CreateObject('Word.Application')
                        word.Visible = False
                        
                        docx_abspath = os.path.abspath(temp_docx)
                        pdf_abspath = os.path.abspath(output_path)
                        
                        doc = word.Documents.Open(docx_abspath)
                        doc.SaveAs(pdf_abspath, FileFormat=17)
                        doc.Close()
                        word.Quit()
                        
                        if os.path.exists(temp_docx):
                            os.remove(temp_docx)
                        return output_path
                    except Exception:
                        pass
                
                try:
                    from docx2pdf import convert
                    convert(temp_docx, output_path)
                    if os.path.exists(temp_docx):
                        os.remove(temp_docx)
                    return output_path
                except ImportError:
                    pass
            except Exception:
                pass
            
            if os.path.exists(temp_docx):
                new_path = output_path.replace('.pdf', '.docx')
                os.rename(temp_docx, new_path)
                return new_path
            
            return temp_docx
            
        except Exception:
            return temp_docx


def export_report(result_data: Dict, output_path: str, format_type: str = 'docx') -> str:
    """导出报告的便捷函数"""
    exporter = ReportExporter()
    
    if format_type.lower() == 'pdf':
        return exporter.export_pdf(result_data, output_path)
    else:
        return exporter.export_docx(result_data, output_path)
