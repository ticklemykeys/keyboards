"""Opt-in independent child process scheduler prototype, no native CAD imports.

Caller must establish shared input preparation immutable, each child output
disjoint, and independent semantic proof. Zero exit is execution-only.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json, math, os, re, signal, subprocess, tempfile, time

LABEL = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")

@dataclass(frozen=True)
class Stage:
    label: str
    argv: tuple[str, ...]
    cwd: Path
    timeout_s: float

def atomic_json(path: Path, value):
    # Parent alone writes JSON. Replace within same directory; temporary
    # path is exclusive and never shared by stages. No stale scratch state.
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".receipt-", suffix=".tmp")
    tmp = Path(name)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(value, f, indent=2, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

def kill_group(p):
    # Used on timeout/cancellation only; all children started new sessions.
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    return p.wait()

def group_exists(p):
    try:os.killpg(p.pid,0)
    except ProcessLookupError:return False
    # PermissionError is not absence. Child is in our own session; fail closed.
    except PermissionError:return True
    return True

def run(stages, out: Path, *, jobs=1, env=None, on_update=None):
    """Run independent execution stages; jobs=1 retains existing fail-fast.
    jobs=2 permits independent siblings/queued stages to finish after HOLD.
    Each stage has its own log/receipt and the parent-only summary is atomic.
    """
    stages = tuple(stages)
    if type(jobs) is not int or jobs not in (1, 2):
        raise ValueError("only jobs=1 (default) or jobs=2 (explicit opt-in)")
    if not stages:
        raise ValueError("no stages")
    labels = set()
    for s in stages:
        if not isinstance(s, Stage) or not LABEL.fullmatch(s.label) or s.label in labels:
            raise ValueError("invalid or duplicate stage label")
        if not s.argv or any(not isinstance(a, str) or not a for a in s.argv):
            raise ValueError("invalid argv")
        if not s.cwd.is_dir():
            raise ValueError("missing child cwd")
        if not isinstance(s.timeout_s, (int,float)) or not math.isfinite(s.timeout_s) or s.timeout_s <= 0:
            raise ValueError("invalid timeout")
        labels.add(s.label)
    out = Path(out)
    if out.is_symlink():
        raise ValueError("output cannot be symlink")
    out.mkdir(parents=True, exist_ok=False)
    out = out.resolve(strict=True)
    rows = {s.label: dict(stage=s.label,status="PENDING",timeout_s=s.timeout_s,
                         log=f"{s.label}/stage.log") for s in stages}
    result = dict(schema="tmk.part-scheduler.prototype.v1", scope="process execution only; not CAD validation",
                  status="RUNNING",jobs=jobs,max_active=0,stages=list(rows.values()))
    for s in stages:
        (out/s.label).mkdir()
        atomic_json(out/s.label/"receipt.json", rows[s.label])
    def update(label=None):
        if label is not None:
            atomic_json(out/label/"receipt.json",rows[label])
        atomic_json(out/"receipt.json",result)
        if on_update is not None:on_update(result)
    def finish(label,status,start,returncode=None,error=None):
        row=rows[label]
        row.update(status=status,wall_s=time.monotonic()-start,finished_monotonic=time.monotonic())
        if returncode is not None: row["returncode"]=returncode
        if error is not None: row["error"]=error
        update(label)
    update()
    active = {}
    queued = list(stages)
    try:
        while active or queued:
            # Never depend on completion order; receipt retains requested stage ordering.
            while queued and len(active)<jobs:
                s=queued.pop(0); row=rows[s.label]
                t=time.monotonic()
                row.update(status="RUNNING",started_monotonic=t);update(s.label)
                try:
                    with (out/s.label/"stage.log").open("xb") as f:
                        p=subprocess.Popen(s.argv,cwd=s.cwd,stdout=f,stderr=subprocess.STDOUT,
                                           env=env,start_new_session=True)
                except Exception as e:
                    finish(s.label,"HOLD_START",t,error=repr(e))
                    if jobs==1: break
                else:
                    active[s.label]=(s,p,t)
                    result["max_active"]=max(result["max_active"],len(active));update()
            for label,(s,p,t) in tuple(active.items()):
                # Deadline first: a successful leader only observed after the
                # deadline is not evidence that the allotted wall time passed.
                if time.monotonic()-t >= s.timeout_s:
                    rc=kill_group(p);del active[label]
                    finish(label,"HOLD_TIMEOUT",t,rc)
                    continue
                rc=p.poll()
                if rc is not None:
                    if group_exists(p):
                        kill_group(p)
                        status="HOLD_DESCENDANT"
                    else:
                        status="EXIT_ZERO" if rc==0 else "HOLD_EXIT"
                    del active[label];finish(label,status,t,rc)
            if jobs==1 and any(r["status"].startswith("HOLD") for r in rows.values()):
                for s in queued:
                    rows[s.label]["status"]="NOT_RUN_AFTER_HOLD";update(s.label)
                queued.clear()
            if active:time.sleep(0.02)
        result["status"]="EXECUTION_COMPLETE" if all(r["status"]=="EXIT_ZERO" for r in rows.values()) else "HOLD"
    except BaseException:
        # Receipt I/O can itself be the failure. Kill every child first,
        # before even one best-effort receipt update.
        cleanup=[]
        for label,(_,p,t) in tuple(active.items()):
            try:cleanup.append((label,t,kill_group(p),None))
            except BaseException as exc:cleanup.append((label,t,None,repr(exc)))
        result["status"]="HOLD"
        # A failure while writing the START receipt may precede Popen.
        for label,row in rows.items():
            if row["status"]=="RUNNING" and label not in active:
                row["status"]="HOLD_CANCELLED"
                try:update(label)
                except BaseException:pass
        for label,t,rc,error in cleanup:
            try:finish(label,"HOLD_CANCELLED",t,rc,error)
            except BaseException:pass
        for s in queued:
            rows[s.label]["status"]="NOT_RUN_CANCELLED"
            try:update(s.label)
            except BaseException:pass
        try:update()
        except BaseException:pass
        raise
    update()
    return result
