from __future__ import annotations

import re
import urllib.parse

from loguru import logger

from backend.core.types import SuccessCriteriaType, TaskDefinition
from backend.core.exceptions import TaskValidationError


def validate_url(url: str) -> bool:
    """Validate that a URL has a valid scheme and netloc."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise TaskValidationError(f"Invalid URL: {url}")
    return True


def validate_success_criteria(criteria: dict) -> bool:
    """Validate success criteria has required fields based on type."""
    if "type" not in criteria:
        raise TaskValidationError("Success criteria must have a 'type' key")

    valid_types = {t.value for t in SuccessCriteriaType}
    if criteria["type"] not in valid_types:
        raise TaskValidationError(
            f"Invalid success criteria type: {criteria['type']}. Must be one of {valid_types}"
        )

    criteria_type = criteria["type"]

    if criteria_type in ("extraction", "comparison", "form_fill"):
        fields = criteria.get("fields")
        if not fields or not isinstance(fields, list) or len(fields) == 0:
            raise TaskValidationError(
                f"Success criteria type '{criteria_type}' requires a non-empty 'fields' list"
            )

    if criteria_type == "navigation":
        target_url = criteria.get("target_url")
        if not target_url or not isinstance(target_url, str):
            raise TaskValidationError(
                "Success criteria type 'navigation' requires a 'target_url' string"
            )

    return True


def validate_task(task: TaskDefinition) -> bool:
    """Validate a full task definition."""
    if not re.match(r"^[a-z0-9-]+$", task.id):
        raise TaskValidationError(
            f"Task id must match ^[a-z0-9-]+$, got: {task.id!r}"
        )

    if not task.name.strip():
        raise TaskValidationError("Task name must not be empty")

    if not task.description.strip():
        raise TaskValidationError("Task description must not be empty")

    if task.time_limit <= 0:
        raise TaskValidationError(f"Task time_limit must be > 0, got: {task.time_limit}")

    validate_url(task.start_url)
    validate_success_criteria(task.success_criteria)

    logger.debug(f"Task '{task.id}' validated successfully")
    return True
