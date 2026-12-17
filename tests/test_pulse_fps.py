"""Пульс: к/с по хвосту журнала — живая камера видна при повреждённом журнале, вставшая даёт 0."""
import importlib.util
import unittest
from datetime import datetime, timezone
from importlib.machinery import SourceFileLoader
from pathlib import Path

PATH = str(Path(__file__).resolve().parent.parent / "ops" / "pulse")
loader = SourceFileLoader("pulse_mod", PATH)
pulse = importlib.util.module_from_spec(importlib.util.spec_from_loader("pulse_mod", loader))
loader.exec_module(pulse)


def log(age_s, n=20):
    """n строк Diagnostic по 100 кадров раз в 10 с; последняя — age_s секунд назад."""
    out = []
    for i in range(n):
        t = datetime.fromtimestamp(pulse.now - age_s - (n - 1 - i) * 10, timezone.utc)
        out.append(f"{t:%Y-%m-%d %H:%M:%S},000 [INFO] Diagnostic: frame {i * 100}, detections: []")
    return "\n".join(out)


class FpsTest(unittest.TestCase):
    def setUp(self):
        self._sh = pulse.sh
        self.addCleanup(lambda: setattr(pulse, "sh", self._sh))

    def test_live_camera(self):
        pulse.sh = lambda cmd, timeout=0: (0, log(5))
        self.assertAlmostEqual(pulse.fps("c"), 10, delta=0.6)

    def test_stopped_camera_is_zero(self):
        pulse.sh = lambda cmd, timeout=0: (0, log(3600))
        self.assertEqual(pulse.fps("c"), 0.0)

    def test_damage_inside_long_tail(self):
        # длинный хвост обрывается на повреждении (видны только старые строки), короткий — целый
        pulse.sh = lambda cmd, timeout=0: (0, log(7200) if int(cmd[3]) > 200 else log(5))
        self.assertAlmostEqual(pulse.fps("c"), 10, delta=0.6)


if __name__ == "__main__":
    unittest.main()
