"""感測節點等角爆炸圖：底層麵包板、中層杜邦線、上層 ESP32 與 DHT11，右側為接線表。

執行：uv run --with matplotlib python docs/make_exploded_view.py docs/exploded_view.png
"""
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.patches import Polygon, Rectangle

fontManager.addfont("C:/Windows/Fonts/msjh.ttc")
fontManager.addfont("C:/Windows/Fonts/msjhbd.ttc")
plt.rcParams["font.family"] = FontProperties(fname="C:/Windows/Fonts/msjh.ttc").get_name()

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "exploded_view.png")

INK = "#2d2d2d"
GUIDE = "#9a9a9a"
RED, BLACK, ORANGE = "#e5484d", "#262626", "#f08c00"

# 等角投影：x 軸往右下、y 軸往右上、z 軸往上（單位 = 麵包板孔距 2.54 mm）
C, S = math.cos(math.radians(30)), math.sin(math.radians(30))


def P(x, y, z):
    return ((x + y) * C, (y - x) * S + z)


_z = [0]


def nz():
    _z[0] += 1
    return _z[0]


def quad(ax, pts3d, fc, ec=INK, lw=0.7):
    ax.add_patch(Polygon([P(*p) for p in pts3d], closed=True, fc=fc, ec=ec, lw=lw,
                         joinstyle="round", zorder=nz()))


def box(ax, x0, y0, z0, dx, dy, dz, top, front, side, ec=INK, lw=0.7):
    x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
    quad(ax, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], front, ec, lw)  # 面向 -y
    quad(ax, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], side, ec, lw)   # 面向 +x
    quad(ax, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top, ec, lw)    # 頂面


def flat_square(ax, x, y, z, s, fc, ec="none", lw=0.0):
    quad(ax, [(x - s, y - s, z), (x + s, y - s, z), (x + s, y + s, z), (x - s, y + s, z)], fc, ec, lw)


def line3d(ax, pts, color, lw, ls="-", z=None):
    xs, ys = zip(*[P(*p) for p in pts])
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round",
            zorder=nz() if z is None else z)


def guide(ax, x, y, z_top, z_bot=0.0, color=GUIDE, lw=0.8):
    line3d(ax, [(x, y, z_top), (x, y, z_bot)], color, lw, ls=(0, (3, 3)))


# ------------------------------------------------------------------ 幾何配置
MAIN_ROWS = [3, 4, 5, 6, 7, 10, 11, 12, 13, 14]   # a–e、f–j
RAIL_MINUS = [0, 17]                               # 外側 - 排
RAIL_PLUS = [1, 16]                                # 內側 + 排
COLS = range(1, 45)

Z_WIRE = 9.0          # 杜邦線層
Z_PIN_TIP = 20.0      # 元件腳尖高度
ESP_ROW_FRONT, ESP_ROW_BACK = 4, 14
ESP_PIN_X = range(16, 31)       # 15 腳／排；x=16 靠 USB
PIN_3V3, PIN_GND, PIN_D4 = 16, 17, 20
DHT_PINS = {"+": 39, "out": 40, "-": 41}
DHT_ROW = 5

# (起點孔, 終點孔, 顏色)
WIRES = [
    ((40, 6), (PIN_D4, 3), ORANGE),           # DHT out → GPIO4 同一直排
    ((DHT_PINS["+"], 3), (38, 1), RED),       # DHT + → + 排
    ((DHT_PINS["-"], 3), (42, 0), BLACK),     # DHT - → - 排
    ((PIN_3V3, 3), (15, 1), RED),             # ESP32 3V3 → + 排
    ((PIN_GND, 3), (18, 0), BLACK),           # ESP32 GND → - 排
]


def breadboard(ax):
    box(ax, -1, -1.5, -2.2, 47, 20, 2.2, "#f7f6f1", "#e3e1d8", "#d3d0c6", lw=0.9)
    quad(ax, [(-0.5, 8.1, 0), (45.5, 8.1, 0), (45.5, 8.9, 0), (-0.5, 8.9, 0)], "#e2dfd5", ec="none")
    for yy, col in ((-0.65, "#3d7bd9"), (1.65, RED), (15.35, RED), (17.65, "#3d7bd9")):
        line3d(ax, [(-0.4, yy, 0), (45.4, yy, 0)], col, 1.1)
    for x in COLS:
        for y in MAIN_ROWS:
            flat_square(ax, x, y, 0, 0.17, "#77756d")
        if x % 6:
            for y in RAIL_MINUS + RAIL_PLUS:
                flat_square(ax, x, y, 0, 0.17, "#77756d")


