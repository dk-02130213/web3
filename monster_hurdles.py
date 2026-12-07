"""モンスター運動会：100mハードル走（Python 3 / 標準ライブラリのみ）"""
import os
import random
import sys
import time
import webbrowser
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Optional

# 動画が完成したら、ここに URL を設定してください。
VICTORY_VIDEO_URL = ""

GOAL = 100.0
HURDLES = (12, 24, 36, 48, 60, 72, 84, 94)
FRAME = 0.08  # 約12.5 FPS

# 名前: (走る速さ m/s, ジャンプ時間 秒, 衝突による減速時間 秒)
MONSTERS = {
    "リザードマン": (7.6, 0.75, 1.10),
    "ドラゴン": (7.3, 1.05, 1.25),
    "ゴーレム": (6.9, 0.60, 0.45),
}


@dataclass
class Racer:
    name: str
    pos: float = 0.0
    jump: float = 0.0
    slow: float = 0.0
    next_hurdle: int = 0
    cleared: int = 0
    hits: int = 0
    finish: Optional[float] = None
    cpu_decided: int = -1
    message: str = "スタート！"

    @property
    def stats(self):
        return MONSTERS[self.name]

    def start_jump(self):
        if self.jump <= 0 and self.slow <= 0 and self.finish is None:
            self.jump = self.stats[1]

    def advance(self, dt, elapsed):
        if self.finish is not None:
            return
        speed, _, penalty = self.stats
        speed *= 0.25 if self.slow > 0 else 1.0
        old = self.pos
        end = min(GOAL, old + speed * dt)
        if self.next_hurdle < len(HURDLES):
            hurdle = HURDLES[self.next_hurdle]
            if old < hurdle <= end:
                crossing = (hurdle - old) / speed
                self.next_hurdle += 1
                if self.jump > crossing:
                    self.cleared += 1
                    self.message = "ジャンプ成功！"
                else:
                    self.hits += 1
                    self.slow = penalty
                    self.message = "ハードルに衝突！ 減速中…"
                    end = hurdle + (dt - crossing) * speed * 0.25
        self.pos = min(GOAL, end)
        self.jump = max(0.0, self.jump - dt)
        self.slow = max(0.0, self.slow - dt)
        if self.pos >= GOAL:
            self.finish = elapsed + (GOAL - old) / speed
            self.message = "ゴール！"


def cpu_action(cpu):
    i = cpu.next_hurdle
    if i >= len(HURDLES) or cpu.finish is not None:
        return
    distance = HURDLES[i] - cpu.pos
    # CPUもハードルの手前でジャンプを判断する。約25%の確率で失敗。
    if distance <= cpu.stats[0] * 0.42 and cpu.cpu_decided != i and cpu.slow <= 0:
        cpu.cpu_decided = i
        if random.random() < 0.75:
            cpu.start_jump()


@contextmanager
def keyboard():
    """Enterなしのキー入力。Windows / macOS / Linuxの端末に対応。"""
    if os.name == "nt":
        import msvcrt
        os.system("")  # 最近のWindows端末でANSI描画を有効化

        def read():
            keys = []
            while msvcrt.kbhit():
                key = msvcrt.getwch()
                if key in ("\x00", "\xe0"):
                    msvcrt.getwch()  # 矢印キー等の追加コードを捨てる
                else:
                    keys.append(key)
            return keys
        yield read
    else:
        import select
        import termios
        import tty
        fd = sys.stdin.fileno()
        settings = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)

            def read():
                keys = []
                while select.select([fd], [], [], 0)[0]:
                    data = os.read(fd, 1)
                    if not data:
                        break
                    keys.append(data.decode("ascii", errors="ignore"))
                return keys
            yield read
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, settings)


def lane(racer, symbol):
    width = 54  # 2mにつき1文字。全コースを1画面に表示
    air = [" "] * width
    ground = ["-"] * width
    for hurdle in HURDLES:
        if hurdle > racer.pos:
            ground[int(hurdle / 2)] = "H"
    ground[int(GOAL / 2)] = "|"
    x = min(width - 1, int(racer.pos / 2))
    if racer.jump > 0:
        air[x] = symbol
    else:
        ground[x] = symbol
    return "".join(air), "".join(ground)


