"""Vue 'Nouvelle procédure' : saisie patient, indication, type, abord, matériel, export PDF."""

from __future__ import annotations

import datetime as dt
import tkinter.messagebox as messagebox

import customtkinter as ctk
try:
    from tkcalendar import DateEntry
    HAS_CALENDAR = True
except Exception:
    HAS_CALENDAR = False

from app import models, pdf_export

ACCENT = "#8B1E1E"

INDICATIONS = ["STEMI", "NSTEMI", "Angor stable", "SCA", "Pre-op", "Controle", "Autre"]
TYPES = ["Coronarographie", "PCI", "PCI primaire", "PCI secondaire", "FFR", "IVUS", "OCT"]
APPROACHES = ["Radial droit", "Radial gauche", "Femoral droit", "Femoral gauche"]


class NewProcedureView(ctk.CTkFrame):
    def __init__(self, parent, app) -> None:
        super().__init__(parent, fg_color="white")
        self.app = app
        self.material_lines: list[models.ProcedureMaterialLine] = []

        outer = ctk.CTkScrollableFrame(self, fg_color="white")
        outer.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            outer, text="Nouvelle procedure", font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=(0, 15))

        self._build_patient_section(outer)
        self._build_procedure_section(outer)
        self._build_material_section(outer)

        btn_bar = ctk.CTkFrame(outer, fg_color="white")
        btn_bar.pack(fill="x", pady=20)
        ctk.CTkButton(
            btn_bar, text="Enregistrer et generer la fiche PDF", fg_color=ACCENT,
            hover_color="#6E1717", height=44, font=ctk.CTkFont(size=14, weight="bold"),
            command=self._save_and_export,
        ).pack(side="left")

    # ------------------------------------------------------------------ #
    def _section_title(self, parent, text):
        ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=15, weight="bold")).pack(
            anchor="w", pady=(15, 6)
        )

    def _build_patient_section(self, parent) -> None:
        self._section_title(parent, "Informations patient")
        grid = ctk.CTkFrame(parent, fg_color="#FAFAFA", corner_radius=8)
        grid.pack(fill="x")

        self.last_name = self._labeled_entry(grid, "Nom", 0, 0)
        self.first_name = self._labeled_entry(grid, "Prenom", 0, 1)
        self.birth_date = self._labeled_entry(grid, "Date de naissance (AAAA-MM-JJ)", 0, 2)
        self.sex = self._labeled_combo(grid, "Sexe", ["M", "F"], 1, 0)
        self.dossier_number = self._labeled_entry(grid, "N° dossier", 1, 1)
        self.patient_id = self._labeled_entry(grid, "N° ID (optionnel)", 1, 2)

    def _build_procedure_section(self, parent) -> None:
        self._section_title(parent, "Informations procedure")
        grid = ctk.CTkFrame(parent, fg_color="#FAFAFA", corner_radius=8)
        grid.pack(fill="x")

        today = dt.date.today().isoformat()
        now = dt.datetime.now().strftime("%H:%M")

        self.proc_date = self._labeled_entry(grid, "Date (AAAA-MM-JJ)", 0, 0, default=today)
        self.proc_time = self._labeled_entry(grid, "Heure (HH:MM)", 0, 1, default=now)
        self.room = self._labeled_entry(grid, "Salle", 0, 2)

        doctors = [d["full_name"] for d in models.list_doctors()]
        self.operator = self._labeled_combo(grid, "Operateur", doctors, 1, 0)
        self.assistant = self._labeled_combo(grid, "Assistant", doctors, 1, 1)

        nurses = [n["full_name"] for n in models.list_nurses()] or [""]
        manips = [m["full_name"] for m in models.list_manipulators()] or [""]
        self.nurse = self._labeled_combo(grid, "IDE", nurses, 1, 2)
        self.manipulator = self._labeled_combo(grid, "Manipulateur", manips, 2, 0)

        self.indication = self._labeled_combo(grid, "Indication", INDICATIONS, 2, 1)
        self.indication_other = self._labeled_entry(grid, "Indication (si Autre)", 2, 2)

        self.proc_type = self._labeled_combo(grid, "Type", TYPES, 3, 0)
        self.approach = self._labeled_combo(grid, "Abord", APPROACHES, 3, 1)

    def _build_material_section(self, parent) -> None:
        self._section_title(parent, "Materiel")
        bar = ctk.CTkFrame(parent, fg_color="white")
        bar.pack(fill="x", pady=(0, 8))

        self.search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(
            bar, placeholder_text="Rechercher un article (nom, reference, taille)...",
            textvariable=self.search_var, width=400,
        )
        search_entry.pack(side="left", padx=(0, 8))
        search_entry.bind("<KeyRelease>", lambda e: self._refresh_material_results())

        self.category_filter = ctk.CTkComboBox(
            bar, values=["Toutes categories"] + models.CATEGORIES, width=220,
            command=lambda _: self._refresh_material_results(),
        )
        self.category_filter.set("Toutes categories")
        self.category_filter.pack(side="left")

        self.results_frame = ctk.CTkScrollableFrame(parent, fg_color="#FAFAFA", height=140)
        self.results_frame.pack(fill="x", pady=(0, 10))
        self._refresh_material_results()

        ctk.CTkLabel(parent, text="Materiel selectionne", font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w"
        )
        self.selected_frame = ctk.CTkFrame(parent, fg_color="#FFF8F0", corner_radius=8)
        self.selected_frame.pack(fill="x", pady=(4, 0))
        self._refresh_selected()

    # ------------------------------------------------------------------ #
    def _labeled_entry(self, parent, label, row, col, default=""):
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=row, column=col, padx=10, pady=8, sticky="nsew")
        parent.grid_columnconfigure(col, weight=1)
        ctk.CTkLabel(cell, text=label, font=ctk.CTkFont(size=11), text_color="#666").pack(anchor="w")
        entry = ctk.CTkEntry(cell, width=260)
        entry.pack(fill="x")
        if default:
            entry.insert(0, default)
        return entry

    def _labeled_combo(self, parent, label, values, row, col):
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=row, column=col, padx=10, pady=8, sticky="nsew")
        parent.grid_columnconfigure(col, weight=1)
        ctk.CTkLabel(cell, text=label, font=ctk.CTkFont(size=11), text_color="#666").pack(anchor="w")
        combo = ctk.CTkComboBox(cell, values=values or [""], width=260)
        if values:
            combo.set(values[0])
        cell.pack_propagate(True)
        combo.pack(fill="x")
        return combo

    # ------------------------------------------------------------------ #
    def _refresh_material_results(self) -> None:
        for w in self.results_frame.winfo_children():
            w.destroy()
        category = self.category_filter.get()
        category = None if category == "Toutes categories" else category
        results = models.list_materials(category=category, search=self.search_var.get())
        if not results:
            ctk.CTkLabel(self.results_frame, text="Aucun resultat", text_color="#999").pack(
                anchor="w", padx=8, pady=6
            )
            return
        for m in results:
            row = ctk.CTkFrame(self.results_frame, fg_color="white")
            row.pack(fill="x", padx=6, pady=2)
            label = f"[{m['category']}] {m['name']} - {m['size'] or ''}  (stock: {m['quantity']})"
            ctk.CTkLabel(row, text=label, anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkButton(
                row, text="Ajouter", width=80, fg_color=ACCENT, hover_color="#6E1717",
                command=lambda mid=m["id"]: self._add_material(mid),
            ).pack(side="right", padx=4)

    def _add_material(self, material_id: int) -> None:
        m = models.get_material(material_id)
        if m is None:
            return
        for line in self.material_lines:
            if line.material_id == material_id:
                line.quantity += 1
                self._refresh_selected()
                return
        self.material_lines.append(
            models.ProcedureMaterialLine(
                material_id=m["id"], name=m["name"], category=m["category"],
                size=m["size"], quantity=1, lot_number="",
            )
        )
        self._refresh_selected()

    def _refresh_selected(self) -> None:
        for w in self.selected_frame.winfo_children():
            w.destroy()
        if not self.material_lines:
            ctk.CTkLabel(self.selected_frame, text="Aucun materiel selectionne", text_color="#999").pack(
                anchor="w", padx=8, pady=6
            )
            return
        for idx, line in enumerate(self.material_lines):
            row = ctk.CTkFrame(self.selected_frame, fg_color="white")
            row.pack(fill="x", padx=6, pady=2)
            ctk.CTkLabel(
                row, text=f"[{line.category}] {line.name} - {line.size or ''}", anchor="w",
            ).pack(side="left", fill="x", expand=True)

            qty_var = ctk.StringVar(value=str(line.quantity))
            qty_entry = ctk.CTkEntry(row, width=50, textvariable=qty_var)
            qty_entry.pack(side="left", padx=4)
            qty_entry.bind("<FocusOut>", lambda e, i=idx, v=qty_var: self._update_qty(i, v.get()))

            lot_var = ctk.StringVar(value=line.lot_number)
            lot_entry = ctk.CTkEntry(row, width=110, placeholder_text="N° lot", textvariable=lot_var)
            lot_entry.pack(side="left", padx=4)
            lot_entry.bind("<FocusOut>", lambda e, i=idx, v=lot_var: self._update_lot(i, v.get()))

            ctk.CTkButton(
                row, text="Retirer", width=70, fg_color="#999", hover_color="#666",
                command=lambda i=idx: self._remove_material(i),
            ).pack(side="right", padx=4)

    def _update_qty(self, idx: int, value: str) -> None:
        try:
            self.material_lines[idx].quantity = max(1, int(value))
        except ValueError:
            self.material_lines[idx].quantity = 1
        self._refresh_selected()

    def _update_lot(self, idx: int, value: str) -> None:
        self.material_lines[idx].lot_number = value

    def _remove_material(self, idx: int) -> None:
        self.material_lines.pop(idx)
        self._refresh_selected()

    # ------------------------------------------------------------------ #
    def _save_and_export(self) -> None:
        if not self.last_name.get().strip() or not self.first_name.get().strip():
            messagebox.showerror("Erreur", "Le nom et le prenom du patient sont obligatoires.")
            return
        if not self.material_lines:
            if not messagebox.askyesno(
                "Confirmation", "Aucun materiel selectionne. Continuer quand meme ?"
            ):
                return

        try:
            patient_id = models.create_patient(
                models.Patient(
                    None, self.last_name.get().strip(), self.first_name.get().strip(),
                    self.birth_date.get().strip(), self.sex.get(), self.dossier_number.get().strip(),
                )
            )

            doctors = {d["full_name"]: d["id"] for d in models.list_doctors()}
            nurses = {n["full_name"]: n["id"] for n in models.list_nurses()}
            manips = {m["full_name"]: m["id"] for m in models.list_manipulators()}

            uid = models.next_procedure_uid()
            data = dict(
                patient_id=patient_id, procedure_uid=uid,
                proc_date=self.proc_date.get().strip(), proc_time=self.proc_time.get().strip(),
                room=self.room.get().strip(),
                operator_id=doctors.get(self.operator.get()),
                assistant_id=doctors.get(self.assistant.get()),
                nurse_id=nurses.get(self.nurse.get()),
                manipulator_id=manips.get(self.manipulator.get()),
                indication=self.indication.get(),
                indication_other=self.indication_other.get().strip(),
                proc_type=self.proc_type.get(),
                approach=self.approach.get(),
            )
            procedure_id = models.create_procedure(data, self.material_lines)

            output_path = pdf_export.default_output_path(procedure_id)
            pdf_export.generate_fiche_pdf(procedure_id, output_path)

            messagebox.showinfo(
                "Succes",
                f"Procedure enregistree ({uid}).\nFiche PDF generee :\n{output_path}",
            )
            self.app.show_dashboard()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Erreur", f"Une erreur est survenue :\n{exc}")
