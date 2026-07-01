from __future__ import annotations

from app.agent.constraints import HiringContext
from app.agent.intent import Intent


def should_refuse(intent: Intent) -> bool:
    return intent in {Intent.OFF_TOPIC, Intent.PROMPT_INJECTION}


def should_compare(intent: Intent) -> bool:
    return intent == Intent.COMPARISON


def should_ask_clarification(intent: Intent, context: HiringContext) -> bool:
    return intent == Intent.VAGUE or not context.has_minimum_information()


def clarification_question(context: HiringContext) -> str:
    if not context.role:
        return "What role or skill area are you hiring for?"
    if not context.skills and not context.required_test_types:
        return "Which skills or assessment type should the test cover?"
    return "What seniority level should the assessment target?"

