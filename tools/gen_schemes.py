#!/usr/bin/env python3
"""Генератор чертежей станка из ОДНОЙ 3D-модели узлов.

Модель — список коробок (габаритов) в мм:
    X — вдоль двери, Y — глубина (+ вглубь от кромки), Z — вверх (0 = плоскость детали).
Чертежи (сбоку / спереди / план) строятся ПРОЕКЦИЕЙ этой модели,
а все размеры (габариты, ходы) вычисляются из неё же, а не вписываются руками.

Запуск:
    python3 tools/gen_schemes.py          # SVG в docs/img/
    python3 tools/gen_schemes.py --check   # проверка геометрии + таблица чисел для docs/

PNG получаются из SVG (sharp / ImageMagick / Inkscape), см. tools/README.md.
"""
from __future__ import annotations

import os
import sys
from typing import Dict, List, Sequence, Tuple

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "img")

# ======================================================================================
# ПАРАМЕТРЫ ТРЕБОВАНИЙ И УЗЛОВ (единственное место, где задаются числа)
# ======================================================================================
REQ = {"x": 250, "y": 70, "z": 90}          # требуемые ходы
CASE = {"x": 382, "y": 266, "z": 285}       # Systainer T-Loc IV, внутренние
RAIL = {                                     # рельсы: длина и положение блоков
    "X": {"len": 370, "blocks": (-40.0, 40.0)},            # блоки на плите головы
    "Y": {"len": 160, "blocks": (-30.0, 30.0)},            # блоки под балкой Y
    "Z": {"len": 160, "blocks": "single_h"},               # один длинный блок MGN9H
}
BLOCK = {"C": 28.9, "H": 39.9}                # длины блоков MGN9C / MGN9H

INK, MUTED, NOTE, DIM = "#111827", "#6b7280", "#1d4ed8", "#0f766e"
ACCENT, CUT, AL, AL_EDGE, AL_DARK = "#b45309", "#dc2626", "#cbd5e1", "#475569", "#334155"
DOOR, DOOR_EDGE, FOAM = "#d2a679", "#7c5320", "#fde68a"


def esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ======================================================================================
# 3D-МОДЕЛЬ
# --------------------------------------------------------------------------------------
# Координаты, мм: X — вдоль двери, Y — вглубь от кромки (упор на y = 0), Z — вверх,
# Z = 0 — плоскость детали (верх полотна). Узлы — оси-ориентированные коробки.
# Цепочка от шпинделя назад: шпиндель → хомут → плита Z → блоки Z → рельсы Z → мачта
#                            → блоки X → рельсы X → балка Y → блоки Y → рельсы Y → рама.
# ======================================================================================
def build_parts() -> List[Dict]:
    P: List[Dict] = []

    def add(name, x, y, z, fill=AL, stroke=AL_EDGE, sw=1.0, dash=None, op=None, hatch=None,
            mat="al"):
        P.append({"name": name, "x": x, "y": y, "z": z, "fill": fill, "stroke": stroke,
                  "sw": sw, "dash": dash, "op": op, "hatch": hatch, "mat": mat})

    # ---- деталь: верх полотна в плоскости Z = 0, кромка прижата к упору (y = 0) ----
    add("door", (-240, 240), (0, 300), (-24, 0), fill=DOOR, stroke=DOOR_EDGE, sw=1.1, hatch="hd")

    # ---- упор-база: лезвие перед кромкой + планка, ложащаяся на торцы стенок ----
    add("fence", (-185, 185), (-8, 0), (0, 34), fill="#e2e8f0", stroke=AL_EDGE, sw=1.0)
    add("fencebar", (-185, 185), (-10, 2), (38, 52), fill="#e2e8f0", stroke=AL_EDGE, sw=1.0)

    # ---- опоры 30 мм: 4 шт. по углам рамы ----
    for sx in (-1, 1):
        for yc in (18, 226):
            add("foot", (sx * 172 - 7, sx * 172 + 7), (yc - 7, yc + 7), (8, 30),
                fill="#9ca3af", stroke=INK, sw=0.8, mat="steel")
            add("pad", (sx * 172 - 15, sx * 172 + 15), (yc - 15, yc + 15), (0, 6),
                fill="#111827", stroke=INK, sw=0.7)

    # ---- рама основания 376 × 250 × 8, окно открыто вперёд ----
    add("baseL", (-188, -163), (0, 242), (30, 38))        # левая стенка
    add("baseR", (163, 188), (0, 242), (30, 38))          # правая стенка
    add("baseB", (-163, 163), (152, 242), (30, 38))       # задняя плита

    # ---- рельсы Y (MGN9, L=160) на стенках + блоки под балкой ----
    for sx in (-1, 1):
        add("railY", (sx * 175 - 4.5, sx * 175 + 4.5), (57.4, 217.4), (38, 48),
            fill=AL_DARK, stroke=INK, sw=0.8, mat="steel")
    for sx in (-1, 1):
        for yc in (107.4, 167.4):
            add("blockY", (sx * 175 - 13, sx * 175 + 13), (yc - 14.45, yc + 14.45), (48, 58),
                fill="#94a3b8", stroke=INK, sw=0.7, mat="block")

    # ---- балка Y 376 × 12 × 28 ----
    add("beamY", (-188, 188), (130.9, 142.9), (56, 84), hatch="ha")

    # ---- рельсы X (MGN9, L=370) на передней грани балки + блоки на мачте ----
    for zc in (64, 75):
        add("railX", (-185, 185), (125.4, 130.9), (zc - 4.5, zc + 4.5),
            fill=AL_DARK, stroke=INK, sw=0.8, mat="steel")
    for xc in (-40, 40):
        for zc in (64, 75):
            add("blockX", (xc - 14.45, xc + 14.45), (114.5, 125.4), (zc - 4.5, zc + 4.5),
                fill="#94a3b8", stroke=INK, sw=0.7, mat="block")

    # ---- мачта 110 × 8 × 206 ----
    add("mast", (-55, 55), (106.5, 114.5), (56, 262), hatch="ha")

    # ---- рельсы Z (MGN9, L=160) на мачте + блоки MGN9H на плите Z ----
    for sx in (-1, 1):
        add("railZ", (sx * 30 - 4.5, sx * 30 + 4.5), (102, 106.5), (102, 262),
            fill=AL_DARK, stroke=INK, sw=0.8, mat="steel")
        add("blockZ", (sx * 30 - 10, sx * 30 + 10), (92, 102), (102, 142),
            fill="#94a3b8", stroke=INK, sw=0.7)

    # ---- плита Z 90 × 6 × 52 ----
    add("zplate", (-45, 45), (86, 92), (96, 148), hatch="ha")

    # ---- хомут: два уха, охватывают шпиндель и крепятся к плите Z ----
    for sx in (-1, 1):
        add("clamp", (sx * 24 - 8, sx * 24 + 8), (30, 86), (112, 138), fill="#e2e8f0", stroke=AL_EDGE, sw=1.0)

    # ---- шпиндель Ø67 × 226, ось y = 45 ----
    add("spindle", (-33.5, 33.5), (11.5, 78.5), (36, 262), fill="#f8fafc", stroke=ACCENT, sw=1.4,
        mat="motor")

    # ---- цанга + фреза ----
    add("collet", (-11, 11), (34, 56), (14, 36), fill="#9ca3af", stroke=INK, sw=0.7, mat="motor")
    add("cutter", (-2, 2), (43, 47), (-14, 14), fill="#374151", stroke=INK, sw=0.4, mat="motor")

    # ---- башмак пылеудаления ----
    add("boot", (-42, 42), (3, 87), (-8, 34), fill="none", stroke=NOTE, sw=0.9, dash="5,4",
        mat="none")
    return P


PARTS = build_parts()


# ======================================================================================
# РАСЧЁТЫ ИЗ МОДЕЛИ
# ======================================================================================
def get(name: str) -> Dict:
    return [p for p in PARTS if p["name"] == name][0]


def bounds(names: Sequence[str] | None = None, axis: str | None = None):
    ps = [p for p in PARTS if names is None or p["name"] in names]
    if axis:
        return min(p[axis][0] for p in ps), max(p[axis][1] for p in ps)
    return {a: (min(p[a][0] for p in ps), max(p[a][1] for p in ps)) for a in ("x", "y", "z")}


def window() -> Dict[str, Tuple[float, float]]:
    """Просвет рамы: по X замкнут стенками, по Y открыт вперёд (упор ниже шпинделя)."""
    return {"x": (get("baseL")["x"][1], get("baseR")["x"][0]),
            "y": (0.0, get("baseB")["y"][0])}


def rail_travel(axis: str) -> float:
    r = RAIL[axis]
    if r["blocks"] == "single_h":
        return r["len"] - BLOCK["H"]
    lo, hi = r["blocks"]
    return r["len"] - (hi - lo) - BLOCK["C"]


def travel(axis: str) -> float:
    """Ход оси = минимум из запаса рельса и просвета окна под шпиндель."""
    if axis == "Z":
        return rail_travel("Z")
    ax = axis.lower()
    dia = get("spindle")[ax][1] - get("spindle")[ax][0]
    if axis == "Y":                      # окно открыто вперёд — ограничивает только задняя стенка
        rear = window()["y"][1] - dia / 2
        return min(rail_travel("Y"), 2 * (rear - get("door")["y"][0]) - 0 * dia)
    return min(rail_travel("X"), (window()["x"][1] - window()["x"][0]) - dia)


FRAME = ["baseB", "baseL", "baseR", "beamY", "mast", "railY", "railX", "railZ",
         "fence", "fencebar"]
MOVING = ["spindle", "clamp", "collet", "cutter", "zplate", "blockZ"]

