#!/usr/bin/env python3
"""Генератор схем станка. Единая 3D-модель узлов → проекции (сбоку/спереди/план).

Запуск: python3 tools/gen_schemes.py   → docs/img/*.svg
Все размеры (мм) — в PARTS; те же числа используются в docs/layout.md.
"""
from __future__ import annotations

import os
from typing import Dict, List, Optional, Sequence, Tuple

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "img")

# ======================================================================================
# 3D-МОДЕЛЬ: оси X (вдоль двери), Y (глубина, +Y от кромки), Z (вверх)
# ======================================================================================
M = {
    # ходы (расчёт) и требования
    "travel": {"x": 254, "y": 70, "z": 96},
    "req": {"x": 250, "y": 70, "z": 90},
    # кейс / масса
    "case": {"x": 382, "y": 266, "z": 285},
    "mass": 8.6, "mass_case": 2.1,
    # высоты
    "z_base0": 30, "z_base1": 38,     # основание
    "z_yr1": 48, "z_yb1": 58,
    "z_xr1": 76, "z_xb1": 86, "z_head1": 94, "z_head0": 86,
    "z_mast": 262, "z_beam_top": 58, "z_collet_low": 3, "z_collet_high": 81,
    "z_collet_low": 22, "z_collet_high": 116,
    "z_zc_low": 95, "z_zc_high": 189,
}

AL = "#cbd5e1"
AL_EDGE = "#475569"
AL_DARK = "#334155"
ACCENT = "#b45309"
INK = "#111827"
MUTED = "#6b7280"
NOTE = "#1d4ed8"
DIM = "#0f766e"
CUT = "#dc2626"
DOOR = "#d2a679"
DOOR_EDGE = "#7c5320"
FOAM = "#fde68a"


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.b = w, h, title, []

    def a(self, s):
        self.b.append(s)

    def save(self, name):
        defs = ('<defs>'
                '<marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7"'
                f' orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{DIM}"/></marker>'
                '<marker id="k" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6"'
                f' orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
                '<pattern id="hd" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                f'<line x1="0" y1="0" x2="0" y2="7" stroke="{DOOR_EDGE}" stroke-width="0.9"/></pattern>'
                '<pattern id="ha" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                f'<line x1="0" y1="0" x2="0" y2="8" stroke="{AL_EDGE}" stroke-width="0.85"/></pattern>'
                '</defs>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" font-family="DejaVu Sans, sans-serif">\n'
               f'<title>{esc(self.title)}</title>\n'
               f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>\n{defs}\n'
               + "\n".join(self.b) + "\n</svg>\n")
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, name), "w", encoding="utf-8").write(svg)
        print("wrote", name)


def Tx(x, y, s, size=12, fill=INK, anchor="start", weight="normal", rot=None):
    r = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
            f' font-weight="{weight}"{r}>{esc(s)}</text>')


def Rc(x, y, w, h, fill=AL, stroke=AL_EDGE, sw=1, rx=0, dash=None, op=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{op}"' if op is not None else ""
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w,0):.2f}" height="{max(h,0):.2f}" rx="{rx}" fill="{fill}"{s}{d}{o}/>'


def Ci(cx, cy, r, fill="none", stroke=INK, sw=1, dash=None, op=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{op}"' if op is not None else ""
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}"{s}{d}{o}/>'


def Ln(x1, y1, x2, y2, stroke=INK, sw=1, dash=None, marker=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#{marker})"' if marker else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}"'
            f' stroke-width="{sw}"{d}{m}/>')


def Pg(pts, fill="none", stroke=INK, sw=1, dash=None, op=None):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{op}"' if op is not None else ""
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<polygon points="{p}" fill="{fill}"{s}{d}{o} stroke-linejoin="round"/>'


class V:
    """Проекция мм → px (z вверх)."""

    def __init__(self, s, u0, z0, px, py):
        self.s, self.u0, self.z0, self.px, self.py = s, u0, z0, px, py

    def u(self, v):
        return self.px + (v - self.u0) * self.s

    def z(self, v):
        return self.py - (v - self.z0) * self.s

    def w(self, v):
        return v * self.s


CUR: List[Svg] = [None]


def dim_u(v, a, b, z, label, size=10.5, dy=-5, color=DIM, tick=4):
    c = CUR[0]
    c.a(Ln(v.u(a), v.z(z), v.u(b), v.z(z), color, 0.9, marker="a"))
    for q in (a, b):
        c.a(Ln(v.u(q), v.z(z) - tick, v.u(q), v.z(z) + tick, color, 0.9))
    c.a(Tx((v.u(a) + v.u(b)) / 2, v.z(z) + dy, label, size, color, "middle"))


def dim_z(v, a, b, u, label, size=10.5, dx=6, color=DIM, anchor="start", tick=4):
    c = CUR[0]
    c.a(Ln(v.u(u), v.z(a), v.u(u), v.z(b), color, 0.9, marker="a"))
    for q in (a, b):
        c.a(Ln(v.u(u) - tick, v.z(q), v.u(u) + tick, v.z(q), color, 0.9))
    c.a(Tx(v.u(u) + dx, (v.z(a) + v.z(b)) / 2 + 4, label, size, color, anchor))


