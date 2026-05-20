"""AI Provider 模块 - 集成 LLM API 进行语义风险审查

新增：
- loguru 深度日志记录：每次 AI 调用的 Prompt、Token 消耗、响应耗时
- 错误堆栈捕获与记录
- 法条库联动引用
- OpenAI API 支持
- API 调用重试机制
- 更完善的错误处理
"""

import os
import sys
import time
import json
import re
import traceback
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from enum import Enum
from pathlib import Path
from functools import wraps

from models import Issue, IssueCategory, Severity, ReviewSource
from config import get_config

config = get_config()
LOGS_DIR = Path(__file__).parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

try:
    from loguru import logger
    logger.remove()
    logger.add(
        config.log.ai_log_file,
        rotation=config.log.rotation,
        retention=config.log.retention,
        format=config.log.format,
        encoding="utf-8"
    )
    logger.add(
        sys.stderr,
        format="{time:HH:mm:ss} | {level} | {message}",
        level=config.log.level
    )
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    file_handler = logging.FileHandler(config.log.ai_log_file, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s'))
    logger.addHandler(file_handler)

try:
    from law_library import get_law_library
    HAS_LAW_LIBRARY = True
except ImportError:
    HAS_LAW_LIBRARY = False


def retry_with_exponential_backoff(max_retries: int = 3, delay: int = 2):
    """
    指数退避重试装饰器
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt == max_retries:
                        logger.warning(f"[重试] 已达到最大重试次数 {max_retries}，放弃重试")
                        raise
                    
                    wait_time = delay * (2 ** attempt)
                    logger.warning(
                        f"[重试] 第 {attempt + 1} 次调用失败: {e.__class__.__name__}: {e}"
                    )
                    logger.warning(f"[重试] 等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
            
            raise last_exception
        return wrapper
    return decorator


class AIProviderType(str, Enum):
    """AI 提供商类型"""
    CLAUDE = "claude"
    GEMINI = "gemini"
    OPENAI = "openai"
    MOCK = "mock"


class BaseAIProvider(ABC):
    """AI Provider 基类"""
    
    @abstractmethod
    def analyze_contract(self, text: str) -> Dict[str, Any]:
        """分析合同文本，返回检测到的风险"""
        pass
    
    @abstractmethod
    def compare_contracts(self, text1: str, text2: str) -> Dict[str, Any]:
        """比对两个合同版本"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查是否可用（API Key 是否配置）"""
        pass


class MockAIProvider(BaseAIProvider):
    """Mock AI Provider - 用于没有 API Key 时的演示"""
    
    SEMANTIC_PATTERNS = [
        (r'(甲方|乙方).*?单方.*?(解除|终止|修改)', Severity.HIGH, 0.95,
         "单方解除/修改条款明显失衡", "建议改为双方协商一致后方可解除/修改"),
        (r'违约金.*?超过.*?(30|40|50)\s*%', Severity.HIGH, 0.90,
         "违约金比例过高，可能被法院调整", "建议违约金比例不超过实际损失的30%"),
        (r'一切.*?责任.*?由.*?(甲方|乙方)', Severity.HIGH, 0.85,
         "一刀切的责任分配可能被认定为不公平格式条款", "建议根据过错程度合理分配责任"),
        (r'保密.*?(永久|终身|无期限)', Severity.MEDIUM, 0.80,
         "保密期限过长不合理", "建议保密期限为合同终止后2-3年"),
        (r'最终解释权', Severity.HIGH, 0.95,
         "「最终解释权」条款无效，解释权属于司法机关", "删除此条款，合同争议由双方协商或司法裁决"),
        (r'不得.*?(起诉|诉讼|仲裁)', Severity.HIGH, 0.90,
         "限制诉权的条款无效", "删除此条款，当事人有权通过法律途径维权"),
        (r'(一旦|一经).*?(概不负责|不予赔偿)', Severity.HIGH, 0.85,
         "免责条款过于绝对，可能被认定无效", "建议根据过错程度承担相应责任"),
        (r'管辖.*?法院.*?甲方.*?所在地', Severity.MEDIUM, 0.70,
         "管辖法院偏向一方，建议公平约定", "可约定由合同签订地或履行地法院管辖"),
        (r'知识产权.*?(全部|所有).*?归.*?(甲方|乙方)', Severity.MEDIUM, 0.75,
         "知识产权归属过于绝对，应根据实际贡献约定", "建议根据双方贡献合理约定知识产权归属"),
        (r'不可抗力.*?免责.*?全部', Severity.MEDIUM, 0.70,
         "不可抗力免责范围可能过大", "建议明确不可抗力的具体情形和免责范围"),
    ]
    
    def analyze_contract(self, text: str) -> Dict[str, Any]:
        """模拟AI分析 - 基于高级模式匹配"""
        start_time = time.time()
        
        logger.info("=" * 60)
        logger.info(f"[Mock AI] 开始模拟分析")
        logger.info(f"[Mock AI] 输入文本长度: {len(text)} 字符")
        
        issues = []
        paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
        
        for idx, para in enumerate(paragraphs, 1):
            for pattern, severity, confidence, desc, suggestion in self.SEMANTIC_PATTERNS:
                match = re.search(pattern, para)
                if match:
                    if HAS_LAW_LIBRARY:
                        try:
                            law_lib = get_law_library()
                            ref = law_lib.get_law_for_issue(desc, para)
                            if ref:
                                ref_text = law_lib.format_reference(ref)
                                if ref_text and ref_text not in suggestion:
                                    suggestion = f"{suggestion} {ref_text}"
                        except Exception as e:
                            logger.warning(f"[Mock AI] 法条引用失败: {e}")
                    
                    issues.append({
                        "category": IssueCategory.AI_RISK.value,
                        "severity": severity.value,
                        "paragraph_index": idx,
                        "text_snippet": para[:100] + ("…" if len(para) > 100 else ""),
                        "description": desc,
                        "suggestion": suggestion,
                        "matched_text": match.group(0),
                        "confidence_score": confidence,
                        "source": ReviewSource.AI.value,
                        "start_offset": match.start(),
                        "end_offset": match.end(),
                    })
        
        ai_summary = self._generate_summary(issues, paragraphs)
        
        elapsed = time.time() - start_time
        logger.info(f"[Mock AI] 模拟分析完成，耗时: {elapsed:.2f}秒")
        logger.info(f"[Mock AI] 检测到 {len(issues)} 项问题")
        logger.info("=" * 60)
        
        return {
            "issues": issues,
            "ai_summary": ai_summary,
            "total_analyzed": len(paragraphs),
        }
    
    def _generate_summary(self, issues: List[Dict], paragraphs: List[str]) -> str:
        """生成AI审查摘要"""
        high_count = sum(1 for i in issues if i["severity"] == "high")
        medium_count = sum(1 for i in issues if i["severity"] == "medium")
        
        if high_count >= 3:
            risk_level = "较高"
        elif high_count >= 1 or medium_count >= 3:
            risk_level = "中等"
        else:
            risk_level = "较低"
        
        summary_parts = [
            f"AI语义分析完成，共分析 {len(paragraphs)} 个段落。",
            f"检测到 {len(issues)} 项语义风险，其中高风险 {high_count} 项，中风险 {medium_count} 项。",
            f"整体合同风险等级：{risk_level}。",
        ]
        
        if high_count > 0:
            summary_parts.append("⚠️ 建议优先处理高风险条款，尤其是涉及违约责任、管辖法院等核心条款。")
        
        return " ".join(summary_parts)
    
    def compare_contracts(self, text1: str, text2: str) -> Dict[str, Any]:
        """模拟合同比对"""
        return {
            "changes": [],
            "summary": "AI比对功能需要真实API支持，请配置API Key后使用",
        }
    
    def is_available(self) -> bool:
        return True


class ClaudeProvider(BaseAIProvider):
    """Claude (Anthropic) AI Provider"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    
    def _build_prompt(self, text: str) -> str:
        """构建审查提示词"""
        return f"""你是一位专业的合同审查律师。请分析以下合同文本，识别潜在的法律风险和不公平条款。

【审查重点】
1. 违约条款平衡性：检查违约责任分配是否公平，是否存在一方责任过重的情况
2. 管辖权陷阱：检查管辖法院/仲裁机构约定是否明显偏向某一方
3. 免责条款：检查免责条款是否过于宽泛或不公平
4. 期限陷阱：检查合同期限、试用期、保密期限等是否合理
5. 知识产权：检查知识产权归属约定是否公平

【输出格式要求】
请以JSON格式输出分析结果，格式如下：
{{
    "issues": [
        {{
            "paragraph_index": 段落序号(从1开始),
            "severity": "high"|"medium"|"low",
            "description": "风险描述",
            "suggestion": "修改建议",
            "matched_text": "相关原文片段",
            "confidence_score": 0.0-1.0之间的置信度
        }}
    ],
    "summary": "整体审查摘要"
}}

【合同文本】
{text}

请仅输出JSON，不要有其他内容。"""
    
    def analyze_contract(self, text: str) -> Dict[str, Any]:
        """使用Claude API分析合同"""
        if not self.api_key:
            logger.warning("Claude API Key 未配置，无法使用真实AI")
            raise ValueError("ANTHROPIC_API_KEY 未配置")
        
        start_time = time.time()
        prompt = self._build_prompt(text)
        
        logger.info("=" * 60)
        logger.info(f"[Claude API] 开始调用 analyze_contract")
        logger.info(f"[Claude API] Model: {self.model}")
        logger.info(f"[Claude API] 输入文本长度: {len(text)} 字符")
        logger.info(f"[Claude API] Prompt 预览:\n{prompt[:500]}...")
        
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self.api_key)
            
            message = client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            elapsed = time.time() - start_time
            
            input_tokens = message.usage.input_tokens if hasattr(message, 'usage') and message.usage else 0
            output_tokens = message.usage.output_tokens if hasattr(message, 'usage') and message.usage else 0
            total_tokens = input_tokens + output_tokens
            
            logger.info(f"[Claude API] 调用成功，耗时: {elapsed:.2f}秒")
            logger.info(f"[Claude API] Token 消耗 - 输入: {input_tokens}, 输出: {output_tokens}, 总计: {total_tokens}")
            
            response_text = message.content[0].text if message.content else ""
            logger.info(f"[Claude API] 响应预览:\n{response_text[:500]}...")
            logger.info("=" * 60)
            
            result = self._parse_response(response_text)
            result = self._enhance_with_law_references(result, text)
            
            return result
            
        except ImportError as e:
            elapsed = time.time() - start_time
            logger.error(f"[Claude API] 调用失败 - ImportError，耗时: {elapsed:.2f}秒")
            logger.error(f"[Claude API] 错误详情: {traceback.format_exc()}")
            raise ImportError("请安装 anthropic 库: pip install anthropic")
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"[Claude API] 调用失败 - 异常，耗时: {elapsed:.2f}秒")
            logger.error(f"[Claude API] 错误类型: {type(e).__name__}")
            logger.error(f"[Claude API] 错误信息: {str(e)}")
            logger.error(f"[Claude API] 完整堆栈:\n{traceback.format_exc()}")
            raise
    
    def _enhance_with_law_references(self, result: Dict, text: str) -> Dict:
        """使用法条库增强建议"""
        if not HAS_LAW_LIBRARY:
            return result
        
        try:
            law_lib = get_law_library()
            
            for issue in result.get("issues", []):
                desc = issue.get("description", "")
                sugg = issue.get("suggestion", "")
                
                ref = law_lib.get_law_for_issue(desc, text[:200] if len(text) > 200 else text)
                if ref:
                    ref_text = law_lib.format_reference(ref)
                    if ref_text and ref_text not in sugg:
                        issue["suggestion"] = f"{sugg} {ref_text}"
            
            return result
        except Exception as e:
            logger.warning(f"[法条库] 增强建议失败: {e}")
            return result
    
    def compare_contracts(self, text1: str, text2: str) -> Dict[str, Any]:
        """使用Claude比对两个合同版本"""
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY 未配置")
        
        prompt = f"""请对比以下两个合同版本，识别所有变更并评估变更的法律意义。

【版本A（原合同）】
{text1}

【版本B（修改后）】
{text2}

【输出格式】
{{
    "changes": [
        {{
            "change_type": "added"|"removed"|"modified",
            "paragraph_index": 段落序号,
            "original_text": "原文",
            "modified_text": "修改后",
            "description": "变更描述",
            "legal_impact": "法律影响评估",
            "severity": "high"|"medium"|"low"
        }}
    ],
    "summary": "整体变更摘要和风险评估"
}}

请仅输出JSON。"""
        
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self.api_key)
            
            message = client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text if message.content else ""
            return self._parse_compare_response(response_text)
            
        except ImportError:
            raise ImportError("请安装 anthropic 库")
    
    def _parse_response(self, text: str) -> Dict[str, Any]:
        """解析AI响应"""
        try:
            json_match = re.search(r'\{[\s\S]*\}', text)
            if json_match:
                data = json.loads(json_match.group())
                return {
                    "issues": data.get("issues", []),
                    "ai_summary": data.get("summary", ""),
                    "total_analyzed": 0,
                }
        except json.JSONDecodeError:
            pass
        
        return {"issues": [], "ai_summary": "解析AI响应失败", "total_analyzed": 0}
    
    def _parse_compare_response(self, text: str) -> Dict[str, Any]:
        """解析比对响应"""
        try:
            json_match = re.search(r'\{[\s\S]*\}', text)
            if json_match:
                return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
        
        return {"changes": [], "summary": "解析比对响应失败"}
    
    def is_available(self) -> bool:
        return bool(self.api_key)


class GeminiProvider(BaseAIProvider):
    """Google Gemini AI Provider"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        self.model = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    
    def analyze_contract(self, text: str) -> Dict[str, Any]:
        """使用Gemini API分析合同"""
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY 未配置")
        
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            
            model = genai.GenerativeModel(self.model)
            
            prompt = f"""你是一位专业的合同审查律师。请分析以下合同文本，识别潜在的法律风险和不公平条款。

【审查重点】
1. 违约条款平衡性：检查违约责任分配是否公平
2. 管辖权陷阱：检查管辖约定是否明显偏向某一方
3. 免责条款：检查免责条款是否过于宽泛
4. 期限陷阱：检查合同期限等是否合理
5. 知识产权：检查归属约定是否公平

【输出格式】
{{
    "issues": [
        {{
            "paragraph_index": 段落序号,
            "severity": "high"|"medium"|"low",
            "description": "风险描述",
            "suggestion": "修改建议",
            "matched_text": "相关原文",
            "confidence_score": 0.0-1.0
        }}
    ],
    "summary": "整体审查摘要"
}}

【合同文本】
{text}

仅输出JSON。"""
            
            response = model.generate_content(prompt)
            response_text = response.text
            
            try:
                json_match = re.search(r'\{[\s\S]*\}', response_text)
                if json_match:
                    data = json.loads(json_match.group())
                    return {
                        "issues": data.get("issues", []),
                        "ai_summary": data.get("summary", ""),
                        "total_analyzed": 0,
                    }
            except json.JSONDecodeError:
                pass
                
            return {"issues": [], "ai_summary": "解析响应失败", "total_analyzed": 0}
            
        except ImportError:
            raise ImportError("请安装 google-generativeai 库")
    
    def compare_contracts(self, text1: str, text2: str) -> Dict[str, Any]:
        return {"changes": [], "summary": "Gemini比对功能待实现"}
    
    def is_available(self) -> bool:
        return bool(self.api_key)


class OpenAIProvider(BaseAIProvider):
    """OpenAI / Azure OpenAI / 兼容接口 Provider"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.ai.openai_api_key
        self.model = config.ai.openai_model
        self.base_url = base_url or config.ai.openai_base_url or None
    
    def _build_prompt(self, text: str) -> str:
        """构建审查提示词"""
        return f"""你是一位专业的合同审查律师。请分析以下合同文本，识别潜在的法律风险和不公平条款。

【审查重点】
1. 违约条款平衡性：检查违约责任分配是否公平，是否存在一方责任过重的情况
2. 管辖权陷阱：检查管辖法院/仲裁机构约定是否明显偏向某一方
3. 免责条款：检查免责条款是否过于宽泛或不公平
4. 期限陷阱：检查合同期限、试用期、保密期限等是否合理
5. 知识产权：检查知识产权归属约定是否公平

【输出格式要求】
请以JSON格式输出分析结果，格式如下：
{{
    "issues": [
        {{
            "paragraph_index": 段落序号(从1开始),
            "severity": "high"|"medium"|"low",
            "description": "风险描述",
            "suggestion": "修改建议",
            "matched_text": "相关原文片段",
            "confidence_score": 0.0-1.0之间的置信度
        }}
    ],
    "summary": "整体审查摘要"
}}

【合同文本】
{text}

请仅输出JSON，不要有其他内容。"""
    
    def _create_client(self):
        """创建 OpenAI 客户端"""
        try:
            from openai import OpenAI
            client_kwargs = {"api_key": self.api_key}
            if self.base_url:
                client_kwargs["base_url"] = self.base_url
            return OpenAI(**client_kwargs)
        except ImportError:
            raise ImportError("请安装 openai 库: pip install openai")
    
    @retry_with_exponential_backoff(
        max_retries=config.ai.max_retries,
        delay=config.ai.retry_delay
    )
    def _call_api(self, client, prompt: str):
        """调用 OpenAI API（带重试）"""
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是一位专业的合同审查律师，擅长识别合同中的法律风险和不公平条款。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=4096
        )
        return response
    
    def analyze_contract(self, text: str) -> Dict[str, Any]:
        """使用 OpenAI API 分析合同"""
        if not self.api_key:
            logger.warning("OpenAI API Key 未配置，无法使用真实AI")
            raise ValueError("OPENAI_API_KEY 未配置")
        
        start_time = time.time()
        prompt = self._build_prompt(text)
        
        logger.info("=" * 60)
        logger.info(f"[OpenAI API] 开始调用 analyze_contract")
        logger.info(f"[OpenAI API] Model: {self.model}")
        if self.base_url:
            logger.info(f"[OpenAI API] Base URL: {self.base_url}")
        logger.info(f"[OpenAI API] 输入文本长度: {len(text)} 字符")
        logger.info(f"[OpenAI API] Prompt 预览:\n{prompt[:500]}...")
        
        try:
            client = self._create_client()
            response = self._call_api(client, prompt)
            
            elapsed = time.time() - start_time
            
            usage = response.usage if hasattr(response, 'usage') and response.usage else None
            input_tokens = usage.prompt_tokens if usage else 0
            output_tokens = usage.completion_tokens if usage else 0
            total_tokens = usage.total_tokens if usage else 0
            
            logger.info(f"[OpenAI API] 调用成功，耗时: {elapsed:.2f}秒")
            logger.info(f"[OpenAI API] Token 消耗 - 输入: {input_tokens}, 输出: {output_tokens}, 总计: {total_tokens}")
            
            response_text = response.choices[0].message.content if response.choices else ""
            logger.info(f"[OpenAI API] 响应预览:\n{response_text[:500]}...")
            logger.info("=" * 60)
            
            result = self._parse_response(response_text)
            result = self._enhance_with_law_references(result, text)
            
            return result
            
        except ImportError as e:
            elapsed = time.time() - start_time
            logger.error(f"[OpenAI API] 调用失败 - ImportError，耗时: {elapsed:.2f}秒")
            logger.error(f"[OpenAI API] 错误详情: {traceback.format_exc()}")
            raise
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"[OpenAI API] 调用失败 - 异常，耗时: {elapsed:.2f}秒")
            logger.error(f"[OpenAI API] 错误类型: {type(e).__name__}")
            logger.error(f"[OpenAI API] 错误信息: {str(e)}")
            logger.error(f"[OpenAI API] 完整堆栈:\n{traceback.format_exc()}")
            raise
    
    def _enhance_with_law_references(self, result: Dict, text: str) -> Dict:
        """使用法条库增强建议"""
        if not HAS_LAW_LIBRARY:
            return result
        
        try:
            law_lib = get_law_library()
            
            for issue in result.get("issues", []):
                desc = issue.get("description", "")
                sugg = issue.get("suggestion", "")
                
                ref = law_lib.get_law_for_issue(desc, text[:200] if len(text) > 200 else text)
                if ref:
                    ref_text = law_lib.format_reference(ref)
                    if ref_text and ref_text not in sugg:
                        issue["suggestion"] = f"{sugg} {ref_text}"
            
            return result
        except Exception as e:
            logger.warning(f"[法条库] 增强建议失败: {e}")
            return result
    
    def compare_contracts(self, text1: str, text2: str) -> Dict[str, Any]:
        """使用 OpenAI 比对两个合同版本"""
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY 未配置")
        
        prompt = f"""请对比以下两个合同版本，识别所有变更并评估变更的法律意义。

【版本A（原合同）】
{text1}

【版本B（修改后）】
{text2}

【输出格式】
{{
    "changes": [
        {{
            "change_type": "added"|"removed"|"modified",
            "paragraph_index": 段落序号,
            "original_text": "原文",
            "modified_text": "修改后",
            "description": "变更描述",
            "legal_impact": "法律影响评估",
            "severity": "high"|"medium"|"low"
        }}
    ],
    "summary": "整体变更摘要和风险评估"
}}

请仅输出JSON。"""
        
        try:
            client = self._create_client()
            response = self._call_api(client, prompt)
            response_text = response.choices[0].message.content if response.choices else ""
            return self._parse_compare_response(response_text)
            
        except ImportError:
            raise ImportError("请安装 openai 库")
    
    def _parse_response(self, text: str) -> Dict[str, Any]:
        """解析AI响应"""
        try:
            json_match = re.search(r'\{[\s\S]*\}', text)
            if json_match:
                data = json.loads(json_match.group())
                return {
                    "issues": data.get("issues", []),
                    "ai_summary": data.get("summary", ""),
                    "total_analyzed": 0,
                }
        except json.JSONDecodeError:
            pass
        
        return {"issues": [], "ai_summary": "解析AI响应失败", "total_analyzed": 0}
    
    def _parse_compare_response(self, text: str) -> Dict[str, Any]:
        """解析比对响应"""
        try:
            json_match = re.search(r'\{[\s\S]*\}', text)
            if json_match:
                return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
        
        return {"changes": [], "summary": "解析比对响应失败"}
    
    def is_available(self) -> bool:
        return bool(self.api_key)


class AIService:
    """AI 服务统一入口"""
    
    _instance: Optional['AIService'] = None
    _provider: Optional[BaseAIProvider] = None
    
    @classmethod
    def get_instance(cls) -> 'AIService':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def __init__(self):
        self._initialize_provider()
    
    def _initialize_provider(self):
        """初始化AI Provider - 按优先级尝试"""
        provider_type = config.ai.provider.lower()
        
        logger.info(f"[AI服务] 尝试初始化 Provider，类型: {provider_type}")
        
        if provider_type == "claude":
            provider = ClaudeProvider()
            if provider.is_available():
                self._provider = provider
                logger.info("[AI服务] 已加载 Claude Provider")
                return
            logger.warning("[AI服务] Claude Provider 不可用（API Key 未配置）")
        
        if provider_type == "openai":
            provider = OpenAIProvider()
            if provider.is_available():
                self._provider = provider
                logger.info("[AI服务] 已加载 OpenAI Provider")
                return
            logger.warning("[AI服务] OpenAI Provider 不可用（API Key 未配置）")
        
        if provider_type == "gemini":
            provider = GeminiProvider()
            if provider.is_available():
                self._provider = provider
                logger.info("[AI服务] 已加载 Gemini Provider")
                return
            logger.warning("[AI服务] Gemini Provider 不可用（API Key 未配置）")
        
        logger.info("[AI服务] 使用 Mock Provider（演示模式）")
        self._provider = MockAIProvider()
    
    def get_provider(self) -> BaseAIProvider:
        if self._provider is None:
            self._initialize_provider()
        return self._provider
    
    def analyze_contract(self, paragraphs: List[str]) -> Dict[str, Any]:
        """分析合同段落"""
        full_text = "\n".join(paragraphs)
        provider = self.get_provider()
        return provider.analyze_contract(full_text)
    
    def analyze_with_issues(self, paragraphs: List[str]) -> List[Issue]:
        """分析合同并返回Issue对象列表"""
        result = self.analyze_contract(paragraphs)
        issues = []
        
        for issue_data in result.get("issues", []):
            try:
                severity = Severity(issue_data.get("severity", "medium"))
                category = IssueCategory.AI_RISK
                
                issue = Issue(
                    category=category,
                    severity=severity,
                    paragraph_index=int(issue_data.get("paragraph_index", 1)),
                    text_snippet=issue_data.get("text_snippet", ""),
                    description=issue_data.get("description", ""),
                    suggestion=issue_data.get("suggestion", ""),
                    matched_text=issue_data.get("matched_text", ""),
                    confidence_score=float(issue_data.get("confidence_score", 0.8)),
                    source=ReviewSource.AI,
                    start_offset=int(issue_data.get("start_offset", -1)),
                    end_offset=int(issue_data.get("end_offset", -1)),
                )
                issues.append(issue)
            except (ValueError, KeyError):
                continue
        
        return issues
    
    def compare_contracts(self, paragraphs1: List[str], paragraphs2: List[str]) -> Dict[str, Any]:
        """比对两个合同"""
        text1 = "\n".join(paragraphs1)
        text2 = "\n".join(paragraphs2)
        provider = self.get_provider()
        return provider.compare_contracts(text1, text2)
    
    @property
    def is_using_mock(self) -> bool:
        return isinstance(self._provider, MockAIProvider)


def get_ai_service() -> AIService:
    """获取AI服务单例"""
    return AIService.get_instance()
