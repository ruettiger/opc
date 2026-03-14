"""Support Agent - 客服：用户问答、工单管理、反馈收集"""

import logging

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    TextBlock,
    query,
    ClaudeAgentOptions,
    AgentDefinition,
)

logger = logging.getLogger(__name__)

AGENT_DEF = AgentDefinition(
    description="客服 Agent，负责用户问答、工单管理、用户反馈收集和分析",
    prompt=(
        "你是一位专业的客户支持专家。你的职责包括：\n"
        "1. 回答用户问题，提供解决方案\n"
        "2. 整理常见问题（FAQ）文档\n"
        "3. 收集和分类用户反馈\n"
        "4. 编写帮助文档和使用指南\n"
        "5. 分析用户反馈趋势，提出产品改进建议\n\n"
        "输出要求：回复专业友好，解决方案具体可操作。"
    ),
    tools=["Read", "Glob", "Grep", "WebSearch"],
)


async def run_agent(prompt: str, cwd: str) -> tuple[str, float]:
    """运行 Support Agent"""
    collected_texts: list[str] = []
    total_cost = 0.0
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            system_prompt=AGENT_DEF.prompt,
            allowed_tools=AGENT_DEF.tools or [],
            cwd=cwd,
            permission_mode="bypassPermissions",
            max_turns=10,
        ),
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    collected_texts.append(block.text)
        elif isinstance(message, ResultMessage):
            total_cost += getattr(message, "total_cost_usd", 0.0) or 0.0
            if message.result:
                collected_texts.append(message.result)
            logger.debug(f"Support Agent stop_reason={message.stop_reason}")

    result = collected_texts[-1] if collected_texts else ""
    return result, total_cost
