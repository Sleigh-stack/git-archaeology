from __future__ import annotations

import pytest

FIXTURE_LOG = (
    "\x01a1b2c3d\x02Ada Lovelace\x02ada@example.com\x022026-03-02T09:15:00+05:30\x02Add the sampler\n"
    "120\t0\tsrc/sampler.py\n"
    "8\t2\tREADME.md\n"
    "\x01b2c3d4e\x02Grace Hopper\x02grace@example.com\x022026-03-05T11:00:00+05:30\x02Ship artwork\n"
    "-\t-\tassets/logo.png\n"
    "4\t0\tsrc/sampler.py\n"
    "\x01c3d4e5f\x02Ada Lovelace\x02ada@example.com\x022026-03-09T18:40:00+05:30\x02Fix sampler edge case\n"
    "6\t3\tsrc/sampler.py\n"
    "1\t1\tREADME.md\n"
)


@pytest.fixture
def fixture_log() -> str:
    return FIXTURE_LOG