def mark_holes(ax):
    used = {(PIN_3V3, ESP_ROW_FRONT): RED, (PIN_GND, ESP_ROW_FRONT): BLACK, (PIN_D4, ESP_ROW_FRONT): ORANGE,
            (DHT_PINS["+"], DHT_ROW): RED, (DHT_PINS["out"], DHT_ROW): ORANGE, (DHT_PINS["-"], DHT_ROW): BLACK}
    for a, b, col in WIRES:
        used[a] = col
        used[b] = col
    for (x, y), col in used.items():
        flat_square(ax, x, y, 0, 0.34, col, ec="white", lw=0.6)


def guides(ax):
    for x in (ESP_PIN_X[0], ESP_PIN_X[-1]):
        for y in (ESP_ROW_FRONT, ESP_ROW_BACK):
            if (x, y) != (PIN_3V3, ESP_ROW_FRONT):
                guide(ax, x, y, Z_PIN_TIP)
    for x, col in ((PIN_3V3, RED), (PIN_GND, BLACK), (PIN_D4, ORANGE)):
        guide(ax, x, ESP_ROW_FRONT, Z_PIN_TIP, color=col, lw=1.1)
    for name, col in (("+", RED), ("out", ORANGE), ("-", BLACK)):
        guide(ax, DHT_PINS[name], DHT_ROW, Z_PIN_TIP, color=col, lw=1.1)
    for a, b, col in WIRES:
        for x, y in (a, b):
            guide(ax, x, y, Z_WIRE - 2.6, color=col, lw=1.1)


def bezier(p0, p1, h, n=48):
    c0 = (p0[0], p0[1], p0[2] + h)
    c1 = (p1[0], p1[1], p1[2] + h)
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        pts.append(tuple(a * p0[k] + b * c0[k] + c * c1[k] + d * p1[k] for k in range(3)))
    return pts


def jumper(ax, a, b, col):
    for x, y in (a, b):
        line3d(ax, [(x, y, Z_WIRE - 1.5), (x, y, Z_WIRE - 2.6)], "#b9b9b9", 1.8)
        box(ax, x - 0.4, y - 0.4, Z_WIRE - 1.5, 0.8, 0.8, 1.5, "#4a4a4a", "#2b2b2b", "#1c1c1c", lw=0.5)
    dist = math.dist(a, b)
    pts = bezier((*a, Z_WIRE), (*b, Z_WIRE), 1.6 + 0.16 * dist)
    line3d(ax, pts, INK, 5.2)
    line3d(ax, pts, col, 3.4)


