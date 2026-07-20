"""Maps typed service-layer errors onto HTTP responses (Slice B).

`AuthorizationError` -> 403, `InvalidStateTransitionError` -> 409,
`NotFoundError` -> 404. Cross-org access is never surfaced through this map:
routers check org ownership themselves and raise a plain 404 *before* calling
the service layer, so existence never leaks across an organization boundary.
"""

from __future__ import annotations

from fastapi import HTTPException

from openroots_api.services.errors import (
    AuthorizationError,
    DomainError,
    InvalidStateTransitionError,
    NotFoundError,
)


def domain_error_to_http(exc: DomainError) -> HTTPException:
    if isinstance(exc, AuthorizationError):
        return HTTPException(status_code=403, detail=str(exc))
    if isinstance(exc, InvalidStateTransitionError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


__all__ = ["domain_error_to_http"]
