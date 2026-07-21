"""Fenêtre de connexion. Si aucun utilisateur n'existe encore, propose la
création du premier compte (administrateur)."""

from __future__ import annotations

import tkinter.messagebox as messagebox

import customtkinter as ctk

from app import auth

ACCENT = "#8B1E1E"


class LoginWindow(ctk.CTk):
    """Fenetre modale de connexion. Definit self.authenticated_user si succes."""

    def __init__(self) -> None:
        super().__init__()
        self.authenticated_user: dict | None = None
        self.first_run = auth.user_count() == 0

        self.title("CathLab Manager - Connexion")
        self.geometry("420x420")
        self.resizable(False, False)

        card = ctk.CTkFrame(self, fg_color="white")
        card.pack(fill="both", expand=True, padx=30, pady=30)

        ctk.CTkLabel(
            card, text="CathLab Manager", font=ctk.CTkFont(size=22, weight="bold"), text_color=ACCENT,
        ).pack(pady=(10, 0))

        if self.first_run:
            ctk.CTkLabel(
                card, text="Premier lancement : creez le compte administrateur",
                font=ctk.CTkFont(size=13), text_color="#555", wraplength=340,
            ).pack(pady=(6, 20))
        else:
            ctk.CTkLabel(card, text="Connexion", font=ctk.CTkFont(size=13), text_color="#555").pack(
                pady=(6, 20)
            )

        self.username_entry = ctk.CTkEntry(card, placeholder_text="Nom d'utilisateur", width=280)
        self.username_entry.pack(pady=6)

        self.password_entry = ctk.CTkEntry(card, placeholder_text="Mot de passe", show="*", width=280)
        self.password_entry.pack(pady=6)

        if self.first_run:
            self.confirm_entry = ctk.CTkEntry(
                card, placeholder_text="Confirmer le mot de passe", show="*", width=280
            )
            self.confirm_entry.pack(pady=6)

        action_text = "Creer le compte et se connecter" if self.first_run else "Se connecter"
        ctk.CTkButton(
            card, text=action_text, fg_color=ACCENT, hover_color="#6E1717",
            width=280, height=40, command=self._submit,
        ).pack(pady=(16, 6))

        self.password_entry.bind("<Return>", lambda e: self._submit())
        self.username_entry.focus()

    def _submit(self) -> None:
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showerror("Erreur", "Veuillez renseigner tous les champs.")
            return

        if self.first_run:
            confirm = self.confirm_entry.get()
            if len(password) < 4:
                messagebox.showerror("Erreur", "Le mot de passe doit contenir au moins 4 caracteres.")
                return
            if password != confirm:
                messagebox.showerror("Erreur", "Les mots de passe ne correspondent pas.")
                return
            auth.create_user(username, password, role="admin")
            self.authenticated_user = {"username": username, "role": "admin"}
            self.destroy()
            return

        user = auth.authenticate(username, password)
        if user is None:
            messagebox.showerror("Erreur", "Identifiants incorrects.")
            self.password_entry.delete(0, "end")
            return
        self.authenticated_user = user
        self.destroy()