# плотности, кг/м³ — для расчёта массы из модели
DENSITY = {"al": 2780, "steel": 7850, "block": 7850, "motor": 1150, "none": 0}
# масса узлов, которые в модели показаны габаритом, а не полным объёмом
FIXED_MASS = {"spindle": 1.8,        # фрезер Makita-класс без АКБ
              "collet": 0.15,
              "motor": 0.0}
# узлы, которых нет в геометрической модели (двигатели, винты, электроника, метиз)
EXTRA_MASS = {"4 × NEMA17": 1.12, "винты T8 + гайки": 0.62, "плата + БП + проводка": 0.85,
              "метизы, присоски, пятки": 0.55}


def mass() -> float:
    """Масса станка из модели, кг."""
    total = 0.0
    for p in PARTS:
        if p["name"] in ("door", "spindle", "collet", "cutter"):
            continue
        vol = (p["x"][1] - p["x"][0]) * (p["y"][1] - p["y"][0]) * (p["z"][1] - p["z"][0])
        if p["mat"] == "block":                       # блок MGN9C/H по таблице, не по габариту
            vol = 0
            total += 0.03 if p["z"][1] - p["z"][0] > 30 else 0.016
            continue
        total += vol * 1e-9 * DENSITY[p["mat"]]
    total += FIXED_MASS["spindle"] + FIXED_MASS["collet"]
    return total + sum(EXTRA_MASS.values())


CUP = 35.0          # чашка скрытой петли Ø35 × 13
CUP_EDGE = 22.5     # центр чашки от кромки полотна (= радиус)


def check() -> Dict[str, float]:
    """Проверки сходимости модели. Возвращает сводку чисел для доков и чертежей."""
    b = bounds(FRAME + MOVING)
    width, depth = b["x"][1] - b["x"][0], b["y"][1] - b["y"][0]
    height = bounds(FRAME + ["spindle"], "z")[1]
    tx, ty, tz = travel("X"), travel("Y"), travel("Z")

    sp = get("spindle")
    win = window()
    # фреза на переднем упоре: ось шпинделя = центру чашки
    cut_fwd = CUP_EDGE                      # ход вперёд от «нейтрали» до центра чашки
    reach_y = sp["y"][0] - cut_fwd          # передняя точка шпинделя у упора

    errs = []
    for ax, t in (("X", tx), ("Y", ty), ("Z", tz)):
        if t < REQ[ax.lower()]:
            errs.append(f"ход {ax} = {t:.1f} < требуемых {REQ[ax.lower()]}")
    if height > CASE["z"]:
        errs.append(f"высота {height:.0f} > кейса {CASE['z']}")
    if width > CASE["x"]:
        errs.append(f"ширина {width:.0f} > кейса {CASE['x']}")
    if depth > CASE["y"]:
        errs.append(f"глубина {depth:.0f} > кейса {CASE['y']}")

    # 1) шпиндель в крайнем заднем положении не должен задевать заднюю плиту рамы
    rear_limit = win["y"][1]
    if sp["y"][1] + ty / 2 > rear_limit:
        errs.append(f"шпиндель упирается в заднюю плиту: {sp['y'][1] + ty / 2:.1f} > {rear_limit:.0f}")
    # 2) шпиндель в крайнем переднем положении проходит над упором (не задевает его)
    if sp["y"][0] - ty / 2 < get("fence")["y"][1] and sp["z"][0] < get("fence")["z"][1]:
        errs.append("шпиндель задевает упор")
    # 3) фреза должна дотянуться до центра чашки у кромки
    if sp["y"][0] - cut_fwd > CUP_EDGE + 0.01:
        errs.append("фреза не достаёт до кромки")
    # 4) цанга должна доходить до плоскости детали
    if get("cutter")["z"][0] > -13:
        errs.append("фреза не заглубляется на 13 мм (чашка)")
    # 5) блоки Y должны оставаться на рельсе в крайних положениях
    r_y, blk = RAIL["Y"], BLOCK["C"]
    r0, r1 = get("railY")["y"]
    b0, b1 = get("blockY")["y"]
    if b0 - ty / 2 < r0 - 0.01 or b1 + ty / 2 > r1 + 0.01:
        errs.append("блоки Y сходят с рельса")
    # 6) коллизии: подвижные узлы не должны пересекать раму
    for m in ("spindle", "zplate", "mast"):
        mp = get(m)
        for f in ("baseB", "baseL", "baseR", "beamY"):
            fp = get(f)
            for a in ("x", "y", "z"):
                if mp[a][1] <= fp[a][0] or mp[a][0] >= fp[a][1]:
                    break
            else:
                errs.append(f"{m} пересекает {f}")

    for e in errs:
        print("ОШИБКА:", e, file=sys.stderr)
    if errs:
        raise SystemExit("Модель не сходится — сначала исправить геометрию.")

    return {"w": width, "d": depth, "h": height, "tx": tx, "ty": ty, "tz": tz, "mass": mass(),
            "win_x": win["x"][1] - win["x"][0], "win_y": win["y"][1] - win["y"][0],
            "reach_y": reach_y, "cup_at": CUP_EDGE, "cyl": sp["y"][1] - sp["y"][0]}


