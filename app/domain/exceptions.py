"""Errors of the domain.

The services raise these errors and ``app.api.errors`` turns them into HTTP
responses, so the business code never deals with status codes.
"""


class BillingError(Exception):
    """Base class for all the errors of the domain."""


class ServiceNotFoundError(BillingError):
    """The requested service does not exist. Returned as 404.

    Attributes:
        service_id: Id of the service that was requested.
    """

    def __init__(self, service_id: int):
        super().__init__(f"Service {service_id} not found")
        self.service_id = service_id


class NoDataError(BillingError):
    """The service exists but has no records in the requested period. Returned as 404."""


class TariffNotFoundError(BillingError):
    """There is no tariff for the market, voltage level and cdi of the service.

    It means the tariffs table is incomplete, so it is returned as 409.
    """


class MissingPriceError(BillingError):
    """An hour with injection has no XM price, so EE2 can not be calculated.

    It means the XM prices table is incomplete, so it is returned as 409.
    """
