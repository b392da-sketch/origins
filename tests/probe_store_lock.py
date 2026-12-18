"""Probes of the store lock (review 059, finding 5). Not a test module: run `python tests/probe_store_lock.py <repo root>`. Takes a few minutes."""
import gc, json, os, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from origins import store as S

SPEC = {"events": {"kind": "events", "keep": ["outbreak"]}}
def ev(i): return {"id": i, "t": i, "kind": "flood"}
def fresh(d, n=1):
    root = Path(d) / f"s{os.urandom(3).hex()}"
    s = S.Store.create(root, SPEC)
    for i in range(n):
        s.writer("events").append(i, ev(i))
    p = Path(d) / "w"; p.write_text("w")
    s.publish({"w": p}); s.close()
    return root
results = {}
def report(name, ok, detail=""):
    results[name] = ok
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))

d = tempfile.mkdtemp()

# 1. Many threads opening, holding briefly, closing: never two holders at once.
root = fresh(d)
holders, overlap, errors = [0], [False], []
hl = threading.Lock()
def worker():
    for _ in range(200):
        try:
            s = S.Store.open(root)
        except S.StoreError:
            continue
        except Exception as e:
            errors.append(repr(e)); continue
        with hl:
            holders[0] += 1
            if holders[0] > 1: overlap[0] = True
        time.sleep(0.0005)
        with hl: holders[0] -= 1
        s.close()
ts = [threading.Thread(target=worker) for _ in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
report("threads: never two holders", not overlap[0] and not errors and not (root / "LOCK").exists(), str(errors[:2]))

# 2. Fork while another thread holds the acquisition lock: the child must not deadlock.
root2 = fresh(d)
S._ACQUIRE.lock.acquire(); S._ACQUIRE.owner = threading.get_ident()
pid = os.fork()
if pid == 0:
    try:
        s = S.Store.open(root2); s.close(); os._exit(0)
    except BaseException:
        os._exit(3)
S._ACQUIRE.owner = None; S._ACQUIRE.lock.release()
deadline = time.time() + 10
while time.time() < deadline:
    wp, st = os.waitpid(pid, os.WNOHANG)
    if wp: break
    time.sleep(0.05)
else:
    os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0); st = None
report("fork while acquisition lock held: child opens, no deadlock", st == 0, f"status {st}")

# 3. A separate process is refused while this process holds the lock, then can open after close.
root3 = fresh(d)
s = S.Store.open(root3)
code = f"import sys; sys.path.insert(0, {sys.argv[1]!r}); from origins import store as S\n" \
       f"try:\n S.Store.open({str(root3)!r}).close(); print('opened')\nexcept S.StoreError: print('refused')"
r1 = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip()
s.close()
r2 = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip()
report("other process refused while held, opens after", (r1, r2) == ("refused", "opened"), f"{r1}, {r2}")

# 4. Another process dies holding the lock: still refused here (removed by hand, per G6).
root4 = fresh(d)
code4 = f"import sys,os; sys.path.insert(0, {sys.argv[1]!r}); from origins import store as S\n" \
        f"s = S.Store.open({str(root4)!r}); os._exit(0)"
subprocess.run([sys.executable, "-c", code4])
try:
    S.Store.open(root4).close(); r = "opened"
except S.StoreError as e:
    r = "refused"
report("dead process's lock still refused (G6: by hand)", r == "refused", r)

# 5. clean-up removing another process's private file mid-acquisition: that open fails cleanly, nothing stranded.
root5 = fresh(d)
holder = S.Store.open(root5)
probe = f"""import sys, os, time; sys.path.insert(0, {sys.argv[1]!r}); from origins import store as S
real = os.link
def slow(a, b):
    time.sleep(0.5); return real(a, b)
os.link = slow
try:
    S.Store.open({str(root5)!r}); print('opened')
except S.StoreError: print('refused')
except OSError as e: print('oserror', e.errno)
"""
pr = subprocess.Popen([sys.executable, "-c", probe], stdout=subprocess.PIPE, text=True)
time.sleep(0.25)
removed = holder.cleanup()
out = pr.communicate()[0].strip()
holder.close()
left = [p.name for p in root5.glob(".LOCK-*")] + (["LOCK"] if (root5 / "LOCK").exists() else [])
report("clean-up during another process's acquisition", out in ("refused",) or out.startswith("oserror") and not left,
       f"other process: {out}; removed {[r for r in removed if 'LOCK' in r]}; left {left}")
