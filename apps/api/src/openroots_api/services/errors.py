"""Typed domain errors raised by the service layer.

Kept distinct from HTTP status codes on purpose: Slice B maps these to
responses (`AuthorizationError` -> 403, `InvalidStateTransitionError` -> 409,
`NotFoundError` -> 404) without the service layer knowing anything about HTTP.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for all typed service-layer errors."""


class AuthorizationError(DomainError):
    """Raised when an actor is not permitted to perform a mutation (D4)."""


class InvalidStateTransitionError(DomainError):
    """Raised when a requested state transition is not in the state machine (A4/A5)."""


class NotFoundError(DomainError):
    """Raised when a referenced entity does not exist (or is not visible to the actor)."""
