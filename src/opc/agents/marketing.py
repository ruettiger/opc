"""Marketing Agent - 运营：内容创作、SEO、数据分析"""

from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition, ResultMessage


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
