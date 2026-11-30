"""API-level E2E scenarios against the running stack. IDs refer to docs/qa/e2e-test-plan.md."""
from datetime import date


def med(p, brand):
    return next(m for m in p["medicines"] if m["brand"] == brand)


def today_status(api, pid, brand, slot="morning"):
    t = api.get(f"/patients/{pid}").json()["today"]
    return next(x for x in t if x["brand"] == brand and x["slot"] == slot)


def alerts_for_call(api, call_id):
    return [a for a in api.get("/alerts").json() if a["call_id"] == call_id]


# ---------- 1. outbound happy path
def test_F1_F7_hindi_happy_path(api, patients, start):
    k = patients["Kamla Sharma"]
    c = start(k["id"])
    assert c.last["line"].startswith("Namaste Sharma ji, main Anvaya. Subah")
    assert c.say("haan bolo")["line"] == "Metformin, safed gol goli, le li?"
    assert "Amlodipine" in c.say("haan le li")["line"]
    assert c.say("nahi li")["line"] == "Koi baat nahi. Kyun reh gayi?"
    assert c.say("chakkar aata hai isse")["line"] == "Kab se?"
    assert "Thyroxine" in c.say("do din se")["line"]
    assert "Neend" in c.say("haan le li")["line"]
    assert "Bhookh" in c.say("theek")["line"]
    assert "Amlodipine ki kitni goliyan" in c.say("theek hai")["line"]
    assert c.say("das")["line"] == "Das goliyan. Sahi?"
    summary = c.say("haan")["line"]
    assert "Metformin li" in summary and "Amlodipine nahi li" in summary and "chakkar" in summary
    end = c.say("haan")
    assert end["ended"] and end["line"].endswith("Agli baat shaam 8 baje.")
    assert today_status(api, k["id"], "Metformin")["status"] == "taken"
    am = today_status(api, k["id"], "Amlodipine")
    assert am["status"] == "missed" and am["reason"] == "side_effect"
    p = api.get(f"/patients/{k['id']}").json()
    assert med(p, "Amlodipine")["stock"] == 10
    types = {a["type"] for a in alerts_for_call(api, c.id)}
    assert {"low_stock", "side_effect"} <= types


def test_F3_pending_schedules_recheck(api, patients, start):
    k = patients["Kamla Sharma"]
    c = start(k["id"])
    c.run("haan bolo", "abhi leta hoon")
    # Look for this call's recheck specifically: around call times the real scheduler also
    # creates/retries slot calls, so counting all scheduled calls is time-of-day flaky.
    newer = [x for x in api.get(f"/patients/{k['id']}/calls").json()
             if x["status"] == "scheduled" and x["id"] > c.id and x["slot"] == "morning"]
    assert len(newer) == 1
    assert "bees minute" in c.turns[-1]["line"]


