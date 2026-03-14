"""Orchestrator 测试 - TaskQueue / TaskItem / Orchestrator 基础功能"""

from opc.orchestrator.scheduler import TaskItem, TaskQueue, TaskStatus


# --- TaskItem ---

def test_task_item_defaults():
    """TaskItem 默认值正确"""
    item = TaskItem(agent_name="dev", prompt="写代码")
    assert item.agent_name == "dev"
    assert item.prompt == "写代码"
    assert item.priority == 0
    assert item.dependencies == []
    assert item.status == TaskStatus.PENDING
    assert item.result == ""
    assert len(item.task_id) == 8  # uuid hex[:8]


def test_task_item_custom_id():
    """如果提供 task_id，不自动生成"""
    item = TaskItem(agent_name="dev", prompt="x", task_id="custom123")
    assert item.task_id == "custom123"


# --- TaskQueue ---

def test_queue_add_and_get_all():
    """添加任务并获取所有任务"""
    q = TaskQueue()
    t1 = TaskItem(agent_name="dev", prompt="a")
    t2 = TaskItem(agent_name="design", prompt="b")
    q.add(t1)
    q.add(t2)
    assert len(q.get_all_tasks()) == 2


def test_queue_get_ready_tasks_no_deps():
    """无依赖的任务直接可执行"""
    q = TaskQueue()
    t1 = TaskItem(agent_name="dev", prompt="a", priority=1)
    t2 = TaskItem(agent_name="design", prompt="b", priority=5)
    q.add(t1)
    q.add(t2)
    ready = q.get_ready_tasks()
    assert len(ready) == 2
    # 优先级高的排前面
    assert ready[0].agent_name == "design"
    assert ready[1].agent_name == "dev"


def test_queue_dependency_blocks_task():
    """有依赖的任务在依赖完成前不可执行"""
    q = TaskQueue()
    t1 = TaskItem(agent_name="product", prompt="需求", task_id="aaa")
    t2 = TaskItem(agent_name="dev", prompt="开发", dependencies=["aaa"])
    q.add(t1)
    q.add(t2)

    ready = q.get_ready_tasks()
    assert len(ready) == 1
    assert ready[0].agent_name == "product"


def test_queue_dependency_unblocks_after_done():
    """依赖完成后，任务变为可执行"""
    q = TaskQueue()
    t1 = TaskItem(agent_name="product", prompt="需求", task_id="aaa")
    t2 = TaskItem(agent_name="dev", prompt="开发", dependencies=["aaa"])
    q.add(t1)
    q.add(t2)

    q.update_status("aaa", TaskStatus.DONE, "需求文档")
    ready = q.get_ready_tasks()
    assert len(ready) == 1
    assert ready[0].agent_name == "dev"


def test_queue_all_done():
    """all_done 正确判断"""
    q = TaskQueue()
    t1 = TaskItem(agent_name="dev", prompt="a", task_id="x")
    q.add(t1)
    assert not q.all_done()

    q.update_status("x", TaskStatus.DONE)
    assert q.all_done()


def test_queue_all_done_with_failed():
    """FAILED 也算完成"""
    q = TaskQueue()
    t1 = TaskItem(agent_name="dev", prompt="a", task_id="x")
    q.add(t1)
    q.update_status("x", TaskStatus.FAILED, "error")
    assert q.all_done()


def test_queue_get_results():
    """get_results 只返回 DONE 的任务结果"""
    q = TaskQueue()
    t1 = TaskItem(agent_name="dev", prompt="a", task_id="x")
    t2 = TaskItem(agent_name="design", prompt="b", task_id="y")
    q.add(t1)
    q.add(t2)
    q.update_status("x", TaskStatus.DONE, "result_x")
    q.update_status("y", TaskStatus.FAILED, "err")
    results = q.get_results()
    assert results == {"x": "result_x"}


# --- Config ---