S.Store.open(root5).close()

# 6. Interrupt sweep: KeyboardInterrupt at every executed line of create, open and _lock.
targets = {S.Store.create.__func__.__code__ if hasattr(S.Store.create, '__func__') else S.Store.create.__code__,
           S.Store.open.__func__.__code__ if hasattr(S.Store.open, '__func__') else S.Store.open.__code__,
           S.Store._lock.__code__}
def lines_hit(fn):
    hit = []
    def tr(frame, event, arg):
        if frame.f_code in targets:
            def lt(f, e, a):
                if e == "line": hit.append((f.f_code.co_name, f.f_lineno))
                return lt
            return lt
        return None
    sys.settrace(tr)
    try: fn()
    finally: sys.settrace(None)
    return hit
def inject_at(fn, k):
    count = [0]
    def tr(frame, event, arg):
        if frame.f_code in targets:
            def lt(f, e, a):
                if e == "line":
                    count[0] += 1
                    if count[0] == k: raise KeyboardInterrupt
                return lt
            return lt
        return None
    sys.settrace(tr)
    try:
        fn(); return "completed"
    except KeyboardInterrupt:
        return "interrupted"
    finally:
        sys.settrace(None)

bad = []
cases = 0
# open of an existing store (current), of an older generation (new branch), with an explicit branch
base = fresh(d, 2)
s = S.Store.open(base); s.writer("events").append(2, ev(2)); p = Path(d) / "w2"; p.write_text("x"); s.publish({"w": p}); s.close()
older = sorted(x.name for x in (base / "generations").iterdir())[0]
kinds = {"open current": lambda: S.Store.open(base),
         "open older": lambda: S.Store.open(base, generation=older),
         "open branch": lambda: S.Store.open(base, branch=f"x{os.urandom(2).hex()}")}
for name, fn in kinds.items():
    n = len(lines_hit(lambda: fn().close()))
    for k in range(1, n + 1):
        cases += 1
        got = []
        outcome = inject_at(lambda: got.append(fn()), k)
        for inst in got:
            inst.abandon(); inst.close()
        got.clear(); gc.collect()
        try:
            S.Store.open(base).close()
        except Exception as e:
            bad.append((name, k, repr(e)))
for k in range(1, 200):
    root6 = Path(d) / f"c{k}"
    got = []
    outcome = inject_at(lambda: got.append(S.Store.create(root6, SPEC)), k)
    for inst in got: inst.close()
    got.clear(); gc.collect()
    if outcome == "completed": break
    cases += 1
    if (root6 / "LOCK").exists():
        try:
            t = S.Store(root6); t._lock(); t.close()
        except Exception as e:
            bad.append(("create", k, repr(e)))
report(f"interrupt sweep: {cases} injections, store reopens after the interrupted instance is gone", not bad, str(bad[:3]))

# 7. Real SIGINT straight after the lock, through the public open.
root7 = fresh(d)
real = S.Store._lock
def wrapped(inst):
    real(inst); os.kill(os.getpid(), signal.SIGINT); time.sleep(0.1)
S.Store._lock = wrapped
try:
    S.Store.open(root7)
except KeyboardInterrupt:
    pass
S.Store._lock = real
gc.collect()
try:
    S.Store.open(root7).close(); r = "reopened"
except Exception as e:
    r = repr(e)
report("real SIGINT after lock, then reopen", r == "reopened", r)

# 8. Private files left by interrupts are removed by clean-up and never block opening.
root8 = fresh(d)
(root8 / f".LOCK-{S._owner()}-dead").write_text(S._owner())
s = S.Store.open(root8); rem = s.cleanup(); s.close()
report("leftover private file: open unaffected, clean-up removes it", not list(root8.glob(".LOCK-*")), str(rem))

print(json.dumps({"passed": sum(results.values()), "of": len(results)}))
