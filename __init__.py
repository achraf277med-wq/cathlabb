name: Build Windows EXE

# Se lance automatiquement a chaque depot de fichiers sur la branche main,
# et peut aussi etre lance manuellement depuis l'onglet "Actions" de GitHub
# (bouton "Run workflow").
on:
  push:
    branches: [ main, master ]
  workflow_dispatch: {}

jobs:
  build:
    runs-on: windows-latest

    steps:
      - name: Recuperer le code
        uses: actions/checkout@v4

      - name: Installer Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Installer les dependances
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pyinstaller

      - name: Compiler l'executable
        run: pyinstaller build.spec --noconfirm

      - name: Publier le resultat (telechargeable depuis l'onglet Actions)
        uses: actions/upload-artifact@v4
        with:
          name: CathLabManager-Windows
          path: dist/CathLabManager/
          retention-days: 30
