"""集成测试 - Orchestrator 上下文传递与完整流程"""

import asyncio
import time
from unittest.mock import AsyncMock, patch

import anyio
import pytest

from opc.orchestrator.agent import Orchestrator
from opc.orchestrator.scheduler import TaskItem, TaskStatus


# --- 上下文传递测试 ---


def test_context_passed_to_dependent_task():
    """dev 依赖 product 时，product 的输出应作为上下文传给 dev"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        call_log = []

        async def mock_run_agent(agent_name, prompt, context=""):
            call_log.append({"agent": agent_name, "prompt": prompt, "context": context})
            if agent_name == "product":
                return "这是产品需求文档：登录功能 PRD", 0.01
            return "代码已生成", 0.02

        product_task = TaskItem(agent_name="product", prompt="写登录页面需求", task_id="t1")
        dev_task = TaskItem(agent_name="dev", prompt="实现登录页面", task_id="t2", dependencies=["t1"])

        orch.queue.add(product_task)
        orch.queue.add(dev_task)

        with patch.object(orch, "_run_agent", side_effect=mock_run_agent):
            while not orch.queue.all_done():
                ready = orch.queue.get_ready_tasks()
                if not ready:
                    break
                for task in ready:
                    orch.queue.update_status(task.task_id, TaskStatus.RUNNING)
                    dep_results = []
                    for dep_id in task.dependencies:
                        dep_task = orch.queue._tasks.get(dep_id)
                        if dep_task and dep_task.result:
                            dep_results.append(f"### {dep_task.agent_name} 的输出\n{dep_task.result}")
                    context = "\n\n".join(dep_results)
                    result, cost = await orch._run_agent(task.agent_name, task.prompt, context)
                    orch.queue.update_status(task.task_id, TaskStatus.DONE, result)

        # product 被调用时没有上下文
        assert call_log[0]["agent"] == "product"
        assert call_log[0]["context"] == ""

        # dev 被调用时有 product 的输出作为上下文
        assert call_log[1]["agent"] == "dev"
        assert "产品需求文档" in call_log[1]["context"]
        assert "登录功能 PRD" in call_log[1]["context"]

    asyncio.run(_run())


def test_run_agent_prepends_context_to_prompt():
    """_run_agent 在有上下文时应将其拼接到 prompt 前面"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        mock_module = AsyncMock()
        mock_module.run_agent = AsyncMock(return_value=("done", 0.01))

        with patch("importlib.import_module", return_value=mock_module):
            await orch._run_agent("dev", "写代码", context="PRD 内容")

        actual_prompt = mock_module.run_agent.call_args[0][0]
        assert "前序任务的输出" in actual_prompt
        assert "PRD 内容" in actual_prompt
        assert "写代码" in actual_prompt

    asyncio.run(_run())


def test_run_agent_no_context():
    """_run_agent 在没有上下文时直接传递原始 prompt"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")
        orch._memory = None  # 禁用记忆，测试纯 prompt 传递

        mock_module = AsyncMock()
        mock_module.run_agent = AsyncMock(return_value=("done", 0.0))

        with patch("importlib.import_module", return_value=mock_module):
            await orch._run_agent("dev", "写代码")

        actual_prompt = mock_module.run_agent.call_args[0][0]
        assert actual_prompt == "写代码"

    asyncio.run(_run())


# --- 完整 process 流程测试 ---


def test_process_full_flow():
    """完整流程：classify_intent -> 调度 -> 执行 -> 汇总"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        product_task = TaskItem(agent_name="product", prompt="分析需求", task_id="p1")
        dev_task = TaskItem(agent_name="dev", prompt="写代码", task_id="d1", dependencies=["p1"])
        mock_tasks = [product_task, dev_task]

        async def mock_run_agent(agent_name, prompt, context=""):
            if agent_name == "product":
                return "PRD 文档内容", 0.03
            return "代码实现完成", 0.05

        with patch("opc.orchestrator.agent.classify_intent", new_callable=AsyncMock, return_value=mock_tasks), \
             patch.object(orch, "_run_agent", side_effect=mock_run_agent):
            result = await orch.process("做一个登录页面")

        all_tasks = orch.queue.get_all_tasks()
        assert len(all_tasks) == 2
        assert all(t.status == TaskStatus.DONE for t in all_tasks)

        assert "产品经理" in result
        assert "开发工程师" in result
        assert "PRD 文档内容" in result
        assert "代码实现完成" in result

    asyncio.run(_run())


