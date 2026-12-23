import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch

fontManager.addfont("C:/Windows/Fonts/msjh.ttc")
fontManager.addfont("C:/Windows/Fonts/msjhbd.ttc")
plt.rcParams["font.family"] = FontProperties(fname="C:/Windows/Fonts/msjh.ttc").get_name()

OUT = Path(sys.argv[1])
INK = "#1f2a1f"
MUTED = "#5b665b"
LINE = "#8a948a"
RED, ORANGE, BLACK = "#e5484d", "#f08c00", "#2b2b2b"


# ---------------------------------------------------------------- 架構圖
def node(ax, x, y, w, h, title, sub, color, small=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc="white", ec=color, lw=2.2, zorder=3))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.34), w, 0.34, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=color, ec=color, lw=2.2, zorder=3))
    ax.text(x + w / 2, y + h - 0.17, title, ha="center", va="center", color="white",
            fontsize=12, weight="bold", zorder=4)
    ax.text(x + w / 2, y + (h - 0.34) / 2, sub, ha="center", va="center", color=INK,
            fontsize=9.5, linespacing=1.5, zorder=4)


def link(ax, p1, p2, text="", dy=0.1, dashed=False, color=MUTED, ha="center", tx=None, ty=None):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=15, lw=1.8, color=color,
                                 ls=(0, (4, 3)) if dashed else "-", zorder=2))
    if text:
        x = tx if tx is not None else (p1[0] + p2[0]) / 2
        y = ty if ty is not None else (p1[1] + p2[1]) / 2 + dy
        ax.text(x, y, text, ha=ha, va="bottom", color=color, fontsize=8.6, linespacing=1.35)


