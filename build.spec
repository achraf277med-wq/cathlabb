"""
Modèles et fonctions de repository (couche Model du pattern MVC).
Toutes les requêtes SQL préparées vivent ici - aucune n'est construite
par concaténation de chaînes issues de l'UI.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Optional

from app import database as db


# --------------------------------------------------------------------------- #
# Dataclasses
# --------------------------------------------------------------------------- #

@dataclass
class Patient:
    id: Optional[int]
    last_name: str
    first_name: str
    birth_date: str
    sex: str
    dossier_number: str


@dataclass
class Material:
    id: Optional[int]
    category: str
    name: str
    reference: str
    size: str
    manufacturer: str
    quantity: int
    alert_threshold: int


@dataclass
class ProcedureMaterialLine:
    material_id: int
    name: str
    category: str
    size: str
    quantity: int
    lot_number: str = ""


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #

def get_setting(key: str, default: str = "") -> str:
    row = db.query_one("SELECT value FROM Settings WHERE key = ?", (key,))
    return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    db.execute(
        "INSERT INTO Settings(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


# --------------------------------------------------------------------------- #
# Reference lists (Doctors / Nurses / Manipulators)
# --------------------------------------------------------------------------- #

def list_doctors(active_only: bool = True) -> list[db.sqlite3.Row]:
    q = "SELECT * FROM Doctors" + (" WHERE active = 1" if active_only else "") + " ORDER BY full_name"
    return db.query(q)


def list_nurses(active_only: bool = True) -> list[db.sqlite3.Row]:
    q = "SELECT * FROM Nurses" + (" WHERE active = 1" if active_only else "") + " ORDER BY full_name"
    return db.query(q)


def list_manipulators(active_only: bool = True) -> list[db.sqlite3.Row]:
    q = "SELECT * FROM Manipulators" + (" WHERE active = 1" if active_only else "") + " ORDER BY full_name"
    return db.query(q)


def add_doctor(name: str, role: str = "") -> int:
    return db.execute("INSERT OR IGNORE INTO Doctors(full_name, role) VALUES (?, ?)", (name, role))


def add_nurse(name: str) -> int:
    return db.execute("INSERT OR IGNORE INTO Nurses(full_name) VALUES (?)", (name,))


def add_manipulator(name: str) -> int:
    return db.execute("INSERT OR IGNORE INTO Manipulators(full_name) VALUES (?)", (name,))


# --------------------------------------------------------------------------- #
# Patients
# --------------------------------------------------------------------------- #

def create_patient(p: Patient) -> int:
    return db.execute(
        """INSERT INTO Patients(last_name, first_name, birth_date, sex, dossier_number)
           VALUES (?, ?, ?, ?, ?)""",
        (p.last_name, p.first_name, p.birth_date, p.sex, p.dossier_number),
    )


def search_patients(term: str) -> list[db.sqlite3.Row]:
    like = f"%{term}%"
    return db.query(
        """SELECT * FROM Patients
           WHERE last_name LIKE ? OR first_name LIKE ? OR dossier_number LIKE ?
           ORDER BY last_name LIMIT 50""",
        (like, like, like),
    )


# --------------------------------------------------------------------------- #
# Materials / Stock
# --------------------------------------------------------------------------- #

CATEGORIES = [
    "Desilets",
    "Catheters diagnostiques",
    "Catheters guides",
    "Guides",
    "Ballons",
    "Ballons NC",
    "Stents",
    "Microcatheters",
    "Produits",
]


def list_materials(category: Optional[str] = None, search: str = "") -> list[db.sqlite3.Row]:
    clauses, params = [], []
    if category:
        clauses.append("category = ?")
        params.append(category)
    if search:
        clauses.append("(name LIKE ? OR reference LIKE ? OR size LIKE ?)")
        like = f"%{search}%"
        params.extend([like, like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return db.query(f"SELECT * FROM Materials {where} ORDER BY category, name", params)


def get_material(material_id: int) -> Optional[db.sqlite3.Row]:
    return db.query_one("SELECT * FROM Materials WHERE id = ?", (material_id,))


def create_material(m: Material) -> int:
    return db.execute(
        """INSERT INTO Materials(category, name, reference, size, manufacturer,
                                  quantity, alert_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (m.category, m.name, m.reference, m.size, m.manufacturer, m.quantity, m.alert_threshold),
    )


def update_material(m: Material) -> None:
    db.execute(
        """UPDATE Materials SET category=?, name=?, reference=?, size=?, manufacturer=?,
                                 quantity=?, alert_threshold=? WHERE id=?""",
        (m.category, m.name, m.reference, m.size, m.manufacturer,
         m.quantity, m.alert_threshold, m.id),
    )


def delete_material(material_id: int) -> None:
    db.execute("DELETE FROM Materials WHERE id = ?", (material_id,))


