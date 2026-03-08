from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from ticktick_sdk.exceptions import TickTickAPIError
from ticktick_sdk.models import Tag
from ticktick_sdk.tools.inputs import TaskCreateItem
from ticktick_sdk.unified.api import UnifiedTickTickAPI


def _build_api() -> UnifiedTickTickAPI:
    api = UnifiedTickTickAPI.__new__(UnifiedTickTickAPI)
    api._initialized = True  # type: ignore[attr-defined]
    api._router = SimpleNamespace(has_v2=True)  # type: ignore[attr-defined]
    api._v2_client = SimpleNamespace()  # type: ignore[attr-defined]
    api._inbox_id = "inbox123456"  # type: ignore[attr-defined]
    return api


@pytest.mark.unit
async def test_batch_update_tasks_priority_string_maps_without_value_error() -> None:
    api = _build_api()

    captured: dict[str, object] = {}

    async def _fake_batch_tasks(*, update: list[dict[str, object]]) -> dict[str, object]:
        captured["update"] = update
        return {"id2etag": {"task1": "etag1"}, "id2error": {}}

    api._v2_client.batch_tasks = AsyncMock(side_effect=_fake_batch_tasks)  # type: ignore[attr-defined]

    response = await api.batch_update_tasks([{
        "task_id": "task1",
        "project_id": "project1",
        "priority": "high",
    }])

    assert response["id2etag"]["task1"] == "etag1"
    update_payload = captured["update"]
    assert isinstance(update_payload, list)
    assert update_payload[0]["priority"] == 5


@pytest.mark.unit
async def test_batch_update_tasks_priority_invalid_string_raises_api_error() -> None:
    api = _build_api()
    api._v2_client.batch_tasks = AsyncMock()  # type: ignore[attr-defined]

    with pytest.raises(TickTickAPIError, match="Invalid priority value"):
        await api.batch_update_tasks([{
            "task_id": "task1",
            "project_id": "project1",
            "priority": "urgent",
        }])


@pytest.mark.unit
async def test_update_tag_accepts_lookup_by_label_and_uses_canonical_name() -> None:
    api = _build_api()

    list_tags = AsyncMock(side_effect=[
        [Tag(name="mynewtag", label="My New Tag", color="#123456")],
        [Tag(name="mynewtag", label="My New Tag", color="#abcdef")],
    ])
    api.list_tags = list_tags  # type: ignore[method-assign]
    api._v2_client.update_tag = AsyncMock()  # type: ignore[attr-defined]

    updated = await api.update_tag("My New Tag", color="#abcdef")

    assert updated.name == "mynewtag"
    kwargs = api._v2_client.update_tag.await_args.kwargs  # type: ignore[attr-defined]
    assert kwargs["name"] == "mynewtag"
    assert kwargs["label"] == "My New Tag"


@pytest.mark.unit
async def test_batch_create_tasks_passes_column_id_to_v2_create_task() -> None:
    api = _build_api()

    created_task = object()
    api.get_task = AsyncMock(return_value=created_task)  # type: ignore[method-assign]
    api._v2_client.set_task_parent = AsyncMock()  # type: ignore[attr-defined]
    api._v2_client.create_task = AsyncMock(  # type: ignore[attr-defined]
        return_value={"id2etag": {"a" * 24: "etag"}, "id2error": {}},
    )

    result = await api.batch_create_tasks([{
        "title": "task with column",
        "project_id": "b" * 24,
        "column_id": "c" * 24,
    }])

    assert result == [created_task]
    kwargs = api._v2_client.create_task.await_args.kwargs  # type: ignore[attr-defined]
    assert kwargs["column_id"] == "c" * 24


@pytest.mark.unit
def test_task_create_item_accepts_column_id() -> None:
    item = TaskCreateItem(title="Test task", column_id="d" * 24)
    assert item.column_id == "d" * 24