def test_config_defaults():
    """config 模块默认值"""
    from opc.config import OPC_MODEL, LOG_LEVEL
    assert OPC_MODEL  # 非空
    assert LOG_LEVEL == "INFO" or LOG_LEVEL  # 有默认值


# --- Orchestrator 基础 ---

def test_orchestrator_init():
    """Orchestrator 可实例化"""
    from opc.orchestrator.agent import Orchestrator
    o = Orchestrator(workspace="/tmp")
    assert o.workspace == "/tmp"
    assert o.queue is not None


def test_orchestrator_get_status_empty():
    """空队列的 get_status"""
    from opc.orchestrator.agent import Orchestrator
    o = Orchestrator()
    assert "没有任务" in o.get_status()


# --- NEEDS_DECISION ---

def test_needs_decision_status():
    """NEEDS_DECISION 状态正确工作"""
    q = TaskQueue()
    t = TaskItem(agent_name="product", prompt="选方案", task_id="d1")
    q.add(t)
    q.update_status("d1", TaskStatus.NEEDS_DECISION)

    # NEEDS_DECISION 不算完成
    assert not q.all_done()

    # NEEDS_DECISION 不在 ready 列表中（不是 PENDING）
    ready = q.get_ready_tasks()
    assert len(ready) == 0


def test_decision_prompt_field():
    """TaskItem 的 decision_prompt 和 decision_response 字段"""
    item = TaskItem(agent_name="dev", prompt="写代码")
    assert item.decision_prompt == ""
    assert item.decision_response == ""

    item.decision_prompt = "用 React 还是 Vue？"
    item.decision_response = "用 React"
    assert item.decision_prompt == "用 React 还是 Vue？"
    assert item.decision_response == "用 React"


def test_handle_decision():
    """handle_decision 正确解析 [DECISION_NEEDED:...] 标记"""
    from opc.orchestrator.agent import Orchestrator
    o = Orchestrator(workspace="/tmp")
    o.queue = TaskQueue()
    t = TaskItem(agent_name="product", prompt="选方案", task_id="d2")
    o.queue.add(t)

    # 含有决策标记的结果
    result_with_decision = "分析完成。[DECISION_NEEDED: 用 React 还是 Vue？] 请选择。"
    assert o.handle_decision("d2", result_with_decision)
    assert t.status == TaskStatus.NEEDS_DECISION
    assert t.decision_prompt == "用 React 还是 Vue？"

    # 不含决策标记的结果
    assert not o.handle_decision("d2", "一切正常，无需决策")


def test_submit_decision():
    """submit_decision 恢复任务为 PENDING 并追加决策到 prompt"""
    from opc.orchestrator.agent import Orchestrator
    o = Orchestrator(workspace="/tmp")
    o.queue = TaskQueue()
    t = TaskItem(agent_name="product", prompt="选方案", task_id="d3")
    o.queue.add(t)

    # 先设为 NEEDS_DECISION
    t.status = TaskStatus.NEEDS_DECISION
    t.decision_prompt = "用哪个框架？"

    # 提交决策
    assert o.submit_decision("d3", "用 React")
    assert t.status == TaskStatus.PENDING
    assert t.decision_response == "用 React"
    assert "用 React" in t.prompt

    # 对非 NEEDS_DECISION 状态的任务返回 False
    assert not o.submit_decision("d3", "再改一次")


def test_summarize_needs_decision():
    """_summarize 中 NEEDS_DECISION 显示 🤔 图标和决策提示"""
    from opc.orchestrator.agent import Orchestrator
    o = Orchestrator(workspace="/tmp")
    o.queue = TaskQueue()
    t = TaskItem(agent_name="product", prompt="选方案", task_id="d4")
    o.queue.add(t)
    t.status = TaskStatus.NEEDS_DECISION
    t.decision_prompt = "用哪个框架？"
    t.result = "需要决策"

    summary = o._summarize()
    assert "🤔" in summary
    assert "需要决策" in summary
    assert "用哪个框架？" in summary
