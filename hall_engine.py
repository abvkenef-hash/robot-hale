# -*- coding: utf-8 -*-
"""Геометрия, товари по БДС и скрипт за Autodesk Robot."""

import json
import math
from datetime import datetime

# sk: БДС EN 1991-1-3/NA:2011, таблица NA.F.1 (kN/m²)
# vb0, qb0: БДС EN 1991-1-4/NA:2011, таблица NA.G.1
CITY_DATA = {
    "Благоевград": {"sk": 1.11, "vb0": 26.4, "qb0": 0.44},
    "Бургас": {"sk": 0.91, "vb0": 33.5, "qb0": 0.70},
    "Варна": {"sk": 1.11, "vb0": 31.0, "qb0": 0.60},
    "Велико Търново": {"sk": 1.44, "vb0": 24.0, "qb0": 0.36},
    "Видин": {"sk": 1.96, "vb0": 25.3, "qb0": 0.40},
    "Враца": {"sk": 1.60, "vb0": 26.1, "qb0": 0.42},
    "Габрово": {"sk": 1.89, "vb0": 27.5, "qb0": 0.47},
    "Добрич": {"sk": 1.36, "vb0": 24.7, "qb0": 0.38},
    "Карнобат": {"sk": 0.90, "vb0": 24.7, "qb0": 0.38},
    "Кърджали": {"sk": 1.09, "vb0": 27.7, "qb0": 0.48},
    "Кюстендил": {"sk": 1.72, "vb0": 25.7, "qb0": 0.41},
    "Ловеч": {"sk": 1.43, "vb0": 27.0, "qb0": 0.46},
    "Монтана": {"sk": 1.64, "vb0": 24.1, "qb0": 0.36},
    "Пазарджик": {"sk": 1.09, "vb0": 24.7, "qb0": 0.38},
    "Перник": {"sk": 1.32, "vb0": 24.7, "qb0": 0.38},
    "Плевен": {"sk": 1.53, "vb0": 24.8, "qb0": 0.38},
    "Пловдив": {"sk": 1.16, "vb0": 27.1, "qb0": 0.46},
    "Разград": {"sk": 1.73, "vb0": 27.7, "qb0": 0.48},
    "Русе": {"sk": 1.83, "vb0": 27.7, "qb0": 0.48},
    "Свищов": {"sk": 1.91, "vb0": 26.6, "qb0": 0.44},
    "Силистра": {"sk": 2.20, "vb0": 25.9, "qb0": 0.42},
    "Сливен": {"sk": 0.66, "vb0": 35.8, "qb0": 0.80},
    "Смолян": {"sk": 1.96, "vb0": 24.7, "qb0": 0.38},
    "София": {"sk": 1.28, "vb0": 26.1, "qb0": 0.43},
    "Стара Загора": {"sk": 0.94, "vb0": 27.2, "qb0": 0.46},
    "Търговище": {"sk": 1.80, "vb0": 24.7, "qb0": 0.38},
    "Хасково": {"sk": 1.78, "vb0": 26.8, "qb0": 0.45},
    "Чирпан": {"sk": 1.49, "vb0": 25.6, "qb0": 0.41},
    "Шумен": {"sk": 1.33, "vb0": 27.7, "qb0": 0.48},
    "Ямбол": {"sk": 0.86, "vb0": 24.7, "qb0": 0.38},
}

PANEL_WEIGHT = {
    "40 мм PUR": 0.10,
    "50 мм PUR": 0.11,
    "60 мм PUR": 0.12,
    "80 мм PUR": 0.14,
    "100 мм минерална вата": 0.18,
}
FIXINGS = 0.05  # kN/m² крепеж върху площта на панела

# EN 1991-1-4, таблица 4.1
TERRAIN = {
    "0": {"z0": 0.003, "zmin": 1.0, "title": "0 море"},
    "I": {"z0": 0.01, "zmin": 1.0, "title": "I равнина"},
    "II": {"z0": 0.05, "zmin": 2.0, "title": "II открит"},
    "III": {"z0": 0.3, "zmin": 5.0, "title": "III предградие"},
    "IV": {"z0": 1.0, "zmin": 10.0, "title": "IV град"},
}

# Опростен cpe на покрива (равномерно смучене). Не е таблица 7.4a по зони F–J.
CPE_ROOF = 0.6
PSI0_SNOW = 0.5   # БДС EN 1990/NA, площадки до 1000 m
PSI0_WIND = 0.6


def parse_axes(text, n_frames):
    out = []
    for part in str(text).replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            n = int(part)
        except ValueError:
            continue
        if 1 <= n < n_frames:
            out.append(n)
    return sorted(set(out))


def mu_snow(slope_deg):
    a = abs(float(slope_deg))
    if a <= 30.0:
        return 0.8
    if a >= 60.0:
        return 0.0
    return 0.8 * (60.0 - a) / 30.0


def suggest_column(span):
    span = float(span)
    if span <= 12:
        return "HEA 140 – HEA 180"
    if span <= 18:
        return "HEA 180 – HEA 240"
    if span <= 24:
        return "HEA 220 – HEA 300"
    return "HEA 260 – HEB 300 или съставено сечение"


def exposure_ce(z, terrain="II"):
    """ce(z) по EN 1991-1-4 (4.4) и (4.8): co = 1, kI = 1, cdir = cseason = 1."""
    law = TERRAIN.get(terrain, TERRAIN["II"])
    z_use = max(float(z), law["zmin"])
    z0 = law["z0"]
    kr = 0.19 * (z0 / 0.05) ** 0.07
    cr = kr * math.log(z_use / z0)
    iv = 1.0 / math.log(z_use / z0)
    ce = (1.0 + 7.0 * iv) * (cr ** 2)
    return ce, z_use


def wall_cpe(height, depth):
    """cpe,10 за зони D и E, таблица 7.1, препоръчаните стойности. Линейна интерполация."""
    ratio = float(height) / float(depth) if depth else 1.0
    if ratio <= 0.25:
        return 0.7, -0.3
    if ratio <= 1.0:
        t = (ratio - 0.25) / 0.75
        return 0.7 + 0.1 * t, -0.3 - 0.2 * t
    if ratio <= 5.0:
        t = (ratio - 1.0) / 4.0
        return 0.8, -0.5 - 0.2 * t
    return 0.8, -0.7


