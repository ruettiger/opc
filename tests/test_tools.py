"""工具模块单元测试"""

from __future__ import annotations

from opc.tools.code_exec import ExecResult, run_code


def test_run_code_success():
    """执行简单 Python 代码应返回正确输出"""
    result = run_code("print('hello')")
    assert isinstance(result, ExecResult)
    assert result.exit_code == 0
    assert result.stdout.strip() == "hello"
    assert result.stderr == ""
    assert result.timed_out is False


def test_run_code_error():
    """执行有错误的代码应返回非零退出码"""
    result = run_code("raise ValueError('boom')")
    assert result.exit_code != 0
    assert "ValueError" in result.stderr
    assert result.timed_out is False


def test_run_code_timeout():
    """执行超时的代码应标记 timed_out"""
    result = run_code("import time; time.sleep(10)", timeout=1)
    assert result.timed_out is True
    assert result.exit_code == -1


def test_run_code_unsupported_language():
    """不支持的语言应返回错误"""
    result = run_code("console.log('hi')", language="javascript")
    assert result.exit_code == 1
    assert "不支持" in result.stderr
