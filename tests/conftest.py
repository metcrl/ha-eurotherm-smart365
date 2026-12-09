"""Fixtures for the Eurotherm Smart365 tests."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import logging

import pytest

from .fake_device import FakeSmart365


@pytest.fixture
async def device(socket_enabled) -> AsyncGenerator[FakeSmart365]:
    """A running fake panel."""
    fake = FakeSmart365()
    await fake.start()
    yield fake
    await fake.stop()


@pytest.fixture(autouse=True)
def no_deprecated_api(caplog: pytest.LogCaptureFixture):
    """Fail when Home Assistant reports this integration using a deprecated API.

    HA only logs these ("Detected that custom integration ..."), so a test would pass anyway.
    """
    yield
    reports = [
        r.getMessage()
        for r in caplog.get_records("call")
        if r.levelno >= logging.WARNING and r.getMessage().startswith("Detected ")
        and "eurotherm_smart365" in r.getMessage()
    ]
    assert not reports, reports