# ======================================================================================
# РИСОВАНИЕ
# ======================================================================================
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
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(svg)
        print("wrote", name)


def Tx(x, y, s, size=12, fill=INK, anchor="start", weight="normal", rot=None):
    r = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
            f' font-weight="{weight}"{r}>{esc(s)}</text>')


def Rc(x, y, w, h, fill=AL, stroke=AL_EDGE, sw=1, dash=None, op=None, rx=0):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{op}"' if op is not None else ""
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return (f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w, 0):.2f}" height="{max(h, 0):.2f}" '
            f'rx="{rx}" fill="{fill}"{s}{d}{o}/>')


def Ci(cx, cy, r, fill="none", stroke=INK, sw=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}"{s}{d}/>'


def Ln(x1, y1, x2, y2, stroke=INK, sw=1, dash=None, marker=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#{marker})"' if marker else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}"'
            f' stroke-width="{sw}"{d}{m}/>')


class View:
    """Проекция: (u, v) мм → px. Для вида сбоку u = Y, v = Z; для плана u = X, v = Y."""

    def __init__(self, s, u0, v0, px, py):
        self.s, self.u0, self.v0, self.px, self.py = s, u0, v0, px, py

    def u(self, val):
        return self.px + (val - self.u0) * self.s

    def v(self, val):
        return self.py - (val - self.v0) * self.s

    def w(self, val):
        return val * self.s


CUR: List[Svg] = [None]


def dim_u(a, b, v, label, size=10.5, dy=-5, color=DIM, tick=4):
    s = CUR[0]
    s.a(Ln(s_view.u(a), s_view.v(v), s_view.u(b), s_view.v(v), color, 0.9, marker="a"))
    for q in (a, b):
        s.a(Ln(s_view.u(q), s_view.v(v) - tick, s_view.u(q), s_view.v(v) + tick, color, 0.9))
    s.a(Tx((s_view.u(a) + s_view.u(b)) / 2, s_view.v(v) + dy, label, size, color, "middle"))


def dim_v(a, b, u, label, size=10.5, dx=6, color=DIM, anchor="start", tick=4):
    s = CUR[0]
    s.a(Ln(s_view.u(u), s_view.v(a), s_view.u(u), s_view.v(b), color, 0.9, marker="a"))
    for q in (a, b):
        s.a(Ln(s_view.u(u) - tick, s_view.v(q), s_view.u(u) + tick, s_view.v(q), color, 0.9))
    s.a(Tx(s_view.u(u) + dx, (s_view.v(a) + s_view.v(b)) / 2 + 4, label, size, color, anchor))


s_view: View = None      # активный вид для размерных линий


def head(c, title, sub=None):
    c.a(Tx(34, 32, title, 17, INK, weight="bold"))
    if sub:
        c.a(Tx(34, 51, sub, 10.5, MUTED))


def foot_note(c, lines, y):
    for i, t in enumerate(lines):
        c.a(Tx(34, y + i * 19, t, 10.5, "#334155"))


