"""Agent 定义测试"""

from claude_agent_sdk import AgentDefinition

from opc.agents import AGENT_REGISTRY


EXPECTED_AGENTS = ["product", "dev", "design", "marketing", "support", "finance"]


def test_registry_has_all_agents():
    """AGENT_REGISTRY 包含 6 个 Agent"""
    assert set(AGENT_REGISTRY.keys()) == set(EXPECTED_AGENTS)


def test_registry_values_are_agent_definitions():
    """每个值都是 AgentDefinition 实例"""
    for name, defn in AGENT_REGISTRY.items():
        assert isinstance(defn, AgentDefinition), f"{name} is not AgentDefinition"


def test_each_agent_has_prompt():
    """每个 Agent 都有非空 prompt"""
    for name, defn in AGENT_REGISTRY.items():
        assert defn.prompt and len(defn.prompt) > 20, f"{name} prompt too short or empty"


def test_each_agent_has_tools():
    """每个 Agent 都有 tools 列表"""
    for name, defn in AGENT_REGISTRY.items():
        assert defn.tools and len(defn.tools) > 0, f"{name} has no tools"


def test_each_agent_has_description():
    """每个 Agent 都有 description"""
    for name, defn in AGENT_REGISTRY.items():
        assert defn.description and len(defn.description) > 5, f"{name} missing description"


def test_agent_modules_have_run_agent():
    """每个 Agent 模块都有 run_agent 异步函数"""
    import importlib

    for name in EXPECTED_AGENTS:
        mod = importlib.import_module(f"opc.agents.{name}")
        assert hasattr(mod, "run_agent"), f"opc.agents.{name} missing run_agent"
        assert callable(mod.run_agent), f"opc.agents.{name}.run_agent not callable"
