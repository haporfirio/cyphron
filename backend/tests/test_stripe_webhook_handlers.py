"""Regression tests for Stripe webhook handler payload normalization.

Covers bug found during Phase 14 14-04 smoke test: Stripe SDK v15+ returns
StripeObject whose .get() is intercepted as a key lookup (not a method),
causing AttributeError on live webhook payloads even though unit tests with
dict mocks passed.

The fix: _as_plain_dict() helper in stripe_webhooks.py normalizes
StripeObject -> dict before calling .get().
"""

from stripe._stripe_object import StripeObject

from app.api.stripe_webhooks import _as_plain_dict


def test_as_plain_dict_converts_stripe_object():
    """Regression: StripeObject must become a dict so .get() works."""
    obj = StripeObject.construct_from(
        {"subscription": "sub_abc", "id": "in_test"},
        key="sk_test_dummy",
    )
    result = _as_plain_dict(obj)
    assert isinstance(result, dict), "Must return a plain dict"
    assert result.get("subscription") == "sub_abc"
    assert result.get("id") == "in_test"
    assert result.get("missing_field") is None


def test_as_plain_dict_passthrough_for_plain_dict():
    """Test dict mocks must still work (backwards compatibility)."""
    d = {"subscription": "sub_xyz"}
    result = _as_plain_dict(d)
    assert result is d or result == d
    assert result.get("subscription") == "sub_xyz"
    assert result.get("nonexistent") is None


def test_stripe_object_raw_get_raises_attribute_error():
    """Prove the original bug still exists on raw StripeObject (documentation).

    This test pins the behavior that motivated _as_plain_dict. If Stripe SDK
    ever fixes this in a future version, this test will start failing — at
    which point we can evaluate whether _as_plain_dict is still needed.
    """
    obj = StripeObject.construct_from(
        {"subscription": "sub_abc"}, key="sk_test_dummy"
    )
    try:
        obj.get("subscription")
        raised = False
    except AttributeError:
        raised = True
    assert raised, (
        "StripeObject.get() unexpectedly worked — re-evaluate _as_plain_dict"
    )
