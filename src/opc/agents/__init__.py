"""Agent 注册表"""

from claude_agent_sdk import AgentDefinition

from opc.agents.product import AGENT_DEF as product_def
from opc.agents.dev import AGENT_DEF as dev_def
from opc.agents.design import AGENT_DEF as design_def
from opc.agents.marketing import AGENT_DEF as marketing_def
from opc.agents.support import AGENT_DEF as support_def
from opc.agents.finance import AGENT_DEF as finance_def

# name -> AgentDefinition 映射
AGENT_REGISTRY: dict[str, AgentDefinition] = {
    "product": product_def,
    "dev": dev_def,
    "design": design_def,
    "marketing": marketing_def,
    "support": support_def,
    "finance": finance_def,
}
