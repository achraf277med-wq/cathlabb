"""Vue Paramètres : identité de l'établissement + listes de personnel."""

from __future__ import annotations

import tkinter.messagebox as messagebox

import customtkinter as ctk

from app import models, auth

ACCENT = "#8B1E1E"


class SettingsView(ctk.CTkFrame):
    def __init__(self, parent, app) -> None:
        super().__init__(parent, fg_color="white")
        self.app = app

        container = ctk.CTkScrollableFrame(self, fg_color="white")
        container.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            container, text="Parametres", font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=(0, 15))

        form = ctk.CTkFrame(container, fg_color="#FAFAFA", corner_radius=8)
        form.pack(fill="x", pady=(0, 20))

        self.hospital_name = self._setting_field(form, "Nom de l'etablissement", "hospital_name")
        self.service_name = self._setting_field(form, "Service", "service_name")
        self.unit_name = self._setting_field(form, "Unite", "unit_name")

        ctk.CTkButton(
            form, text="Enregistrer", fg_color=ACCENT, hover_color="#6E1717",
            command=self._save_settings,
        ).pack(anchor="w", padx=10, pady=10)

        self._staff_section(container, "Medecins", models.list_doctors, models.add_doctor)
        self._staff_section(container, "IDE", models.list_nurses, models.add_nurse)
        self._staff_section(container, "Manipulateurs", models.list_manipulators, models.add_manipulator)
        self._users_section(container)

    def _users_section(self, parent) -> None:
        ctk.CTkLabel(
            parent, text="Utilisateurs de l'application", font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", pady=(10, 6))

        bar = ctk.CTkFrame(parent, fg_color="white")
        bar.pack(fill="x")
        username_var = ctk.StringVar()
        password_var = ctk.StringVar()
        role_var = ctk.StringVar(value="operator")

        ctk.CTkEntry(bar, placeholder_text="Nom d'utilisateur", textvariable=username_var, width=180).pack(
            side="left", padx=(0, 6)
        )
        ctk.CTkEntry(
            bar, placeholder_text="Mot de passe", textvariable=password_var, show="*", width=180
        ).pack(side="left", padx=(0, 6))
        ctk.CTkComboBox(bar, values=["operator", "admin"], variable=role_var, width=120).pack(
            side="left", padx=(0, 6)
        )

        box = ctk.CTkScrollableFrame(parent, fg_color="#FAFAFA", height=120)

        def refresh():
            for w in box.winfo_children():
                w.destroy()
            for u in auth.list_users():
                row = ctk.CTkFrame(box, fg_color="white")
                row.pack(fill="x", padx=4, pady=1)
                ctk.CTkLabel(row, text=f"{u['username']}  -  {u['role']}", anchor="w").pack(
                    side="left", fill="x", expand=True
                )
                ctk.CTkButton(
                    row, text="Supprimer", width=80, fg_color=ACCENT, hover_color="#6E1717",
                    command=lambda uid=u["id"]: (auth.delete_user(uid), refresh()),
                ).pack(side="right")

        def add():
            if not username_var.get().strip() or len(password_var.get()) < 4:
                messagebox.showerror(
                    "Erreur", "Nom d'utilisateur requis et mot de passe d'au moins 4 caracteres."
                )
                return
            try:
                auth.create_user(username_var.get().strip(), password_var.get(), role_var.get())
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror("Erreur", f"Impossible de creer l'utilisateur :\n{exc}")
                return
            username_var.set("")
            password_var.set("")
            refresh()

        ctk.CTkButton(bar, text="Ajouter", fg_color=ACCENT, hover_color="#6E1717", command=add).pack(
            side="left"
        )
        box.pack(fill="x", pady=(6, 10))
        refresh()

    def _setting_field(self, parent, label, key):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=6)
        ctk.CTkLabel(row, text=label, width=220, anchor="w").pack(side="left")
        entry = ctk.CTkEntry(row, width=400)
        entry.insert(0, models.get_setting(key, ""))
        entry.pack(side="left")
        entry.key = key  # type: ignore[attr-defined]
        return entry

    def _save_settings(self) -> None:
        for entry in (self.hospital_name, self.service_name, self.unit_name):
            models.set_setting(entry.key, entry.get().strip())
        messagebox.showinfo("Parametres", "Parametres enregistres.")

    def _staff_section(self, parent, title, list_fn, add_fn) -> None:
        ctk.CTkLabel(parent, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(
            anchor="w", pady=(10, 6)
        )
        bar = ctk.CTkFrame(parent, fg_color="white")
        bar.pack(fill="x")
        name_var = ctk.StringVar()
        entry = ctk.CTkEntry(bar, placeholder_text="Nom complet", textvariable=name_var, width=300)
        entry.pack(side="left", padx=(0, 8))

        box = ctk.CTkScrollableFrame(parent, fg_color="#FAFAFA", height=100)

        def refresh():
            for w in box.winfo_children():
                w.destroy()
            for person in list_fn():
                ctk.CTkLabel(box, text=person["full_name"], anchor="w").pack(fill="x", padx=8, pady=1)

        def add():
            name = name_var.get().strip()
            if name:
                add_fn(name)
                name_var.set("")
                refresh()

        ctk.CTkButton(bar, text="Ajouter", fg_color=ACCENT, hover_color="#6E1717", command=add).pack(
            side="left"
        )
        box.pack(fill="x", pady=(6, 10))
        refresh()