def n_dot(v, n, u, z, dx=0, dy=0):
    c = CUR[0]
    c.a(Ci(v.u(u) + dx, v.z(z) + dy, 9, fill="#ffffff", stroke=NOTE, sw=1.1))
    c.a(Tx(v.u(u) + dx, v.z(z) + dy + 3.6, str(n), 9.5, NOTE, "middle", weight="bold"))


def legend(c, items, x, y, colw=610, rows=8, size=10.5):
    for i, it in enumerate(items):
        col, r = i // rows, i % rows
        cx, cy = x + col * colw, y + r * 19
        c.a(Ci(cx, cy - 4, 9, fill="#ffffff", stroke=NOTE, sw=1.0))
        c.a(Tx(cx, cy - 0.4, str(i + 1), 9.5, NOTE, "middle", weight="bold"))
        c.a(Tx(cx + 15, cy, it, size))


def head(c, t, sub=None):
    c.a(Tx(34, 32, t, 17, INK, weight="bold"))
    if sub:
        c.a(Tx(34, 51, sub, 10.5, MUTED))


def gauge(c, s, x, y, mm=150, step=50):
    c.a(Rc(x, y, mm * s, 7, fill="#f3f4f6", stroke=INK, sw=0.8))
    for i in range(int(mm // step) + 1):
        xx = x + i * step * s
        c.a(Ln(xx, y, xx, y + 7, INK, 0.6))
        c.a(Tx(xx, y + 18, str(i * step), 8.5, MUTED, "middle"))
    c.a(Tx(x - 8, y + 7, "мм", 9, MUTED, "end"))


# ======================================================================================
# УЗЛЫ (3D). Каждый: (x0,x1,y0,y1,z0,z1) + оформление
# ======================================================================================
def parts() -> List[Dict]:
    """Финальная 3D-модель (мм). MGN9: сборка 10 мм (рельс 6,5 + блок)."""
    P: List[Dict] = []

    def add(name, x, y, z, fill=AL, stroke=AL_EDGE, sw=1.0, dash=None, op=None, hatch=None):
        P.append(dict(name=name, x=x, y=y, z=z, fill=fill, stroke=stroke, sw=sw,
                      dash=dash, op=op, hatch=hatch))

    # материал
    add("door", (-235, 235), (-160, 160), (-24, 0), fill=DOOR, stroke=DOOR_EDGE, sw=1.1, hatch="hd")
    # опоры 30 мм (присоски + пятки)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add("foot", (sx * 160 - 8, sx * 160 + 8), (sy * 100 - 8, sy * 100 + 8), (6, 30),
                fill="#9ca3af", stroke=INK, sw=0.8)
            add("pad", (sx * 160 - 15, sx * 160 + 15), (sy * 100 - 15, sy * 100 + 15), (0, 6),
                fill="#111827", stroke=INK, sw=0.7)
    # основание 376×260×8, окно 326×150 (x ±163, y −55…95)
    add("baseB", (-188, 188), (-130, -55), (30, 38), hatch="ha")
    add("baseF", (-188, 188), (95, 130), (30, 38), hatch="ha")
    add("baseL", (-188, -163), (-55, 95), (30, 38), hatch="ha")
    add("baseR", (163, 188), (-55, 95), (30, 38), hatch="ha")
    # рельсы Y MGN9 L=150 на боковинах (x = ±175), стек 10 мм
    for sx in (-1, 1):
        add("railY", (sx * 175 - 4.5, sx * 175 + 4.5), (-120, 30), (38, 48), fill=AL_DARK, stroke=INK, sw=0.8)
    # блоки Y MGN9C (4 шт.) под балкой
    for sx in (-1, 1):
        for yc in (-100, -60):
            add("blockY", (sx * 175 - 13, sx * 175 + 13), (yc - 14.45, yc + 14.45), (43, 48),
                fill="#94a3b8", stroke=INK, sw=0.7)
    # балка Y 376×80×8
    add("beamY", (-188, 188), (-120, -40), (48, 56), hatch="ha")
    # винты Y T8×8 (x = ±100) — под балкой, вдоль Y
    for sx in (-1, 1):
        add("screwY", (sx * 100 - 4, sx * 100 + 4), (-125, 115), (41, 43), fill="#a8a29e", stroke=INK, sw=0.5)
    # рельсы X MGN9 L=320 на балке (y = −110 и −50)
    for yc in (-110, -50):
        add("railX", (-160, 160), (yc - 4.5, yc + 4.5), (56, 66), fill=AL_DARK, stroke=INK, sw=0.8)
    # блоки X MGN9C (4 шт., x = ±55, по 2 на рельс)
    for sx in (-1, 1):
        for yc in (-110, -50):
            add("blockX", (sx * 55 - 14.45, sx * 55 + 14.45), (yc - 10, yc + 10), (61, 66),
                fill="#94a3b8", stroke=INK, sw=0.7)
    # плита головы 110×84×8
    add("head", (-55, 55), (-120, -36), (66, 74), hatch="ha")
    # мачта 100×196×8
    add("mast", (-50, 50), (-74, -66), (74, 270), hatch="ha")
    # рельсы Z MGN9 L=160 (x = ±30), стек 10
    for sx in (-1, 1):
        add("railZ", (sx * 30 - 4.5, sx * 30 + 4.5), (-66, -56), (100, 260), fill=AL_DARK, stroke=INK, sw=0.8)
    # блоки Z — по одному MGN9H на рельс (40 мм)
    for sx in (-1, 1):
        add("blockZ", (sx * 30 - 10, sx * 30 + 10), (-56, -46), (100, 140), fill="#94a3b8", stroke=INK, sw=0.7)
    # плита Z 90×90×6
    add("zplate", (-45, 45), (-46, -40), (74, 164), hatch="ha")
    # кронштейн хомута
    add("brk", (-25, 25), (-40, -34), (74, 92), fill="#e2e8f0", stroke=AL_EDGE, sw=1.0)
    # хомут Ø89 (z 74…92)
    add("clamp", (-44.5, 44.5), (-34, 55), (74, 92), fill="#e2e8f0", stroke=AL_EDGE, sw=1.0)
    # шпиндель Ø67×226 (низ 14 → верх 240 при нижнем положении Z)
    add("spindle", (-33.5, 33.5), (-20, 47), (14, 240), fill="#f8fafc", stroke=ACCENT, sw=1.4)
    # цанга + фреза
    add("collet", (-11, 11), (3, 24), (0, 14), fill="#9ca3af", stroke=INK, sw=0.7)
    add("cutter", (-2, 2), (11, 16), (-14, 0), fill="#374151", stroke=INK, sw=0.4)
    # башмак
    add("boot", (-44, 44), (-30, 60), (-10, 34), fill="none", stroke=NOTE, sw=0.9, dash="5,4")
    return P


PARTS = parts()


def draw_part(c: Svg, p: Dict, x0, x1, y0, y1, u_axis: str, z0, z1, v: V):
    """Нарисовать габарит узла в текущей проекции (координаты уже в мм)."""
    X = v.u(x0 if u_axis == "x" else y0)
    W = v.w((x1 - x0) if u_axis == "x" else (y1 - y0))
    Y = v.z(z1)
    H = v.w(z1 - z0)
    c.a(Rc(X, Y, W, H, fill=p["fill"], stroke=p["stroke"], sw=p["sw"], dash=p["dash"], op=p["op"]))
    if p.get("hatch") and W > 3 and H > 3:
        c.a(Rc(X, Y, W, H, fill=f"url(#{p['hatch']})", stroke=None, op=0.4))


def section(axis: str, at: float) -> List[Dict]:
    """Узлы, пересекающие плоскость axis = at, в порядке отрисовки (по z)."""
    out = []
    for p in PARTS:
        a0, a1 = p[axis]
        if a0 - 0.01 <= at <= a1 + 0.01:
            out.append(p)
    return sorted(out, key=lambda p: p["z"][1])


# ======================================================================================
def fig1():
    """Сбоку: разрез по X = 0."""
    S = 1.95
    v = V(S, u0=-190, z0=-45, px=270, py=720)
    c = Svg(1310, 920, "Вид сбоку")
    CUR[0] = c
    head(c, "Вид сбоку (разрез по X = 0)",
         "Y — глубина (влево/вправо), Z — вверх. C-рама: механизм сзади, шпиндель вынесен к кромке.")

    # узлы, пересекающие X=0
    for p in section("x", 0):
        draw_part(c, p, p["y"][0], p["y"][1], p["y"][0], p["y"][1], "y", p["z"][0], p["z"][1], v)

    # подпись материалов
    c.a(Tx(v.u(-188), v.z(-24) + 16, "полотно / погонаж", 10, DOOR_EDGE))
    c.a(Tx(v.u(-186), v.z(22), "основание 376×260×8, окно 326×150", 9, AL_EDGE))
    c.a(Tx(v.u(-186), v.z(45), "балка Y 376×80×8", 8.5, AL_EDGE))
    c.a(Tx(v.u(-52), v.z(170), "мачта", 8.5, AL_EDGE, rot=-90))
    c.a(Tx(v.u(48), v.z(175), "шпиндель", 11, ACCENT, weight="bold"))
    c.a(Tx(v.u(48), v.z(160), "Ø67 × 226", 9, ACCENT))
    c.a(Tx(v.u(52), v.z(30), "башмак Ø32", 9, NOTE))

    # ходы
    c.a(Ln(v.u(76), v.z(0), v.u(76), v.z(M["travel"]["z"]), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(99), v.z(70), f"ход Z {M['travel']['z']}", 9.5, DIM))
    c.a(Ln(v.u(0), v.z(-8), v.u(M["travel"]["y"]), v.z(-8), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(M['travel']['y'] / 2), v.z(-3), f"ход Y {M['travel']['y']}", 9.5, DIM, "middle"))

    dim_u(v, -188, 188, -38, "глубина 260", 10.5, dy=13)
    dim_z(v, 0, 270, 148, "высота 270", 10.5)
    dim_z(v, 0, 30, -172, "30", 9, dx=-5, anchor="end")
    c.a(Ln(v.u(-160), v.z(285), v.u(178), v.z(285), MUTED, 0.9, dash="7,5"))
    c.a(Tx(v.u(176), v.z(285) + 13, "внутр. высота кейса 285", 9, MUTED, "end"))
    c.a(Tx(v.u(-160), v.z(285) + 13, "верх шпинделя 240 / мачты 270", 9, MUTED))

    n_dot(v, 1, 40, 160)
    n_dot(v, 2, 38, 100)
    n_dot(v, 3, 42, 30)
    n_dot(v, 4, -40, 200)
    n_dot(v, 5, -30, 130)
    n_dot(v, 6, -95, 52)
    n_dot(v, 7, -70, 61)
    n_dot(v, 8, -20, 82)
    n_dot(v, 9, -60, 34)
    n_dot(v, 10, 150, 34)

    items = [
        "Шпиндель: аналог Makita DRT50, 18 В, Ø67 × 226, цанги Ø6/Ø8",
        "Хомут Ø89 + кронштейн, быстросъём шпинделя на 2 винта",
        "Башмак пылеудаления, патрубок Ø32 под пылесос",
        "Мачта 100×196×8 (Д16Т), рельсы Z MGN9 L=160, ход 96",
        "Плита Z 90×90×6 на 2 блоках MGN9H (рельсы по x = ±30)",
        "Балка Y 376×80×8 на 4 блоках MGN9C; винты Y 2 × T8×8 (x = ±100)",
        "Рельсы X MGN9 L=320, 2 шт. на балке (y = −110 и −50)",
        "Плита головы 110×84×8, 4 блока MGN9C; ход X 254",
        "Основание 376×260×8, окно 326×150 (рама из 4 полос)",
        "Опоры 30 мм: 2 присоски + 2 регулируемые пятки",
    ]
    legend(c, items, 60, 800)
    gauge(c, S, 1010, 815, 150, 50)
    c.save("fig1_side.svg")


def fig2():
    """Вид спереди, разрез по Y = −95 (по рельсам Y)."""
    S = 1.6
    v = V(S, u0=-230, z0=-45, px=200, py=690)
    c = Svg(1310, 860, "Вид спереди")
    CUR[0] = c
    head(c, "Вид спереди (разрез по Y = −95): ходы X и Z",
         "Пунктир — внутренняя высота кейса 285 мм. Шпиндель показан в среднем положении Z.")

    # материал
    c.a(Rc(v.u(-225), v.z(0), v.w(450), v.w(24), fill=DOOR, stroke=DOOR_EDGE, sw=1.1))
    c.a(Rc(v.u(-225), v.z(0), v.w(450), v.w(24), fill="url(#hd)", stroke=None, op=0.4))
    c.a(Tx(v.u(-222), v.z(-8), "полотно / погонаж", 10, DOOR_EDGE))

    # опоры
    for xx in (-160, 160):
        c.a(Rc(v.u(xx) - v.w(8), v.z(30), v.w(16), v.w(24), fill="#9ca3af", stroke=INK, sw=0.8))
        c.a(Rc(v.u(xx) - v.w(15), v.z(6), v.w(30), v.w(6), fill="#111827", stroke=INK, sw=0.7))

    # основание (полоса + скрытое окно)
    c.a(Rc(v.u(-188), v.z(38), v.w(376), v.w(8), fill=AL, stroke=AL_EDGE, sw=1.2))
    c.a(Rc(v.u(-188), v.z(38), v.w(376), v.w(8), fill="url(#ha)", stroke=None, op=0.25))
    c.a(Rc(v.u(-163), v.z(38), v.w(326), v.w(8), fill="none", stroke=CUT, sw=0.9, dash="6,4"))

    # торцы рельсов Y (x = ±175) + блоки
    for xx in (-175, 175):
        c.a(Rc(v.u(xx) - v.w(4.5), v.z(48), v.w(9), v.w(10), fill=AL_DARK, stroke=INK, sw=0.7))
        c.a(Rc(v.u(xx) - v.w(13), v.z(43), v.w(26), v.w(5), fill="#94a3b8", stroke=INK, sw=0.7))

    # балка Y
    c.a(Rc(v.u(-188), v.z(56), v.w(376), v.w(8), fill=AL, stroke=AL_EDGE, sw=1.1))
    # рельсы X (проекция двух) + блоки
    c.a(Rc(v.u(-160), v.z(66), v.w(320), v.w(0.1), fill="none", stroke="none"))
    for xx in (-55, 55):
        c.a(Rc(v.u(xx) - v.w(14.45), v.z(61), v.w(28.9), v.w(5), fill="#94a3b8", stroke=INK, sw=0.7))
    c.a(Rc(v.u(-160), v.z(56), v.w(320), v.w(10), fill="none", stroke=AL_DARK, sw=0.7, dash="4,3"))
    # плита головы
    c.a(Rc(v.u(-55), v.z(74), v.w(110), v.w(8), fill=AL, stroke=AL_EDGE, sw=1.1))
    # мачта
    c.a(Rc(v.u(-50), v.z(270), v.w(100), v.w(196), fill=AL, stroke=AL_EDGE, sw=1.2))
    c.a(Rc(v.u(-50), v.z(270), v.w(100), v.w(196), fill="url(#ha)", stroke=None, op=0.25))
    # рельсы Z + блоки
    for xx in (-30, 30):
        c.a(Rc(v.u(xx) - v.w(4.5), v.z(260), v.w(9), v.w(160), fill=AL_DARK, stroke=INK, sw=0.7))
        c.a(Rc(v.u(xx) - v.w(10), v.z(140), v.w(20), v.w(40), fill="#94a3b8", stroke=INK, sw=0.6))
    # плита Z + хомут + шпиндель
    c.a(Rc(v.u(-45), v.z(164), v.w(90), v.w(90), fill="#e2e8f0", stroke=AL_EDGE, sw=1.0))
    c.a(Rc(v.u(-44.5), v.z(92), v.w(89), v.w(18), fill="#e2e8f0", stroke=AL_EDGE, sw=1.0))
    c.a(Rc(v.u(-33.5), v.z(240), v.w(67), v.w(226), fill="#f8fafc", stroke=ACCENT, sw=1.4, rx=5))
    c.a(Pg([(v.u(-11), v.z(14)), (v.u(11), v.z(14)), (v.u(4.5), v.z(0)), (v.u(-4.5), v.z(0))],
           fill="#9ca3af", stroke=INK, sw=0.7))
    c.a(Rc(v.u(-2), v.z(0), v.w(4), v.w(16), fill="#374151", stroke=INK, sw=0.5))
    c.a(Tx(v.u(0), v.z(175), "Ø67", 9.5, ACCENT, "middle", weight="bold"))
    c.a(Tx(v.u(-57), v.z(190), "мачта", 8.5, AL_EDGE, rot=-90))

    # ходы
    c.a(Ln(v.u(-127), v.z(288), v.u(127), v.z(288), DIM, 1.2, marker="a"))
    c.a(Tx(v.u(0), v.z(298), f"ход X {M['travel']['x']} (требуется {M['req']['x']})", 10.5, DIM, "middle"))
    c.a(Ln(v.u(74), v.z(0), v.u(74), v.z(M["travel"]["z"]), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(64), v.z(88), f"ход Z {M['travel']['z']}", 9.5, DIM, "end"))

    # размеры
    dim_u(v, -160, 160, -30, "рельс X 320", 10, dy=13)
    dim_u(v, -188, 188, -42, "основание 376", 10, dy=13)
    dim_u(v, -163, 163, -54, "окно 326", 10, dy=13, color=CUT)
    dim_z(v, 0, 270, 200, "высота 270", 10.5)
    dim_z(v, 0, 30, -205, "30", 9, dx=-5, anchor="end")
    c.a(Ln(v.u(-215), v.z(285), v.u(215), v.z(285), MUTED, 0.9, dash="7,5"))
    c.a(Tx(v.u(215), v.z(285) + 13, "внутр. высота кейса 285", 9, MUTED, "end"))

    n_dot(v, 1, 40, 215)
    n_dot(v, 2, -36, 155)
    n_dot(v, 3, 40, 130)
    n_dot(v, 4, 100, 30)
    n_dot(v, 5, -140, 61)
    n_dot(v, 6, -175, 43)
    n_dot(v, 7, -100, 58)
    n_dot(v, 8, 196, 240)

    items = [
        "Мачта 100 мм: едет по X вместе с плитой головы",
        "Плита Z 90×90×6, 2 блока MGN9H (рельсы z-набора x = ±30)",
        "Хомут Ø89 (z 74…92) — база шпинделя по Z",
        f"Ход Z {M['travel']['z']} мм при требовании {M['req']['z']} — запас {M['travel']['z'] - M['req']['z']}",
        "Рельсы X MGN9 L=320, 2 шт.; блоки MGN9C ×4 (S=29)",
        "Рельсы Y MGN9 L=150 на боковинах основания (x = ±175)",
        "Балка Y 376×80×8 на 4 блоках MGN9C; винты Y 2 × T8×8",
        "Габарит 270 при высоте кейса 285 — запас 15 мм",
    ]
    legend(c, items, 60, 760, colw=620)
    gauge(c, S, 1020, 790, 150, 50)
    c.save("fig2_front.svg")


def fig3():
    S = 1.6
    v = V(S, u0=-205, z0=-175, px=320, py=600)
    c = Svg(1310, 900, "План")
    CUR[0] = c
    head(c, "План (вид сверху): окно и рабочие зоны",
         "Y — вверх по рисунку (вглубь полотна). Пример: чашка Ø35 скрытой петли у кромки.")

    # материал
    c.a(Rc(v.u(-200), v.z(160), v.w(400), v.w(160), fill="#fdf6e3", stroke=DOOR_EDGE, sw=1.0, op=0.85))
    c.a(Ln(v.u(-200), v.z(0), v.u(200), v.z(0), DOOR_EDGE, 1.8))
    c.a(Tx(v.u(140), v.z(150), "плоскость полотна", 9.5, DOOR_EDGE, "middle"))

    # узлы сверху (порядок по z)
    for p in sorted(PARTS, key=lambda p: p["z"][1]):
        if p["name"] in ("door",):
            continue
        x0, x1 = p["x"]
        y0, y1 = p["y"]
        c.a(Rc(v.u(x0), v.z(y1), v.w(x1 - x0), v.w(y1 - y0), fill=p["fill"], stroke=p["stroke"],
               sw=p["sw"], dash=p["dash"], op=p["op"]))
    # окно
    c.a(Rc(v.u(-163), v.z(95), v.w(326), v.w(150), fill="none", stroke=CUT, sw=1.2, dash="7,5"))
    c.a(Tx(v.u(-160), v.z(-95), "окно 326 × 150", 10, CUT))
    c.a(Ln(v.u(-168), v.z(-88), v.u(-163), v.z(-70), CUT, 1.6))
    # кромка-подпись
    c.a(Tx(v.u(-198), v.z(12), "кромка = база", 9.5, DOOR_EDGE))

    # чашка
    c.a(Ci(v.u(110), v.z(22.5), 17.5 * S, fill="#fee2e2", stroke=CUT, sw=1.2))
    c.a(Tx(v.u(110), v.z(22.5) + 3.5, "Ø35", 9, CUT, "middle"))
    # шпиндель
    c.a(Ci(v.u(13), v.z(13), 33.5 * S, fill="none", stroke=ACCENT, sw=1.5))
    c.a(Ci(v.u(13), v.z(13), 44.5 * S, fill="none", stroke=ACCENT, sw=0.9, dash="3,3"))
    c.a(Ci(v.u(13), v.z(13), 2.5, fill=ACCENT))
    c.a(Tx(v.u(13), v.z(13) - 5, "Ø67", 9, ACCENT, "middle", weight="bold"))

    # ходы
    c.a(Ln(v.u(-150), v.z(-10), v.u(-150), v.z(60), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(-154), v.z(25), "Y 70", 9.5, DIM, "end"))
    c.a(Ln(v.u(-127), v.z(120), v.u(127), v.z(120), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(0), v.z(114), f"ход X {M['travel']['x']}", 10, DIM, "middle"))

    dim_u(v, -188, 188, -160, "основание 376", 10.5, dy=13)
    dim_z(v, -130, 130, -205, "260", 10.5, dx=-5, anchor="end")

    items = [
        "Окно 326×150 — единственная зона, где фреза касается детали",
        "Механизм сзади: балка Y (−120…−40) обходит шпиндель",
        "Шпиндель вынесен вперёд: ось на y = +13,5",
        "Ход Y 70 — от кромки (база) вглубь полотна",
        "Чашка Ø35 у кромки: ось фрезы на 22,5 мм от базы",
        f"Ход X {M['travel']['x']} при требовании {M['req']['x']} — запас {M['travel']['x'] - M['req']['x']}",
        "Рельсы Y MGN9 L=150 на боковых полосах, x = ±175",
        "Стружка: башмак + щётка по периметру окна",
    ]
    legend(c, items, 60, 760, colw=620)
    gauge(c, S, 1030, 790, 150, 50)
    c.save("fig3_plan.svg")


def fig4():
    """Схемы установки: 3 панели. z = 0 — плоскость полотна."""
    c = Svg(1310, 780, "Схемы установки")
    CUR[0] = c
    head(c, "Три схемы установки: один станок, разные упоры",
         "Станок ставится на деталь сверху. База — кромка полотна; опоры — присоски и регулируемые пятки.")

    PW, PH, PY = 400, 500, 66
    for i in range(3):
        c.a(Rc(28 + i * (PW + 12), PY, PW, PH, fill="#f8fafc", stroke="#cbd5e1", sw=1.2, rx=10))

    def station(v):
        """Силуэт станка сбоку (z=0 — плоскость детали)."""
        # опоры 30 мм
        for xx in (-100, 100):
            c.a(Rc(v.u(xx) - v.w(7), v.z(30), v.w(14), v.w(30), fill="#9ca3af", stroke=INK, sw=0.6))
        # основание 8 + балка 8
        c.a(Rc(v.u(-100), v.z(38), v.w(200), v.w(8), fill=AL, stroke=AL_EDGE, sw=0.9))
        c.a(Rc(v.u(-100), v.z(46), v.w(200), v.w(8), fill=AL, stroke=AL_EDGE, sw=0.8))
        # мачта 94…262
        c.a(Rc(v.u(-50), v.z(270), v.w(100), v.w(196), fill="#e2e8f0", stroke=AL_EDGE, sw=0.9))
        # плита Z
        c.a(Rc(v.u(-45), v.z(164), v.w(90), v.w(90), fill="#cbd5e1", stroke=AL_EDGE, sw=0.8))
        # хомут
        c.a(Rc(v.u(-44.5), v.z(92), v.w(89), v.w(18), fill="#e2e8f0", stroke=AL_EDGE, sw=0.8))
        # шпиндель 22…248
        c.a(Rc(v.u(-33.5), v.z(240), v.w(67), v.w(226), fill="#f8fafc", stroke=ACCENT, sw=1.1, rx=4))
        # башмак
        c.a(Pg([(v.u(-40), v.z(34)), (v.u(40), v.z(34)), (v.u(30), v.z(-10)), (v.u(-30), v.z(-10))],
               fill="none", stroke=NOTE, sw=0.8, dash="4,3"))
        # фреза
        c.a(Rc(v.u(-2), v.z(-10), v.w(4), v.w(10), fill="#374151", stroke=INK, sw=0.4))

    # ---------- A ----------
    x0 = 28
    c.a(Tx(x0 + 14, 88, "A. Скрытая петля: чашка Ø35×13", 11.5, INK, weight="bold"))
    c.a(Tx(x0 + 14, 105, "полотно лежит, станок сверху", 9, MUTED))
    v = V(1.2, u0=-135, z0=-55, px=x0 + 100, py=560)
    c.a(Rc(v.u(-135), v.z(0), v.w(135), v.w(-22), fill="#fdf6e3", stroke=DOOR_EDGE, sw=1.0))
    c.a(Ln(v.u(-135), v.z(0), v.u(135), v.z(0), DOOR_EDGE, 1.6))
    c.a(Tx(v.u(-132), v.z(-10), "полотно", 8, DOOR_EDGE))
    station(v)
    c.a(Ci(v.u(40), v.z(-13), 17.5 * 1.2, fill="#fee2e2", stroke=CUT, sw=1.1))
    c.a(Ci(v.u(40), v.z(-13), 17.5 * 1.2, fill="#fee2e2", stroke=CUT, sw=1.1))
    c.a(Tx(v.u(40), v.z(-13) + 3.5, "Ø35", 8, CUT, "middle"))
    c.a(Ln(v.u(0), v.z(-2), v.u(0), v.z(30), DIM, 0.8, marker="a"))
    c.a(Tx(v.u(-4), v.z(14), "Y 70", 8, DIM, "end"))

    # ---------- B ----------
    x0 = 28 + PW + 12
    c.a(Tx(x0 + 14, 88, "B. Накладная петля / кромка", 11.5, INK, weight="bold"))
    c.a(Tx(x0 + 14, 105, "выборка 3–4 мм в торец полотна", 9, MUTED))
    v = V(1.2, u0=-135, z0=-55, px=x0 + 100, py=560)
    c.a(Rc(v.u(-135), v.z(0), v.w(135), v.w(-40), fill="#e8d5bd", stroke=DOOR_EDGE, sw=1.0))
    c.a(Rc(v.u(-135), v.z(0), v.w(135), v.w(-40), fill="url(#hd)", stroke=None, op=0.35))
    c.a(Ln(v.u(-135), v.z(0), v.u(135), v.z(0), DOOR_EDGE, 1.6))
    c.a(Tx(v.u(-132), v.z(-30), "торец (кромка)", 8, DOOR_EDGE))
    station(v)
    c.a(Rc(v.u(-55), v.z(0), v.w(110), v.w(-6), fill="#fee2e2", stroke=CUT, sw=0.9))
    c.a(Tx(v.u(0), v.z(-8) - 4, "выборка", 8, CUT, "middle"))
    c.a(Pg([(v.u(-100), v.z(-8)), (v.u(-100), v.z(-26)), (v.u(-82), v.z(-26)), (v.u(-82), v.z(-14))],
           fill="none", stroke=NOTE, sw=1.3))
    c.a(Tx(v.u(-104), v.z(-30), "захват", 8, NOTE, "end"))

    # ---------- C ----------
    x0 = 28 + 2 * (PW + 12)
    c.a(Tx(x0 + 14, 88, "C. Коробочный погонаж ≤100 мм", 11.5, INK, weight="bold"))
    c.a(Tx(x0 + 14, 105, "станок на погонаже, опора — нога", 9, MUTED))
    v = V(1.2, u0=-135, z0=-55, px=x0 + 100, py=560)
    c.a(Rc(v.u(-135), v.z(0), v.w(270), v.w(-40), fill="#fdf6e3", stroke=DOOR_EDGE, sw=1.0))
    c.a(Rc(v.u(-135), v.z(0), v.w(270), v.w(-40), fill="url(#hd)", stroke=None, op=0.3))
    c.a(Ln(v.u(-135), v.z(0), v.u(135), v.z(0), DOOR_EDGE, 1.6))
    c.a(Tx(v.u(-132), v.z(-10), "погонаж 100", 8, DOOR_EDGE))
    station(v)
    c.a(Rc(v.u(-45), v.z(0), v.w(90), v.w(-8), fill="#fee2e2", stroke=CUT, sw=0.9))
    c.a(Tx(v.u(0), v.z(-4) - 4, "гнездо", 8, CUT, "middle"))
    c.a(Rc(v.u(112), v.z(0), v.w(6), v.w(-40), fill="#cbd5e1", stroke=AL_EDGE, sw=0.8, dash="4,3"))
    c.a(Tx(v.u(108), v.z(-32), "нога", 8, AL_EDGE, "end"))

    c.a(Tx(32, 600, "Во всех схемах станок один и тот же: меняются упоры, база и опоры.", 11, NOTE))
    c.a(Tx(32, 620, "Захват за кромку удерживает свес основания (90 мм за окном) и задаёт базу.", 11, NOTE))
    c.a(Tx(32, 640, "Повторяемость: база по кромке + шкала по X; контроль щупом 0,1 мм.", 11, NOTE))
    c.save("fig4_setups.svg")


def fig5():
    c = Svg(1310, 780, "Укладка в Systainer IV")
    CUR[0] = c
    head(c, "Укладка в Systainer IV (внутр. 382 × 266 × 285)",
         "Станок не разбирается: шпиндель на месте, Z в нижнем положении, фреза вынута.")

    # ---------- план ----------
    S = 1.55
    v = V(S, u0=-8, z0=-8, px=80, py=560)
    c.a(Rc(v.u(0), v.z(266), v.w(382), v.w(266), fill=FOAM, stroke=INK, sw=1.5, rx=10, op=0.7))
    c.a(Rc(v.u(3), v.z(6 + 260), v.w(376), v.w(260), fill=AL, stroke=AL_EDGE, sw=1.4))
    c.a(Rc(v.u(3), v.z(6 + 260), v.w(376), v.w(260), fill="url(#ha)", stroke=None, op=0.2))
    c.a(Rc(v.u(3 + 25), v.z(6 + 95), v.w(326), v.w(150), fill="#ffffff", stroke=CUT, sw=1.0, dash="5,4"))
    c.a(Ci(v.u(6 + 198), v.z(6 + 143), 33.5 * S, fill="#f8fafc", stroke=ACCENT, sw=1.2))
    c.a(Ci(v.u(3 + 198), v.z(6 + 143), 44.5 * S, fill="none", stroke=ACCENT, sw=0.8, dash="3,3"))
    c.a(Tx(v.u(6 + 198), v.z(6 + 143) + 4, "Ø67", 8.5, ACCENT, "middle"))
    c.a(Tx(v.u(3 + 60), v.z(6 + 60), "мачта", 8, AL_EDGE, rot=-90))
    # батарея/БП/фрезы — справа в свободной полосе кейса
    for i, t in enumerate(["АКБ 2 шт.", "БП 24 В", "фрезы"]):
        yy = 60 + i * 62
        c.a(Rc(v.u(380), v.z(yy), 0, 0, fill="none", stroke=None))
    c.a(Tx(v.u(196), v.z(-6), "План: станок 376×260 в ложементе", 9, MUTED, "middle"))
    dim_u(v, 0, 382, -26, "кейс 382", 10, dy=14, color=MUTED)
    dim_u(v, 6, 376, 276, "станок 376", 9, dy=-4)
    dim_z(v, 0, 266, 396, "266", 10, dx=6, color=MUTED)

    # ---------- разрез ----------
    S2 = 1.25
    v2 = V(S2, u0=-8, z0=-8, px=780, py=560)
    c.a(Rc(v2.u(0), v2.z(285), v2.w(382), v2.w(285), fill=FOAM, stroke=INK, sw=1.5, rx=8, op=0.7))
    # станок: опоры, основание, балка, мачта, шпиндель
    for xx in (6, 360):
        c.a(Rc(v2.u(xx), v2.z(8), v2.w(16), v2.w(30), fill="#9ca3af", stroke=INK, sw=0.7))
    c.a(Rc(v2.u(3), v2.z(38), v2.w(376), v2.w(8), fill=AL, stroke=AL_EDGE, sw=1.0))
    c.a(Rc(v2.u(3), v2.z(46), v2.w(376), v2.w(8), fill=AL, stroke=AL_EDGE, sw=0.9))
    c.a(Rc(v2.u(138), v2.z(270), v2.w(100), v2.w(196), fill="#e2e8f0", stroke=AL_EDGE, sw=0.9))
    c.a(Rc(v2.u(154), v2.z(240), v2.w(67), v2.w(226), fill="#f8fafc", stroke=ACCENT, sw=1.2, rx=4))
    c.a(Rc(v2.u(3), v2.z(10), v2.w(376), v2.w(8), fill=FOAM, stroke=AL_EDGE, sw=0.8))
    c.a(Tx(v2.u(191), v2.z(20), "ложемент EVA 10 мм", 8, AL_EDGE, "middle"))
    c.a(Ln(v2.u(0), v2.z(285), v2.u(382), v2.z(285), MUTED, 0.9, dash="6,4"))
    dim_z(v2, 0, 285, 392, "285", 10, dx=8, color=MUTED)
    dim_z(v2, 0, 270, -16, "270", 10, dx=-4, anchor="end")
    c.a(Tx(v2.u(191), v2.z(272), "станок 270 — запас 15 мм", 8.5, MUTED, "middle"))

    items = [
        "Кейс T-Loc IV: внутр. 382 × 266 × 285 (паспорт Tanos)",
        "Станок 376 × 260 × 270 — входит по всем размерам",
        "Запас: 6 мм по X, 6 мм по Y, 15 мм по Z",
        "Ложемент EVA 10 мм по контуру основания и мачты",
        "Шпиндель остаётся на станке, Z — в нижнем положении",
        "Мелочь (АКБ, БП, фрезы, ключи) — во втором слое ложемента",
        "Масса: станок ~8,6 кг + кейс 2,1 кг = 10,7 кг",
        "Проверить кейс рулеткой до заказа рамы (±1–2 мм у партий)",
    ]
    legend(c, items, 60, 660, colw=630)
    c.save("fig5_case.svg")


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
