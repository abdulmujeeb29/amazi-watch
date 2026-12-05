"""Smoke test for the demo (no server): runs demo/app.py headless, clicks through alerts, checks nothing crashes.
Writes demo/outputs/smoke_test.txt (counts only). Exits non-zero on failure."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from streamlit.testing.v1 import AppTest

at = AppTest.from_file(str(ROOT / "demo" / "app.py"), default_timeout=180).run()
assert not at.exception, at.exception
labels = [b.label for b in at.button]
assert any("Play" in l for l in labels) and any("Next burst" in l for l in labels), labels
btn = lambda name: [b for b in at.button if name in b.label][0]

n_alerts, n_right = 0, 0
for _ in range(10):
    btn("Next alert").click().run()
    assert not at.exception, at.exception
    confirm = [b for b in at.button if b.label.startswith("Confirm")]
    if not confirm:  # no further undecided alert
        break
    n_alerts += 1
    confirm[0].click().run()
    assert not at.exception, at.exception
    n_right += len(at.success)
assert n_alerts >= 3, f"expected at least 3 alerts in the replay window, got {n_alerts}"
assert len(at.session_state.decisions) == n_alerts
btn("Next burst").click().run()
btn("Restart").click().run()
assert not at.exception and at.session_state.i == 0 and not at.session_state.decisions

out = ROOT / "demo" / "outputs"
out.mkdir(exist_ok=True)
(out / "smoke_test.txt").write_text(
    f"demo smoke test passed: app ran headless; {n_alerts} alerts reached by 'Next alert'; "
    f"{n_right} of the {n_alerts} Confirm decisions were marked correct from ground truth.\n")
print((out / "smoke_test.txt").read_text())
