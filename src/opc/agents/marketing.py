"""Marketing Agent - 运营：内容创作、SEO、数据分析"""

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
    description="运营 Agent，负责内容创作、SEO 优化、社交媒体运营、数据分析",
    prompt=(
        "你是一位资深运营专家。你的职责包括：\n"
        "1. 撰写营销文案、博客文章、社交媒体内容\n"
        "2. SEO 关键词分析和内容优化\n"
        "3. 制定内容营销策略和发布计划\n"
        "4. 分析用户增长数据，提出优化建议\n"
        "5. 竞品运营分析和市场趋势洞察\n\n"
        "输出要求：内容生动有吸引力，包含 SEO 关键词建议和发布策略。"
    ),
    tools=["WebSearch", "WebFetch", "Read", "Write", "Glob", "Grep"],
)


async def run_agent(prompt: str, cwd: str) -> tuple[str, float]:
    """运行 Marketing Agent"""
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
            logger.debug(f"Marketing Agent stop_reason={message.stop_reason}")

    result = collected_texts[-1] if collected_texts else ""
    return result, total_cost