def test_F5_wellbeing_followup(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    c.run("haan bolo", "haan le li", "haan le li", "haan le li")
    assert "Thoda batayiye" in c.say("neend nahi aayi")["line"]
    assert "Bhookh" in c.say("raat bhar jaagti rahi")["line"]


def test_F8_tamil_call(api, patients, start):
    l = patients["Lakshmi Iyer"]
    c = start(l["id"])
    assert c.last["line"].startswith("வணக்கம் Lakshmi amma")
    assert "Metformin" in c.say("சரி சொல்லுங்க")["line"]
    assert "Telmisartan" in c.say("ஆமா சாப்பிட்டேன்")["line"]
    assert "தூக்கம்" in c.say("ஆமா சாப்பிட்டேன்")["line"]
    c.run("நல்லா தூங்கினேன்", "பசி நல்லா இருக்கு")
    assert "சரியா" in c.last["line"]
    assert c.say("ஆமா")["ended"]


# ---------- 2. inbound
def test_P1_inbound_concern(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"], direction="inbound")
    assert "kya baat hai" in c.last["line"]
    assert "Aur kuch" in c.say("ghutne mein bahut dard hai")["line"]
    assert c.say("nahi bas")["ended"]
    assert any(a["type"] == "concern" for a in alerts_for_call(api, c.id))


def test_P2_inbound_red_flag(api, patients, start):
    c = start(patients["Lakshmi Iyer"]["id"], direction="inbound")
    t = c.say("மூச்சு வாங்குது")
    assert t["ended"] and "108" in t["line"] and "மகளுக்கு" in t["line"]
    assert any(a["priority"] == "red" for a in alerts_for_call(api, c.id))


# ---------- 3. red flags
def test_R1_chest_pain_mid_call(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    c.say("haan bolo")
    t = c.say("seene mein dard ho raha hai")
    assert t["ended"]
    assert t["line"] == "Yeh zaroori hai. Main abhi aapke bete ko bata rahi hoon. Takleef badhe toh 108 par call karein."
    assert any(a["priority"] == "red" for a in alerts_for_call(api, c.id))


def test_R2_sugar_reading_out_of_limits(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    c.say("haan bolo")
    assert c.say("haan le li, aaj sugar 320 aaya")["ended"]


def test_R3_medicine_mentions_are_not_red_flags(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    c.say("haan bolo")
    t = c.say("haan sugar wali ek goli le li")
    assert not t["ended"] and "Amlodipine" in t["line"]
    t = c.say("haan BP ki dawai bhi le li")
    assert not t["ended"]


# ---------- 4. things going wrong
def test_E1_low_confidence_then_unclear(api, patients, start):
    k = patients["Kamla Sharma"]
    c = start(k["id"])
    c.say("haan bolo")
    assert c.say("hmm")["line"] == "Sirf haan ya na boliye, Metformin li?"
    t = c.say("hmm")
    assert "Amlodipine" in t["line"]
    assert today_status(api, k["id"], "Metformin")["status"] == "unclear"
    assert any(a["type"] == "unclear" for a in alerts_for_call(api, c.id))


def test_E4_number_correction_at_confirm(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    c.run("haan bolo", "haan le li", "haan le li", "haan le li", "theek", "theek")
    assert c.say("das")["line"] == "Das goliyan. Sahi?"
    assert c.say("pandrah")["line"] == "Pandrah goliyan. Sahi?"


def test_E5_correction_reaches_summary(api, patients, start):
    k = patients["Kamla Sharma"]
    c = start(k["id"])
    c.run("haan bolo", "haan le li")
    t = c.say("nahi nahi, metformin nahi li")
    assert "Metformin nahi li" in t["line"] and "Amlodipine" in t["line"]
    c.run("haan le li", "bhool gayi", "haan le li", "theek", "theek", "das", "haan")
    assert "Metformin nahi li" in c.last["line"]
    assert today_status(api, k["id"], "Metformin")["status"] == "missed"


def test_E7_silence_twice(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    assert "Aap sun rahe hain?" in c.say(event="silence")["line"]
    assert c.say(event="silence")["ended"]


def test_E8_noisy(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    assert c.say(event="noisy")["line"].startswith("Thoda phone ke paas aaiye.")


def test_E9_baad_mein(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    t = c.say("abhi nahi, baad mein")
    assert t["ended"] and "aadhe ghante" in t["line"]


def test_E10_three_declines_alert(api, patients):
    pid = patients["Lakshmi Iyer"]["id"]
    for _ in range(3):
        cid = api.post(f"/patients/{pid}/ring", params={"slot": "evening"}).json()["id"]
        api.post(f"/calls/{cid}/decline")
    assert any(a["type"] == "missed_calls" and a["patient_id"] == pid for a in api.get("/alerts").json())


# ---------- 5. dashboard / editor / report
def test_D1_D2_alerts_sorted_and_ack(api, patients, start):
    c = start(patients["Kamla Sharma"]["id"])
    c.run("haan bolo", "saans phool rahi hai")
    alerts = api.get("/alerts").json()
    open_ = [a for a in alerts if not a["acknowledged_at"]]
    assert open_[0]["priority"] == "red"
    api.post(f"/alerts/{open_[0]['id']}/ack")
    a = next(x for x in api.get("/alerts").json() if x["id"] == open_[0]["id"])
    assert a["acknowledged_at"]


def test_D3_D4_ring_incoming_retry_now(api, patients):
    pid = patients["Kamla Sharma"]["id"]
    r = api.post(f"/patients/{pid}/ring").json()
    inc = api.get(f"/patients/{pid}/incoming").json()
    assert inc and inc["id"] == r["id"]
    nxt = api.post(f"/calls/{r['id']}/decline").json()["next"]
    if nxt:
        api.post(f"/calls/{nxt['id']}/retry-now")
        assert api.get(f"/patients/{pid}/incoming").json()["id"] == nxt["id"]
        api.post(f"/calls/{nxt['id']}/end")


def test_D5_new_medicine_is_asked(api, patients, start):
    k = patients["Kamla Sharma"]
    m = api.post(f"/patients/{k['id']}/medicines", json={
        "brand": "Ecosprin", "generic": "aspirin", "purpose": "heart", "look_hi": "chhoti safed goli",
        "look_en": "small white tablet", "times": ["morning"], "stock": 30}).json()
    try:
        c = start(k["id"])
        c.run("haan bolo", "haan le li", "haan le li", "haan le li")
        assert c.last["line"] == "Ecosprin, chhoti safed goli, le li?"
        fc = next(f for f in api.get(f"/patients/{k['id']}").json()["forecast"] if f["brand"] == "Ecosprin")
        assert fc["days_left"] == 30
    finally:
        api.delete(f"/medicines/{m['id']}")


def test_D6_report(api, patients):
    r = api.get(f"/patients/{patients['Lakshmi Iyer']['id']}/report").json()
    assert len(r["adherence"]) == 3 and all(0 <= a["pct"] <= 100 for a in r["adherence"])
    assert r["red_flags"] and r["red_flags"][0]["acknowledged_minutes"] == 40
    assert any(c["quote_en"] for c in r["concerns"])
    k = api.get(f"/patients/{patients['Kamla Sharma']['id']}/report").json()
    assert k["missed_reasons"].get("side_effect", 0) >= 3
    assert r["period"]["to"] == date.today().isoformat()