def test_process_empty_intent():
    """空意图返回提示信息"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        with patch("opc.orchestrator.agent.classify_intent", new_callable=AsyncMock, return_value=[]):
            result = await orch.process("???")

        assert "无法理解" in result

    asyncio.run(_run())


# --- 错误处理测试 ---


def test_failed_task_blocks_dependents():
    """某个 Agent 失败时，依赖它的任务不应执行"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        product_task = TaskItem(agent_name="product", prompt="分析需求", task_id="p1")
        dev_task = TaskItem(agent_name="dev", prompt="写代码", task_id="d1", dependencies=["p1"])
        mock_tasks = [product_task, dev_task]

        call_count = {"product": 0, "dev": 0}

        async def mock_run_agent(agent_name, prompt, context=""):
            call_count[agent_name] = call_count.get(agent_name, 0) + 1
            if agent_name == "product":
                raise RuntimeError("API 调用失败")
            return "不应执行到这里", 0.0

        with patch("opc.orchestrator.agent.classify_intent", new_callable=AsyncMock, return_value=mock_tasks), \
             patch.object(orch, "_run_agent", side_effect=mock_run_agent):
            result = await orch.process("做一个登录页面")

        assert call_count["product"] == 1
        assert call_count.get("dev", 0) == 0

        tasks = {t.agent_name: t for t in orch.queue.get_all_tasks()}
        assert tasks["product"].status == TaskStatus.FAILED
        assert tasks["dev"].status == TaskStatus.PENDING

    asyncio.run(_run())


def test_run_agent_unknown_agent():
    """调用未知 Agent 应抛出 ValueError"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")
        with pytest.raises(ValueError, match="未知的 Agent"):
            await orch._run_agent("unknown_agent", "test")

    asyncio.run(_run())


# --- 汇总报告测试 ---


def test_summarize_uses_display_names():
    """汇总报告使用中文 Agent 名称"""
    orch = Orchestrator(workspace="/tmp/test")
    task = TaskItem(agent_name="product", prompt="分析", task_id="t1")
    orch.queue.add(task)
    orch.queue.update_status("t1", TaskStatus.DONE, "报告内容")

    result = orch._summarize()
    assert "产品经理" in result
    assert "报告内容" in result
    assert "执行报告" in result


def test_summarize_unknown_agent_uses_raw_name():
    """未知 Agent 使用原始名称"""
    orch = Orchestrator(workspace="/tmp/test")
    task = TaskItem(agent_name="unknown_role", prompt="x", task_id="t1")
    orch.queue.add(task)
    orch.queue.update_status("t1", TaskStatus.DONE, "result")

    result = orch._summarize()
    assert "unknown_role" in result


# --- 并行执行测试 ---


def test_parallel_execution_faster_than_serial():
    """同层级无依赖任务应并行执行，总耗时应远小于串行之和"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        # 3 个无依赖任务，每个 sleep 0.3s
        sleep_duration = 0.3
        task_a = TaskItem(agent_name="product", prompt="任务A", task_id="a1")
        task_b = TaskItem(agent_name="dev", prompt="任务B", task_id="b1")
        task_c = TaskItem(agent_name="design", prompt="任务C", task_id="c1")
        mock_tasks = [task_a, task_b, task_c]

        async def mock_run_agent(agent_name, prompt, context=""):
            await anyio.sleep(sleep_duration)
            return f"{agent_name} 完成", 0.01

        with patch("opc.orchestrator.agent.classify_intent", new_callable=AsyncMock, return_value=mock_tasks), \
             patch.object(orch, "_run_agent", side_effect=mock_run_agent):
            start = time.monotonic()
            result = await orch.process("并行测试")
            elapsed = time.monotonic() - start

        # 串行需要 0.9s，并行应在 0.5s 内完成
        assert elapsed < sleep_duration * 2, f"并行执行耗时 {elapsed:.2f}s，应小于 {sleep_duration * 2}s"

        all_tasks = orch.queue.get_all_tasks()
        assert all(t.status == TaskStatus.DONE for t in all_tasks)
        assert len(all_tasks) == 3

    asyncio.run(_run())


