"""Deterministic isolated Python code execution engine with timeout safety (V3.4)."""

import asyncio
import logging
import sys
import tempfile
import time
from pathlib import Path

from pydantic import BaseModel

from app.llm.client import GroqLLMClient

logger = logging.getLogger(__name__)


class CodeExecutionResult(BaseModel):
    """Result of deterministic code execution sandbox."""

    is_passed: bool
    stdout: str = ""
    stderr: str = ""
    execution_time_ms: float = 0.0
    failed_assertion: str | None = None
    pedagogical_feedback: str | None = None


class CodeEvaluator:
    """Safely evaluates user Python submissions against unit test assertions in isolated subprocesses."""

    def __init__(self, llm_client: GroqLLMClient | None = None) -> None:
        self.llm = llm_client or GroqLLMClient()

    async def evaluate_submission(
        self,
        student_code: str,
        test_assertions: str,
        timeout_seconds: float = 3.0,
        generate_pedagogical_hint: bool = True,
    ) -> CodeExecutionResult:
        """Run student code with assertions in an isolated subprocess.

        Returns CodeExecutionResult. LLM is strictly used for explanatory feedback, NOT as correctness oracle.
        """
        combined_script = f"{student_code}\n\n# --- Test Suite ---\n{test_assertions}\n"

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as tmp:
            tmp.write(combined_script)
            tmp_path = Path(tmp.name)

        start_t = time.perf_counter()
        try:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                str(tmp_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout_b, stderr_b = await asyncio.wait_for(
                    process.communicate(), timeout=timeout_seconds
                )
                duration_ms = round((time.perf_counter() - start_t) * 1000.0, 2)
                stdout_str = stdout_b.decode("utf-8", errors="replace")
                stderr_str = stderr_b.decode("utf-8", errors="replace")
                is_passed = process.returncode == 0
            except TimeoutError:
                process.kill()
                duration_ms = round(timeout_seconds * 1000.0, 2)
                stdout_str = ""
                stderr_str = f"ExecutionTimedOut: Code execution exceeded {timeout_seconds}s limit (possible infinite loop)."
                is_passed = False

        except Exception as e:
            duration_ms = round((time.perf_counter() - start_t) * 1000.0, 2)
            stdout_str = ""
            stderr_str = f"ExecutionError: {e}"
            is_passed = False
        finally:
            try:
                tmp_path.unlink(missing_ok=True)
            except Exception:
                pass

        failed_assertion = None
        feedback = None

        if not is_passed:
            if "AssertionError" in stderr_str:
                failed_assertion = "AssertionError: One or more test assertions failed."

            if generate_pedagogical_hint:
                try:
                    hint_prompt = (
                        f"Student Code:\n```python\n{student_code}\n```\n\n"
                        f"Error Output:\n```\n{stderr_str}\n```\n\n"
                        "Give a concise, helpful 1-2 sentence hint to guide the learner on how to fix their error without revealing the full answer."
                    )
                    feedback = await self.llm.generate_text(
                        prompt=hint_prompt,
                        system_prompt="You are a supportive, concise computer science tutor.",
                    )
                except Exception as exc:
                    logger.warning(f"Could not generate LLM feedback: {exc}")
                    feedback = "Check your edge cases and make sure your return types match the specification."
        else:
            feedback = "All test assertions passed successfully!"

        return CodeExecutionResult(
            is_passed=is_passed,
            stdout=stdout_str,
            stderr=stderr_str,
            execution_time_ms=duration_ms,
            failed_assertion=failed_assertion,
            pedagogical_feedback=feedback,
        )
