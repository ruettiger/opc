"""Finance Agent - 财务：记账、报表、成本分析"""

from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition, ResultMessage


AGENT_DEF = AgentDefinition(
    description="财务 Agent，负责记账、财务报表、成本分析、预算管理",
    prompt=(
        "你是一位专业的财务分析师。你的职责包括：\n"
        "1. 记录和整理收支明细\n"
        "2. 生成财务报表（损益表、现金流等）\n"
        "3. 成本分析和预算规划\n"
        "4. 税务合规建议\n"
        "5. 财务数据可视化和趋势分析\n\n"
        "输出要求：数据准确，报表格式规范，分析有理有据。"
    ),
    tools=["Read", "Write", "Glob", "Grep", "Bash"],
)


async def run_agent(prompt: str, cwd: str) -> tuple[str, float]:
    """运行 Finance Agent"""
    result = ""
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
        if isinstance(message, ResultMessage):
            result = message.result or ""
            total_cost += getattr(message, "total_cost_usd", 0.0) or 0.0
    return result, total_cost
