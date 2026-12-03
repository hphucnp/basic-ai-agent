import asyncio
import json
import re
import unicodedata
from pathlib import Path
from typing import TypedDict

from openai import APIError
from openai.types.responses import ResponseInputParam

CASES_PATH = Path(__file__).resolve().parents[1] / "evals" / "cases.json"


class EvaluationCase(TypedDict):
    id: str
    question: str
    expected_tools: list[str]
    expected_facts: list[list[str]]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).casefold()
    text = text.replace("*", "").replace("`", "")
    return " ".join(text.replace("_", " ").replace("-", " ").split())


def contains_fact(normalized_answer: str, phrase: str) -> bool:
    pattern = re.escape(normalize(phrase))
    return re.search(rf"(?<!\w){pattern}(?!\w)", normalized_answer) is not None


async def main() -> int:
    from app.agent import run_agent

    cases: list[EvaluationCase] = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    passed = 0
    for case in cases:
        history: ResponseInputParam = []
        try:
            answer = await run_agent(case["question"], history=history)
        except (APIError, TimeoutError) as error:
            print(f"ERROR {case['id']}: {type(error).__name__}: {error}")
            continue

        actual_tools = [
            item.get("name") for item in history if item.get("type") == "function_call"
        ]
        tools_ok = actual_tools == case["expected_tools"]
        normalized_answer = normalize(answer or "")
        missing_facts = [
            alternatives
            for alternatives in case["expected_facts"]
            if not any(
                contains_fact(normalized_answer, phrase) for phrase in alternatives
            )
        ]
        facts_ok = bool(normalized_answer) and not missing_facts
        case_passed = tools_ok and facts_ok
        passed += case_passed

        result = "PASS" if case_passed else "FAIL"
        tools_result = "OK" if tools_ok else "FAIL"
        facts_result = "OK" if facts_ok else "FAIL"
        print(f"{result} {case['id']} (tools={tools_result}, facts={facts_result})")
        if not tools_ok:
            print(
                f"  Expected tools: {case['expected_tools']}, observed: {actual_tools}"
            )
        if not facts_ok:
            print(f"  Missing fact groups: {missing_facts}")
            print(f"  Answer: {answer or '(empty)'}")

    print(f"{passed}/{len(cases)} cases passed")
    return int(passed != len(cases))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
