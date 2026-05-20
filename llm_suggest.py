"""LLM 建议增强模块

用大模型为规则引擎检测到的问题生成上下文相关的修改建议，
替代静态模板，使每条建议更具体、可操作。

批量处理以减少 API 调用次数。
"""

import os
import json
import logging
from typing import Optional

import httpx

from models import Issue, IssueCategory

logger = logging.getLogger(__name__)

# ── 配置 ──────────────────────────────────────────
DASHSCOPE_KEY = os.getenv("QWEN_API_KEY", "")
DASHSCOPE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
MODEL = "qwen-plus"  # qwen-plus 性价比高；qwen-max 效果最好
MAX_BATCH = 20       # 单次请求最多处理的问题数
TIMEOUT = 30         # 请求超时秒数

# 不用 LLM 的分类（文字错误已有明确修改，不需要增强）
SKIP_CATEGORIES = {IssueCategory.TEXT_ERROR}

SYSTEM_PROMPT = """你是合同审查专家。针对以下规则引擎检测到的合同问题，请为每个问题生成一条具体、可操作的修改建议。

要求：
1. 建议必须结合原文上下文，给出具体修改方向（不是泛泛而谈）
2. 语言简洁，20-50字以内
3. 如果涉及法律条款，引用具体法条
4. 输出JSON数组，每个元素 {"idx": 序号, "suggestion": "建议内容"}

示例输入：模糊表述「及时」无具体时限，原文："乙方应及时完成交付"
示例输出：{"idx": 0, "suggestion": "建议改为「乙方应在收到甲方通知后5个工作日内完成交付」，明确起算点和具体天数"}"""


def _build_user_prompt(issues: list[Issue]) -> str:
    """构建用户提示词"""
    lines = ["请为以下合同问题生成修改建议：\n"]
    for i, issue in enumerate(issues):
        lines.append(
            f"[{i}] 类别：{issue.category.value} | "
            f"严重度：{issue.severity.value} | "
            f"段落：第{issue.paragraph_index}段 | "
            f"匹配：「{issue.matched_text}」 | "
            f"描述：{issue.description} | "
            f"原文：{issue.text_snippet}"
        )
    return "\n".join(lines)


def _call_llm(prompt: str) -> Optional[list[dict]]:
    """调用通义千问 API"""
    if not DASHSCOPE_KEY:
        logger.warning("QWEN_API_KEY 未设置，跳过 LLM 建议增强")
        return None

    headers = {
        "Authorization": f"Bearer {DASHSCOPE_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 2000,
    }

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.post(DASHSCOPE_URL, json=payload, headers=headers)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            # 提取 JSON 数组
            start = content.find("[")
            end = content.rfind("]") + 1
            if start == -1 or end == 0:
                logger.warning("LLM 返回格式异常: %s", content[:200])
                return None
            return json.loads(content[start:end])
    except Exception as e:
        logger.error("LLM 调用失败: %s", e)
        return None


def enrich_suggestions(issues: list[Issue]) -> list[Issue]:
    """用 LLM 增强问题建议（原地修改）

    跳过文字错误类（已有明确修改方案）。
    按 MAX_BATCH 分批处理。
    """
    # 筛选需要增强的问题
    to_enhance = [(i, issue) for i, issue in enumerate(issues) if issue.category not in SKIP_CATEGORIES]

    if not to_enhance:
        return issues

    # 分批处理
    for batch_start in range(0, len(to_enhance), MAX_BATCH):
        batch = to_enhance[batch_start:batch_start + MAX_BATCH]
        batch_issues = [item[1] for item in batch]
        batch_indices = [item[0] for item in batch]

        prompt = _build_user_prompt(batch_issues)
        results = _call_llm(prompt)

        if not results:
            continue

        # 应用 LLM 建议
        for result in results:
            idx = result.get("idx", -1)
            suggestion = result.get("suggestion", "")
            if 0 <= idx < len(batch_indices) and suggestion:
                real_idx = batch_indices[idx]
                issues[real_idx].suggestion = suggestion

    return issues
