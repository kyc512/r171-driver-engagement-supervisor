"""des_main 로그를 des_gui.py 화면으로 다시 그린다 (영상 제작용).

des_main --ui 는 5스텝(20 Hz)마다 로그와 같은 값을 GUI로 보낸다. 이 스크립트는
로그에서 같은 메시지를 만들어 des_gui 의 그리기 코드를 그대로 호출하므로, --csv 재생에서는
Pi 화면과 같은 내용이 나온다(깜빡임 시계만 재생 시각으로 바꾼다).

    python render_gui_log.py LOG.csv --src 3_evasion.csv [--solo] --shot 15 out.png
    python render_gui_log.py LOG.csv --src 3_evasion.csv [--solo] --frames 24 OUTDIR
"""
import argparse
import csv
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

import des_gui  # noqa: E402

DT = 0.01


def load_log(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def msg(r, ended, solo, src):
    """des_main.c ui_send() 와 같은 필드와 형식."""
    return ["S", f"{int(r['step']) * DT:.2f}", r["valid"], f"{float(r['yaw']):.2f}", f"{float(r['pitch']):.2f}",
            r["gaze_on"], r["frozen"], r["esc_m0"], f"{float(r['metric_m0']):.3f}",
            r["esc_sel"], f"{float(r['metric_sel']):.3f}", r["action"], "3",
            "1" if ended else "0", "0", "1" if solo else "0", src]


class Renderer:
    def __init__(self, rows, solo, src):
        self.rows, self.solo, self.src = rows, solo, src
        self.clock = 0.0
        des_gui.time.monotonic = lambda: self.clock      # 깜빡임을 재생 시각에 맞춤
        args = argparse.Namespace(window=True, mock=True, solo=solo, port=5006)
        self.app = des_gui.App(args)
        self.app.mock = None                              # 대기 화면을 그리지 않도록 last_rx 를 씀
        self.next = 0                                     # 다음에 보낼 로그 행 index

    def advance(self, t):
        """재생 시각 t [s] 까지 des_main 이 보냈을 메시지를 GUI 에 넣는다."""
        self.clock = t
        n = len(self.rows)
        while self.next < n:
            r = self.rows[self.next]
            k = int(r["step"])
            if k * DT > t + 1e-9:
                break
            last = self.next == n - 1
            if k % 5 == 0 or last:
                self.app.st.update(msg(r, last, self.solo, self.src))
            self.next += 1
        self.app.st.last_rx = max(self.clock, 1e-6)

    def draw(self):
        self.app.draw()
        return self.app.screen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log")
    ap.add_argument("--src", default="")
    ap.add_argument("--solo", action="store_true")
    ap.add_argument("--shot", nargs=2, metavar=("T", "PNG"))
    ap.add_argument("--frames", nargs=2, metavar=("FPS", "DIR"))
    ap.add_argument("--duration", type=float, default=None)
    a = ap.parse_args()
    rows = load_log(a.log)
    R = Renderer(rows, a.solo, a.src or os.path.basename(a.log))
    if a.shot:
        R.advance(float(a.shot[0]))
        pygame.image.save(R.draw(), a.shot[1])
    if a.frames:
        fps, out = float(a.frames[0]), a.frames[1]
        os.makedirs(out, exist_ok=True)
        dur = a.duration if a.duration else int(rows[-1]["step"]) * DT
        n = int(round(dur * fps))
        for i in range(n + 1):
            R.advance(i / fps)
            pygame.image.save(R.draw(), os.path.join(out, f"{i:05d}.png"))
        print(f"{n + 1} frames -> {out}")


if __name__ == "__main__":
    main()
