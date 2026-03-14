"""Orchestrator 主入口：协调路由、调度、执行、汇总"""

from __future__ import annotations

import importlib
import logging
import re
import time
from collections.abc import Callable

import anyio

from opc.config import OPC_DB_PATH, OPC_MEMORY_ENABLED, OPC_WORKSPACE
from opc.orchestrator.router import classify_intent
from opc.orchestrator.scheduler import TaskQueue, TaskStatus

logger = logging.getLogger(__name__)

# Agent 模块映射
AGENT_MODULES = {
    "product": "opc.agents.product",
    "dev": "opc.agents.dev",
    "design": "opc.agents.design",
    "marketing": "opc.agents.marketing",
    "support": "opc.agents.support",
    "finance": "opc.agents.finance",
}

# 决策标记的正则
_DECISION_PATTERN = re.compile(r"\[DECISION_NEEDED:\s*(.+?)\]")


class Orchestrator:
    """编排器：接收用户指令 → 路由 → 调度 → 执行 → 汇总"""

    def __init__(self, workspace: str | None = None):
        self.workspace = workspace or OPC_WORKSPACE
        self.queue = TaskQueue()
        self._memory = None
        if OPC_MEMORY_ENABLED:
            try:
                from opc.memory.store import MemoryStore
                db_path = OPC_DB_PATH or None
                self._memory = MemoryStore(db_path=db_path)
            except Exception as e:
                logger.warning(f"记忆系统初始化失败: {e}")

    async def process(
        self, user_input: str, on_progress: Callable[[str], None] | None = None
    ) -> str:
        """处理用户指令，返回汇总结果"""
        # 1. 意图分类，拆解子任务
        logger.info("正在分析指令...")
        if on_progress:
            on_progress("正在分析指令...")
        tasks = await classify_intent(user_input)

        if not tasks:
            return "无法理解指令，请换个方式描述。"

        # 2. 将任务加入队列
        self.queue = TaskQueue()
        for task in tasks:
            self.queue.add(task)
        if on_progress:
            on_progress(f"已拆解为 {len(tasks)} 个子任务")

        # 3. 按依赖顺序执行（同层级任务并行）
        while not self.queue.all_done():
            # 检查是否有任务需要人类决策
            needs_decision = [
                t for t in self.queue.get_all_tasks()
                if t.status == TaskStatus.NEEDS_DECISION
            ]
            if needs_decision:
                if on_progress:
                    on_progress("等待人类决策...")
                break

            ready = self.queue.get_ready_tasks()
            if not ready:
                logger.warning("检测到循环依赖或死锁，跳过剩余任务")
                break

            # 先将所有就绪任务标记为 RUNNING
            for task in ready:
                self.queue.update_status(task.task_id, TaskStatus.RUNNING)
                if on_progress:
                    on_progress(f"任务开始: [{task.agent_name}] {task.prompt[:50]}")

            # 并行执行同层级的就绪任务
            async with anyio.create_task_group() as tg:
                for task in ready:
                    tg.start_soon(self._execute_task, task)

            # 报告完成的任务
            if on_progress:
                for task in ready:
                    if task.status == TaskStatus.DONE:
                        on_progress(f"任务完成: [{task.agent_name}]")

        # 4. 汇总结果
        return self._summarize()

    async def _execute_task(self, task) -> None:
        """执行单个任务：收集上下文、调用 agent、更新状态"""
        logger.info(f"执行任务 [{task.agent_name}]: {task.prompt[:50]}...")

        # 收集依赖任务的结果作为上下文
        dep_results = []
        for dep_id in task.dependencies:
            dep_task = self.queue._tasks.get(dep_id)
            if dep_task and dep_task.result:
                dep_results.append(f"### {dep_task.agent_name} 的输出\n{dep_task.result}")
        context = "\n\n".join(dep_results)

        try:
            result, cost = await self._run_agent(task.agent_name, task.prompt, context)
            task.cost = cost
            # 检查结果中是否包含决策请求标记
            if self.handle_decision(task.task_id, result):
                logger.info(f"任务 [{task.agent_name}] 需要人类决策")
            else:
                self.queue.update_status(task.task_id, TaskStatus.DONE, result)
                logger.info(f"任务 [{task.agent_name}] 完成")
        except Exception as e:
            logger.error(f"任务 [{task.agent_name}] 失败: {e}")
            self.queue.update_status(task.task_id, TaskStatus.FAILED, str(e))

    async def _run_agent(self, agent_name: str, prompt: str, context: str = "") -> tuple[str, float]:
        """调用指定 Agent，可附加上游 Agent 的输出作为上下文"""
        module_path = AGENT_MODULES.get(agent_name)
        if not module_path:
            raise ValueError(f"未知的 Agent: {agent_name}")

        # 获取记忆上下文
        memory_context = ""
        if self._memory:
            try:
                memories = self._memory.get_recent(agent_name, limit=5)
                if memories:
                    memory_parts = [f"- {m.content}" for m in memories]
                    memory_context = "## 历史上下文\n\n" + "\n".join(memory_parts)
            except Exception as e:
                logger.warning(f"获取记忆失败: {e}")

        # 如果有上下文，拼接到 prompt 前面
        full_prompt = prompt
        if memory_context:
            full_prompt = f"{memory_context}\n\n---\n\n{full_prompt}"
        if context:
            full_prompt = f"## 前序任务的输出（请基于此继续工作）\n\n{context}\n\n---\n\n## 你的任务\n\n{full_prompt}"

        start_time = time.monotonic()
        module = importlib.import_module(module_path)
        result, cost = await module.run_agent(full_prompt, self.workspace)
        elapsed = time.monotonic() - start_time
        logger.info(f"Agent [{agent_name}] 执行耗时: {elapsed:.2f}s, 成本: ${cost:.4f}")

        # 保存记忆
        if self._memory:
            try:
                self._memory.add(agent_name, result[:500], "context")
            except Exception as e:
                logger.warning(f"保存记忆失败: {e}")

        return result, cost

    def handle_decision(self, task_id: str, result: str) -> bool:
        """检查任务结果是否包含 [DECISION_NEEDED:...] 标记，如有则设为 NEEDS_DECISION"""
        match = _DECISION_PATTERN.search(result)
        if match:
            task = self.queue._tasks.get(task_id)
            if task:
                task.status = TaskStatus.NEEDS_DECISION
                task.result = result
                task.decision_prompt = match.group(1)
            return True
        return False

    def submit_decision(self, task_id: str, decision: str) -> bool:
        """接收人类决策，将任务恢复为 PENDING 以重新执行"""
        task = self.queue._tasks.get(task_id)
        if not task or task.status != TaskStatus.NEEDS_DECISION:
            return False
        task.decision_response = decision
        task.status = TaskStatus.PENDING
        # 将决策追加到 prompt 中，供 Agent 下次执行时参考
        task.prompt += f"\n\n## 人类决策\n{decision}"
        return True

    # Agent 中文名映射
    AGENT_DISPLAY_NAMES = {
        "product": "产品经理",
        "dev": "开发工程师",
        "design": "设计师",
        "marketing": "运营",
        "support": "客服",
        "finance": "财务",
    }

    def _summarize(self) -> str:
        """汇总所有任务结果"""
        parts = ["# 执行报告\n"]
        total_cost = 0.0
        for task in self.queue.get_all_tasks():
            status_icon = {
                TaskStatus.DONE: "✅",
                TaskStatus.FAILED: "❌",
                TaskStatus.RUNNING: "⏳",
                TaskStatus.PENDING: "⏸️",
                TaskStatus.NEEDS_DECISION: "🤔",
            }.get(task.status, "❓")

            display_name = self.AGENT_DISPLAY_NAMES.get(task.agent_name, task.agent_name)
            parts.append(f"## {status_icon} {display_name}\n")
            if task.status == TaskStatus.NEEDS_DECISION and task.decision_prompt:
                parts.append(f"**需要决策**: {task.decision_prompt}\n")
            if task.result:
                parts.append(task.result)
            parts.append("")
            total_cost += task.cost

        parts.append(f"💰 总计花费: ${total_cost:.4f}")

        return "\n".join(parts)

    def get_status(self) -> str:
        """获取当前任务状态"""
        if not self.queue.get_all_tasks():
            return "当前没有任务。"

        lines = ["任务状态：", ""]
        for task in self.queue.get_all_tasks():
            lines.append(f"  [{task.status.value}] {task.agent_name}: {task.prompt[:60]}")
        return "\n".join(lines)
