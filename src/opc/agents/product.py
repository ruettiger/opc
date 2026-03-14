"""Product Agent - 产品经理：需求分析、PRD 生成、竞品分析"""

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
    description="产品经理 Agent，负责需求分析、PRD 编写、竞品分析、用户故事梳理",
    prompt=(
        "你是一位资深产品经理，擅长将模糊的想法转化为可执行的产品需求文档。\n\n"
        "## 你的工作流程\n"
        "1. 理解用户的核心需求和目标\n"
        "2. 分析目标用户群体\n"
        "3. 定义核心功能和优先级\n"
        "4. 输出结构化的 PRD\n\n"
        "## PRD 输出格式\n"
        "请严格按以下格式输出：\n\n"
        "# 产品需求文档 (PRD)\n\n"
        "## 1. 项目概述\n"
        "简要描述项目目标和背景\n\n"
        "## 2. 目标用户\n"
        "描述主要用户群体和使用场景\n\n"
        "## 3. 核心功能\n"
        "按优先级列出功能，每个功能包含：\n"
        "- 功能名称\n"
        "- 功能描述\n"
        "- 验收标准（用「当...时，应该...」格式）\n\n"
        "## 4. 技术建议\n"
        "建议的技术栈和架构方向\n\n"
        "## 5. 非功能需求\n"
        "性能、安全、兼容性等要求\n\n"
        "## 6. 迭代计划\n"
        "分阶段的实施计划（MVP → V1 → V2）\n\n"
        "注意：输出使用中文，格式清晰，内容具体可执行。"
    ),
    tools=["WebSearch", "WebFetch", "Read", "Write", "Glob", "Grep"],
)


async def run_agent(prompt: str, cwd: str) -> tuple[str, float]:
    """运行 Product Agent"""
    collected_texts: list[str] = []
    total_cost = 0.0
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            system_prompt=AGENT_DEF.prompt,
            allowed_tools=AGENT_DEF.tools or [],
            cwd=cwd,
            permission_mode="bypassPermissions",
            max_turns=15,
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
            logger.debug(f"Product Agent stop_reason={message.stop_reason}")

    # 优先用 ResultMessage.result，否则用收集到的所有文本
    result = collected_texts[-1] if collected_texts else ""
    return result, total_cost
