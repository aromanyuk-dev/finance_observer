class DomainError(Exception):
    """Base class for domain-level errors."""


class ReportNotFound(DomainError):
    pass


class InvalidReportRequest(DomainError):
    pass


class TickerNotFound(DomainError):
    pass


class SecEdgarError(DomainError):
    pass
