"""记忆存储测试"""

from opc.memory import MemoryItem, MemoryStore


def _make_store() -> MemoryStore:
    return MemoryStore(db_path=":memory:")


def test_add_and_get_recent():
    """添加记忆并按时间查询"""
    store = _make_store()
    store.add("dev", "第一条记忆")
    store.add("dev", "第二条记忆")
    store.add("dev", "第三条记忆")

    recent = store.get_recent("dev", limit=2)
    assert len(recent) == 2
    # 最新的在前
    assert recent[0].content == "第三条记忆"
    assert recent[1].content == "第二条记忆"


def test_search():
    """关键词搜索"""
    store = _make_store()
    store.add("dev", "Python 项目架构设计")
    store.add("dev", "Java 微服务部署")
    store.add("dev", "Python 测试框架选型")

    results = store.search("dev", "Python")
    assert len(results) == 2
    for item in results:
        assert "Python" in item.content


def test_delete():
    """删除单条记忆"""
    store = _make_store()
    mid = store.add("dev", "待删除的记忆")

    assert store.delete(mid) is True
    assert store.get_recent("dev") == []
    # 删除不存在的 ID 返回 False
    assert store.delete("nonexistent") is False


def test_clear():
    """清空某个 agent 的记忆"""
    store = _make_store()
    store.add("dev", "记忆1")
    store.add("dev", "记忆2")
    store.add("qa", "QA 记忆")

    count = store.clear("dev")
    assert count == 2
    assert store.get_recent("dev") == []
    # qa 的记忆不受影响
    assert len(store.get_recent("qa")) == 1


def test_multiple_agents():
    """不同 agent 的记忆互不干扰"""
    store = _make_store()
    store.add("dev", "dev 的记忆")
    store.add("qa", "qa 的记忆")
    store.add("product", "product 的记忆")

    dev_memories = store.get_recent("dev")
    assert len(dev_memories) == 1
    assert dev_memories[0].content == "dev 的记忆"

    qa_memories = store.get_recent("qa")
    assert len(qa_memories) == 1
    assert qa_memories[0].content == "qa 的记忆"

    # 搜索也互不干扰
    assert len(store.search("dev", "记忆")) == 1
    assert len(store.search("qa", "记忆")) == 1


def test_default_category():
    """默认 category 是 context"""
    store = _make_store()
    mid = store.add("dev", "一条记忆")

    items = store.get_recent("dev")
    assert len(items) == 1
    assert items[0].category == "context"

    # 指定 category
    store.add("dev", "一个决策", category="decision")
    decisions = store.search("dev", "决策")
    assert len(decisions) == 1
    assert decisions[0].category == "decision"
