# -*- coding: utf-8 -*-
"""モンスター運動会：飛び込み単体版（Python 3 / 標準ライブラリのみ）"""
import os
import random
import sys
import time
import webbrowser
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Optional

# 動画が完成したら、ここにURLを設定してください。
VICTORY_VIDEO_URL = ""
MONSTERS = ["リザードマン", "ドラゴン", "ゴーレム"]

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



# ===== 飛び込みの設定 =====
DIVE_TIME = 4.0
DIVE_ATTEMPTS = 3
DIVE_KEYS = "wasd"
DIVE_KEY_COUNT = 6
TIME_BONUS_PER_SECOND = 5


@dataclass
class Dive:
    sequence: str
    index: int = 0
    combo: int = 0
    misses: int = 0
    points: int = 0
    message: str = "空中で技を決めよう！"
    completed_at: Optional[float] = None

    @property
    def complete(self):
        return self.index == len(self.sequence)

    @property
    def time_bonus(self):
        if self.completed_at is None:
            return 0
        return max(0, int((DIVE_TIME - self.completed_at) * TIME_BONUS_PER_SECOND))

    @property
    def score(self):
        # パーフェクトボーナスは全入力を終え、ミスがないときのみ。
        perfect_bonus = 10 if self.complete and self.misses == 0 else 0
        return max(0, self.points + perfect_bonus + self.time_bonus)

    def press(self, key, elapsed):
        if self.complete or key not in DIVE_KEYS:
            return
        if key == self.sequence[self.index]:
            self.index += 1
            self.combo += 1
            gained = 10 + 2 * (self.combo - 1)
            self.points += gained
            self.message = f"成功！ +{gained}点"
            if self.complete:
                self.completed_at = elapsed
                self.message = "PERFECT！ +10点 / タイムボーナス確定" if self.misses == 0 else "全入力成功！ タイムボーナス確定"
        else:
            self.misses += 1
            self.combo = 0
            self.points -= 5
            self.message = "ミス！ -5点（同じキーに再挑戦）"


def new_sequence():
    return "".join(random.choice(DIVE_KEYS) for _ in range(DIVE_KEY_COUNT))


def cpu_dive_press(cpu, elapsed):
    if cpu.complete:
        return
    expected = cpu.sequence[cpu.index]
    key = expected if random.random() < 0.82 else random.choice([k for k in DIVE_KEYS if k != expected])
    cpu.press(key, elapsed)


def draw_dive(player_name, cpu_name, player, cpu, elapsed, attempt):
    remaining = max(0.0, DIVE_TIME - elapsed)
    height = 9
    y = min(height, int(elapsed / DIVE_TIME * height))
    lines = ["========== MONSTER SPORTS DAY : DIVING ==========",
             f"試技 {attempt}/{DIVE_ATTEMPTS}  残り {remaining:4.1f}秒  Q: 終了",
             f"PLAYER: {player_name} / CPU: {cpu_name}",
             "       PLAYER             CPU",
             "======台======      ======台======"]
    for row in range(height):
        p = "P" if row == y else " "
        c = "C" if row == y else " "
        lines.append(f"       {p}                  {c}")
    lines.extend(["~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~  水面",
                  "着水！" if elapsed >= DIVE_TIME else "空中で指定キーを入力！"])
    keys = []
    for i, k in enumerate(player.sequence):
        keys.append(f"({k.upper()})" if i < player.index else
                    f"[{k.upper()}]" if i == player.index else f" {k.upper()} ")
    lines.extend(["KEY: " + " ".join(keys),
                  f"SCORE: {player.score:3d}  COMBO: {player.combo}  MISS: {player.misses}",
                  f"TIME BONUS: +{player.time_bonus}  / CPU: +{cpu.time_bonus}",
                  f"CPU SCORE: {cpu.score:3d}  成功: {cpu.index}/{DIVE_KEY_COUNT}",
                  player.message,
                  "[ ]: 次のキー  ( ): 入力済み / W A S D を順番に押す"])
    print("\x1b[H" + "\n".join(line + "\x1b[K" for line in lines) + "\x1b[J", end="", flush=True)


