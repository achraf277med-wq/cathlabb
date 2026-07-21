"""
Génération de la 'Fiche de consommation coro' au format PDF (A4),
reproduisant la mise en page du modèle Word fourni :
  - en-tête : logo + nom du CHU / service / unité (gauche)
  - bloc hiérarchie du service (droite) : chef de service, assistants, résidents
  - bloc identité patient + informations procédure
  - tableau du matériel utilisé, groupé par catégorie
  - grande zone blanche en bas de page pour coller les étiquettes/stickers
"""

from __future__ import annotations

import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, KeepTogether,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from app import models

STYLES = getSampleStyleSheet()
STYLE_TITLE = ParagraphStyle(
    "Title", parent=STYLES["Normal"], fontName="Helvetica-Bold",
    fontSize=11, alignment=TA_CENTER, leading=13,
)
STYLE_SUB = ParagraphStyle(
    "Sub", parent=STYLES["Normal"], fontName="Helvetica-Bold",
    fontSize=9.5, alignment=TA_CENTER, leading=12,
)
STYLE_STAFF_HEAD = ParagraphStyle(
    "StaffHead", parent=STYLES["Normal"], fontName="Helvetica-Bold",
    fontSize=7.5, alignment=TA_LEFT, leading=9, spaceBefore=2,
)
STYLE_STAFF = ParagraphStyle(
    "Staff", parent=STYLES["Normal"], fontName="Helvetica",
    fontSize=7.2, alignment=TA_LEFT, leading=8.6,
)
STYLE_LABEL = ParagraphStyle(
    "Label", parent=STYLES["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11,
)
STYLE_VALUE = ParagraphStyle(
    "Value", parent=STYLES["Normal"], fontName="Helvetica", fontSize=8.5, leading=11,
)
STYLE_CELL = ParagraphStyle(
    "Cell", parent=STYLES["Normal"], fontName="Helvetica", fontSize=8, leading=10,
)
STYLE_CELL_HEAD = ParagraphStyle(
    "CellHead", parent=STYLES["Normal"], fontName="Helvetica-Bold",
    fontSize=8, leading=10, textColor=colors.white, alignment=TA_CENTER,
)

ACCENT = colors.HexColor("#8B1E1E")   # bordeaux hospitalier
LIGHT_GREY = colors.HexColor("#F2F2F2")


def _asset_path(relative: str) -> str:
    base = Path(__file__).resolve().parent.parent
    return str(base / relative)


def _header_block() -> Table:
    logo_path = models.get_setting("logo_path", "assets/logo.jpeg")
    full_logo_path = _asset_path(logo_path)

    if os.path.exists(full_logo_path):
        logo = Image(full_logo_path, width=22 * mm, height=13 * mm)
    else:
        logo = Paragraph("", STYLE_VALUE)

    hospital = models.get_setting("hospital_name", "Centre Hospitalo-universitaire HASSANI Abdelkader")
    service = models.get_setting("service_name", "Service de cardiologie")
    unit = models.get_setting("unit_name", "Unite de cardiologie interventionnelle")

    left_col = Table(
        [[logo], [Paragraph(hospital, STYLE_TITLE)],
         [Paragraph(service, STYLE_SUB)], [Paragraph(unit, STYLE_SUB)]],
        colWidths=[110 * mm],
    )
    left_col.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))

    doctors = models.list_doctors()
    chief = [d for d in doctors if "chef" in (d["role"] or "").lower()]
    assistants = [d for d in doctors if (d["role"] or "").lower() == "assistant"]
    residents = [d for d in doctors if (d["role"] or "").lower() == "resident"]

    staff_rows = [[Paragraph("CHEF DE SERVICE", STYLE_STAFF_HEAD)]]
    for d in chief:
        staff_rows.append([Paragraph(d["full_name"], STYLE_STAFF)])
    staff_rows.append([Paragraph("MCA, MA ET ASSISTANTS", STYLE_STAFF_HEAD)])
    for d in assistants:
        staff_rows.append([Paragraph(d["full_name"], STYLE_STAFF)])
    staff_rows.append([Paragraph("RESIDENTS", STYLE_STAFF_HEAD)])
    for d in residents:
        staff_rows.append([Paragraph(d["full_name"], STYLE_STAFF)])

    right_col = Table(staff_rows, colWidths=[55 * mm])
    right_col.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 0.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ]))

    header = Table([[left_col, right_col]], colWidths=[115 * mm, 65 * mm])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 1, ACCENT),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return header