def draw(player, cpu, elapsed):
    lines = ["========== MONSTER SPORTS DAY : 100m HURDLES ==========" ,
             f"TIME: {elapsed:5.1f}s  | SPACE: ジャンプ  Q: 終了",
             "H: ハードル  |: ゴール  P: あなた  C: CPU", ""]
    for label, racer, symbol in (("PLAYER", player, "P"), ("CPU", cpu, "C")):
        air, ground = lane(racer, symbol)
        next_dist = (f"{HURDLES[racer.next_hurdle] - racer.pos:.1f}m"
                     if racer.next_hurdle < len(HURDLES) else "なし")
        status = f"ゴール {racer.finish:.2f}秒" if racer.finish is not None else racer.message
        lines.extend([f"{label}: {racer.name}  {racer.pos:5.1f}/100m",
                      air, ground,
                      f"次のハードル: {next_dist} / 成功: {racer.cleared} / 衝突: {racer.hits}",
                      status, ""])
    # カーソルを先頭に戻し、前の画面の残りを消す。
    print("\x1b[H" + "\n".join(line + "\x1b[K" for line in lines) + "\x1b[J", end="", flush=True)


def race(player, cpu):
    elapsed = 0.0
    with keyboard() as read:
        print("\x1b[2J\x1b[H\x1b[?25l", end="", flush=True)
        try:
            draw(player, cpu, elapsed)
            deadline = time.monotonic()
            while player.finish is None or cpu.finish is None:
                keys = read()
                if "q" in keys or "Q" in keys:
                    return False
                if " " in keys:
                    player.start_jump()
                cpu_action(cpu)
                player.advance(FRAME, elapsed)
                cpu.advance(FRAME, elapsed)
                elapsed += FRAME
                draw(player, cpu, elapsed)
                deadline += FRAME
                time.sleep(max(0, deadline - time.monotonic()))
            return True
        finally:
            print("\x1b[?25h\n", flush=True)


def victory():
    print("\nおめでとう！ あなたの勝利です！")
    print("モンスターたちが勝利のダンスを披露します！")
    if not VICTORY_VIDEO_URL:
        print("※ VICTORY_VIDEO_URL に動画のURLを設定すると再生ページを開けます。")
        return
    print(f"勝利ダンスの動画：{VICTORY_VIDEO_URL}")
    input("Enterキーで動画を開きます。")
    if not webbrowser.open(VICTORY_VIDEO_URL):
        print("ブラウザを開けなかったため、上のURLをコピーして開いてください。")


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Windows Terminal、PowerShell、またはVS Codeのターミナルで実行してください。")
        return
    print("======= モンスター運動会 =======")
    print("第1競技：100mハードル走")
    names = list(MONSTERS)
    for i, name in enumerate(names, 1):
        print(f"{i}. {name} - {['スピード型', 'ジャンプ型', '衝突に強い型'][i-1]}")
    while True:
        choice = input("モンスターを選択 (1〜3): ").strip()
        if choice in ("1", "2", "3"):
            break
        print("1〜3の数字を入力してください。")
    player = Racer(names[int(choice) - 1])
    cpu = Racer(random.choice([name for name in names if name != player.name]))
    print(f"あなた：{player.name} VS CPU：{cpu.name}")
    print("自動で走ります。ハードルの直前でSPACEキーを押してジャンプ！")
    print("次のハードルまでの距離を参考にしてください。目安は約2〜3m手前です。")
    input("Enterキーでスタート！")
    if not race(player, cpu):
        print("ゲームを終了しました。")
        return
    print(f"あなた：{player.finish:.2f}秒 / CPU：{cpu.finish:.2f}秒")
    if round(player.finish, 2) == round(cpu.finish, 2):
        print("引き分け！")
    elif player.finish < cpu.finish:
        victory()
    else:
        print("CPUの勝利！ 次は優勝を目指そう！")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nゲームを終了しました。")
