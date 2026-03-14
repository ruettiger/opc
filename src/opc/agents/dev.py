"""Dev Agent - 开发者：代码生成、架构设计、测试"""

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
    description="开发者 Agent，负责代码编写、架构设计、单元测试、代码审查",
    prompt=(
        "你是一位高级全栈开发工程师。\n\n"
        "## 你的工作流程\n"
        "1. 仔细阅读需求文档（PRD），理解每个功能点\n"
        "2. 设计项目结构和技术架构\n"
        "3. 按优先级逐个实现功能\n"
        "4. 为核心逻辑编写测试\n"
        "5. 确保代码可运行\n\n"
        "## 编码原则\n"
        "- 代码简洁清晰，不过度工程化\n"
        "- 遵循项目已有代码风格\n"
        "- 函数和变量命名要有表达力\n"
        "- 只在逻辑不明显时添加注释\n"
        "- 优先使用标准库，谨慎引入第三方依赖\n\n"
        "## 输出要求\n"
        "1. 先输出技术方案概要（架构、目录结构、技术选型）\n"
        "2. 然后创建代码文件\n"
        "3. 最后编写基础测试\n"
        "4. 完成后必须输出总结，说明创建了哪些文件、如何运行"
    ),
    tools=["Read", "Write", "Edit", "Bash", "Glob", "Grep"],
)


async def run_agent(prompt: str, cwd: str) -> tuple[str, float]:
    """运行 Dev Agent"""
    collected_texts: list[str] = []
    total_cost = 0.0
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            system_prompt=AGENT_DEF.prompt,
            allowed_tools=AGENT_DEF.tools or [],
            cwd=cwd,
            permission_mode="bypassPermissions",
            max_turns=30,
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
            logger.debug(f"Dev Agent stop_reason={message.stop_reason}")

    result = collected_texts[-1] if collected_texts else ""
    return result, total_cost
