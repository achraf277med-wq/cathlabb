"""Vue Historique : recherche des procédures passées et réimpression de la fiche."""

from __future__ import annotations

import tkinter.messagebox as messagebox

import customtkinter as ctk

from app import models, pdf_export

ACCENT = "#8B1E1E"


class HistoryView(ctk.CTkFrame):
    def __init__(self, parent, app) -> None:
        super().__init__(parent, fg_color="white")
        self.app = app

        container = ctk.CTkFrame(self, fg_color="white")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            container, text="Historique des procedures", font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=(0, 15))

        bar = ctk.CTkFrame(container, fg_color="white")
        bar.pack(fill="x", pady=(0, 10))

        self.name_var = ctk.StringVar()
        self.date_var = ctk.StringVar()
        self.dossier_var = ctk.StringVar()
        self.uid_var = ctk.StringVar()
        self.operator_var = ctk.StringVar()

        self._search_field(bar, "Nom patient", self.name_var)
        self._search_field(bar, "Date (AAAA-MM-JJ)", self.date_var)
        self._search_field(bar, "N° dossier", self.dossier_var)
        self._search_field(bar, "N° fiche", self.uid_var)
        self._search_field(bar, "Operateur", self.operator_var)

        ctk.CTkButton(
            bar, text="Rechercher", fg_color=ACCENT, hover_color="#6E1717",
            command=self._refresh,
        ).pack(side="left", padx=6)

        self.results_frame = ctk.CTkScrollableFrame(container, fg_color="#FAFAFA")
        self.results_frame.pack(fill="both", expand=True)

        self._refresh()

    def _search_field(self, parent, placeholder, var):
        entry = ctk.CTkEntry(parent, placeholder_text=placeholder, textvariable=var, width=150)
        entry.pack(side="left", padx=4)
        entry.bind("<Return>", lambda e: self._refresh())

    def _refresh(self) -> None:
        for w in self.results_frame.winfo_children():
            w.destroy()

        results = models.search_procedures(
            name=self.name_var.get(), date=self.date_var.get(),
            dossier=self.dossier_var.get(), procedure_uid=self.uid_var.get(),
            operator=self.operator_var.get(),
        )

        header = ctk.CTkFrame(self.results_frame, fg_color="#EDEDED")
        header.pack(fill="x", pady=(0, 2))
        for text, w in [("Fiche", 120), ("Date", 100), ("Patient", 200),
                         ("Dossier", 120), ("Type", 150), ("Operateur", 160), ("", 90)]:
            ctk.CTkLabel(header, text=text, width=w, font=ctk.CTkFont(weight="bold")).pack(side="left")

        if not results:
            ctk.CTkLabel(self.results_frame, text="Aucune procedure trouvee", text_color="#999").pack(
                anchor="w", padx=8, pady=10
            )
            return

        for r in results:
            row = ctk.CTkFrame(self.results_frame, fg_color="white")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=r["procedure_uid"] or "-", width=120).pack(side="left")
            ctk.CTkLabel(row, text=r["proc_date"] or "-", width=100).pack(side="left")
            ctk.CTkLabel(row, text=f"{r['last_name']} {r['first_name']}", width=200).pack(side="left")
            ctk.CTkLabel(row, text=r["dossier_number"] or "-", width=120).pack(side="left")
            ctk.CTkLabel(row, text=r["proc_type"] or "-", width=150).pack(side="left")
            ctk.CTkLabel(row, text=r["operator_name"] or "-", width=160).pack(side="left")
            ctk.CTkButton(
                row, text="Reimprimer", width=90, fg_color=ACCENT, hover_color="#6E1717",
                command=lambda pid=r["id"]: self._reprint(pid),
            ).pack(side="left")

    def _reprint(self, procedure_id: int) -> None:
        try:
            path = pdf_export.default_output_path(procedure_id)
            pdf_export.generate_fiche_pdf(procedure_id, path)
            messagebox.showinfo("Fiche generee", f"Fiche PDF regeneree :\n{path}")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Erreur", str(exc))
