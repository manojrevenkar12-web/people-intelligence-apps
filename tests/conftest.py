import pytest

from pia.world.company import build


@pytest.fixture(scope="session")
def world():
    return build(1)


@pytest.fixture(scope="session")
def detected(world):
    """One year of nightly syncs and checks (about a minute): shared by the tests that need it."""
    from pia.lab.sim import detect
    return detect(world)
