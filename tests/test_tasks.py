from __future__ import annotations

import pytest

from backend.core.types import TaskDefinition, TaskDifficulty
from backend.core.exceptions import TaskNotFoundError, TaskValidationError
from backend.tasks.loader import load_task, load_all_tasks
from backend.tasks.validator import validate_task, validate_url, validate_success_criteria
from backend.tasks.registry import TaskRegistry


@pytest.fixture(autouse=True)
def reset_registry():
    """Reset TaskRegistry singleton between tests."""
    TaskRegistry.reset()
    yield
    TaskRegistry.reset()


# --- load_task ---


async def test_load_task_valid():
    task = await load_task("find-product-price")
    assert task.id == "find-product-price"
    assert task.name == "Find Product Price"
    assert task.difficulty == TaskDifficulty.EASY


async def test_load_task_not_found():
    with pytest.raises(TaskNotFoundError):
        await load_task("nonexistent-task-xyz")


# --- load_all_tasks ---


async def test_load_all_tasks():
    tasks = await load_all_tasks()
    assert len(tasks) >= 6
    ids = [t.id for t in tasks]
    assert "find-product-price" in ids
    assert "fill-contact-form" in ids


# --- validate_url ---


def test_validate_url_valid():
    assert validate_url("https://www.example.com") is True
    assert validate_url("http://localhost:8080") is True


def test_validate_url_invalid():
    with pytest.raises(TaskValidationError):
        validate_url("not-a-url")
    with pytest.raises(TaskValidationError):
        validate_url("ftp://example.com")
    with pytest.raises(TaskValidationError):
        validate_url("")


# --- validate_success_criteria ---


def test_validate_success_criteria_valid():
    assert validate_success_criteria({"type": "extraction", "fields": ["price"]}) is True
    assert validate_success_criteria({"type": "navigation", "target_url": "https://x.com"}) is True
    assert validate_success_criteria({"type": "form_fill", "fields": ["name"]}) is True


def test_validate_success_criteria_missing_type():
    with pytest.raises(TaskValidationError):
        validate_success_criteria({"fields": ["price"]})


def test_validate_success_criteria_invalid_type():
    with pytest.raises(TaskValidationError):
        validate_success_criteria({"type": "unknown_type"})


def test_validate_success_criteria_extraction_no_fields():
    with pytest.raises(TaskValidationError):
        validate_success_criteria({"type": "extraction"})
    with pytest.raises(TaskValidationError):
        validate_success_criteria({"type": "extraction", "fields": []})


def test_validate_success_criteria_navigation_no_url():
    with pytest.raises(TaskValidationError):
        validate_success_criteria({"type": "navigation"})


# --- validate_task ---


def test_validate_task_valid():
    task = TaskDefinition(
        id="test-task",
        name="Test Task",
        description="A test",
        start_url="https://example.com",
        time_limit=60,
        success_criteria={"type": "extraction", "fields": ["data"]},
    )
    assert validate_task(task) is True


def test_validate_task_bad_id():
    task = TaskDefinition(
        id="Bad_ID!",
        name="Test",
        description="A test",
        start_url="https://example.com",
        success_criteria={"type": "extraction", "fields": ["data"]},
    )
    with pytest.raises(TaskValidationError):
        validate_task(task)


def test_validate_task_bad_url():
    task = TaskDefinition(
        id="test-task",
        name="Test",
        description="A test",
        start_url="not-a-url",
        success_criteria={"type": "extraction", "fields": ["data"]},
    )
    with pytest.raises(TaskValidationError):
        validate_task(task)


# --- TaskRegistry singleton ---


def test_registry_singleton():
    r1 = TaskRegistry()
    r2 = TaskRegistry()
    assert r1 is r2


# --- TaskRegistry operations ---


async def test_registry_load_and_get():
    registry = TaskRegistry()
    await registry.load()
    task = registry.get("find-product-price")
    assert task.id == "find-product-price"


async def test_registry_get_not_found():
    registry = TaskRegistry()
    await registry.load()
    with pytest.raises(TaskNotFoundError):
        registry.get("nonexistent")


async def test_registry_list_all():
    registry = TaskRegistry()
    await registry.load()
    tasks = registry.list_all()
    assert len(tasks) >= 6
    # Verify sorted by id
    ids = [t.id for t in tasks]
    assert ids == sorted(ids)


async def test_registry_search_by_tags():
    registry = TaskRegistry()
    await registry.load()
    results = registry.search(["github"])
    assert any(t.id == "find-github-stars" for t in results)


async def test_registry_search_no_match():
    registry = TaskRegistry()
    await registry.load()
    results = registry.search(["nonexistent-tag-xyz"])
    assert len(results) == 0


async def test_registry_add_custom():
    registry = TaskRegistry()
    await registry.load()
    custom = TaskDefinition(
        id="custom-test",
        name="Custom Test",
        description="A custom test task",
        start_url="https://example.com",
        time_limit=30,
        success_criteria={"type": "extraction", "fields": ["result"]},
        tags=["custom"],
    )
    registry.add_custom(custom)
    assert registry.get("custom-test").id == "custom-test"
    assert any(t.id == "custom-test" for t in registry.search(["custom"]))
