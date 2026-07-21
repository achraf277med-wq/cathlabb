"""Vue Patients : recherche et consultation de la base patients."""

from __future__ import annotations

import customtkinter as ctk

from app import models


class PatientsView(ctk.CTkFrame):
    def __init__(self, parent, app) -> None:
        super().__init__(parent, fg_color="white")
        self.app = app

        container = ctk.CTkFrame(self, fg_color="white")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            container, text="Patients", font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=(0, 15))

        self.search_var = ctk.StringVar()
        entry = ctk.CTkEntry(
            container, placeholder_text="Rechercher par nom, prenom ou dossier...",
            textvariable=self.search_var, width=400,
        )
        entry.pack(anchor="w", pady=(0, 10))
        entry.bind("<KeyRelease>", lambda e: self._refresh())

        self.table_frame = ctk.CTkScrollableFrame(container, fg_color="#FAFAFA")
        self.table_frame.pack(fill="both", expand=True)
        self._refresh()

    def _refresh(self) -> None:
        for w in self.table_frame.winfo_children():
            w.destroy()

        header = ctk.CTkFrame(self.table_frame, fg_color="#EDEDED")
        header.pack(fill="x")
        for text, w in [("Nom", 200), ("Prenom", 200), ("Naissance", 140),
                         ("Sexe", 60), ("Dossier", 160)]:
            ctk.CTkLabel(header, text=text, width=w, font=ctk.CTkFont(weight="bold")).pack(side="left")

        patients = models.search_patients(self.search_var.get())
        if not patients:
            ctk.CTkLabel(self.table_frame, text="Aucun patient trouve", text_color="#999").pack(
                anchor="w", padx=8, pady=10
            )
            return
        for p in patients:
            row = ctk.CTkFrame(self.table_frame, fg_color="white")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=p["last_name"], width=200).pack(side="left")
            ctk.CTkLabel(row, text=p["first_name"], width=200).pack(side="left")
            ctk.CTkLabel(row, text=p["birth_date"] or "-", width=140).pack(side="left")
            ctk.CTkLabel(row, text=p["sex"] or "-", width=60).pack(side="left")
            ctk.CTkLabel(row, text=p["dossier_number"] or "-", width=160).pack(side="left")