def test_parallel_with_dependencies_respects_order():
    """有依赖关系时，依赖任务先执行完，后续任务才开始"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        execution_order = []

        # product 无依赖，dev 和 design 都依赖 product
        task_product = TaskItem(agent_name="product", prompt="需求", task_id="p1")
        task_dev = TaskItem(agent_name="dev", prompt="开发", task_id="d1", dependencies=["p1"])
        task_design = TaskItem(agent_name="design", prompt="设计", task_id="s1", dependencies=["p1"])
        mock_tasks = [task_product, task_dev, task_design]

        async def mock_run_agent(agent_name, prompt, context=""):
            execution_order.append(("start", agent_name))
            await anyio.sleep(0.1)
            execution_order.append(("end", agent_name))
            return f"{agent_name} 完成", 0.01

        with patch("opc.orchestrator.agent.classify_intent", new_callable=AsyncMock, return_value=mock_tasks), \
             patch.object(orch, "_run_agent", side_effect=mock_run_agent):
            start = time.monotonic()
            await orch.process("依赖测试")
            elapsed = time.monotonic() - start

        # product 应先完成
        product_end_idx = execution_order.index(("end", "product"))
        dev_start_idx = execution_order.index(("start", "dev"))
        design_start_idx = execution_order.index(("start", "design"))
        assert product_end_idx < dev_start_idx, "dev 应在 product 完成后才开始"
        assert product_end_idx < design_start_idx, "design 应在 product 完成后才开始"

        # dev 和 design 应并行（总耗时约 0.2s 而非 0.3s）
        assert elapsed < 0.4, f"第二层任务应并行执行，总耗时 {elapsed:.2f}s"

    asyncio.run(_run())


# --- 记忆系统集成测试 ---


def test_memory_integration():
    """验证 MemoryStore 在 _run_agent 中被正确调用（存和取）"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        # 创建 mock memory store
        from unittest.mock import MagicMock
        from opc.memory.store import MemoryItem

        mock_memory = MagicMock()
        mock_memory.get_recent.return_value = [
            MemoryItem(
                id="mem1",
                agent_name="dev",
                content="之前实现了用户注册功能",
                category="context",
                created_at="2025-01-01T00:00:00",
            )
        ]
        orch._memory = mock_memory

        mock_module = AsyncMock()
        mock_module.run_agent = AsyncMock(return_value=("代码已生成", 0.02))

        with patch("importlib.import_module", return_value=mock_module):
            result, cost = await orch._run_agent("dev", "写登录功能")

        # 验证 get_recent 被调用
        mock_memory.get_recent.assert_called_once_with("dev", limit=5)

        # 验证 prompt 中包含历史上下文
        actual_prompt = mock_module.run_agent.call_args[0][0]
        assert "历史上下文" in actual_prompt
        assert "用户注册功能" in actual_prompt

        # 验证 add 被调用保存结果
        mock_memory.add.assert_called_once_with("dev", "代码已生成", "context")

        assert result == "代码已生成"
        assert cost == 0.02

    asyncio.run(_run())


# --- 成本追踪测试 ---


def test_cost_tracking():
    """验证汇总报告包含成本统计"""

    async def _run():
        orch = Orchestrator(workspace="/tmp/test")

        product_task = TaskItem(agent_name="product", prompt="分析需求", task_id="p1")
        dev_task = TaskItem(agent_name="dev", prompt="写代码", task_id="d1", dependencies=["p1"])
        mock_tasks = [product_task, dev_task]

        async def mock_run_agent(agent_name, prompt, context=""):
            return "完成", 0.05

        with patch("opc.orchestrator.agent.classify_intent", new_callable=AsyncMock, return_value=mock_tasks), \
             patch.object(orch, "_run_agent", side_effect=mock_run_agent):
            result = await orch.process("做一个功能")

        # 验证汇总包含成本信息
        assert "总计花费" in result
        assert "$0.1000" in result

    asyncio.run(_run())
