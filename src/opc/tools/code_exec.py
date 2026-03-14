"""代码执行工具：在子进程中安全执行代码片段"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass


@dataclass
class ExecResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False


def run_code(
    code: str,
    language: str = "python",
    timeout: int = 30,
    cwd: str | None = None,
) -> ExecResult:
    """执行代码并返回结果。

    Args:
        code: 要执行的代码字符串
        language: 编程语言，目前支持 "python"
        timeout: 超时秒数
        cwd: 工作目录
    """
    if language != "python":
        return ExecResult(
            exit_code=1,
            stdout="",
            stderr=f"不支持的语言: {language}",
        )

    try:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
        )
        return ExecResult(
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
        )
    except subprocess.TimeoutExpired:
        return ExecResult(
            exit_code=-1,
            stdout="",
            stderr=f"执行超时（{timeout}s）",
            timed_out=True,
        )
