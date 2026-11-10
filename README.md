# 🎨 Pôle Graphisme, Vectoriel & Jeux de Société (Design)

> **Répertoire central des créations graphiques vectorielles, chartes d'identité visuelle et projets de réédition Print & Play de jeux de société.**

---

## 🎯 Contenu des Sous-Dossiers

### 1. 🏸 `Champibad/` — Identité Visuelle Club & Application Mobile
Contient les fichiers sources du logo et de la mascotte pour l'application mobile et le club de badminton :
- `AAA.ai` : Fichier vectoriel source Adobe Illustrator.
- `WHOSBAD-03.svg` & `WHOSBAD-03.pdf` : Logos vectoriels haute définition prêts pour l'intégration mobile (React Native / iOS) et l'impression sur textile (maillots du club).
- `Gemini_Generated_Image_...png` : Visuels de concept avec fond détouré.

### 2. 🥚 `Danse Des oeufs/` — Réédition & Livret de Règles Print & Play
Travail de modernisation et de mise en page du célèbre jeu de dextérité et d'ambiance "La Danse des Œufs" :
- `la_danse_des_oeufs.docx` & `Doc1.docx` : Maquettes de règles du jeu enrichies et illustrées.
- `AAA.pdf`, `la_danse_des_oeufs.pdf` : Documents finaux prêts pour l'impression recto/verso.
- `IMG_1020.PNG` à `IMG_1026.PNG` : Illustrations originales des positions et gages avec les œufs (sous le bras, sous le menton, entre les genoux).

### 3. 🃏 `Level 8/` — Documentation & Scans de Cartes
Ressources visuelles et scans haute résolution pour l'analyse des mécaniques et des cartes du jeu de société Level 8 :
- `2025_11_12_09_59_IMG_1144.HEIC` : Cliché haute fidélité du matériel.
- `Document scanne.pdf` : Scan des règles et des cartes d'objectifs.

---

## 🏗️ Structure du Dossier

```
Design/
├── Champibad/                 # Fichiers sources vectoriels (AI, SVG, PDF) du logo Champibad
├── Danse Des oeufs/           # Maquettes et illustrations Print & Play de La Danse des Œufs
├── Level 8/                   # Scans et règles du jeu Level 8
└── README.md                  # Documentation technique
```

---

## 🤖 Guide de Reprise pour une IA

Si vous devez réutiliser ces ressources graphiques :
1. **Intégration d'Assets dans les Applications Mobiles** :
   - Pour l'application `Champibad/`, utiliser `WHOSBAD-03.svg` en le convertissant via `react-native-svg-transformer` ou en générant des icônes matricielles (1x, 2x, 3x) pour iOS et Android.
2. **Impression & Prépresse** :
   - Pour l'impression des livrets de règles de "La Danse des Œufs", exporter les fichiers PDF en profil CMJN (Fogra39 ou ISO Coated) avec une résolution minimale de 300 DPI et des traits de coupe avec fond perdu de 3 mm.
