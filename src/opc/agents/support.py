"""Support Agent - 客服：用户问答、工单管理、反馈收集"""

from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition, ResultMessage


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
