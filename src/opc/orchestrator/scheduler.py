"""任务调度器：管理任务队列和依赖关系"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    NEEDS_DECISION = "needs_decision"


@dataclass
class TaskItem:
    agent_name: str
    prompt: str
    priority: int = 0  # 数字越大优先级越高
    dependencies: list[str] = field(default_factory=list)  # 依赖的任务 ID
    status: TaskStatus = TaskStatus.PENDING
    result: str = ""
    task_id: str = ""
    cost: float = 0.0
    decision_prompt: str = ""
    decision_response: str = ""

    def __post_init__(self):
        if not self.task_id:
            import uuid
            self.task_id = uuid.uuid4().hex[:8]


class TaskQueue:
    """任务队列，支持依赖关系和优先级"""

    def __init__(self):
        self._tasks: dict[str, TaskItem] = {}

    def add(self, task: TaskItem) -> str:
        self._tasks[task.task_id] = task
        return task.task_id

    def get_ready_tasks(self) -> list[TaskItem]:
        """获取所有依赖已满足、可以执行的任务（按优先级降序）"""
        ready = []
        for task in self._tasks.values():
            if task.status != TaskStatus.PENDING:
                continue
            # 检查所有依赖是否已完成
            deps_met = all(
                self._tasks.get(dep_id) and self._tasks[dep_id].status == TaskStatus.DONE
                for dep_id in task.dependencies
            )
            if deps_met:
                ready.append(task)
        return sorted(ready, key=lambda t: t.priority, reverse=True)

    def update_status(self, task_id: str, status: TaskStatus, result: str = ""):
        if task_id in self._tasks:
            self._tasks[task_id].status = status
            if result:
                self._tasks[task_id].result = result

    def all_done(self) -> bool:
        return all(
            t.status in (TaskStatus.DONE, TaskStatus.FAILED)
            for t in self._tasks.values()
        )

    def get_all_tasks(self) -> list[TaskItem]:
        return list(self._tasks.values())

    def get_results(self) -> dict[str, str]:
        """返回所有已完成任务的结果"""
        return {
            t.task_id: t.result
            for t in self._tasks.values()
            if t.status == TaskStatus.DONE
        }
