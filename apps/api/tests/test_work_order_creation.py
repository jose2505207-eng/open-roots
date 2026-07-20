"""Invariant 2: a WorkOrder can only come into existence inside `approve_proposal`."""

from __future__ import annotations

import inspect
import uuid

import pytest
from openroots_api.actor import ActorContext
from openroots_api.services import workflow
from openroots_api.services.errors import NotFoundError
from sqlalchemy.orm import Session


def test_work_order_constructor_appears_only_in_approve_proposal() -> None:
    """No other function in the service module constructs a `WorkOrder(...)`."""
    source = inspect.getsource(workflow)
    functions_constructing_work_order = [
        name
        for name, func in inspect.getmembers(workflow, inspect.isfunction)
        if func.__module__ == workflow.__name__ and "WorkOrder(" in inspect.getsource(func)
    ]
    assert functions_constructing_work_order == ["approve_proposal"]
    assert source.count("WorkOrder(") == 1


def test_work_order_actions_are_impossible_without_an_approved_proposal(
    db_session: Session, reviewer_actor: ActorContext
) -> None:
    bogus_work_order_id = str(uuid.uuid4())
    with pytest.raises(NotFoundError):
        workflow.complete_work_order(
            db_session,
            work_order_id=bogus_work_order_id,
            actor=reviewer_actor,
            correlation_id=str(uuid.uuid4()),
        )
    with pytest.raises(NotFoundError):
        workflow.record_evidence(
            db_session,
            work_order_id=bogus_work_order_id,
            actor=reviewer_actor,
            evidence_type="photo",
            data={"url": "https://example.com/photo.jpg"},
            correlation_id=str(uuid.uuid4()),
        )
