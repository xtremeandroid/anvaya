from datetime import datetime, timedelta, timezone

import pytest

from app import clock
from app.engine import keywords as kw
from app.engine import nlu
from app.engine.call_engine import CallEngine
from app.models import Call, Patient
from app.providers import gemini
from app.schemas import MedInfo, NLUContext
from app.seed import seed

LIMITS = {"sugar_max": 250, "sugar_min": 70, "bp_sys_max": 160, "bp_sys_min": 90}


# C1: medicine mentions must not be red flags


# Live finding: a timed-out model must not trigger a cascade of slow retries
def test_deadline_not_retried(monkeypatch):
    calls = []

    class Models:
        def generate_content(self, model, contents, config):
            calls.append(model)
            raise Exception("504 DEADLINE_EXCEEDED")

    class Client:
        models = Models()

    from google.genai import types
    monkeypatch.setattr(gemini, "_get_client", lambda t: (Client(), types, types.HttpOptions(timeout=10000)))
    with pytest.raises(Exception):
        gemini._generate("x", {}, 10)
    assert len(calls) == 1
