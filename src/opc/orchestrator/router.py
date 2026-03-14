"""意图识别与路由：分析用户输入，拆解为子任务"""

from __future__ import annotations

import json
import logging

import anthropic

from opc.config import OPC_MODEL
from opc.orchestrator.scheduler import TaskItem

logger = logging.getLogger(__name__)

VALID_AGENTS = {"product", "dev", "design", "marketing", "support", "finance"}
MAX_TASKS = 10

CLASSIFY_PROMPT = """\
你是一个任务分类器。分析用户的指令，将其拆解为一个或多个子任务，每个子任务分配给合适的 Agent。

可用的 Agent：
- product: 产品经理，负责需求分析、PRD、竞品分析
- dev: 开发者，负责代码编写、架构设计、测试
- design: 设计师，负责 UI/UX 设计、品牌素材
- marketing: 运营，负责内容创作、SEO、数据分析
- support: 客服，负责用户问答、帮助文档
- finance: 财务，负责记账、报表、成本分析

请以 JSON 格式返回任务列表，格式如下：
```json
{
  "tasks": [
    {
      "agent_name": "agent名称",
      "prompt": "给该 agent 的具体指令",
      "priority": 0,
      "dependencies": []
    }
  ]
}
```

规则：
1. prompt 要具体明确，包含用户原始意图的关键信息
2. priority 数字越大越优先执行
3. dependencies 填写该任务依赖的其他任务的索引（从 0 开始）
4. 如果任务间有先后关系（如先写需求再开发），用 dependencies 表示
5. 只返回 JSON，不要其他内容
"""


async def classify_intent(user_input: str) -> list[TaskItem]:
    """分析用户输入，返回子任务列表"""
    try:
        client = anthropic.Anthropic()
        response = client.messages.create(
            model=OPC_MODEL,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": f"{CLASSIFY_PROMPT}\n\n用户指令：{user_input}"},
            ],
        )
    except (anthropic.APIError, anthropic.APIConnectionError) as exc:
        logger.error("Router API 调用失败: %s", exc)
        return []

    # 提取响应文本
    text = ""
    for block in response.content:
        if block.type == "text":
            text += block.text

    # 解析 JSON（兼容 markdown 代码块包裹的情况）
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # 去掉首尾的 ``` 行
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        logger.warning("Router JSON 解析失败: %s — 原始文本: %s", exc, text[:200])
        return []

    tasks_data = data.get("tasks", [])

    # 限制最大任务数
    if len(tasks_data) > MAX_TASKS:
        logger.warning("任务数 %d 超过上限 %d，截取前 %d 个", len(tasks_data), MAX_TASKS, MAX_TASKS)
        tasks_data = tasks_data[:MAX_TASKS]

    # 过滤无效 agent，创建 TaskItem
    items: list[TaskItem] = []
    index_map: dict[int, int] = {}  # 原始索引 -> items 索引
    for orig_idx, t in enumerate(tasks_data):
        agent_name = t.get("agent_name", "")
        if agent_name not in VALID_AGENTS:
            logger.warning("忽略无效 agent_name: %r", agent_name)
            continue
        index_map[orig_idx] = len(items)
        item = TaskItem(
            agent_name=agent_name,
            prompt=t.get("prompt", ""),
            priority=t.get("priority", 0),
        )
        items.append(item)

    # 处理依赖关系：将索引转为实际 task_id
    for orig_idx, t in enumerate(tasks_data):
        if orig_idx not in index_map:
            continue
        item_idx = index_map[orig_idx]
        dep_indices = t.get("dependencies", [])
        items[item_idx].dependencies = [
            items[index_map[dep]].task_id
            for dep in dep_indices
            if dep in index_map
        ]

    return items
