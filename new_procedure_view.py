"""Fenêtre principale : tableau de bord + navigation entre les vues."""

from __future__ import annotations

import customtkinter as ctk

from app import models

customtkinter = ctk
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

ACCENT = "#8B1E1E"


class MainWindow(ctk.CTk):
    def __init__(self, current_user: dict | None = None) -> None:
        super().__init__()
        self.current_user = current_user or {"username": "?", "role": "operator"}
        self.title("CathLab Manager v1.0")
        self.geometry("1200x760")
        self.minsize(1000, 650)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self.content = ctk.CTkFrame(self, fg_color="white")
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.current_view = None
        self.show_dashboard()

    # ------------------------------------------------------------------ #
    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#1E2430")
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar, text="CathLab\nManager", font=ctk.CTkFont(size=20, weight="bold"),
            text_color="white", justify="left",
        ).pack(pady=(24, 4), padx=20, anchor="w")

        ctk.CTkLabel(
            sidebar, text=f"{self.current_user.get('username', '?')} ({self.current_user.get('role', '')})",
            font=ctk.CTkFont(size=11), text_color="#9AA3B2", justify="left",
        ).pack(pady=(0, 26), padx=20, anchor="w")

        buttons = [
            ("Tableau de bord", self.show_dashboard),
            ("Nouvelle procedure", self.show_new_procedure),
            ("Historique", self.show_history),
            ("Gestion du stock", self.show_stock),
            ("Patients", self.show_patients),
            ("Parametres", self.show_settings),
        ]
        for label, cmd in buttons:
            ctk.CTkButton(
                sidebar, text=label, anchor="w", fg_color="transparent",
                hover_color="#2C3444", text_color="white", height=42,
                font=ctk.CTkFont(size=14), command=cmd,
            ).pack(fill="x", padx=10, pady=2)

        ctk.CTkButton(
            sidebar, text="Quitter", fg_color=ACCENT, hover_color="#6E1717",
            command=self.destroy, height=42,
        ).pack(fill="x", padx=10, pady=(30, 4), side="bottom")

        ctk.CTkButton(
            sidebar, text="Deconnexion", fg_color="transparent", border_width=1,
            border_color="#555", hover_color="#2C3444", text_color="white",
            height=36, command=self._logout,
        ).pack(fill="x", padx=10, pady=(0, 4), side="bottom")

    def _logout(self) -> None:
        self.destroy()
        from app.ui.login_window import LoginWindow
        login = LoginWindow()
        login.mainloop()
        if login.authenticated_user:
            new_app = MainWindow(current_user=login.authenticated_user)
            new_app.mainloop()

    def _clear_content(self) -> None:
        for widget in self.content.winfo_children():
            widget.destroy()

    # ------------------------------------------------------------------ #
    def show_dashboard(self) -> None:
        self._clear_content()
        frame = ctk.CTkFrame(self.content, fg_color="white")
        frame.pack(fill="both", expand=True, padx=30, pady=30)

        ctk.CTkLabel(
            frame, text="Tableau de bord", font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w", pady=(0, 20))

        cards_frame = ctk.CTkFrame(frame, fg_color="white")
        cards_frame.pack(fill="x")

        procedures_count = len(models.search_procedures())
        low_stock = models.low_stock_materials()
        patients_count = len(models.search_patients(""))

        self._stat_card(cards_frame, "Procedures enregistrees", str(procedures_count), 0)
        self._stat_card(cards_frame, "Patients", str(patients_count), 1)
        self._stat_card(cards_frame, "Alertes stock", str(len(low_stock)), 2, alert=len(low_stock) > 0)

        if low_stock:
            ctk.CTkLabel(
                frame, text="Materiel en stock bas", font=ctk.CTkFont(size=16, weight="bold"),
            ).pack(anchor="w", pady=(30, 10))
            box = ctk.CTkScrollableFrame(frame, fg_color="#FFF4F4", height=220)
            box.pack(fill="x")
            for m in low_stock:
                ctk.CTkLabel(
                    box, text=f"{m['category']} - {m['name']} ({m['size']}) : {m['quantity']} restant(s)",
                    text_color="#8B1E1E", anchor="w",
                ).pack(fill="x", padx=10, pady=2)

    def _stat_card(self, parent, title, value, col, alert=False):
        card = ctk.CTkFrame(parent, fg_color="#F5F5F5", corner_radius=10, width=250, height=110)
        card.grid(row=0, column=col, padx=10, sticky="nsew")
        parent.grid_columnconfigure(col, weight=1)
        card.grid_propagate(False)
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=13), text_color="#555").pack(
            anchor="w", padx=16, pady=(16, 0)
        )
        ctk.CTkLabel(
            card, text=value, font=ctk.CTkFont(size=30, weight="bold"),
            text_color=ACCENT if alert else "#1E2430",
        ).pack(anchor="w", padx=16)

    # ------------------------------------------------------------------ #
    def show_new_procedure(self) -> None:
        from app.ui.new_procedure_view import NewProcedureView
        self._clear_content()
        NewProcedureView(self.content, self).pack(fill="both", expand=True)

    def show_history(self) -> None:
        from app.ui.history_view import HistoryView
        self._clear_content()
        HistoryView(self.content, self).pack(fill="both", expand=True)

    def show_stock(self) -> None:
        from app.ui.stock_view import StockView
        self._clear_content()
        StockView(self.content, self).pack(fill="both", expand=True)

    def show_patients(self) -> None:
        from app.ui.patients_view import PatientsView
        self._clear_content()
        PatientsView(self.content, self).pack(fill="both", expand=True)

    def show_settings(self) -> None:
        from app.ui.settings_view import SettingsView
        self._clear_content()
        SettingsView(self.content, self).pack(fill="both", expand=True)
