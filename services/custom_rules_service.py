"""Application services for user-defined local detection rules."""
from __future__ import annotations

from db.storage import (
    add_custom_rule as _add_custom_rule,
    delete_custom_rule as _delete_custom_rule,
    get_custom_rules as _get_custom_rules,
)


def create_custom_rule(keyword: str, label: str, explanation: str) -> bool:
    return _add_custom_rule(keyword, label, explanation)


def get_saved_custom_rules() -> list[tuple]:
    return _get_custom_rules()


def remove_custom_rule(rule_id: int) -> None:
    _delete_custom_rule(rule_id)