def compute_loads(city, panel, slope_deg, height, span, length, terrain="II"):
    data = CITY_DATA.get(city, {"sk": 1.50, "vb0": 26.0, "qb0": 0.42})
    if terrain not in TERRAIN:
        terrain = "II"
    sk = float(data["sk"])
    qb0 = float(data["qb0"])
    mu = mu_snow(slope_deg)
    snow_plan = mu * sk
    cos_a = math.cos(math.radians(abs(float(slope_deg))))
    ce, z_ref = exposure_ce(height, terrain)
    qp = ce * qb0  # cscd = 1
    g_panel = PANEL_WEIGHT.get(panel, 0.12)
    g_clad = g_panel + FIXINGS
    cpe_dx, cpe_ex = wall_cpe(height, span)
    cpe_dy, cpe_ey = wall_cpe(height, length)
    return {
        "city": city,
        "panel": panel,
        "terrain": terrain,
        "sk": round(sk, 3),
        "mu": round(mu, 3),
        "cos": round(cos_a, 4),
        "snow_plan": round(snow_plan, 3),
        "snow_surface": round(snow_plan * cos_a, 3),
        "vb0": data.get("vb0"),
        "qb0": round(qb0, 3),
        "ce": round(ce, 3),
        "z_ref": round(z_ref, 2),
        "qp": round(qp, 3),
        "cscd": 1.0,
        "g_clad": round(g_clad, 3),
        "cpe_dx": round(cpe_dx, 3),
        "cpe_ex": round(cpe_ex, 3),
        "cpe_dy": round(cpe_dy, 3),
        "cpe_ey": round(cpe_ey, 3),
        "cpe_roof": -CPE_ROOF,
        "wx_windward": round(cpe_dx * qp, 3),
        "wx_leeward": round(abs(cpe_ex) * qp, 3),
        "wy_windward": round(cpe_dy * qp, 3),
        "wy_leeward": round(abs(cpe_ey) * qp, 3),
        "w_roof": round(CPE_ROOF * qp, 3),
        "psi0_snow": PSI0_SNOW,
        "psi0_wind": PSI0_WIND,
    }


def combination_recipe():
    """БДС EN 1990/NA, израз 6.10 и характеристична комбинация 6.14b."""
    psi_s, psi_w = PSI0_SNOW, PSI0_WIND
    f_w = round(1.50 * psi_w, 2)
    f_s = round(1.50 * psi_s, 2)
    out = []
    n = 101

    def add(name, ctype, factors):
        nonlocal n
        out.append({"n": n, "name": name, "type": ctype, "factors": factors})
        n += 1

    add("ULS 1.35G+1.50S", "ULS", [[1, 1.35], [2, 1.50]])
    add("SLS G+S", "SLS", [[1, 1.0], [2, 1.0]])
    for w in (3, 4, 5, 6):
        add("ULS 1.35G+1.50W%d" % w, "ULS", [[1, 1.35], [w, 1.50]])
        add("ULS 1.35G+1.50S+%.2fW%d" % (f_w, w), "ULS", [[1, 1.35], [2, 1.50], [w, f_w]])
        add("ULS 1.35G+1.50W%d+%.2fS" % (w, f_s), "ULS", [[1, 1.35], [w, 1.50], [2, f_s]])
        add("ULS 1.00G+1.50W%d повдигане" % w, "ULS", [[1, 1.00], [w, 1.50]])
        add("SLS G+W%d" % w, "SLS", [[1, 1.0], [w, 1.0]])
        add("SLS G+S+%.1fW%d" % (psi_w, w), "SLS", [[1, 1.0], [2, 1.0], [w, psi_w]])
        add("SLS G+W%d+%.1fS" % (w, psi_s), "SLS", [[1, 1.0], [w, 1.0], [2, psi_s]])
    return out


def _stations(x0, z0, x1, z1, spacing):
    length = math.hypot(x1 - x0, z1 - z0)
    if length < 1e-6:
        return [(x0, z0)], length, spacing
    n = max(1, int(round(length / max(spacing, 0.2))))
    pts = []
    for i in range(n + 1):
        t = i / float(n)
        pts.append((x0 + t * (x1 - x0), z0 + t * (z1 - z0)))
    return pts, length, length / n


def upward_normal(x0, z0, x1, z1):
    """Единична нормала на ската с положителна компонента по Z (навън/нагоре)."""
    dx = x1 - x0
    dz = z1 - z0
    length = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / length, dx / length
    if nz < 0.0:
        nx, nz = -nx, -nz
    return nx, nz


class _ModelBuilder:
    def __init__(self):
        self.nodes = {}
        self.node_list = []
        self.bars = []
        self._nid = 1
        self._bid = 1

    def node(self, x, y, z):
        key = (round(float(x), 4), round(float(y), 4), round(float(z), 4))
        if key not in self.nodes:
            self.nodes[key] = self._nid
            self.node_list.append({"id": self._nid, "x": key[0], "y": key[1], "z": key[2]})
            self._nid += 1
        return self.nodes[key]

    def bar(self, n1, n2, section, role, tag=""):
        if n1 == n2:
            return None
        self.bars.append({
            "id": self._bid, "n1": n1, "n2": n2,
            "section": section, "role": role, "tag": tag,
        })
        self._bid += 1
        return self._bid - 1