def gauge(c, s, x, y, mm=150, step=50):
    c.a(Rc(x, y, mm * s, 7, fill="#f3f4f6", stroke=INK, sw=0.8))
    for i in range(int(mm // step) + 1):
        xa = x + i * step * s
        c.a(Ln(xa, y, xa, y + 7, INK, 0.6))
        c.a(Tx(xa, y + 18, str(i * step), 8.5, MUTED, "middle"))
    c.a(Tx(x - 8, y + 7, "мм", 9, MUTED, "end"))


def draw(c, v, p, ua: str, va: str = "z"):
    a, b = p[ua]
    X, W = v.u(a), v.w(b - a)
    c0, c1 = p[va]
    Y, H = v.v(c1), v.w(c1 - c0)
    c.a(Rc(X, Y, W, H, fill=p["fill"], stroke=p["stroke"], sw=p["sw"], dash=p["dash"], op=p["op"]))
    if p.get("hatch") and W > 3 and H > 3:
        c.a(Rc(X, Y, W, H, fill=f"url(#{p['hatch']})", stroke=None, op=0.35))


def section(axis: str, at: float) -> List[Dict]:
    return sorted([p for p in PARTS if p[axis][0] - 0.01 <= at <= p[axis][1] + 0.01],
                  key=lambda p: p["z"][1])


def box(c, v, u0, u1, v0, v1, label, color=MUTED):
    c.a(Rc(v.u(u0), v.v(v1), v.w(u1 - u0), v.w(v1 - v0), fill="none", stroke=color, sw=0.9, dash="7,5"))
    c.a(Tx(v.u(u1), v.v(v1) + 13, label, 9, color, "end"))


def legend(c, x, y, items):
    for i, (col, dash, text) in enumerate(items):
        yy = y + i * 17
        c.a(Ln(x, yy, x + 22, yy, col, 2.0, dash=dash))
        c.a(Tx(x + 28, yy + 3.5, text, 9, "#334155"))


# ======================================================================================
# ЧЕРТЕЖИ
# ======================================================================================
def fig1(m) -> None:
    """Вид сбоку: разрез по X = 0."""
    global s_view
    S = 1.95
    v = View(S, u0=-110, v0=-40, px=200, py=720)
    s_view = v
    c = Svg(1310, 900, "Вид сбоку")
    CUR[0] = c
    head(c, "Вид сбоку (разрез по X = 0)",
         "Y — вглубь от кромки (упор слева), Z — вверх. Размеры и стрелки ходов вычислены из модели.")

    for p in section("x", 0):
        draw(c, v, p, "y")

    c.a(Tx(v.u(110), v.v(-14), "полотно / погонаж", 10, DOOR_EDGE))
    c.a(Tx(v.u(124), v.v(150), "мачта", 9, AL_EDGE, rot=-90))
    c.a(Tx(v.u(86), v.v(250), "шпиндель Ø67×226", 10.5, ACCENT, weight="bold"))
    c.a(Tx(v.u(-30), v.v(16), "упор", 9, AL_EDGE))
    c.a(Tx(v.u(55), v.v(-6), "башмак", 9, NOTE))

    sp = get("spindle")
    c.a(Ln(v.u(238), v.v(sp["z"][0]), v.u(238), v.v(sp["z"][0] + m["tz"]), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(244), v.v(sp["z"][0] + m["tz"] / 2), f"ход Z {m['tz']:.0f}", 9.5, DIM))
    c.a(Ln(v.u(-m["ty"]), v.v(-33), v.u(0), v.v(-33), DIM, 1.0, marker="a"))
    c.a(Ln(v.u(0), v.v(-33), v.u(m["ty"]), v.v(-33), DIM, 1.0, marker="a"))
    c.a(Tx(v.u(0), v.v(-40), f"ход Y {m['ty']:.0f}", 9.5, DIM, "middle"))

    dim_u(-10, 242, -50, f"глубина {m['d']:.0f}", 11, dy=16)
    dim_v(0, m["h"], 256, f"высота {m['h']:.0f}", 11)
    dim_v(0, 30, -62, "опоры 30", 9, dx=-6, anchor="end")
    box(c, v, -34, 246, -10, CASE["z"] - 10, f"кейс {CASE['y']}×{CASE['z']}")

    foot_note(c, [
        f"Габарит {m['w']:.0f} × {m['d']:.0f} × {m['h']:.0f} мм; ходы X {m['tx']:.0f} / Y {m['ty']:.0f} / Z {m['tz']:.0f} мм.",
        "Основание — П-рама: окно открыто вперёд, кромка детали прижата к упору (y = 0).",
        f"Шпиндель Ø{m['cyl']:.0f} проходит в окно {m['win_x']:.0f} × {m['win_y']:.0f} мм и достаёт до центра чашки Ø35.",
        "Все числа на чертеже вычислены генератором (tools/gen_schemes.py), вручную не вписаны.",
    ], 830)
    gauge(c, S, 1010, 845, 150, 40)
    legend(c, 1010, 690, [(AL_DARK, None, "рельс"), ("#94a3b8", None, "блок"),
                          (NOTE, "4,3", "башмак"), (DIM, None, "ход")])
    c.save("fig1_side.svg")


def fig2(m) -> None:
    """Вид спереди: проекция всех узлов на плоскость XZ."""
    global s_view
    S = 1.55
    v = View(S, u0=-212, v0=-46, px=250, py=700)
    s_view = v
    c = Svg(1310, 880, "Вид спереди")
    CUR[0] = c
    head(c, "Вид спереди: ходы X и Z",
         "Проекция модели на плоскость XZ. Пунктир — внутренняя высота кейса.")

    for p in sorted(PARTS, key=lambda p: p["z"][1]):
        if p["name"] in ("door", "cutter", "collet", "boot"):
            continue
        draw(c, v, p, "x")

    sp = get("spindle")
    c.a(Tx(v.u(0), v.v(150), "Ø67", 10, ACCENT, "middle", weight="bold"))
    c.a(Tx(v.u(-150), v.v(64), "рельс X", 8.5, AL_DARK, "middle"))
    c.a(Tx(v.u(150), v.v(90), "балка Y", 8.5, AL_EDGE, "middle"))
    c.a(Tx(v.u(-78), v.v(200), "мачта", 8.5, AL_EDGE, "middle"))
    c.a(Tx(v.u(-176), v.v(30), "стенка", 8.5, AL_EDGE, "middle"))

    c.a(Ln(v.u(-m["tx"] / 2), v.v(m["h"] + 34), v.u(m["tx"] / 2), v.v(m["h"] + 34), DIM, 1.2, marker="a"))
    for xx in (-m["tx"] / 2, m["tx"] / 2):
        c.a(Ln(v.u(xx), v.v(m["h"] + 28), v.u(xx), v.v(m["h"] + 40), DIM, 1.0))
    c.a(Tx(v.u(0), v.v(m["h"] + 47), f"ход X {m['tx']:.0f} (требуется {REQ['x']})", 10.5, DIM, "middle"))

    c.a(Ln(v.u(190), v.v(sp["z"][0]), v.u(190), v.v(sp["z"][0] + m["tz"]), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(196), v.v(sp["z"][0] + m["tz"] / 2), f"ход Z {m['tz']:.0f}", 9.5, DIM))

    dim_u(*bounds(["railX"], "x"), -30, f"рельс X {RAIL['X']['len']}", 10, dy=14)
    dim_u(*bounds(["baseL", "baseR"], "x"), -44, f"основание {m['w']:.0f}", 10, dy=14)
    dim_u(*window()["x"], -58, f"окно {m['win_x']:.0f}", 10, dy=14, color=CUT)
    dim_v(0, m["h"], 206, f"высота {m['h']:.0f}", 10.5)
    box(c, v, -CASE["x"] / 2, CASE["x"] / 2, -10, CASE["z"] - 10, f"кейс {CASE['x']}×{CASE['z']}")

    foot_note(c, [
        f"Ход X {m['tx']:.0f} мм при требовании {REQ['x']} (запас {m['tx'] - REQ['x']:.0f}); "
        f"ход Z {m['tz']:.0f} мм при требовании {REQ['z']} (запас {m['tz'] - REQ['z']:.0f}).",
        f"Габарит {m['w']:.0f} × {m['d']:.0f} × {m['h']:.0f} мм; в кейс {CASE['x']}×{CASE['y']}×{CASE['z']} — "
        f"запас {CASE['x'] - m['w']:.0f} / {CASE['y'] - m['d']:.0f} / {CASE['z'] - m['h']:.0f} мм.",
        "Рельсы MGN9 (высота сборки 10 мм): X и Y — блоки MGN9C, Z — MGN9H.",
        "Мачта висит на каретке X; шпиндель внизу выходит ниже основания.",
    ], 775)
    gauge(c, S, 1010, 810, 150, 50)
    c.save("fig2_front.svg")


def fig3(m) -> None:
    """План: проекция сверху."""
    global s_view
    S = 1.5
    v = View(S, u0=-215, v0=-25, px=270, py=630)
    s_view = v
    c = Svg(1310, 830, "План")
    CUR[0] = c
    head(c, "План (вид сверху)",
         "Y — вверх по рисунку. Контуры — проекция 3D-модели; окно открыто вперёд.")

    for p in sorted(PARTS, key=lambda p: p["z"][1]):
        if p["name"] in ("door", "cutter", "collet"):
            continue
        draw(c, v, p, "x", "y")

    # окно
    wx, wy = window()["x"], window()["y"]
    c.a(Rc(v.u(wx[0]), v.v(wy[1]), v.w(wx[1] - wx[0]), v.w(wy[1] - wy[0]),
           fill="none", stroke=CUT, sw=1.3, dash="7,5"))
    c.a(Tx(v.u(wx[0] + 4), v.v(wy[1] - 8), f"окно {m['win_x']:.0f} × {m['win_y']:.0f}", 10, CUT))

    # рабочая зона фрезы
    cut = get("cutter")
    cx, cy = (cut["x"][0] + cut["x"][1]) / 2, (cut["y"][0] + cut["y"][1]) / 2
    c.a(Ci(v.u(cx), v.v(cy), 3, fill="#374151"))
    c.a(Ln(v.u(cx - m["tx"] / 2), v.v(cy), v.u(cx + m["tx"] / 2), v.v(cy), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(cx), v.v(cy) + 18, f"ход X {m['tx']:.0f}", 10, DIM, "middle"))
    c.a(Ln(v.u(cx), v.v(cy + m["ty"] / 2), v.u(cx), v.v(cy - m["ty"] / 2), DIM, 1.1, marker="a"))
    c.a(Tx(v.u(cx + 9), v.v(cy + m["ty"] / 2), f"ход Y {m['ty']:.0f}", 9.5, DIM))

    # упор и кромка
    c.a(Tx(v.u(-150), v.v(-14), "упор-база", 9, AL_EDGE))
    c.a(Tx(v.u(120), v.v(-16), "кромка полотна", 9, DOOR_EDGE))

    dim_u(*bounds(["baseB"], "x"), CASE["y"] + 4, f"основание {m['w']:.0f}", 11, dy=14)
    dim_u(*window()["x"], -40, f"окно {m['win_x']:.0f}", 10, dy=14, color=CUT)
    dim_v(0, m["d"], 200, f"глубина {m['d']:.0f}", 11)

    foot_note(c, [
        f"План — проекция той же 3D-модели, что и другие виды: контуры узлов совпадают.",
        f"Ход Y {m['ty']:.0f} мм: ось шпинделя доходит до центра чашки Ø35 (кромка − 22,5 мм).",
        "Рельсы Y идут вдоль бортов, балка Y перекрывает раму; мачта висит на каретке X.",
        "Упор и захват задают базу; по периметру окна — щётка башмака.",
    ], 730)
    gauge(c, S, 1000, 742, 150, 50)
    c.save("fig3_plan.svg")


def fig4(m) -> None:
    """Три схемы установки: тот же станок (проекция модели), разные базы."""
    global s_view
    c = Svg(1310, 800, "Схемы установки")
    CUR[0] = c
    head(c, "Три схемы установки: один станок, разные упоры",
         "Силуэт — проекция той же 3D-модели (вид сбоку), уменьшенный масштаб.")

    S = 0.82
    PW, PH, PY, GAP = 400, 430, 96, 12
    for i in range(3):
        c.a(Rc(24 + i * (PW + GAP), PY, PW, PH, fill="#f8fafc", stroke="#cbd5e1", sw=1.2, rx=10))

    def panel(i, title, sub, kind):
        global s_view
        x0 = 24 + i * (PW + GAP)
        c.a(Tx(x0 + 14, PY + 24, title, 11.5, INK, weight="bold"))
        c.a(Tx(x0 + 14, PY + 41, sub, 9, MUTED))

        v = View(S, u0=-60, v0=-48, px=x0 + 120, py=PY + 400)
        s_view = v
        c.a(Rc(v.u(-60), v.v(0), v.w(300), v.w(-34), fill="#fdf6e3", stroke=DOOR_EDGE, sw=1.0))
        c.a(Ln(v.u(-60), v.v(0), v.u(240), v.v(0), DOOR_EDGE, 1.6))
        for p in section("x", 0):
            if p["name"] in ("door", "boot"):
                continue
            draw(c, v, p, "y")

        if kind == "cup":
            c.a(Ci(v.u(-m["cup_at"]), v.v(-13), CUP / 2 * S, fill="#fee2e2", stroke=CUT, sw=1.1))
            c.a(Tx(v.u(-m["cup_at"]), v.v(-13) + 3.5, "Ø35", 8.5, CUT, "middle"))

        elif kind == "edge":
            c.a(Rc(v.u(-55), v.v(0), v.w(110), v.w(-6), fill="#fee2e2", stroke=CUT, sw=0.9))
            
        else:
            c.a(Rc(v.u(-45), v.v(0), v.w(90), v.w(-8), fill="#fee2e2", stroke=CUT, sw=0.9))
            

        c.a(Tx(v.u(-56), v.v(-40), "деталь / погонаж", 8.5, DOOR_EDGE))

    panel(0, "A. Скрытая петля Ø35×13", "полотно лежит, станок сверху", "cup")
    panel(1, "B. Накладная / врезная петля", "выборка 110×6 в плоскость у кромки", "edge")
    panel(2, "C. Коробочный погонаж ≤100 мм", "гнездо 90×8, станок на погонаже", "groove")

    foot_note(c, [
        "Во всех схемах станок один и тот же; меняются упор, база и опоры.",
        f"Габарит станка {m['w']:.0f} × {m['d']:.0f} × {m['h']:.0f} мм — по модели, не по эскизу.",
        f"Рабочий ход X {m['tx']:.0f} мм, Y {m['ty']:.0f} мм, Z {m['tz']:.0f} мм.",
        "Повторяемость: база по кромке + шкала по X; контроль щупом 0,1 мм.",
    ], PY + PH + 28)
    c.save("fig4_setups.svg")


def fig5(m) -> None:
    """Укладка в Systainer IV: план + вид спереди (станок вписан в кейс)."""
    global s_view
    c = Svg(1360, 830, "Укладка в Systainer IV")
    CUR[0] = c
    head(c, f"Укладка в Systainer IV (внутр. {CASE['x']} × {CASE['y']} × {CASE['z']})",
         f"Станок {m['w']:.0f} × {m['d']:.0f} × {m['h']:.0f} мм; запас "
         f"{CASE['x'] - m['w']:.0f} / {CASE['y'] - m['d']:.0f} / {CASE['z'] - m['h']:.0f} мм.")

    b = bounds(FRAME + MOVING)
    dx, dy = (CASE["x"] - m["w"]) / 2 - b["x"][0], (CASE["y"] - m["d"]) / 2 - b["y"][0]

    S = 1.3
    v = View(S, u0=-12, v0=-12, px=70, py=600)
    s_view = v
    c.a(Rc(v.u(0), v.v(CASE["y"]), v.w(CASE["x"]), v.w(CASE["y"]),
           fill=FOAM, stroke=INK, sw=1.5, rx=10, op=0.6))
    for p in sorted(PARTS, key=lambda p: p["z"][1]):
        if p["name"] in ("door", "cutter", "collet", "boot"):
            continue
        x0, x1 = p["x"][0] + dx, p["x"][1] + dx
        y0, y1 = p["y"][0] + dy, p["y"][1] + dy
        c.a(Rc(v.u(x0), v.v(y1), v.w(x1 - x0), v.w(y1 - y0), fill=p["fill"], stroke=p["stroke"],
               sw=p["sw"], dash=p["dash"], op=p["op"]))
    dim_u(0, CASE["x"], -30, f"кейс {CASE['x']}", 10, dy=14, color=MUTED)
    dim_u(dx + b["x"][0], dx + b["x"][1], CASE["y"] + 16, f"станок {m['w']:.0f}", 9, dy=-4)
    dim_v(0, CASE["y"], CASE["x"] + 14, f"{CASE['y']}", 10, color=MUTED)

    v2 = View(S, u0=-12, v0=-12, px=745, py=600)
    s_view = v2
    c.a(Rc(v2.u(0), v2.v(CASE["z"]), v2.w(CASE["x"]), v2.w(CASE["z"]),
           fill=FOAM, stroke=INK, sw=1.5, rx=8, op=0.6))
    for p in sorted(PARTS, key=lambda p: p["z"][1]):
        if p["name"] in ("door", "cutter", "collet", "boot", "fence"):
            continue
        x0, x1 = p["x"][0] + dx, p["x"][1] + dx
        c.a(Rc(v2.u(x0), v2.v(p["z"][1]), v2.w(x1 - x0), v2.w(p["z"][1] - p["z"][0]),
               fill=p["fill"], stroke=p["stroke"], sw=p["sw"], dash=p["dash"], op=p["op"]))
    c.a(Rc(v2.u(dx + b["x"][0]), v2.v(30), v2.w(m["w"]), v2.w(10),
           fill=FOAM, stroke=AL_EDGE, sw=0.8))
    c.a(Tx(v2.u(dx + b["x"][1] - 4), v2.v(22), "ложемент EVA 10", 8.5, AL_EDGE, "end"))
    dim_v(0, CASE["z"], CASE["x"] + 30, f"кейс {CASE['z']}", 10, dx=7, color=MUTED)
    dim_v(0, m["h"], -14, f"станок {m['h']:.0f}", 10, dx=-6, anchor="end")
    c.a(Tx(v2.u(CASE["x"] / 2), v2.v(CASE["z"] - 8), f"запас {CASE['z'] - m['h']:.0f} мм", 9.5, MUTED, "middle"))

    foot_note(c, [
        f"Проверка по модели: {m['w']:.0f}×{m['d']:.0f}×{m['h']:.0f} ≤ {CASE['x']}×{CASE['y']}×{CASE['z']} — по всем осям.",
        "Шпиндель остаётся на станке, Z — внизу, фреза снята; ложемент EVA 10 мм по контуру.",
        "Мелочь (АКБ, БП, фрезы, ключи) — второй слой ложемента.",
        "Кейс замерить рулеткой до заказа рамы: у разных партий ±1–2 мм.",
    ], 670)
    c.save("fig5_case.svg")


def report(m) -> None:
    print("\n=== ЧИСЛА ИЗ МОДЕЛИ (копировать в docs) ===")
    print(f"габарит:  {m['w']:.0f} × {m['d']:.0f} × {m['h']:.0f} мм")
    print(f"ходы:     X {m['tx']:.1f} / Y {m['ty']:.1f} / Z {m['tz']:.1f} мм "
          f"(требуется {REQ['x']} / {REQ['y']} / {REQ['z']})")
    wx, wy = window()["x"], window()["y"]
    print(f"окно:     {m['win_x']:.0f} × {m['win_y']:.0f} мм (x {wx[0]:.0f}…{wx[1]:.0f}, y {wy[0]:.0f}…{wy[1]:.0f})")
    print(f"рельсы:   X {RAIL['X']['len']} / Y {RAIL['Y']['len']} / Z {RAIL['Z']['len']} мм")
    print(f"масса:    {m['mass']:.2f} кг (без кейса; рама из модели + {sum(EXTRA_MASS.values()):.2f} кг узлов)")
    print(f"кейс:     {CASE['x']} × {CASE['y']} × {CASE['z']} мм; "
          f"запас {CASE['x'] - m['w']:.0f} / {CASE['y'] - m['d']:.0f} / {CASE['z'] - m['h']:.0f} мм")
    print("все проверки пройдены\n")


DFIG = {"fig1": fig1, "fig2": fig2, "fig3": fig3, "fig4": fig4, "fig5": fig5}


if __name__ == "__main__":
    m = check()
    if "--check" in sys.argv:
        report(m)
    else:
        for fn in DFIG.values():
            fn(m)
        report(m)
