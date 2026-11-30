import os

import httpx
import pytest

BASE = os.environ.get("ANVAYA_API", "http://localhost:8000")
DEFAULT_STOCK = {"Kamla Sharma": {"Metformin": 40, "Amlodipine": 4, "Thyroxine": 60},
                 "Lakshmi Iyer": {"Metformin": 50, "Telmisartan": 24, "Atorvastatin": 18}}


@pytest.fixture(scope="session")
def api():
    with httpx.Client(base_url=BASE, timeout=60) as c:
        c.get("/health").raise_for_status()
        yield c


@pytest.fixture(scope="session")
def providers(api):
    return api.get("/health/providers").json()


@pytest.fixture
def patients(api):
    """Reset stock/active flags so every scenario starts from the seeded medicine state."""
    ps = {p["name"]: p for p in api.get("/patients").json()}
    for name, stocks in DEFAULT_STOCK.items():
        for m in ps[name]["medicines"]:
            if m["brand"] in stocks:
                api.patch(f"/medicines/{m['id']}", json={"stock": stocks[m["brand"]], "active": True})
    return {n: api.get(f"/patients/{p['id']}").json() for n, p in ps.items()}


class Call:
    def __init__(self, api, pid, slot="morning", direction="outbound"):
        self.api = api
        r = api.post("/calls", json={"patient_id": pid, "slot": slot, "direction": direction}).json()
        self.id = r["call_id"]
        self.turns = [r["turn"]]

    @property
    def last(self):
        return self.turns[-1]

    def say(self, text=None, event="speech"):
        assert not self.last["ended"], f"call already ended: {self.last['line']}"
        data = {"event": event}
        if text is not None:
            data["text"] = text
        r = self.api.post(f"/calls/{self.id}/turn", data=data)
        assert r.status_code == 200, r.text
        self.turns.append(r.json())
        return self.last

    def run(self, *answers):
        for a in answers:
            self.say(a)
        return self.last

    def lines(self):
        return [t["line"] for t in self.turns]


@pytest.fixture
def start(api):
    return lambda pid, **kw: Call(api, pid, **kw)