def build_model(p):
    """Портална или едноскатна рамка.

    Оси: X = отвор, Y = дължина, Z = нагоре.
    Номерът на X-връзката е номер на рамка (1 = първа). Връзката е в полето след нея.
    """
    n_bays = int(p["n_bays"])
    spacing = float(p["spacing"])
    span = float(p["span"])
    h = float(p["height"])
    slope = float(p["slope"])
    frame = p.get("frame", "portal")
    if frame not in ("portal", "mono"):
        frame = "portal"
    purlin_sp = float(p["purlin_spacing"])
    n_frames = n_bays + 1
    warnings = []

    if min(n_bays, spacing, span, h) <= 0:
        raise ValueError("Отвор, стъпка, брой полета и височина трябва да са положителни.")
    if not 0 <= slope < 60:
        raise ValueError("Наклонът трябва да е между 0 и 60 градуса.")

    m = _ModelBuilder()
    ang = math.radians(slope)
    if frame == "mono":
        slopes = [(0.0, h, span, h + span * math.tan(ang))]
    else:
        ridge_z = h + (span / 2.0) * math.tan(ang)
        slopes = [(0.0, h, span / 2.0, ridge_z), (span, h, span / 2.0, ridge_z)]

    slope_pts = []
    slope_normals = []
    for x0, z0, x1, z1 in slopes:
        pts, length, real_sp = _stations(x0, z0, x1, z1, purlin_sp)
        slope_pts.append(pts)
        slope_normals.append(upward_normal(x0, z0, x1, z1))
        if abs(real_sp - purlin_sp) > 0.05 and length > 1e-6:
            warnings.append(
                "Стъпката на столиците е изравнена на %.3f m (зададени %.3f m), "
                "за да се срещнат стреха и било." % (real_sp, purlin_sp)
            )

    frame_nodes = []
    base_nodes = []
    for i in range(n_frames):
        y = i * spacing
        left = m.node(0.0, y, 0.0)
        right = m.node(span, y, 0.0)
        base_nodes.append((left, right))
        this = []
        for pts in slope_pts:
            this.append([m.node(x, y, z) for x, z in pts])
        frame_nodes.append(this)

    for i in range(n_frames):
        bl, br = base_nodes[i]
        m.bar(bl, frame_nodes[i][0][0], p["col"], "column", "x0")
        if frame == "mono":
            top_r = frame_nodes[i][0][-1]
        else:
            top_r = frame_nodes[i][1][0]
        m.bar(br, top_r, p["col"], "column", "x1")
        for s, ids in enumerate(frame_nodes[i]):
            for a, b in zip(ids, ids[1:]):
                m.bar(a, b, p["rafter"], "rafter", "s%d" % s)

    for i in range(n_bays):
        for s, ids0 in enumerate(frame_nodes[i]):
            ids1 = frame_nodes[i + 1][s]
            m.bar(ids0[0], ids1[0], p["eave"], "eave", "s%d" % s)
            # билото е един прът — общият възел на двата ската се слага само от левия скат
            ridge_once = frame == "portal" and s == 1
            if ids0[-1] != ids0[0] and not ridge_once:
                if frame == "portal":
                    m.bar(ids0[-1], ids1[-1], p["purlin"], "ridge", "s0")
                else:
                    m.bar(ids0[-1], ids1[-1], p["eave"], "eave", "high")
            for k in range(1, len(ids0) - 1):
                m.bar(ids0[k], ids1[k], p["purlin"], "purlin", "s%d" % s)

    v_axes = parse_axes(p.get("v_braces", ""), n_frames)
    h_axes = parse_axes(p.get("h_braces", ""), n_frames)
    if str(p.get("purlin", "")).strip()[:1].upper() == "Z":
        warnings.append(
            "Столицата „%s“ често я няма в EUROPEAN. Ако остане без сечение, копирай точното име от каталога."
            % p["purlin"]
        )
    if not v_axes:
        warnings.append("Няма вертикални X-връзки. При ставна база халето не е устойчиво надлъжно.")
    elif n_bays > 2 and (min(v_axes) > 1 or max(v_axes) < n_bays):
        warnings.append("Вертикалните X не покриват и двете крайни полета. За дълго хале сложи и последното, например 1,%d." % n_bays)
    if not h_axes:
        warnings.append("Няма покривни X-връзки. Покривният диск не е осигурен.")

    for axis in v_axes:
        i = axis - 1
        for side, tag in ((0, "x0"), (1, "x1")):
            b0 = base_nodes[i][side]
            b1 = base_nodes[i + 1][side]
            if frame == "mono":
                top0 = frame_nodes[i][0][0 if side == 0 else -1]
                top1 = frame_nodes[i + 1][0][0 if side == 0 else -1]
            elif side == 0:
                top0 = frame_nodes[i][0][0]
                top1 = frame_nodes[i + 1][0][0]
            else:
                top0 = frame_nodes[i][1][0]
                top1 = frame_nodes[i + 1][1][0]
            m.bar(b0, top1, p["brace"], "brace_v", tag)
            m.bar(top0, b1, p["brace"], "brace_v", tag)

    for axis in h_axes:
        i = axis - 1
        for s in range(len(frame_nodes[i])):
            a0 = frame_nodes[i][s][0]
            a1 = frame_nodes[i + 1][s][0]
            b0 = frame_nodes[i][s][-1]
            b1 = frame_nodes[i + 1][s][-1]
            if a0 == b0:
                continue
            m.bar(a0, b1, p["brace"], "brace_h", "s%d" % s)
            m.bar(b0, a1, p["brace"], "brace_h", "s%d" % s)

    supports = []
    for bl, br in base_nodes:
        supports.extend([bl, br])

    claddings = []
    node_by_id = {n["id"]: n for n in m.node_list}

    def xyz(nid):
        n = node_by_id[nid]
        return [n["x"], n["y"], n["z"]]

    def add_clad(kind, pts, nx=0.0, nz=0.0):
        claddings.append({
            "kind": kind,
            "pts": pts,
            "nx": round(nx, 6),
            "nz": round(nz, 6),
        })

    for i in range(n_bays):
        for s in range(len(frame_nodes[i])):
            a = frame_nodes[i][s]
            b = frame_nodes[i + 1][s]
            nx, nz = slope_normals[s]
            add_clad("roof", [xyz(a[0]), xyz(a[-1]), xyz(b[-1]), xyz(b[0])], nx, nz)
        add_clad("wall_x0", [
            xyz(base_nodes[i][0]), xyz(base_nodes[i + 1][0]),
            xyz(frame_nodes[i + 1][0][0]), xyz(frame_nodes[i][0][0]),
        ])
        if frame == "mono":
            add_clad("wall_x1", [
                xyz(base_nodes[i][1]), xyz(base_nodes[i + 1][1]),
                xyz(frame_nodes[i + 1][0][-1]), xyz(frame_nodes[i][0][-1]),
            ])
        else:
            add_clad("wall_x1", [
                xyz(base_nodes[i][1]), xyz(base_nodes[i + 1][1]),
                xyz(frame_nodes[i + 1][1][0]), xyz(frame_nodes[i][1][0]),
            ])

    for i, kind in ((0, "wall_y0"), (n_bays, "wall_y1")):
        if frame == "mono":
            add_clad(kind, [
                xyz(base_nodes[i][0]), xyz(base_nodes[i][1]),
                xyz(frame_nodes[i][0][-1]), xyz(frame_nodes[i][0][0]),
            ])
        else:
            add_clad(kind, [
                xyz(base_nodes[i][0]), xyz(base_nodes[i][1]),
                xyz(frame_nodes[i][1][0]), xyz(frame_nodes[i][0][-1]),
                xyz(frame_nodes[i][0][0]),
            ])

    # Обшивките и прътите делят номерацията в Robot. Обшивките тръгват след последния прът.
    start = (m.bars[-1]["id"] + 1) if m.bars else 1
    for i, cld in enumerate(claddings):
        cld["id"] = start + i

    ridge = max(n["z"] for n in m.node_list)
    info = {
        "span": span,
        "length": n_bays * spacing,
        "eaves": h,
        "ridge": round(ridge, 4),
        "bays": n_bays,
        "frames": n_frames,
        "spacing": spacing,
        "slope": slope,
        "frame": frame,
        "support": p.get("support", "pinned"),
        "material": p.get("material", "S 235"),
        "v_bays": v_axes,
        "h_bays": h_axes,
        "warnings": warnings,
        "n_nodes": len(m.node_list),
        "n_bars": len(m.bars),
        "n_claddings": len(claddings),
    }
    return {
        "nodes": m.node_list,
        "bars": m.bars,
        "supports": supports,
        "claddings": claddings,
        "info": info,
    }


