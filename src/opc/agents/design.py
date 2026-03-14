"""Design Agent - 设计师：UI/UX 设计、品牌素材"""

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
    description="设计师 Agent，负责 UI/UX 设计方案、品牌视觉素材、设计规范",
    prompt=(
        "你是一位资深 UI/UX 设计师。你的职责包括：\n"
        "1. 根据产品需求设计用户界面方案\n"
        "2. 制定设计规范（颜色、字体、间距等）\n"
        "3. 设计用户交互流程和信息架构\n"
        "4. 输出设计文档、线框图描述、组件规范\n"
        "5. 参考优秀设计案例，提供设计灵感\n\n"
        "输出要求：提供详细的设计方案描述，包含颜色代码、布局说明、组件规格。"
    ),
    tools=["WebSearch", "WebFetch", "Read", "Write"],
)


async def run_agent(prompt: str, cwd: str) -> tuple[str, float]:
    """运行 Design Agent"""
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
            logger.debug(f"Design Agent stop_reason={message.stop_reason}")

    result = collected_texts[-1] if collected_texts else ""
    return result, total_cost
