"""モンスター運動会：ハードル走 → 飛び込み → 総合結果。"""
import random
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlencode
import monster_hurdles as hurdles
import diving


def play_hurdles(player_name, cpu_name):
    player = hurdles.Racer(player_name)
    cpu = hurdles.Racer(cpu_name)
    print("\n======= 第1競技：100mハードル走 =======")
    print("SPACE：ジャンプ / Q：運動会を終了")
    print("次のハードルの約2〜3m手前でジャンプしよう！")
    input("Enterキーでスタート！")
    if not hurdles.race(player, cpu):
        return None
    p, c = round(player.finish, 2), round(cpu.finish, 2)
    print(f"あなた：{p:.2f}秒 / CPU：{c:.2f}秒")
    return (p < c) - (p > c)


def event_points(result):
    # 勝利3点・引き分け1点・敗北0点
    return {1: (3, 0), 0: (1, 1), -1: (0, 3)}[result]


def victory(player_name):
    winner = {
        "リザードマン": "lizardman",
        "ドラゴン": "dragon",
        "ゴーレム": "golem",
    }[player_name]
    index_url = Path(__file__).with_name("index.html").as_uri()
    url = f"{index_url}?{urlencode({'winner': winner})}"
    print("\nおめでとう！ 総合優勝です！ 勝利ダンスを開きます。")
    if not webbrowser.open(url):
        print(f"ブラウザーを開けませんでした：{url}")


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("VS Codeなどのターミナルで実行してください。")
        return

    print("======= モンスター運動会 =======")
    names = list(hurdles.MONSTERS)
    for i, name in enumerate(names, 1):
        print(f"{i}. {name}")
    while True:
        choice = input("モンスターを選択 (1〜3)：").strip()
        if choice in ("1", "2", "3"):
            break
        print("1〜3の数字を入力してください。")
    player_name = names[int(choice) - 1]
    cpu_name = random.choice([name for name in names if name != player_name])
    print(f"あなた：{player_name} VS CPU：{cpu_name}")

    events = [("ハードル走", play_hurdles), ("飛び込み", diving.diving)]
    player_total = cpu_total = 0
    results = []
    for i, (name, event) in enumerate(events, 1):
        if i > 1:
            print(f"\n次は第{i}競技：{name}です！")
        result = event(player_name, cpu_name)
        if result is None:
            print("運動会を終了しました。")
            return
        p, c = event_points(result)
        player_total += p
        cpu_total += c
        results.append((name, p, c))
        print(f"{name}：" + {1: "あなたの勝利！", 0: "引き分け！", -1: "CPUの勝利！"}[result])
        print(f"総合得点（途中経過）：あなた {player_total}点 / CPU {cpu_total}点")

    print("\n======= 総合結果 =======")
    for name, p, c in results:
        print(f"{name}：あなた {p}点 / CPU {c}点")
    print(f"合計：あなた {player_total}点 / CPU {cpu_total}点")
    if player_total > cpu_total:
        victory(player_name)
    elif player_total == cpu_total:
        print("総合結果は引き分け！")
    else:
        print("CPUの総合優勝！")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n運動会を終了しました。")
