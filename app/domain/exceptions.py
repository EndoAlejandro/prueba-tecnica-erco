class BillingError(Exception):
    """Base class for the errors of the domain"""


class ServiceNotFoundError(BillingError):
    def __init__(self, service_id: int):
        super().__init__(f"Service {service_id} not found")
        self.service_id = service_id


class NoDataError(BillingError):
    """The service exists but there are no records for the requested period"""


class TariffNotFoundError(BillingError):
    """There is no tariff for the market, voltage level and cdi of the service"""


class MissingPriceError(BillingError):
    """An hour with injection has no XM price"""
