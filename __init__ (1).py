"""Vue Gestion du stock : CRUD matériel + décrément/alerte stock bas."""

from __future__ import annotations

import tkinter.messagebox as messagebox

import customtkinter as ctk

from app import models

ACCENT = "#8B1E1E"


class StockView(ctk.CTkFrame):
    def __init__(self, parent, app) -> None:
        super().__init__(parent, fg_color="white")
        self.app = app
        self.editing_id: int | None = None

        container = ctk.CTkFrame(self, fg_color="white")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            container, text="Gestion du stock", font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=(0, 15))

        form = ctk.CTkFrame(container, fg_color="#FAFAFA", corner_radius=8)
        form.pack(fill="x", pady=(0, 15))

        self.category = self._combo(form, "Categorie", models.CATEGORIES, 0, 0)
        self.name = self._entry(form, "Nom", 0, 1)
        self.reference = self._entry(form, "Reference", 0, 2)
        self.size = self._entry(form, "Taille", 0, 3)
        self.manufacturer = self._entry(form, "Fabricant", 1, 0)
        self.quantity = self._entry(form, "Quantite", 1, 1)
        self.alert_threshold = self._entry(form, "Seuil d'alerte", 1, 2, default="5")

        btns = ctk.CTkFrame(form, fg_color="transparent")
        btns.grid(row=1, column=3, padx=10, pady=8, sticky="s")
        ctk.CTkButton(
            btns, text="Enregistrer", fg_color=ACCENT, hover_color="#6E1717",
            command=self._save,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            btns, text="Nouveau", fg_color="#999", hover_color="#666",
            command=self._reset_form,
        ).pack(side="left", padx=4)

        bar = ctk.CTkFrame(container, fg_color="white")
        bar.pack(fill="x", pady=(0, 8))
        self.search_var = ctk.StringVar()
        entry = ctk.CTkEntry(bar, placeholder_text="Rechercher...", textvariable=self.search_var, width=300)
        entry.pack(side="left", padx=(0, 8))
        entry.bind("<KeyRelease>", lambda e: self._refresh())
        self.category_filter = ctk.CTkComboBox(
            bar, values=["Toutes categories"] + models.CATEGORIES, width=220,
            command=lambda _: self._refresh(),
        )
        self.category_filter.set("Toutes categories")
        self.category_filter.pack(side="left")

        self.table_frame = ctk.CTkScrollableFrame(container, fg_color="#FAFAFA")
        self.table_frame.pack(fill="both", expand=True)
        self._refresh()

    def _entry(self, parent, label, row, col, default=""):
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=row, column=col, padx=10, pady=8, sticky="nsew")
        parent.grid_columnconfigure(col, weight=1)
        ctk.CTkLabel(cell, text=label, font=ctk.CTkFont(size=11), text_color="#666").pack(anchor="w")
        e = ctk.CTkEntry(cell, width=180)
        e.pack(fill="x")
        if default:
            e.insert(0, default)
        return e

    def _combo(self, parent, label, values, row, col):
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=row, column=col, padx=10, pady=8, sticky="nsew")
        parent.grid_columnconfigure(col, weight=1)
        ctk.CTkLabel(cell, text=label, font=ctk.CTkFont(size=11), text_color="#666").pack(anchor="w")
        combo = ctk.CTkComboBox(cell, values=values, width=180)
        combo.set(values[0])
        combo.pack(fill="x")
        return combo

    def _reset_form(self) -> None:
        self.editing_id = None
        self.category.set(models.CATEGORIES[0])
        for e in (self.name, self.reference, self.size, self.manufacturer):
            e.delete(0, "end")
        self.quantity.delete(0, "end")
        self.alert_threshold.delete(0, "end")
        self.alert_threshold.insert(0, "5")

    def _save(self) -> None:
        try:
            quantity = int(self.quantity.get() or 0)
            threshold = int(self.alert_threshold.get() or 5)
        except ValueError:
            messagebox.showerror("Erreur", "Quantite et seuil doivent etre des nombres entiers.")
            return
        if not self.name.get().strip():
            messagebox.showerror("Erreur", "Le nom de l'article est obligatoire.")
            return

        m = models.Material(
            id=self.editing_id, category=self.category.get(), name=self.name.get().strip(),
            reference=self.reference.get().strip(), size=self.size.get().strip(),
            manufacturer=self.manufacturer.get().strip(), quantity=quantity,
            alert_threshold=threshold,
        )
        if self.editing_id:
            models.update_material(m)
        else:
            models.create_material(m)
        self._reset_form()
        self._refresh()

    def _refresh(self) -> None:
        for w in self.table_frame.winfo_children():
            w.destroy()

        category = self.category_filter.get()
        category = None if category == "Toutes categories" else category
        items = models.list_materials(category=category, search=self.search_var.get())

        header = ctk.CTkFrame(self.table_frame, fg_color="#EDEDED")
        header.pack(fill="x")
        for text, w in [("Categorie", 160), ("Nom", 200), ("Ref.", 130), ("Taille", 100),
                         ("Fabricant", 130), ("Stock", 70), ("Seuil", 60), ("", 140)]:
            ctk.CTkLabel(header, text=text, width=w, font=ctk.CTkFont(weight="bold")).pack(side="left")

        for m in items:
            low = m["quantity"] < m["alert_threshold"]
            row = ctk.CTkFrame(self.table_frame, fg_color="#FFF4F4" if low else "white")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=m["category"], width=160).pack(side="left")
            ctk.CTkLabel(row, text=m["name"], width=200).pack(side="left")
            ctk.CTkLabel(row, text=m["reference"] or "-", width=130).pack(side="left")
            ctk.CTkLabel(row, text=m["size"] or "-", width=100).pack(side="left")
            ctk.CTkLabel(row, text=m["manufacturer"] or "-", width=130).pack(side="left")
            ctk.CTkLabel(
                row, text=str(m["quantity"]), width=70,
                text_color=ACCENT if low else "black", font=ctk.CTkFont(weight="bold" if low else "normal"),
            ).pack(side="left")
            ctk.CTkLabel(row, text=str(m["alert_threshold"]), width=60).pack(side="left")

            actions = ctk.CTkFrame(row, fg_color="transparent", width=140)
            actions.pack(side="left")
            ctk.CTkButton(
                actions, text="Modifier", width=65, fg_color="#555", hover_color="#333",
                command=lambda mm=m: self._edit(mm),
            ).pack(side="left", padx=2)
            ctk.CTkButton(
                actions, text="Suppr.", width=65, fg_color=ACCENT, hover_color="#6E1717",
                command=lambda mid=m["id"]: self._delete(mid),
            ).pack(side="left", padx=2)

    def _edit(self, m) -> None:
        self.editing_id = m["id"]
        self.category.set(m["category"])
        for entry, value in [
            (self.name, m["name"]), (self.reference, m["reference"]),
            (self.size, m["size"]), (self.manufacturer, m["manufacturer"]),
        ]:
            entry.delete(0, "end")
            entry.insert(0, value or "")
        self.quantity.delete(0, "end")
        self.quantity.insert(0, str(m["quantity"]))
        self.alert_threshold.delete(0, "end")
        self.alert_threshold.insert(0, str(m["alert_threshold"]))

    def _delete(self, material_id: int) -> None:
        if messagebox.askyesno("Confirmation", "Supprimer cet article du stock ?"):
            models.delete_material(material_id)
            self._refresh()