def low_stock_materials() -> list[db.sqlite3.Row]:
    return db.query("SELECT * FROM Materials WHERE quantity < alert_threshold ORDER BY quantity ASC")


def adjust_stock(material_id: int, delta: int, movement_type: str,
                  reason: str = "", procedure_id: Optional[int] = None) -> None:
    """delta positif = entrée, delta negatif = sortie."""
    db.execute("UPDATE Materials SET quantity = quantity + ? WHERE id = ?", (delta, material_id))
    db.execute(
        """INSERT INTO StockMovements(material_id, movement_type, quantity, reason, procedure_id)
           VALUES (?, ?, ?, ?, ?)""",
        (material_id, movement_type, delta, reason, procedure_id),
    )


# --------------------------------------------------------------------------- #
# Procedures
# --------------------------------------------------------------------------- #

def next_procedure_uid() -> str:
    seq = int(get_setting("next_procedure_seq", "1"))
    year = dt.date.today().year
    uid = f"CORO-{year}-{seq:04d}"
    set_setting("next_procedure_seq", str(seq + 1))
    return uid


def create_procedure(data: dict, materials: list[ProcedureMaterialLine]) -> int:
    """Crée la procédure, ses lignes de matériel, et décrémente le stock."""
    procedure_id = db.execute(
        """INSERT INTO Procedures
           (patient_id, procedure_uid, proc_date, proc_time, room,
            operator_id, assistant_id, nurse_id, manipulator_id,
            indication, indication_other, proc_type, approach, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            data["patient_id"], data["procedure_uid"], data["proc_date"], data["proc_time"],
            data["room"], data.get("operator_id"), data.get("assistant_id"),
            data.get("nurse_id"), data.get("manipulator_id"), data["indication"],
            data.get("indication_other", ""), data["proc_type"], data["approach"],
            data.get("notes", ""),
        ),
    )
    for line in materials:
        db.execute(
            """INSERT INTO ProcedureMaterials(procedure_id, material_id, quantity, lot_number)
               VALUES (?, ?, ?, ?)""",
            (procedure_id, line.material_id, line.quantity, line.lot_number),
        )
        adjust_stock(
            line.material_id, -abs(line.quantity), "OUT",
            reason=f"Procedure {data['procedure_uid']}", procedure_id=procedure_id,
        )
    return procedure_id


def get_procedure(procedure_id: int) -> Optional[db.sqlite3.Row]:
    return db.query_one(
        """SELECT Procedures.*, Patients.last_name, Patients.first_name,
                  Patients.birth_date, Patients.sex, Patients.dossier_number,
                  d1.full_name AS operator_name, d2.full_name AS assistant_name,
                  n.full_name AS nurse_name, m.full_name AS manipulator_name
           FROM Procedures
           JOIN Patients ON Patients.id = Procedures.patient_id
           LEFT JOIN Doctors d1 ON d1.id = Procedures.operator_id
           LEFT JOIN Doctors d2 ON d2.id = Procedures.assistant_id
           LEFT JOIN Nurses n ON n.id = Procedures.nurse_id
           LEFT JOIN Manipulators m ON m.id = Procedures.manipulator_id
           WHERE Procedures.id = ?""",
        (procedure_id,),
    )


def get_procedure_materials(procedure_id: int) -> list[db.sqlite3.Row]:
    return db.query(
        """SELECT ProcedureMaterials.*, Materials.name, Materials.category,
                  Materials.size, Materials.reference
           FROM ProcedureMaterials
           JOIN Materials ON Materials.id = ProcedureMaterials.material_id
           WHERE procedure_id = ?""",
        (procedure_id,),
    )


def search_procedures(name: str = "", date: str = "", dossier: str = "",
                       procedure_uid: str = "", operator: str = "") -> list[db.sqlite3.Row]:
    clauses, params = [], []
    if name:
        clauses.append("(Patients.last_name LIKE ? OR Patients.first_name LIKE ?)")
        like = f"%{name}%"
        params.extend([like, like])
    if date:
        clauses.append("Procedures.proc_date = ?")
        params.append(date)
    if dossier:
        clauses.append("Patients.dossier_number LIKE ?")
        params.append(f"%{dossier}%")
    if procedure_uid:
        clauses.append("Procedures.procedure_uid LIKE ?")
        params.append(f"%{procedure_uid}%")
    if operator:
        clauses.append("Doctors.full_name LIKE ?")
        params.append(f"%{operator}%")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return db.query(
        f"""SELECT Procedures.id, Procedures.procedure_uid, Procedures.proc_date,
                   Procedures.proc_type, Patients.last_name, Patients.first_name,
                   Patients.dossier_number, Doctors.full_name AS operator_name
            FROM Procedures
            JOIN Patients ON Patients.id = Procedures.patient_id
            LEFT JOIN Doctors ON Doctors.id = Procedures.operator_id
            {where}
            ORDER BY Procedures.proc_date DESC, Procedures.id DESC LIMIT 200""",
        params,
    )