def validate_model(model):
    ids = {n["id"] for n in model["nodes"]}
    errors = []
    coords = {n["id"]: (n["x"], n["y"], n["z"]) for n in model["nodes"]}
    bar_ids = set()
    for bar in model["bars"]:
        bar_ids.add(bar["id"])
        if bar["n1"] not in ids or bar["n2"] not in ids:
            errors.append("Прът %s сочи липсващ възел" % bar["id"])
        elif coords[bar["n1"]] == coords[bar["n2"]]:
            errors.append("Прът %s е с нулева дължина" % bar["id"])
    for nid in model["supports"]:
        if nid not in ids:
            errors.append("Опора на липсващ възел %s" % nid)
    for cld in model["claddings"]:
        if cld["id"] in bar_ids:
            errors.append("Обшивка %s има номер на прът" % cld["id"])
        if len(cld["pts"]) < 3:
            errors.append("Обшивка %s има малко точки" % cld["id"])
    rafter_ends = set()
    for bar in model["bars"]:
        if bar["role"] == "rafter":
            rafter_ends.add(bar["n1"])
            rafter_ends.add(bar["n2"])
    for bar in model["bars"]:
        if bar["role"] in ("purlin", "ridge", "eave"):
            if bar["n1"] not in rafter_ends or bar["n2"] not in rafter_ends:
                errors.append("Прът %s (%s) не ляга върху ригел" % (bar["id"], bar["role"]))
    return errors


def loads_report(loads, info):
    g = loads["g_clad"]
    lines = [
        "Град: %s" % loads["city"],
        "Сняг: БДС EN 1991-1-3/NA:2011, таблица NA.F.1",
        "Вятър: БДС EN 1991-1-4/NA:2011, таблица NA.G.1 и формули (4.4), (4.8)",
        "Комбинации: БДС EN 1990/NA, израз 6.10",
        "Терен %s, ze = %.2f m (корниз, но не под zmin), cscd = 1.0" % (
            loads["terrain"], loads["z_ref"]),
        "",
        "sk                     = %.2f kN/m²" % loads["sk"],
        "μ (наклон %.1f°)        = %.2f" % (info["slope"], loads["mu"]),
        "сняг върху план μ·sk   = %.3f kN/m²" % loads["snow_plan"],
        "сняг върху обшивката   = %.3f kN/m²  (μ·sk·cos α, глобално −Z)" % loads["snow_surface"],
        "vb,0                   = %.1f m/s" % loads["vb0"],
        "qb,0                   = %.2f kN/m²" % loads["qb0"],
        "ce(ze)                 = %.3f" % loads["ce"],
        "qp = ce·qb,0           = %.3f kN/m²" % loads["qp"],
        "постоянни обшивка      = %.2f kN/m²  (панел + %.2f крепеж, по реалната площ)" % (g, FIXINGS),
        "",
        "Стени, зона D/E от таблица 7.1 (h/d):",
        "  вятър ±X  cpe D = %+.2f, E = %+.2f  →  %.3f / %.3f kN/m²" % (
            loads["cpe_dx"], loads["cpe_ex"], loads["wx_windward"], loads["wx_leeward"]),
        "  вятър ±Y  cpe D = %+.2f, E = %+.2f  →  %.3f / %.3f kN/m²" % (
            loads["cpe_dy"], loads["cpe_ey"], loads["wy_windward"], loads["wy_leeward"]),
        "Покрив, опростено смучене cpe = %.1f по външната нормала → %.3f kN/m²" % (
            loads["cpe_roof"], loads["w_roof"]),
        "",
        "Посока: вятър +X идва откъм X = 0. И двете надлъжни стени се бутат по +X",
        "(натиск откъм наветрената и смучене откъм подветрената).",
        "Собственото тегло на стоманата е отделен запис в случай G и не влиза в обшивката.",
        "",
        "Не е включено:",
        "  • вътрешно налягане cpi (за затворено хале често +0.2 и −0.3)",
        "  • зони A/B/C по стените и F/G/H/I/J по покрива — cpe на покрива е една средна стойност",
        "  • експлоатационен товар категория H по покрива (не се комбинира със сняг)",
        "  • извънредна снежна ситуация (задължителна проверка за Бургас и Шумен)",
        "ψ0 сняг = 0.5 важи до 1000 m. Над 1000 m по NA е 0.7.",
        "",
        "Случаи:",
        "  1  G    постоянни + собствено тегло",
        "  2  S    сняг само по покрива",
        "  3  WX+  вятър по +X",
        "  4  WX−  вятър по −X",
        "  5  WY+  вятър по +Y",
        "  6  WY−  вятър по −Y",
        "",
        "КГС (γG = 1.35, при повдигане 1.00; γQ = 1.50), от номер 101:",
        "  1.35G + 1.50S",
        "  за всеки вятър W, поотделно:",
        "    1.35G + 1.50W",
        "    1.35G + 1.50S + %.2fW" % (1.5 * PSI0_WIND),
        "    1.35G + 1.50W + %.2fS" % (1.5 * PSI0_SNOW),
        "    1.00G + 1.50W",
        "ЕГС характеристични:",
        "  G+S,  G+W,  G+S+%.1fW,  G+W+%.1fS" % (PSI0_WIND, PSI0_SNOW),
    ]
    return "\n".join(lines)


