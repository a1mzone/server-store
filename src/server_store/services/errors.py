class ServiceError(Exception):
    """Base class for service-layer errors."""


class NotFoundError(ServiceError):
    pass


class InsufficientStockError(ServiceError):
    pass


class InvalidStateError(ServiceError):
    pass
