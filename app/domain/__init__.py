"""Business rules of the billing, without any database or HTTP code.

Everything in this package works with plain Python values (``Decimal``,
``datetime`` and the dataclasses of ``models``), so it can be tested without
a database.
"""
