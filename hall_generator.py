# -*- coding: utf-8 -*-
"""Старт. Двете части са отделни програми."""

import os
import sys
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hall_full
import hall_geometry


def main():
    root = tk.Tk()
    root.title("Генератор на метално хале")
    root.geometry("520x280")
    frm = ttk.Frame(root, padding=16)
    frm.pack(fill="both", expand=True)
    ttk.Label(frm, text="Избери какво да генерира скриптът за Robot.", wraplength=460).pack(anchor="w", pady=(0, 12))

    def open_part(fn):
        root.destroy()
        fn()

    ttk.Button(
        frm, text="Част 1 — само модел",
        command=lambda: open_part(hall_geometry.main),
    ).pack(fill="x", pady=4)
    ttk.Label(
        frm,
        text="Рамки, столици, стрехи, X-връзки, сечения, ставни опори.",
        wraplength=460,
    ).pack(anchor="w", pady=(0, 10))
    ttk.Button(
        frm, text="Част 2 — модел + товари + комбинации",
        command=lambda: open_part(hall_full.main),
    ).pack(fill="x", pady=4)
    ttk.Label(
        frm,
        text="Същата геометрия, плюс обшивки, сняг, вятър и комбинации по БДС EN 1990/NA.",
        wraplength=460,
    ).pack(anchor="w")
    root.mainloop()


if __name__ == "__main__":
    main()
