---
name: Bugfix - Shipping Rate Rules
description: Fix shipping totals across normalized zones, conditional surcharges, and free-shipping rules.
type: bugfix
weight: 8.0
metadata:
  language: python
  timeout: 60
---

# Problem

Checkout prices are wrong for some shipping addresses. Zone matching should ignore surrounding whitespace and case. Metro and regional orders at or above the free-shipping threshold ship free, but remote orders never do. Rural and heavy-package surcharges apply only to paid shipping. A package is heavy only when its weight is strictly greater than 10 kg. Fix the rate calculation without changing tests.

# Files

```path=shipping/models.py
from dataclasses import dataclass


@dataclass
class Address:
    zone: str
    rural: bool = False
    weight_kg: float = 0.0
```

```path=shipping/rates.py
BASE_RATES = {
    "metro": 5.0,
    "regional": 9.0,
    "remote": 15.0,
}

FREE_SHIPPING_THRESHOLD = 100.0
RURAL_SURCHARGE = 4.0
HEAVY_SURCHARGE = 6.0


def shipping_total(subtotal, address):
    zone = address.zone.lower()
    rate = BASE_RATES.get(zone, BASE_RATES["regional"])
    if address.rural:
        rate += RURAL_SURCHARGE
    if address.weight_kg >= 10:
        rate += HEAVY_SURCHARGE
    if subtotal >= FREE_SHIPPING_THRESHOLD:
        return 0.0
    return rate
```

```path=tests/test_rates.py
from shipping.models import Address
from shipping.rates import shipping_total


def test_zone_matching_is_case_insensitive():
    assert shipping_total(20.0, Address(zone="Metro")) == 5.0
    assert shipping_total(20.0, Address(zone="REMOTE")) == 15.0


def test_zone_matching_ignores_surrounding_whitespace():
    assert shipping_total(20.0, Address(zone=" regional ")) == 9.0


def test_free_shipping_includes_exact_threshold_for_non_remote_zones():
    assert shipping_total(100.0, Address(zone="metro")) == 0.0
    assert shipping_total(120.0, Address(zone="regional", rural=True)) == 0.0


def test_remote_shipping_is_never_free():
    address = Address(zone=" REMOTE ", rural=True, weight_kg=12.0)
    assert shipping_total(250.0, address) == 25.0


def test_rural_surcharge_only_applies_to_paid_shipping():
    assert shipping_total(40.0, Address(zone="regional", rural=True)) == 13.0


def test_heavy_surcharge_uses_strict_boundary():
    assert shipping_total(40.0, Address(zone="regional", weight_kg=10.0)) == 9.0
    assert shipping_total(40.0, Address(zone="regional", weight_kg=10.1)) == 15.0


def test_unknown_zone_uses_regional_rate():
    assert shipping_total(10.0, Address(zone="island")) == 9.0
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=shipping/rates.py
BASE_RATES = {
    "metro": 5.0,
    "regional": 9.0,
    "remote": 15.0,
}

FREE_SHIPPING_THRESHOLD = 100.0
RURAL_SURCHARGE = 4.0
HEAVY_SURCHARGE = 6.0


def shipping_total(subtotal, address):
    zone = address.zone.strip().lower()
    if zone != "remote" and subtotal >= FREE_SHIPPING_THRESHOLD:
        return 0.0

    rate = BASE_RATES.get(zone, BASE_RATES["regional"])
    if address.rural:
        rate += RURAL_SURCHARGE
    if address.weight_kg > 10:
        rate += HEAVY_SURCHARGE
    return rate
```
