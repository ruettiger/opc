"""Router 单元测试"""

from __future__ import annotations

import asyncio
import json
from unittest.mock import MagicMock, patch

import anthropic

from opc.orchestrator.router import VALID_AGENTS, classify_intent


def _mock_response(text: str) -> MagicMock:
    """构造一个模拟的 anthropic Message 响应"""
    block = MagicMock()
    block.type = "text"
    block.text = text
    resp = MagicMock()
    resp.content = [block]
    return resp


def _run(coro):
    return asyncio.run(coro)


def test_classify_intent_json_error():
    """API 返回非 JSON 时应返回空列表"""
    with patch("opc.orchestrator.router.anthropic.Anthropic") as mock_cls:
        mock_cls.return_value.messages.create.return_value = _mock_response("这不是 JSON")
        result = _run(classify_intent("测试"))
        assert result == []


def test_classify_intent_api_error():
    """API 抛出异常时应返回空列表"""
    with patch("opc.orchestrator.router.anthropic.Anthropic") as mock_cls:
        mock_cls.return_value.messages.create.side_effect = anthropic.APIConnectionError(
            request=MagicMock()
        )
        result = _run(classify_intent("测试"))
        assert result == []


def test_classify_intent_invalid_agent():
    """无效的 agent_name 应被过滤"""
    payload = json.dumps({
        "tasks": [
            {"agent_name": "dev", "prompt": "有效任务"},
            {"agent_name": "hacker", "prompt": "无效任务"},
            {"agent_name": "marketing", "prompt": "另一个有效任务"},
        ]
    })
    with patch("opc.orchestrator.router.anthropic.Anthropic") as mock_cls:
        mock_cls.return_value.messages.create.return_value = _mock_response(payload)
        result = _run(classify_intent("测试"))
        assert len(result) == 2
        assert result[0].agent_name == "dev"
        assert result[1].agent_name == "marketing"


def test_classify_intent_max_tasks():
    """超过 10 个任务时只保留前 10 个"""
    tasks = [
        {"agent_name": "dev", "prompt": f"任务 {i}"}
        for i in range(15)
    ]
    payload = json.dumps({"tasks": tasks})
    with patch("opc.orchestrator.router.anthropic.Anthropic") as mock_cls:
        mock_cls.return_value.messages.create.return_value = _mock_response(payload)
        result = _run(classify_intent("测试"))
        assert len(result) == 10


def test_classify_intent_valid_agents_set():
    """VALID_AGENTS 应包含所有 6 个 agent"""
    assert VALID_AGENTS == {"product", "dev", "design", "marketing", "support", "finance"}
