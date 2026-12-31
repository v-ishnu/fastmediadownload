from __future__ import annotations


class AppError(Exception):
    """Base application error carrying an HTTP status code and machine-readable code."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "bad_request",
        details: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


class InvalidURLError(AppError):
    def __init__(self, message: str = "Invalid or unsupported URL.", details: str | None = None) -> None:
        super().__init__(message, status_code=400, code="invalid_url", details=details)


class UnsupportedPlatformError(AppError):
    def __init__(self, message: str = "This platform is not supported.") -> None:
        super().__init__(message, status_code=400, code="unsupported_platform")


class SecurityBlockError(AppError):
    def __init__(self, message: str = "URL blocked by security policy.") -> None:
        super().__init__(message, status_code=403, code="security_blocked")


class RateLimitExceededError(AppError):
    def __init__(self, retry_after: int) -> None:
        super().__init__(
            f"Too many requests. Please try again in {retry_after} seconds.",
            status_code=429,
            code="rate_limit_exceeded",
        )
        self.retry_after = retry_after


class ExtractionError(AppError):
    """
    Upstream extraction failure. Defaults to 502 Bad Gateway so it is clearly
    distinguished from Pydantic request validation errors (HTTP 422).
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        code: str = "extraction_failed",
        details: str | None = None,
    ) -> None:
        super().__init__(message, status_code=status_code, code=code, details=details)


class AccessRestrictedError(ExtractionError):
    def __init__(self, message: str, *, details: str | None = None) -> None:
        super().__init__(message, status_code=403, code="access_restricted", details=details)


class MediaNotFoundError(AppError):
    def __init__(self, message: str = "The requested media or file was not found.") -> None:
        super().__init__(message, status_code=404, code="not_found")


class MediaProcessingError(AppError):
    def __init__(self, message: str, *, code: str = "processing_failed", details: str | None = None) -> None:
        super().__init__(message, status_code=500, code=code, details=details)


class ServerBusyError(AppError):
    def __init__(self, message: str = "Server is currently at capacity. Please try again shortly.") -> None:
        super().__init__(message, status_code=503, code="server_busy")


class FileTooLargeError(AppError):
    def __init__(self, message: str = "Media exceeds the maximum permitted file size.") -> None:
        super().__init__(message, status_code=413, code="file_too_large")