def esp32(ax):
    zb = Z_PIN_TIP + 3.5   # 板子底面
    # 排針與塑膠座
    for y in (ESP_ROW_BACK, ESP_ROW_FRONT):
        for x in ESP_PIN_X:
            col = {PIN_3V3: RED, PIN_GND: BLACK, PIN_D4: ORANGE}.get(x) if y == ESP_ROW_FRONT else None
            line3d(ax, [(x, y, zb - 1.0), (x, y, Z_PIN_TIP)], col or "#b9b9b9", 2.2 if col else 1.6)
        box(ax, ESP_PIN_X[0] - 0.5, y - 0.45, zb - 1.0, 15, 0.9, 1.0, "#3a3a3a", "#222222", "#151515", lw=0.5)
    # PCB
    box(ax, 13.5, 3.3, zb, 19.5, 11.4, 0.6, "#24384f", "#1a2a3c", "#15222f", lw=0.9)
    zt = zb + 0.6
    for y in (ESP_ROW_FRONT, ESP_ROW_BACK):
        for x in ESP_PIN_X:
            col = {PIN_3V3: RED, PIN_GND: BLACK, PIN_D4: ORANGE}.get(x) if y == ESP_ROW_FRONT else None
            flat_square(ax, x, y, zt, 0.28, col or "#d8b45a", ec="#f5f5f5" if col else "none", lw=0.5)
    # USB、按鍵、晶片
    box(ax, 12.4, 7.8, zt, 2.0, 2.4, 0.8, "#dcdfe2", "#b9bdc1", "#a5aaaf", lw=0.6)
    for y in (5.0, 12.0):
        box(ax, 14.2, y, zt, 1.0, 1.0, 0.35, "#e8e8e8", "#c9c9c9", "#b5b5b5", lw=0.5)
        flat_square(ax, 14.7, y + 0.5, zt + 0.35, 0.28, "#2b2b2b")
    box(ax, 16.2, 9.2, zt, 1.8, 2.2, 0.45, "#3a3a3a", "#262626", "#1a1a1a", lw=0.5)
    box(ax, 18.0, 5.8, zt, 2.4, 2.4, 0.35, "#3a3a3a", "#262626", "#1a1a1a", lw=0.5)
    flat_square(ax, 15.6, 6.4, zt + 0.01, 0.22, RED)
    # ESP32-WROOM-32 模組
    box(ax, 22.4, 5.2, zt, 10.4, 7.6, 0.25, "#2f3d4a", "#25313c", "#1d2731", lw=0.6)
    box(ax, 22.6, 5.6, zt + 0.25, 7.6, 6.8, 0.7, "#e3e6e9", "#c3c8cd", "#adb3b9", lw=0.7)
    zz = zt + 0.26
    path = [(30.8, 6.0, zz)]
    for i, y in enumerate([6.0, 7.2, 7.2, 8.4, 8.4, 9.6, 9.6, 10.8, 10.8, 12.0]):
        path.append((30.8 + (1.4 if (i // 2) % 2 == 0 else 0), y, zz))
    line3d(ax, path, "#d8b45a", 1.2)


def dht11(ax):
    zb = Z_PIN_TIP + 2.5
    for name, x in DHT_PINS.items():
        col = {"+": RED, "out": ORANGE, "-": BLACK}[name]
        line3d(ax, [(x, DHT_ROW, zb), (x, DHT_ROW, Z_PIN_TIP)], col, 2.2)
    box(ax, 38.5, 4.7, zb, 3.0, 0.6, 0.8, "#3a3a3a", "#222222", "#151515", lw=0.5)
    box(ax, 37.9, 5.0, zb + 0.8, 4.2, 0.3, 5.0, "#2a2f35", "#20252a", "#181c20", lw=0.7)
    x0, y0, z0, dx, dz = 38.3, 3.8, zb + 1.3, 3.4, 4.0
    box(ax, x0, y0, z0, dx, 1.2, dz, "#8cc4ee", "#5aa9e6", "#3f8fcf", lw=0.8)
    for k in range(5):
        za = z0 + 0.55 + k * 0.7
        quad(ax, [(x0 + 0.45, y0, za), (x0 + dx - 0.45, y0, za),
                  (x0 + dx - 0.45, y0, za + 0.32), (x0 + 0.45, y0, za + 0.32)], "#2f78b5", ec="none")


def wiring_table(ax):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.02, 0.83, "接線表", fontsize=17, weight="bold", color=INK, va="bottom")
    header = ["線色", "起點", "終點"]
    rows = [(RED, "DHT11 +", "麵包板 + 排"),
            (ORANGE, "DHT11 out", "ESP32 GPIO4（D4）"),
            (BLACK, "DHT11 -", "麵包板 - 排"),
            (RED, "ESP32 3V3", "麵包板 + 排"),
            (BLACK, "ESP32 GND", "麵包板 - 排")]
    widths = [0.17, 0.33, 0.48]
    h = 0.075
    top = 0.81
    for r in range(len(rows) + 1):
        y = top - (r + 1) * h
        x = 0.02
        for c, w in enumerate(widths):
            ax.add_patch(Rectangle((x, y), w, h, fc="#eeeeea" if r == 0 else "white", ec="#bdbdb5", lw=0.9))
            if r == 0:
                ax.text(x + 0.02, y + h / 2, header[c], fontsize=12, weight="bold", va="center", color=INK)
            elif c == 0:
                ax.plot([x + 0.03, x + w - 0.03], [y + h / 2] * 2, color=INK, lw=7.5, solid_capstyle="round")
                ax.plot([x + 0.03, x + w - 0.03], [y + h / 2] * 2, color=rows[r - 1][0], lw=5.5,
                        solid_capstyle="round")
            else:
                ax.text(x + 0.02, y + h / 2, rows[r - 1][c], fontsize=12, va="center", color=INK)
            x += w


def main():
    fig = plt.figure(figsize=(18, 10), dpi=200)
    ax = fig.add_axes([0.0, 0.0, 0.72, 1.0])
    ax.set_aspect("equal")
    ax.axis("off")
    breadboard(ax)
    mark_holes(ax)
    guides(ax)
    for a, b, col in sorted(WIRES, key=lambda w: -max(w[0][1], w[1][1])):
        jumper(ax, a, b, col)
    esp32(ax)
    dht11(ax)
    ax.autoscale_view()
    ax.margins(0.03)
    wiring_table(fig.add_axes([0.70, 0.22, 0.29, 0.56]))
    fig.savefig(OUT, facecolor="white", bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    print("saved", OUT)


main()