def architecture():
    fig, ax = plt.subplots(figsize=(16, 6.2), dpi=150)
    ax.set_xlim(0, 16)
    ax.set_ylim(-0.6, 5.6)
    ax.axis("off")
    ax.text(0.2, 5.2, "系統架構圖", fontsize=16, weight="bold", color=INK)

    y, h = 2.6, 1.6
    node(ax, 0.2, y, 1.9, h, "DHT11", "溫濕度感測器\n3.3V，GPIO4", "#8a6d1f")
    node(ax, 2.9, y, 2.5, h, "ESP32", "MicroPython\n每 10 秒讀取、判斷狀態", "#2b5d8a")
    node(ax, 6.2, y, 2.4, h, "esp32_log.csv", "存在 ESP32\n快閃記憶體", "#7a5a3d")
    node(ax, 9.4, y, 2.6, h, "電腦端程式", "src/main.py\nCLI 選單、統計", "#8a3b3b")
    node(ax, 12.8, y, 3.0, h, "統計結果", "平均／最高／最低\n每日平均長條圖", "#2f6f3e")
    node(ax, 2.9, 0.2, 2.5, 1.3, "Wi-Fi + NTP", "連上網路校正時鐘\n（紀錄時間才會正確）", "#4f6d7a")
    node(ax, 9.4, 0.2, 2.6, 1.3, "dht11_log.csv", "手動輸入的紀錄", "#7a5a3d")

    mid = y + h / 2 - 0.15
    link(ax, (2.15, mid), (2.85, mid), "單線\n數位", dy=0.08)
    link(ax, (5.45, mid), (6.15, mid), "寫入", dy=0.08)
    link(ax, (8.65, mid), (9.35, mid), "Thonny\n下載", dy=0.08)
    link(ax, (12.05, mid), (12.75, mid), "", dy=0.08)
    link(ax, (4.15, 1.55), (4.15, y - 0.05), "校時", ha="left", tx=4.25, ty=1.9)
    link(ax, (10.4, y - 0.05), (10.4, 1.55), "選單 1：手動輸入", ha="right", tx=10.3, ty=1.9)
    link(ax, (11.0, 1.55), (11.0, y - 0.05), "選單 2：讀取統計", ha="left", tx=11.1, ty=1.9)

    ax.text(8.0, -0.5, "圖 3-1　系統架構圖（ESP32 量測並存檔 → 下載到電腦 → 電腦端程式統計）",
            ha="center", fontsize=11, color=INK)
    fig.savefig(OUT / "architecture.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 爆炸圖
def callout(ax, x, y, tx, ty, title, lines):
    ax.plot([x, tx - 0.15], [y, ty], color=LINE, lw=1)
    ax.plot(x, y, "o", color=LINE, ms=3.5)
    ax.text(tx, ty + 0.06, title, fontsize=12, weight="bold", color=INK, va="bottom")
    ax.text(tx, ty - 0.04, "\n".join(lines), fontsize=9.3, color=MUTED, va="top", linespacing=1.45)


def wire(ax, x1, y1, x2, y2, color):
    verts = [(x1, y1), (x1, (y1 + y2) / 2), (x2, (y1 + y2) / 2), (x2, y2)]
    ax.add_patch(PathPatch(MPath(verts, [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4]),
                           fc="none", ec=color, lw=3, capstyle="round", zorder=5))
    for (px, py) in ((x1, y1), (x2, y2)):
        ax.add_patch(Rectangle((px - 0.07, py - 0.09), 0.14, 0.18, fc=BLACK, ec=BLACK, zorder=6))


def exploded():
    fig, ax = plt.subplots(figsize=(15, 13.5), dpi=150)
    ax.set_xlim(0, 15)
    ax.set_ylim(-2.4, 13.5)
    ax.axis("off")
    ax.text(0.2, 13.0, "裝置設備爆炸圖：宿舍植物環境預警（感測節點）", fontsize=16, weight="bold", color=INK)

    # ① DHT11 模組
    dx, dy = 4.6, 10.6
    ax.add_patch(FancyBboxPatch((dx - 0.95, dy - 0.45), 1.9, 0.9, boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc="#2f7fc1", ec=INK, lw=1.2))
    ax.add_patch(FancyBboxPatch((dx - 0.55, dy - 0.3), 1.1, 1.3, boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc="#9cc6ea", ec=INK, lw=1.2))
    for r in range(6):
        ax.add_patch(Rectangle((dx - 0.4, dy - 0.15 + r * 0.18), 0.8, 0.07, fc="#4f86b5", ec="none"))
    dht_pins = {"+": dx - 0.5, "out": dx, "-": dx + 0.5}
    for name, px in dht_pins.items():
        ax.plot([px, px], [dy - 0.45, dy - 0.85], color="#b0b0b0", lw=3, solid_capstyle="butt")
        ax.text(px + 0.07, dy - 0.68, name, ha="left", va="center", fontsize=8.5, color=INK, weight="bold")
    callout(ax, dx + 1.0, dy + 0.2, 9.0, 11.4, "① DHT11 溫濕度感測器模組 ×1",
            ["型號：DHT11（3 腳模組，板上已有上拉電阻）",
             "腳位：+（VCC）、out（DATA）、-（GND）",
             "工作電壓 3.3V｜溫度 0–50°C ±2°C｜濕度 20–90% ±5%"])

    # ESP32 腳位（30 腳 DevKit V1，USB 在左側）
    bx, by, bw, bh = 1.6, 5.4, 6.6, 2.1
    top_row = ["3V3", "GND", "D15", "D2", "D4", "RX2", "TX2", "D5", "D18", "D19", "D21", "RX0", "TX0", "D22", "D23"]
    bottom_row = ["VIN", "GND", "D13", "D12", "D14", "D27", "D26", "D25", "D33", "D32", "D35", "D34", "VN", "VP", "EN"]
    pitch = (bw - 1.2) / (len(top_row) - 1)
    pin_x = {name: bx + 0.75 + i * pitch for i, name in enumerate(top_row)}

    # ② 杜邦線（畫在 DHT11 與 ESP32 之間，連到對應腳位）
    wire(ax, dht_pins["+"], dy - 0.95, pin_x["3V3"], by + bh + 0.35, RED)
    wire(ax, dht_pins["out"], dy - 0.95, pin_x["D4"], by + bh + 0.35, ORANGE)
    wire(ax, dht_pins["-"], dy - 0.95, pin_x["GND"], by + bh + 0.35, BLACK)
    ax.text(5.5, 9.75, "紅：+ → 3V3（3.3V）", fontsize=9.5, color=RED, weight="bold")
    ax.text(5.5, 9.4, "橙：out → GPIO4（D4）", fontsize=9.5, color=ORANGE, weight="bold")
    ax.text(5.5, 9.05, "黑：- → GND", fontsize=9.5, color=BLACK, weight="bold")
    callout(ax, 4.6, 8.55, 9.0, 9.15, "② 杜邦線（母對公）×3",
            ["DHT11 模組端為母頭，插入麵包板端為公頭",
             "紅 VCC → 3V3｜橙 DATA → GPIO4｜黑 GND → GND"])

    # ③ ESP32 開發板
    ax.add_patch(FancyBboxPatch((bx, by), bw, bh, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="#1f3f63", ec=INK, lw=1.4))
    ax.add_patch(Rectangle((bx + 2.6, by + 0.45), 2.6, 1.2, fc="#c9ced4", ec=INK, lw=1))
    ax.add_patch(Rectangle((bx + 5.2, by + 0.45), 0.8, 1.2, fc="#2a4d73", ec=INK, lw=1))
    for k in range(4):
        ax.plot([bx + 5.3 + k * 0.17] * 2, [by + 0.6, by + 1.5], color="#e0c060", lw=1)
    ax.text(bx + 3.9, by + 1.05, "ESP32-WROOM-32", ha="center", va="center", fontsize=8.5, color=INK)
    ax.add_patch(Rectangle((bx - 0.25, by + 0.75), 0.5, 0.6, fc="#b8b8b8", ec=INK, lw=1))
    ax.text(bx - 0.3, by + 1.15, "USB", ha="right", va="bottom", fontsize=8, color=INK)
    for k, name in enumerate(["EN", "BOOT"]):
        ax.add_patch(Rectangle((bx + 0.45, by + 0.45 + k * 0.85), 0.32, 0.32, fc="#dddddd", ec=INK, lw=0.8))
        ax.text(bx + 0.61, by + 0.36 + k * 0.85 + (0.5 if k else 0), name, ha="center",
                va="top" if not k else "bottom", fontsize=6, color="white")
    ax.add_patch(Circle((bx + 1.35, by + 0.75), 0.08, fc="#ff4d4d", ec="white", lw=0.8))
    ax.text(bx + 1.5, by + 0.75, "電源燈", fontsize=7, color="white", va="center")
    used = {"3V3": RED, "GND": BLACK, "D4": ORANGE}
    for i, name in enumerate(top_row):
        px = bx + 0.75 + i * pitch
        color = used.get(name, "#d9d9d9")
        ax.add_patch(Rectangle((px - 0.07, by + bh - 0.22), 0.14, 0.14, fc=color, ec=INK, lw=0.6))
        ax.text(px, by + bh + 0.02, name, ha="center", va="bottom", fontsize=6.5,
                color=INK if name in used else MUTED, weight="bold" if name in used else "normal")
    for i, name in enumerate(bottom_row):
        px = bx + 0.75 + i * pitch
        ax.add_patch(Rectangle((px - 0.07, by + 0.08), 0.14, 0.14, fc="#d9d9d9", ec=INK, lw=0.6))
        ax.text(px, by - 0.03, name, ha="center", va="top", fontsize=6.5, color=MUTED)
    callout(ax, bx + bw + 0.1, by + 1.05, 9.0, 6.9, "③ ESP32 開發板 ×1",
            ["型號：ESP32 DevKit V1（ESP32-WROOM-32，30 腳）",
             "內建 2.4GHz Wi-Fi，跑 MicroPython",
             "GPIO4 讀取 DHT11（3.3V 邏輯準位）",
             "腳位排列以 30 腳版為例，請對照自己的板子"])

    # 插入方向箭頭
    for x in (2.6, 7.2):
        ax.add_patch(FancyArrowPatch((x, by - 0.45), (x, 4.35), arrowstyle="-|>", mutation_scale=14,
                                     color=LINE, lw=1.2, ls=(0, (3, 3))))
    ax.text(7.35, 4.6, "插入麵包板", fontsize=8.5, color=MUTED)

    # ④ 麵包板
    gx, gy, gw, gh = 0.9, 2.2, 8.0, 2.0
    ax.add_patch(FancyBboxPatch((gx, gy), gw, gh, boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc="#f4f4ee", ec=INK, lw=1.2))
    ax.add_patch(Rectangle((gx, gy + gh / 2 - 0.06), gw, 0.12, fc="#dcdcd2", ec="none"))
    for row in range(10):
        for col in range(40):
            yy = gy + 0.2 + row * 0.165 + (0.12 if row >= 5 else 0)
            ax.add_patch(Rectangle((gx + 0.3 + col * 0.188, yy), 0.05, 0.05, fc="#8c8c80", ec="none"))
    callout(ax, gx + gw + 0.1, gy + 1.0, 9.0, 4.25, "④ 麵包板 ×1（固定件）",
            ["830 孔或 400 孔皆可，免焊接",
             "ESP32 兩排腳跨在中間凹槽兩側",
             "DHT11 插在另一區，不與 ESP32 同排"])

    # ⑤ USB 傳輸線 + ⑥ 電源
    ax.plot([bx - 0.25, 0.5, 0.5, 1.2], [by + 1.05, by + 1.05, 1.15, 1.15], color=BLACK, lw=4,
            solid_joinstyle="round")
    ax.add_patch(FancyBboxPatch((1.2, 0.65), 2.2, 1.0, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="#eef1f4", ec=INK, lw=1.2))
    ax.text(2.3, 1.15, "電腦 USB 埠\n或 5V 充電器", ha="center", va="center", fontsize=9, color=INK)
    callout(ax, 3.45, 1.15, 9.0, 1.9, "⑤ USB 傳輸線 ×1　⑥ 電源 ×1",
            ["USB 傳輸線需支援資料傳輸（燒錄程式用）",
             "供電 5V → 板上穩壓成 3.3V 給 ESP32 與 DHT11",
             "展示時可改接行動電源或 5V 充電器"])

    # 接腳對應表
    tx, ty = 9.0, 0.3
    ax.text(tx, ty, "接腳對應表", fontsize=11, weight="bold", color=INK)
    header = ["元件", "元件腳位", "ESP32 腳位", "電壓", "線色"]
    rows = [["DHT11", "+（VCC）", "3V3", "3.3V", "紅"],
            ["DHT11", "out（DATA）", "GPIO4（D4）", "3.3V", "橙"],
            ["DHT11", "-（GND）", "GND", "—", "黑"]]
    widths = [1.05, 1.25, 1.35, 0.65, 0.95]
    for r, values in enumerate([header] + rows):
        x = tx
        yy = ty - 0.42 - r * 0.32
        for c, value in enumerate(values):
            ax.add_patch(Rectangle((x, yy - 0.12), widths[c], 0.32,
                                   fc="#e7efe5" if r == 0 else "white", ec="#c5cec3", lw=0.8))
            ax.text(x + 0.07, yy + 0.04, value, fontsize=8.3, va="center", color=INK,
                    weight="bold" if r == 0 else "normal")
            x += widths[c]

    ax.text(7.5, -2.2, "圖 3-2　感測節點爆炸圖（由上而下為組裝順序；彩色線為杜邦線對應的接腳）",
            ha="center", fontsize=11, color=INK)
    fig.savefig(OUT / "exploded_view.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


architecture()
exploded()
print("ok")