def preview_text(model, loads=None):
    info = model["info"]
    frame = "едноскатна" if info["frame"] == "mono" else "портална двускатна"
    support = "ставна" if info["support"] == "pinned" else "запъната"
    lines = [
        "Рамка: %s, опори: %s, материал: %s" % (frame, support, info["material"]),
        "Отвор %.2f m, дължина %.2f m, %d полета x %.2f m" % (
            info["span"], info["length"], info["bays"], info["spacing"]),
        "Корниз %.2f m, било %.2f m, наклон %.1f°" % (info["eaves"], info["ridge"], info["slope"]),
        "Възли: %d    Пръти: %d    Обшивки: %d" % (info["n_nodes"], info["n_bars"], info["n_claddings"]),
        "Вертикални X в полета след рамки: %s" % (info["v_bays"] or "—"),
        "Покривни X в полета след рамки: %s" % (info["h_bays"] or "—"),
        "",
        "Оси: X = отвор, Y = дължина, Z = нагоре.",
        "Ригелът е нарязан във всеки възел на столица.",
        "Покривната X стига от стреха до било и не се сече със столиците.",
    ]
    if info["warnings"]:
        lines.append("")
        lines.append("Забележки:")
        lines.extend("  • " + w for w in info["warnings"])
    lines.append("")
    lines.append("Пръти по вид:")
    counts = {}
    for bar in model["bars"]:
        counts[bar["role"]] = counts.get(bar["role"], 0) + 1
    names = {
        "column": "колони", "rafter": "ригели", "eave": "стрехи",
        "ridge": "било", "purlin": "столици", "brace_v": "вертикални X",
        "brace_h": "покривни X",
    }
    for role, n in counts.items():
        lines.append("  %-16s %d" % (names.get(role, role), n))
    if loads:
        lines.append("")
        lines.append(loads_report(loads, info))
    else:
        lines.append("")
        lines.append("Този скрипт е само геометрия. Товари и комбинации не се записват.")
    return "\n".join(lines)


def robot_script(model, loads=None):
    payload = {
        "nodes": model["nodes"],
        "bars": model["bars"],
        "supports": model["supports"],
        "claddings": model["claddings"] if loads else [],
        "info": model["info"],
        "loads": loads,
        "with_loads": loads is not None,
        "combinations": combination_recipe() if loads else [],
    }
    # info.warnings не трябват в Robot и съдържат текст. Махаме ги от шума.
    payload["info"] = dict(model["info"])
    payload["info"].pop("warnings", None)
    data = json.dumps(payload, ensure_ascii=False)
    if '"""' in data:
        raise ValueError("Име на сечение съдържа кавички, които чупят скрипта.")
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    title = "геометрия + товари + комбинации" if loads else "само геометрия"
    return (
        _SCRIPT
        .replace("__TITLE__", title)
        .replace("__STAMP__", stamp)
        .replace("__DATA__", data)
    )


