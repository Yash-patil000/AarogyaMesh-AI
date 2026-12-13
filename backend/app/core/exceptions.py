"""Domain exceptions mapped cleanly to safe HTTP API responses."""

from __future__ import annotations


class AppError(Exception):
    """Base application error carrying a safe client-facing message and code."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "APPLICATION_ERROR",
        error: str = "application_error",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.error = error


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, identifier: object) -> None:
        super().__init__(
            f"{resource} '{identifier}' was not found.",
            status_code=404,
            code="NOT_FOUND",
            error="not_found",
        )


class ValidationDomainError(AppError):
    """Raised when business or capacity invariants reject an input."""

    def __init__(self, message: str, code: str = "VALIDATION_ERROR") -> None:
        super().__init__(
            message,
            status_code=422,
            code=code,
            error="validation_error",
        )