def dive_attempt(player_name, cpu_name, attempt):
    # 同じキー列を使うことで、試技ごとの条件をそろえる。
    sequence = new_sequence()
    player, cpu = Dive(sequence), Dive(sequence)
    with keyboard() as read:
        print("\x1b[2J\x1b[H\x1b[?25l", end="", flush=True)
        try:
            read()  # 開始前に残ったキー入力を捨てる
            start = time.monotonic()
            cpu_next = random.uniform(0.40, 0.65)
            while True:
                elapsed = time.monotonic() - start
                if elapsed >= DIVE_TIME:
                    break
                keys = read()
                if any(k.lower() == "q" for k in keys):
                    return None
                if time.monotonic() - start < DIVE_TIME:
                    input_elapsed = time.monotonic() - start
                    for key in keys:
                        player.press(key.lower(), input_elapsed)
                while cpu_next <= elapsed and cpu_next < DIVE_TIME and not cpu.complete:
                    cpu_dive_press(cpu, cpu_next)
                    cpu_next += random.uniform(0.45, 0.75)
                draw_dive(player_name, cpu_name, player, cpu, elapsed, attempt)
                time.sleep(min(0.04, max(0.0, DIVE_TIME - (time.monotonic() - start))))
            # 最後の描画間隔中に予定されていたCPUの入力も反映する。
            while cpu_next < DIVE_TIME and not cpu.complete:
                cpu_dive_press(cpu, cpu_next)
                cpu_next += random.uniform(0.45, 0.75)
            draw_dive(player_name, cpu_name, player, cpu, DIVE_TIME, attempt)
            return player.score, cpu.score
        finally:
            print("\x1b[?25h\n", flush=True)


def diving(player_name, cpu_name):
    print("\n======= 飛び込み =======")
    print(f"{DIVE_ATTEMPTS}回の試技で合計得点を競います。")
    print(f"着水までの{DIVE_TIME:g}秒間に、W A S Dを表示順に入力してください。")
    print(f"全キーを早く入力するほどタイムボーナスが増えます（最大{int(DIVE_TIME * TIME_BONUS_PER_SECOND)}点）。")
    print("ミスしたらコンボが途切れ、同じキーに再挑戦します。")
    p_total = c_total = 0
    for attempt in range(1, DIVE_ATTEMPTS + 1):
        input(f"Enterキーで第{attempt}試技を開始！")
        result = dive_attempt(player_name, cpu_name, attempt)
        if result is None:
            return None
        p, c = result
        p_total += p
        c_total += c
        print(f"第{attempt}試技：あなた {p}点 / CPU {c}点")
        print(f"累計：あなた {p_total}点 / CPU {c_total}点")
    return (p_total > c_total) - (p_total < c_total)


def choose(prompt, options):
    while True:
        for i, name in enumerate(options, 1):
            print(f"{i}. {name}")
        choice = input(prompt).strip()
        if choice in [str(i) for i in range(1, len(options) + 1)]:
            return int(choice) - 1
        print("表示された数字を入力してください。")


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Windows Terminal、PowerShell、またはVS Codeのターミナルで実行してください。")
        return

    print("======= モンスター運動会：飛び込み =======")
    player_name = MONSTERS[choose("モンスターを選択 (1〜3): ", MONSTERS)]
    cpu_name = random.choice([name for name in MONSTERS if name != player_name])
    print(f"あなた：{player_name} VS CPU：{cpu_name}")
    result = diving(player_name, cpu_name)
    if result is None:
        print("ゲームを終了しました。")
    elif result == 1:
        victory()
    elif result == 0:
        print("引き分け！")
    else:
        print("CPUの勝利！")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nゲームを終了しました。")