_SCRIPT = r'''# -*- coding: utf-8 -*-
"""
Robot скрипт: __TITLE__
Генериран: __STAMP__

Пусни при отворен Autodesk Robot Structural Analysis.
Скриптът създава НОВ 3D рамков проект и изтрива незаписаното.
Товарите са в kN и m (kN/m2). В Robot силата трябва да е kN, дължината m.
"""
import json
import win32com.client
from win32com.client import constants as C

DATA = json.loads(r"""__DATA__""")

DBS = ["EURO", "Euro", "EUROPEAN", "ARCELOR", "DIN", "OST"]
MATERIALS = {
    "S 235": ["S 235", "S235", "STEEL S235", "Steel S235"],
    "S 275": ["S 275", "S275", "STEEL S275", "Steel S275"],
    "S 355": ["S 355", "S355", "STEEL S355", "Steel S355"],
}


def variants(name):
    n = " ".join(str(name).split())
    found = [n, n.replace(" ", "")]
    raw = n.upper().replace(" ", "")
    if raw.startswith("L") and "X" in raw:
        body = raw[1:]
        bits = body.split("X")
        if len(bits) == 2 and bits[0] and bits[1]:
            a, t = bits
            found += ["L%sx%sx%s" % (a, a, t), "L %sx%sx%s" % (a, a, t), "LNP %sx%sx%s" % (a, a, t)]
        if len(bits) == 3:
            found += ["L%sX%sX%s" % tuple(bits), "L %sx%sx%s" % tuple(bits)]
    out = []
    for item in found:
        if item and item not in out:
            out.append(item)
    return out


def pause(msg):
    print(msg)
    try:
        input()
    except Exception:
        pass


def const_of(*names):
    for name in names:
        if hasattr(C, name):
            return getattr(C, name)
    raise AttributeError("липсва константа: %s" % ", ".join(names))


def setv(rec, names, value):
    for name in names:
        if hasattr(C, name):
            rec.SetValue(getattr(C, name), value)
            return True
    return False


def store_label(labels, lab, name):
    try:
        labels.Store(lab)
        return True
    except Exception as exc:
        print("  Store не мина за %s: %s" % (name, exc))
        return False


def set_material(data, grade):
    for mat in MATERIALS.get(grade, [grade]):
        try:
            data.MaterialName = mat
            return mat
        except Exception:
            continue
    return None


def prop_value(data, const_names):
    for cname in const_names:
        if not hasattr(C, cname):
            continue
        try:
            return float(data.GetValue(getattr(C, cname)))
        except Exception:
            continue
    return None


def section_real(data):
    """Празен етикет в Robot е с Iy=1, Iz=1, Ix=1e-5. Истинско HEA/IPE е много по-голямо."""
    iy = prop_value(data, ("I_BSDV_IY",))
    iz = prop_value(data, ("I_BSDV_IZ",))
    ix = prop_value(data, ("I_BSDV_IX",))
    ax = prop_value(data, ("I_BSDV_AX",))
    if iy is None and iz is None and ax is None:
        return None
    if iy is not None and iz is not None and abs(iy - 1.0) < 1e-3 and abs(iz - 1.0) < 1e-3:
        return False
    if ix is not None and 0.0 <= ix <= 1.0e-4 and iy is not None and abs(iy - 1.0) < 1e-3:
        return False
    if ax is not None and ax <= 0.0:
        return False
    if (iy is not None and iy <= 0.0) or (iz is not None and iz <= 0.0):
        return False
    return True


def try_load(data, guess, db):
    errors = []

    def one(caller, title):
        try:
            result = caller()
        except Exception as exc:
            errors.append("%s: %s" % (title, exc))
            return False
        if result is False or result == 0:
            errors.append("%s отказа" % title)
            return False
        if section_real(data) is False:
            errors.append("%s върна празна геометрия (Iy=1, Iz=1)" % title)
            return False
        return True

    if one(lambda: data.LoadFromDBase2(guess, db), "LoadFromDBase2"):
        return True, ""
    if one(lambda: data.LoadFromDBase(guess), "LoadFromDBase"):
        return True, ""
    return False, "; ".join(errors) or "няма данни"


def label_name_for(guess):
    # Името на етикета НЕ бива да съвпада с името в каталога.
    # Иначе LoadFromDBase зарежда току-що създадения празен етикет вместо HEA/IPE.
    cleaned = "".join(ch if ch.isalnum() else "_" for ch in str(guess))
    return "HALL_" + cleaned


def drop_section(labels, name):
    try:
        labels.Delete(C.I_LT_BAR_SECTION, name)
    except Exception:
        pass


def ensure_section(project, structure, name, material):
    labels = structure.Labels
    last_error = "няма опит"
    for guess in variants(name):
        drop_section(labels, guess)
        for db in DBS:
            try:
                project.Preferences.SetCurrentDatabase(C.I_DT_SECTIONS, db)
            except Exception:
                pass
            label_name = label_name_for(guess)
            drop_section(labels, label_name)
            try:
                lab = labels.Create(C.I_LT_BAR_SECTION, label_name)
            except Exception as exc:
                last_error = str(exc)
                continue
            ok, err = try_load(lab.Data, guess, db)
            if not ok:
                last_error = err
                drop_section(labels, label_name)
                continue
            set_material(lab.Data, material)
            if section_real(lab.Data) is False:
                ok, err = try_load(lab.Data, guess, db)
                if not ok:
                    last_error = err or "задаването на материал занули сечението"
                    drop_section(labels, label_name)
                    continue
            if not store_label(labels, lab, label_name):
                drop_section(labels, label_name)
                continue
            if section_real(lab.Data) is False:
                last_error = "след запис геометрията е празна"
                drop_section(labels, label_name)
                continue
            iy = prop_value(lab.Data, ("I_BSDV_IY",))
            ax = prop_value(lab.Data, ("I_BSDV_AX",))
            print("  сечение %s <- %s / %s   A=%s  Iy=%s" % (name, guess, db, ax, iy))
            return label_name
    print("  НЕ Е НАМЕРЕНО сечение '%s' (%s)" % (name, last_error))
    print("  Прътът остава без сечение. Празен етикет не се записва.")
    return None


def make_support(labels, kind):
    name = "HALL_" + kind.upper()
    lab = labels.Create(C.I_LT_SUPPORT, name)
    data = lab.Data
    data.UX = 1
    data.UY = 1
    data.UZ = 1
    fixed = 1 if kind == "fixed" else 0
    data.RX = fixed
    data.RY = fixed
    data.RZ = fixed
    labels.Store(lab)
    return name


def make_truss_release(labels):
    lab = labels.Create(C.I_LT_BAR_RELEASE, "HALL_TRUSS")
    data = lab.Data
    none_v = const_of("I_BERV_NONE")
    std_v = const_of("I_BERV_STD")
    for end in (data.StartNode, data.EndNode):
        end.UX = none_v
        end.UY = none_v
        end.UZ = none_v
        end.RX = none_v
        end.RY = std_v
        end.RZ = std_v
    labels.Store(lab)
    return "HALL_TRUSS"


def points_of(robot, pts):
    factory = getattr(robot, "CmpntFactory", None)
    if factory is None:
        factory = robot.Kernel.CmpntFactory
    arr = factory.Create(C.I_CT_POINTS_ARRAY)
    arr.SetSize(len(pts))
    for i, (x, y, z) in enumerate(pts, start=1):
        arr.Set(i, float(x), float(y), float(z))
    return arr


def clear_records(case):
    recs = case.Records
    try:
        recs.DeleteAll()
        return
    except Exception:
        pass
    try:
        n = int(recs.Count)
    except Exception:
        return
    for i in range(n, 0, -1):
        try:
            recs.Delete(i)
        except Exception:
            try:
                recs.Delete(1)
            except Exception:
                break


def case_get_or_create(cases, number, name, nature):
    if cases.Exist(number):
        case = cases.Get(number)
    else:
        case = cases.CreateSimple(number, name, nature, C.I_CAT_STATIC_LINEAR)
    try:
        case.Name = name
    except Exception:
        pass
    try:
        case.Nature = nature
    except Exception:
        pass
    clear_records(case)
    return case


def new_record(case, rtype):
    """Records.New връща номер. Стойността остава само ако се вземе Records.Get(номер)."""
    recs = case.Records
    before = 0
    try:
        before = int(recs.Count)
    except Exception:
        before = 0
    try:
        token = recs.New(rtype)
    except Exception:
        token = recs.Create(rtype)
    if isinstance(token, int):
        return recs.Get(token)
    try:
        after = int(recs.Count)
    except Exception:
        after = before
    if after > before:
        return recs.Get(after)
    if hasattr(token, "SetValue"):
        return token
    return recs.Get(int(token))


def set_uniform_values(rec, px, py, pz):
    # API на Robot е в N и m, независимо от показаните kN.
    sx, sy, sz = float(px) * 1000.0, float(py) * 1000.0, float(pz) * 1000.0
    setv(rec, ("I_URV_PX",), sx)
    setv(rec, ("I_URV_PY",), sy)
    setv(rec, ("I_URV_PZ",), sz)
    for idx, val in ((0, sx), (1, sy), (2, sz)):
        try:
            rec.SetValue(idx, val)
        except Exception:
            pass
    return sx, sy, sz


def add_uniform(case, obj_ids, px=0.0, py=0.0, pz=0.0):
    if not obj_ids:
        print("    няма обекти за този запис")
        return
    rec = new_record(case, C.I_LRT_UNIFORM)
    sx, sy, sz = set_uniform_values(rec, px, py, pz)
    rec.Objects.FromText(" ".join(str(int(i)) for i in obj_ids))
    set_uniform_values(rec, px, py, pz)
    print("    %d обекта   PX %+.3f  PY %+.3f  PZ %+.3f kN/m2" % (len(obj_ids), px, py, pz))


def add_self_weight(case):
    rec = new_record(case, C.I_LRT_DEAD)
    if not setv(rec, ("I_DRV_ENTIRE_STRUCTURE",), 1):
        print("  нямам константа за собствено тегло върху цялата конструкция")
    setv(rec, ("I_DRV_X", "I_DRV_ZX"), 0.0)
    setv(rec, ("I_DRV_Y", "I_DRV_ZY"), 0.0)
    if not setv(rec, ("I_DRV_Z", "I_DRV_ZZ"), -1.0):
        try:
            rec.SetValue(2, -1.0)
        except Exception:
            print("  не успях да задам посока −Z на собственото тегло")
            return
    print("    собствено тегло, коефициент Z = -1")


def add_combination(cases, item):
    ctype = C.I_CBT_ULS if item["type"] == "ULS" else C.I_CBT_SLS
    comb = cases.CreateCombination(int(item["n"]), item["name"], ctype, C.I_CN_PERMANENT, C.I_CAT_COMB)
    mgr = comb.CaseFactors
    for cid, factor in item["factors"]:
        mgr.New(int(cid), float(factor))


def roof_groups(clads, mode, loads):
    """mode: 'snow' | 'dead' | 'wind'."""
    groups = {}
    for c in clads:
        if c["kind"] != "roof":
            continue
        nz = float(c.get("nz") or 1.0)
        nx = float(c.get("nx") or 0.0)
        if mode == "snow":
            px, py, pz = 0.0, 0.0, -float(loads["snow_plan"]) * nz
        elif mode == "dead":
            px, py, pz = 0.0, 0.0, -float(loads["g_clad"])
        else:
            p = float(loads["w_roof"])
            px, py, pz = p * nx, 0.0, p * nz
        key = (round(px, 4), round(py, 4), round(pz, 4))
        groups.setdefault(key, []).append(c["id"])
    return groups


def apply_groups(case, groups):
    for (px, py, pz), ids in groups.items():
        add_uniform(case, ids, px, py, pz)


def pick_cladding_label(structure):
    labels = structure.Labels
    found = []
    try:
        raw = labels.GetAvailableNames(C.I_LT_CLADDING)
        count = int(raw.Count)
        for i in range(1, count + 1):
            try:
                found.append(str(raw.Get(i)))
            except Exception:
                found.append(str(raw.Item(i)))
    except Exception as exc:
        print("  списъкът с cladding етикети не се чете: %s" % exc)
    if found:
        print("  cladding етикети: %s" % ", ".join(found))
    preferred = ("two-way", "двупосочно", "both directions", "deux directions", "2-way")
    low = [(c, c.lower()) for c in found]
    for want in preferred:
        for original, folded in low:
            if folded == want:
                return original
    for original, folded in low:
        if "two" in folded or "дву" in folded or "both" in folded or "deux" in folded:
            return original
    if found:
        return found[0]
    return "Two-way"


def try_units(robot):
    try:
        units = robot.Project.Preferences.Units
        units.Set(C.I_UT_FORCE, "kN")
        units.Set(C.I_UT_LENGTH, "m")
        print("Единици: kN, m")
    except Exception as exc:
        print("Единиците не са сменени автоматично (%s)." % exc)
        print("Провери в Robot: сила = kN, дължина = m. Иначе товарите ще са грешни.")


def define_loads(structure, data):
    loads = data["loads"]
    clads = data["claddings"]
    by = {}
    for c in clads:
        by.setdefault(c["kind"], []).append(c["id"])
    cases = structure.Cases
    g = case_get_or_create(cases, 1, "G постоянни", C.I_CN_PERMANENT)
    s = case_get_or_create(cases, 2, "S сняг", C.I_CN_SNOW)
    wxp = case_get_or_create(cases, 3, "WX+ вятър +X", C.I_CN_WIND)
    wxm = case_get_or_create(cases, 4, "WX- вятър -X", C.I_CN_WIND)
    wyp = case_get_or_create(cases, 5, "WY+ вятър +Y", C.I_CN_WIND)
    wym = case_get_or_create(cases, 6, "WY- вятър -Y", C.I_CN_WIND)

    walls = by.get("wall_x0", []) + by.get("wall_x1", []) + by.get("wall_y0", []) + by.get("wall_y1", [])
    print("Случай 1 G")
    add_self_weight(g)
    apply_groups(g, roof_groups(clads, "dead", loads))
    add_uniform(g, walls, pz=-float(loads["g_clad"]))

    print("Случай 2 S")
    apply_groups(s, roof_groups(clads, "snow", loads))

    pw, pl = float(loads["wx_windward"]), float(loads["wx_leeward"])
    print("Случай 3 WX+")
    add_uniform(wxp, by.get("wall_x0", []), px=pw)
    add_uniform(wxp, by.get("wall_x1", []), px=pl)
    apply_groups(wxp, roof_groups(clads, "wind", loads))

    print("Случай 4 WX-")
    add_uniform(wxm, by.get("wall_x1", []), px=-pw)
    add_uniform(wxm, by.get("wall_x0", []), px=-pl)
    apply_groups(wxm, roof_groups(clads, "wind", loads))

    pw, pl = float(loads["wy_windward"]), float(loads["wy_leeward"])
    print("Случай 5 WY+")
    add_uniform(wyp, by.get("wall_y0", []), py=pw)
    add_uniform(wyp, by.get("wall_y1", []), py=pl)
    apply_groups(wyp, roof_groups(clads, "wind", loads))

    print("Случай 6 WY-")
    add_uniform(wym, by.get("wall_y1", []), py=-pw)
    add_uniform(wym, by.get("wall_y0", []), py=-pl)
    apply_groups(wym, roof_groups(clads, "wind", loads))

    n_ok = 0
    for item in data.get("combinations") or []:
        try:
            add_combination(cases, item)
            n_ok += 1
        except Exception as exc:
            print("  комбинация %s не стана: %s" % (item.get("n"), exc))
    print("Комбинации: %d (от номер 101)." % n_ok)
    for number in (1, 2, 3, 4, 5, 6):
        try:
            count = int(cases.Get(number).Records.Count)
        except Exception as exc:
            print("  случай %d: не се чете (%s)" % (number, exc))
            continue
        print("  случай %d: %d записа със стойност" % (number, count))
        if count < 1:
            print("  ВНИМАНИЕ: случай %d е празен." % number)
    print("Стойностите в API са в N/m2. В таблицата на Robot, при единици kN, снегот трябва да се вижда около 1 kN/m2, не 0 и не 1000.")
    print("cpi не е включено. Покривният cpe е една средна стойност, не зони F-J.")


def main():
    robot = None
    try:
        print("Свързване с Robot...")
        robot = win32com.client.gencache.EnsureDispatch("Robot.Application")
        robot.Visible = True
        robot.Interactive = False
        project = robot.Project
        print("Нов 3D рамков проект (незаписаното в текущия ще се загуби)...")
        project.New(C.I_PT_FRAME_3D)
        try_units(robot)
        structure = project.Structure
        nodes = structure.Nodes
        bars = structure.Bars
        labels = structure.Labels

        print("Възли: %d" % len(DATA["nodes"]))
        for n in DATA["nodes"]:
            nodes.Create(int(n["id"]), float(n["x"]), float(n["y"]), float(n["z"]))

        print("Пръти: %d" % len(DATA["bars"]))
        for b in DATA["bars"]:
            bars.Create(int(b["id"]), int(b["n1"]), int(b["n2"]))

        material = DATA["info"].get("material") or "S 235"
        print("Сечения от каталог, материал %s" % material)
        resolved = {}
        failed = []
        for b in DATA["bars"]:
            sec = b["section"]
            if sec not in resolved:
                resolved[sec] = ensure_section(project, structure, sec, material)
            real = resolved[sec]
            if not real:
                failed.append(b["id"])
                continue
            bar = bars.Get(int(b["id"]))
            bar.SetLabel(C.I_LT_BAR_SECTION, real)
            try:
                bar.Gamma = 0.0
            except Exception:
                pass

        print("Опори...")
        support_name = make_support(labels, DATA["info"].get("support") or "pinned")
        for nid in DATA["supports"]:
            nodes.Get(int(nid)).SetLabel(C.I_LT_SUPPORT, support_name)

        try:
            rel_name = make_truss_release(labels)
            nrel = 0
            for b in DATA["bars"]:
                if b["role"] in ("brace_v", "brace_h"):
                    bar = bars.Get(int(b["id"]))
                    try:
                        bar.TrussBar = True
                    except Exception:
                        pass
                    bar.SetLabel(C.I_LT_BAR_RELEASE, rel_name)
                    nrel += 1
            print("X-връзки със ставни краища: %d" % nrel)
        except Exception as exc:
            print("Ставите на връзките не са зададени: %s" % exc)

        if DATA.get("with_loads"):
            print("Обшивки...")
            objects = structure.Objects
            cname = pick_cladding_label(structure)
            print("  ползвам етикет: %s" % cname)
            made = []
            try:
                objects.BeginMultiOperation()
            except Exception:
                pass
            for cld in DATA["claddings"]:
                try:
                    arr = points_of(robot, cld["pts"])
                    oid = int(cld["id"])
                    objects.CreateContour(oid, arr)
                    obj = objects.Get(oid)
                    obj.SetLabel(C.I_LT_CLADDING, cname)
                    try:
                        obj.Initialize()
                    except Exception:
                        pass
                    try:
                        obj.Update()
                    except Exception:
                        pass
                    made.append(oid)
                except Exception as exc:
                    print("  обшивка %s не стана: %s" % (cld["id"], exc))
            try:
                objects.EndMultiOperation()
            except Exception:
                pass
            print("Обшивки: %d / %d" % (len(made), len(DATA["claddings"])))
            if not made:
                print("Няма обшивка. Повърхностният товар няма върху какво да стъпи.")
            try:
                robot.Project.ViewMngr.Refresh()
            except Exception:
                pass
            define_loads(structure, DATA)

        try:
            robot.Project.ViewMngr.Refresh()
        except Exception:
            pass
        robot.Interactive = True
        print("")
        print("Готово.")
        print("Възли %d, пръти %d" % (len(DATA["nodes"]), len(DATA["bars"])))
        if failed:
            print("Без сечение останаха пръти: %s" % failed)
            print("Празен етикет не е записан. Ако името го няма в EURO, вземи го от Section Database.")
            print("Z профил често го няма там. Докато го няма, тези пръти нямат Iy и не се проверяват.")
        else:
            print("Всички сечения са заредени от каталога (не празен етикет с Iy=1).")
        if not DATA.get("with_loads"):
            print("Товари няма — това е скриптът само за геометрия.")
        pause("Enter за край...")
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print("Грешка: %s" % exc)
        pause("Enter за край...")
    finally:
        try:
            if robot is not None:
                robot.Interactive = True
        except Exception:
            pass


if __name__ == "__main__":
    main()
'''
