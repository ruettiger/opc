"""CLI 命令测试"""

from click.testing import CliRunner

from opc.cli import main


def test_version():
    """验证 version 命令输出包含版本号"""
    runner = CliRunner()
    result = runner.invoke(main, ["version"])
    assert result.exit_code == 0
    assert "OPC v" in result.output
    assert "0.1.0" in result.output


def test_agents_command():
    """验证 agents 命令列出所有 6 个 agent"""
    runner = CliRunner()
    result = runner.invoke(main, ["agents"])
    assert result.exit_code == 0
    for name in ("product", "dev", "design", "marketing", "support", "finance"):
        assert name in result.output


def test_memory_list_empty(monkeypatch):
    """验证空记忆列表输出"""
    from opc.memory import MemoryStore

    runner = CliRunner()
    monkeypatch.setattr(
        "opc.cli.MemoryStore" if False else "opc.memory.store.MemoryStore.__init__",
        None,
    ) if False else None

    # 使用 :memory: 数据库避免写磁盘
    original_init = MemoryStore.__init__

    def patched_init(self, db_path=None):
        original_init(self, db_path=":memory:")

    monkeypatch.setattr(MemoryStore, "__init__", patched_init)

    result = runner.invoke(main, ["memory", "list", "test_agent"])
    assert result.exit_code == 0
    assert "暂无记忆" in result.output


def test_memory_clear_confirm(monkeypatch):
    """验证清空确认"""
    from opc.memory import MemoryStore

    original_init = MemoryStore.__init__

    def patched_init(self, db_path=None):
        original_init(self, db_path=":memory:")

    monkeypatch.setattr(MemoryStore, "__init__", patched_init)

    runner = CliRunner()
    # 输入 'y' 确认清空
    result = runner.invoke(main, ["memory", "clear", "test_agent"], input="y\n")
    assert result.exit_code == 0
    assert "已清空" in result.output

    # 输入 'n' 取消清空
    result = runner.invoke(main, ["memory", "clear", "test_agent"], input="n\n")
    assert result.exit_code == 0
    assert "已取消" in result.output


def test_status_empty():
    """验证空状态输出"""
    runner = CliRunner()
    result = runner.invoke(main, ["status"])
    assert result.exit_code == 0
