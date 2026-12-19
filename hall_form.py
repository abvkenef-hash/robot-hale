# -*- coding: utf-8 -*-
"""Общ прозорец. full=False е само геометрия, full=True добавя товари."""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hall_engine as eng


def _row(parent, r, label, widget):
    ttk.Label(parent, text=label).grid(row=r, column=0, sticky="w", pady=3, padx=4)
    widget.grid(row=r, column=1, sticky="w", pady=3)


def run_app(full):
    root = tk.Tk()
    title = "Хале — пълен модел" if full else "Хале — само геометрия"
    root.title(title + " → Robot")
    root.geometry("980x820")

    n_bays = tk.IntVar(value=5)
    spacing = tk.DoubleVar(value=6.0)
    span = tk.DoubleVar(value=18.0)
    height = tk.DoubleVar(value=6.0)
    slope = tk.DoubleVar(value=10.0)
    frame = tk.StringVar(value="портална двускатна")
    support = tk.StringVar(value="ставна")
    col = tk.StringVar(value="HEA 200")
    rafter = tk.StringVar(value="IPE 300")
    eave = tk.StringVar(value="IPE 200")
    purlin = tk.StringVar(value="Z 200x2.0")
    brace = tk.StringVar(value="L 80x8")
    purlin_sp = tk.DoubleVar(value=1.50)
    v_braces = tk.StringVar(value="1")
    h_braces = tk.StringVar(value="1")
    material = tk.StringVar(value="S 235")
    city = tk.StringVar(value="София")
    panel = tk.StringVar(value="60 мм PUR")
    terrain = tk.StringVar(value="II")

    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=8, pady=8)

    tab_g = ttk.Frame(nb)
    tab_p = ttk.Frame(nb)
    tab_x = ttk.Frame(nb)
    nb.add(tab_g, text="Геометрия")
    nb.add(tab_p, text="Профили")
    nb.add(tab_x, text="X-връзки")

    box = ttk.LabelFrame(tab_g, text="Размери", padding=8)
    box.pack(fill="x", padx=8, pady=8)
    _row(box, 0, "Брой полета по дължина", ttk.Spinbox(box, from_=1, to=40, textvariable=n_bays, width=10))
    _row(box, 1, "Стъпка между рамките (m)", ttk.Entry(box, textvariable=spacing, width=12))
    _row(box, 2, "Отвор (m)", ttk.Entry(box, textvariable=span, width=12))
    _row(box, 3, "Височина до корниз (m)", ttk.Entry(box, textvariable=height, width=12))
    _row(box, 4, "Наклон (°)", ttk.Entry(box, textvariable=slope, width=12))
    _row(box, 5, "Рамка", ttk.Combobox(
        box, textvariable=frame, state="readonly", width=24,
        values=["портална двускатна", "едноскатна"]))
    _row(box, 6, "Опора в основата", ttk.Combobox(
        box, textvariable=support, state="readonly", width=24,
        values=["ставна", "запъната"]))
    ttk.Label(
        tab_g,
        text="X = отвор, Y = дължина, Z = нагоре. Ригелът се дели във всеки възел на столица.",
    ).pack(anchor="w", padx=12)

    boxp = ttk.LabelFrame(tab_p, text="Имена както са в каталога на Robot", padding=8)
    boxp.pack(fill="x", padx=8, pady=8)
    _row(boxp, 0, "Колони", ttk.Entry(boxp, textvariable=col, width=24))
    _row(boxp, 1, "Ригели", ttk.Entry(boxp, textvariable=rafter, width=24))
    _row(boxp, 2, "Надлъжна греда на стрехата", ttk.Entry(boxp, textvariable=eave, width=24))
    _row(boxp, 3, "Столици и било", ttk.Entry(boxp, textvariable=purlin, width=24))
    _row(boxp, 4, "Стъпка на столиците (m)", ttk.Entry(boxp, textvariable=purlin_sp, width=12))
    _row(boxp, 5, "X-връзки", ttk.Entry(boxp, textvariable=brace, width=24))
    _row(boxp, 6, "Материал", ttk.Combobox(
        boxp, textvariable=material, state="readonly", width=16, values=["S 235", "S 275", "S 355"]))
    check = scrolledtext.ScrolledText(tab_p, height=6, font=("Consolas", 10))
    check.pack(fill="x", padx=8, pady=6)

    def on_check():
        try:
            sp = float(span.get())
        except Exception:
            sp = 0
        check.delete("1.0", tk.END)
        check.insert(tk.END, "Ориентир за колона при отвор %.1f m: %s\n" % (sp, eng.suggest_column(sp)))
        check.insert(tk.END, "Името трябва да съвпада с каталога EUROPEAN.\n")
        check.insert(tk.END, "Ъгъл: L 80x8 се търси и като L 80x80x8.\n")
        check.insert(tk.END, "Z профил често не е в EUROPEAN. Ако липсва, смени името от базата.\n")

    ttk.Button(tab_p, text="Проверка на профила", command=on_check).pack(anchor="w", padx=8)
    on_check()

    boxx = ttk.LabelFrame(tab_x, text="Номер на рамката, след която е полето с X", padding=8)
    boxx.pack(fill="x", padx=8, pady=8)
    _row(boxx, 0, "Вертикални X (стени)", ttk.Entry(boxx, textvariable=v_braces, width=28))
    _row(boxx, 1, "Покривни X", ttk.Entry(boxx, textvariable=h_braces, width=28))
    ttk.Label(
        boxx,
        text="Пример: 1,5  при 5 полета слага X в първо и пето поле.\n"
             "И двете стени и двата ската. Връзките са ставни в краищата.",
        justify="left",
    ).grid(row=2, column=0, columnspan=2, sticky="w", pady=8)

    if full:
        tab_l = ttk.Frame(nb)
        nb.add(tab_l, text="Натоварвания")
        boxl = ttk.LabelFrame(tab_l, text="БДС EN 1991 / NA", padding=8)
        boxl.pack(fill="x", padx=8, pady=8)
        _row(boxl, 0, "Град", ttk.Combobox(
            boxl, textvariable=city, state="readonly", width=24, values=sorted(eng.CITY_DATA)))
        _row(boxl, 1, "Термопанел", ttk.Combobox(
            boxl, textvariable=panel, state="readonly", width=24, values=list(eng.PANEL_WEIGHT)))
        _row(boxl, 2, "Категория терен", ttk.Combobox(
            boxl, textvariable=terrain, state="readonly", width=24, values=["0", "I", "II", "III", "IV"]))
        ttk.Label(
            tab_l,
            text="II е открит терен и е обичайният за хале. qp = ce(ze)·qb,0, ze = корниз.\n"
                 "Покривният cpe е една средна стойност (−0.6), не зоните F–J. cpi не се слага.",
            justify="left",
        ).pack(anchor="w", padx=12)

    out = scrolledtext.ScrolledText(root, height=16, font=("Consolas", 10))
    out.pack(fill="both", expand=True, padx=8, pady=4)
    status = tk.StringVar(value="Готов")
    ttk.Label(root, textvariable=status, relief=tk.SUNKEN).pack(fill="x", side=tk.BOTTOM)

    def params():
        kind = "mono" if "едно" in frame.get() else "portal"
        return {
            "n_bays": int(n_bays.get()),
            "spacing": float(spacing.get()),
            "span": float(span.get()),
            "height": float(height.get()),
            "slope": float(slope.get()),
            "frame": kind,
            "support": "fixed" if support.get().startswith("зап") else "pinned",
            "col": col.get().strip(),
            "rafter": rafter.get().strip(),
            "eave": eave.get().strip(),
            "purlin": purlin.get().strip(),
            "brace": brace.get().strip(),
            "purlin_spacing": float(purlin_sp.get()),
            "v_braces": v_braces.get(),
            "h_braces": h_braces.get(),
            "material": material.get(),
        }

    def current():
        p = params()
        model = eng.build_model(p)
        problems = eng.validate_model(model)
        loads = None
        if full:
            loads = eng.compute_loads(
                city.get(), panel.get(), p["slope"], p["height"], p["span"],
                p["n_bays"] * p["spacing"], terrain.get(),
            )
        return model, loads, problems

    def show():
        try:
            model, loads, problems = current()
        except Exception as exc:
            messagebox.showerror("Вход", str(exc))
            return
        text = eng.preview_text(model, loads)
        if problems:
            text += "\n\nГРЕШКИ:\n" + "\n".join(problems)
        out.delete("1.0", tk.END)
        out.insert(tk.END, text)
        status.set("%d възела, %d пръта" % (model["info"]["n_nodes"], model["info"]["n_bars"]))

    def export():
        try:
            model, loads, problems = current()
        except Exception as exc:
            messagebox.showerror("Вход", str(exc))
            return
        if problems:
            messagebox.showerror("Геометрия", "\n".join(problems))
            return
        script = eng.robot_script(model, loads if full else None)
        initial = "hall_full.py" if full else "hall_geometry_robot.py"
        path = filedialog.asksaveasfilename(
            defaultextension=".py",
            filetypes=[("Python", "*.py")],
            initialfile=initial,
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(script)
        status.set("Записан " + os.path.basename(path))
        messagebox.showinfo(
            "Готово",
            "Скриптът е записан.\n\n"
            "1. Отвори Robot.\n"
            "2. Пусни файла с Python.\n"
            "3. Той прави НОВ проект.\n"
            "4. Силата трябва да е в kN, дължината в m.\n"
            "5. Накрая натисни Enter в черния прозорец.",
        )

    bar = ttk.Frame(root)
    bar.pack(fill="x", padx=8, pady=4)
    ttk.Button(bar, text="Преглед", command=show).pack(side=tk.LEFT, padx=4)
    label = "Запиши скрипт за Robot (модел + товари)" if full else "Запиши скрипт за Robot (само модел)"
    ttk.Button(bar, text=label, command=export).pack(side=tk.LEFT, padx=4)
    show()
    root.mainloop()
