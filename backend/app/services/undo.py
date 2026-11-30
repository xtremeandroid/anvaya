"""One-step undo for a call turn.

The phone may resend a patient's whole sentence after they paused mid-thought and kept talking. By then the
server has already handled the first half: maybe saved a dose, changed stock, raised an alert, moved the call
on. A TurnJournal records exactly what one turn created or changed, and undo_last() reverts it before the full
sentence is handled. Only the most recent turn can be undone; the record lives in call.state["_undo"].
"""
import copy
from datetime import date, datetime

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.db import Base
from app.models import Call

CALL_FIELDS = ("state", "transcript", "status", "outcome", "ended_at", "audio_path")


def _enc(v):
    if isinstance(v, datetime):
        return {"__dt": v.isoformat()}
    if isinstance(v, date):
        return {"__d": v.isoformat()}
    return copy.deepcopy(v)


def _dec(v):
    if isinstance(v, dict) and "__dt" in v:
        return datetime.fromisoformat(v["__dt"])
    if isinstance(v, dict) and "__d" in v:
        return date.fromisoformat(v["__d"])
    return v


def _models() -> dict:
    return {m.class_.__tablename__: m.class_ for m in Base.registry.mappers}


class TurnJournal:
    """Watches one turn's flushes; finish() stores what to revert in call.state["_undo"]."""

    def __init__(self, db: Session, call: Call):
        self.db, self.call_id = db, call.id
        state = dict(call.state or {})
        state.pop("_undo", None)  # one level only
        self.snapshot = {k: _enc(getattr(call, k)) for k in CALL_FIELDS}
        self.snapshot["state"] = copy.deepcopy(state)
        self.created: list = []
        self.changed: dict = {}  # (table, id) -> {column: original value}
        event.listen(db, "before_flush", self._before_flush)

    def _before_flush(self, session, _ctx, _instances):
        for obj in session.new:
            self.created.append(obj)
        for obj in session.dirty:
            if isinstance(obj, Call) and obj.id == self.call_id:
                continue  # restored from the snapshot
            st = inspect(obj)
            key = (obj.__tablename__, st.identity[0] if st.identity else None)
            if key[1] is None:
                continue
            olds = self.changed.setdefault(key, {})
            for attr in st.mapper.column_attrs:
                hist = st.attrs[attr.key].history
                if hist.deleted and attr.key not in olds:
                    olds[attr.key] = _enc(hist.deleted[0])

    def finish(self) -> None:
        event.remove(self.db, "before_flush", self._before_flush)
        self.db.flush()
        created = [[o.__tablename__, o.id] for o in self.created if getattr(o, "id", None) is not None]
        changed = [[t, i, cols] for (t, i), cols in self.changed.items() if cols]
        call = self.db.get(Call, self.call_id)
        state = dict(call.state or {})
        state["_undo"] = {"call": self.snapshot, "created": created, "changed": changed}
        call.state = state
        flag_modified(call, "state")
        self.db.commit()


def undo_last(db: Session, call: Call) -> bool:
    """Revert the call's most recent turn. Returns False if there is nothing to undo."""
    rec = (call.state or {}).get("_undo")
    if not rec:
        return False
    models = _models()
    for table, oid in reversed(rec["created"]):
        obj = db.get(models[table], oid)
        if obj is not None:
            db.delete(obj)
    for table, oid, cols in rec["changed"]:
        obj = db.get(models[table], oid)
        if obj is not None:
            for k, v in cols.items():
                setattr(obj, k, _dec(v))
    for k, v in rec["call"].items():
        setattr(call, k, _dec(v))
    flag_modified(call, "state")
    flag_modified(call, "transcript")
    db.commit()
    return True