def _info_block(proc: dict) -> Table:
    def cell(label, value):
        return [Paragraph(label, STYLE_LABEL), Paragraph(str(value or "-"), STYLE_VALUE)]

    patient_name = f"{proc['last_name']} {proc['first_name']}"
    rows = [
        [*cell("Patient :", patient_name), *cell("N° Dossier :", proc["dossier_number"])],
        [*cell("Date de naissance :", proc["birth_date"]), *cell("Sexe :", proc["sex"])],
        [*cell("N° Fiche :", proc["procedure_uid"]), *cell("Date :", proc["proc_date"])],
        [*cell("Heure :", proc["proc_time"]), *cell("Salle :", proc["room"])],
        [*cell("Operateur :", proc["operator_name"]), *cell("Assistant :", proc["assistant_name"])],
        [*cell("IDE :", proc["nurse_name"]), *cell("Manipulateur :", proc["manipulator_name"])],
        [*cell("Indication :", proc["indication"] or proc["indication_other"]),
         *cell("Type :", proc["proc_type"])],
        [*cell("Abord :", proc["approach"]), "", ""],
    ]
    table = Table(rows, colWidths=[28 * mm, 62 * mm, 28 * mm, 62 * mm])
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_GREY),
        ("BACKGROUND", (2, 0), (2, -1), LIGHT_GREY),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("SPAN", (1, 7), (3, 7)),
    ]))
    return table


def _materials_table(lines: list) -> Table:
    header = [
        Paragraph("Categorie", STYLE_CELL_HEAD),
        Paragraph("Designation", STYLE_CELL_HEAD),
        Paragraph("Reference", STYLE_CELL_HEAD),
        Paragraph("Taille", STYLE_CELL_HEAD),
        Paragraph("Lot", STYLE_CELL_HEAD),
        Paragraph("Qte", STYLE_CELL_HEAD),
    ]
    rows = [header]
    for line in lines:
        rows.append([
            Paragraph(line["category"], STYLE_CELL),
            Paragraph(line["name"], STYLE_CELL),
            Paragraph(line["reference"] or "-", STYLE_CELL),
            Paragraph(line["size"] or "-", STYLE_CELL),
            Paragraph(line["lot_number"] or "-", STYLE_CELL),
            Paragraph(str(line["quantity"]), STYLE_CELL),
        ])
    # remplit jusqu'à 12 lignes minimum pour garder un tableau homogène
    while len(rows) < 13:
        rows.append([Paragraph("", STYLE_CELL)] * 6)

    col_widths = [28 * mm, 55 * mm, 30 * mm, 25 * mm, 20 * mm, 12 * mm]
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("ALIGN", (5, 0), (5, -1), "CENTER"),
    ]
    table.setStyle(TableStyle(style))
    return table


def generate_fiche_pdf(procedure_id: int, output_path: str) -> str:
    """Génère le PDF de la fiche de consommation pour une procédure donnée."""
    proc = models.get_procedure(procedure_id)
    if proc is None:
        raise ValueError(f"Procedure {procedure_id} introuvable")
    lines = models.get_procedure_materials(procedure_id)

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        topMargin=10 * mm, bottomMargin=10 * mm,
        leftMargin=12 * mm, rightMargin=12 * mm,
    )

    story = [
        _header_block(),
        Spacer(1, 4 * mm),
        Paragraph("FICHE DE CONSOMMATION - CORONAROGRAPHIE / ANGIOPLASTIE", STYLE_TITLE),
        Spacer(1, 3 * mm),
        _info_block(proc),
        Spacer(1, 4 * mm),
        Paragraph("Materiel utilise", STYLE_SUB),
        Spacer(1, 2 * mm),
        _materials_table(lines),
        Spacer(1, 6 * mm),
        Paragraph("Zone d'apposition des etiquettes / stickers de tracabilite", STYLE_STAFF_HEAD),
        # Grande zone blanche réservée aux stickers, avec cadre pointillé léger
        Table([[""]], colWidths=[186 * mm], rowHeights=[90 * mm],
              style=TableStyle([("BOX", (0, 0), (-1, -1), 0.5, colors.grey)])),
    ]

    doc.build(story)
    return output_path


def default_output_path(procedure_id: int) -> str:
    proc = models.get_procedure(procedure_id)
    out_dir = Path.home() / "CathLabManager" / "fiches"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{proc['last_name']}_{proc['first_name']}_{proc['procedure_uid']}".replace(" ", "_")
    return str(out_dir / f"fiche_{safe_name}.pdf")
