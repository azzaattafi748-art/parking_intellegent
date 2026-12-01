# Parking intelligent – plaques tunisiennes (prototype)

Application desktop Python/Tkinter pour enregistrer les entrées et sorties, lire une plaque avec EasyOCR (si installé), et calculer la durée du stationnement. SQLite est utilisé pour conserver les pointages.

## Installation

1. Installer Python 3.10+.
2. Dans le dossier du projet, ouvrir un terminal :
   ```bash
   python -m pip install -r requirements.txt
   ```
3. Lancer :
   ```bash
   python main.py
   ```

Tkinter est généralement inclus avec Python sur Windows. EasyOCR télécharge ses modèles lors de sa première utilisation et peut nécessiter un accès internet.

## Utilisation

- Démarrer la caméra.
- Sélectionner Entrée ou Sortie.
- Si l'OCR ne lit pas correctement la plaque, saisir le numéro dans la zone de texte.
- Cliquer sur « Valider le pointage ».
- Les pointages sont conservés dans `parking.db`.

## Limites du prototype

La cascade Haar d'OpenCV pour les voitures est une détection illustrative et peut ne pas être présente ou fiable selon la version d'OpenCV. EasyOCR tente de lire le texte dans l'image entière : la reconnaissance des plaques tunisiennes n'est pas garantie. Pour une solution robuste, utiliser un détecteur spécialisé (YOLO entraîné sur véhicules et plaques) et un OCR entraîné sur les formats tunisiens, ainsi qu'une validation humaine.
