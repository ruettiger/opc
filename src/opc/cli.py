"""OPC CLI 入口"""

import asyncio
import logging

import click

from opc.config import LOG_LEVEL
from opc.orchestrator.agent import Orchestrator
from opc.orchestrator.scheduler import TaskStatus


@click.group()
def main():
    """OPC - One Person Company AI Agent 系统"""
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def _on_progress(message: str) -> None:
    """进度回调：在 CLI 中打印进度信息"""
    click.echo(click.style(f"  ⟳ {message}", fg="cyan"))


def _handle_decisions(orchestrator: Orchestrator) -> bool:
    """检查并处理需要人类决策的任务，返回是否有决策被处理"""
    handled = False
    for task in orchestrator.queue.get_all_tasks():
        if task.status == TaskStatus.NEEDS_DECISION:
            click.echo(click.style(f"\n🤔 需要你的决策: {task.decision_prompt}", fg="yellow"))
            decision = click.prompt("你的决策")
            orchestrator.submit_decision(task.task_id, decision)
            handled = True
    return handled


@main.command()
def chat():
    """交互式对话模式"""
    orchestrator = Orchestrator()
    click.echo("OPC 交互模式 (输入 quit 退出)\n")

    while True:
        try:
            user_input = click.prompt("你", prompt_suffix="> ")
        except (EOFError, KeyboardInterrupt):
            click.echo("\n再见！")
            break

        if user_input.strip().lower() in ("quit", "exit", "q"):
            click.echo("再见！")
            break

        if not user_input.strip():
            continue

        result = asyncio.run(orchestrator.process(user_input, on_progress=_on_progress))

        # 如果有任务需要人类决策，循环处理
        while _handle_decisions(orchestrator):
            result = asyncio.run(orchestrator.process(user_input, on_progress=_on_progress))

        click.echo(f"\n{result}\n")


@main.command()
@click.argument("instruction")
def run(instruction: str):
    """单次执行模式

    示例: opc run "帮我做一个登录页面"
    """
    orchestrator = Orchestrator()
    result = asyncio.run(orchestrator.process(instruction))
    click.echo(result)


@main.command()
def status():
    """查看当前任务状态"""
    orchestrator = Orchestrator()
    click.echo(orchestrator.get_status())


@main.command()
def agents():
    """列出所有可用的 Agent"""
    from opc.agents import AGENT_REGISTRY

    for name, defn in AGENT_REGISTRY.items():
        click.echo(f"  {name:12s} {defn.description}")
        click.echo(f"  {'':12s} 工具: {', '.join(defn.tools or [])}")
        click.echo()


@main.command()
def version():
    """显示版本号"""
    from opc import __version__

    click.echo(f"OPC v{__version__}")


@main.group()
def memory():
    """管理 Agent 记忆"""
    pass


@memory.command("list")
@click.argument("agent_name")
@click.option("--limit", default=10, help="显示条数")
def memory_list(agent_name: str, limit: int):
    """查看某 agent 最近的记忆"""
    from opc.memory import MemoryStore

    store = MemoryStore()
    items = store.get_recent(agent_name, limit=limit)
    if not items:
        click.echo(f"Agent '{agent_name}' 暂无记忆")
        return
    for item in items:
        preview = item.content[:80].replace("\n", " ")
        click.echo(f"  {item.id}  {preview}")
        click.echo(f"          分类: {item.category}  时间: {item.created_at}")


@memory.command("search")
@click.argument("agent_name")
@click.argument("query")
def memory_search(agent_name: str, query: str):
    """搜索 agent 记忆"""
    from opc.memory import MemoryStore

    store = MemoryStore()
    items = store.search(agent_name, query)
    if not items:
        click.echo("未找到匹配的记忆")
        return
    for item in items:
        preview = item.content[:80].replace("\n", " ")
        click.echo(f"  {item.id}  {preview}")
        click.echo(f"          分类: {item.category}  时间: {item.created_at}")


@memory.command("clear")
@click.argument("agent_name")
def memory_clear(agent_name: str):
    """清空某 agent 的所有记忆"""
    if not click.confirm(f"确认清空 Agent '{agent_name}' 的所有记忆？"):
        click.echo("已取消")
        return
    from opc.memory import MemoryStore

    store = MemoryStore()
    count = store.clear(agent_name)
    click.echo(f"已清空 {count} 条记忆")


main.add_command(memory)


if __name__ == "__main__":
    main()
