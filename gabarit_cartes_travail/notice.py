from math import atan
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "kit"
INK = "#14292D"
TEAL = "#006C69"
MUTED = "#425659"
LIGHT = "#E9F3F1"
BORDER = "#C9DAD8"
ORANGE = "#AA4B16"
W, H = A4
for name, file in (("Notice", "arial.ttf"), ("NoticeBold", "arialbd.ttf")):
    registerFont(TTFont(name, str(Path("C:/Windows/Fonts") / file)))
c = canvas.Canvas(str(KIT / "Notice_de_montage_et_reglage.pdf"), pagesize=A4,
                  initialFontName="Notice")
c.setTitle("Gabarit de coupe biaise pour cartes")


def label(x, y, msg, size=10, color=INK, weight=False):
    c.setFont("NoticeBold" if weight else "Notice", size)
    c.setFillColor(colors.HexColor(color))
    c.drawString(x, H - y, msg)


def paragraph(x, y, msg, width, size=10.4, color=INK, leading=14.4):
    line = ""
    for word in msg.split():
        candidate = f"{line} {word}".strip()
        if stringWidth(candidate, "Notice", size) > width:
            label(x, y, line, size, color)
            y += leading
            line = word
        else:
            line = candidate
    if line:
        label(x, y, line, size, color)
    return y + leading


def box(x, y, width, height, fill, outline=None, radius=0):
    c.setFillColor(colors.HexColor(fill))
    c.setStrokeColor(colors.HexColor(outline or fill))
    c.roundRect(x, H - y - height, width, height, radius, fill=1, stroke=bool(outline))


def line(x1, y1, x2, y2, color=BORDER, width=0.75, dash=None):
    c.setDash(dash or [])
    c.setStrokeColor(colors.HexColor(color))
    c.setLineWidth(width)
    c.line(x1, H - y1, x2, H - y2)
    c.setDash()


def poly(points, stroke=INK, fill=None, width=0.9):
    c.setStrokeColor(colors.HexColor(stroke))
    c.setLineWidth(width)
    if fill:
        c.setFillColor(colors.HexColor(fill))
    p = c.beginPath()
    p.moveTo(points[0][0], H - points[0][1])
    for x, y in points[1:]:
        p.lineTo(x, H - y)
    p.close()
    c.drawPath(p, stroke=1, fill=bool(fill))


def badge(x, y, number):
    c.setFillColor(colors.HexColor(TEAL))
    c.circle(x, H - y, 8, stroke=0, fill=1)
    label(x - 2.45, y + 3.0, str(number), 9, "#FFFFFF", True)


def head(title, subtitle, number):
    label(37, 38, "GABARIT DE COUPE POUR CARTES", 10, TEAL, True)
    label(37, 75, title, 29, INK, True)
    label(38, 96, subtitle, 10.5, MUTED)
    line(37, 799, 558, 799)
    label(37, 816, "GABARIT DE COUPE BIAISE", 8, MUTED, True)
    label(531, 816, f"{number} / 2", 8, MUTED)


def step(y, number, title, description):
    badge(46, y - 3, number)
    label(64, y, title, 10.9, INK, True)
    return paragraph(64, y + 15, description, 493, size=10.15, leading=13.4)


head("Montage du gabarit", "Socle de 136 × 112 mm  •  Cartes de 54 à 66 mm de large et de 80 à 92 mm de long", 1)
box(37, 119, 521, 309, "#F6F9F8", BORDER, 12)
label(53, 141, "VUE DU DESSUS", 9, TEAL, True)
scale, x0, y0 = 2.10, 71, 394
X, Y = lambda x: x0 + scale*x, lambda y: y0 - scale*y


def plan_box(x1, y1, x2, y2, fill, outline=None, radius=0):
    box(X(x1), Y(y2), scale*(x2 - x1), scale*(y2 - y1), fill, outline, radius)


plan_box(0, 0, 136, 112, "#DBE5E4", "#A6BDBA", 4)
poly([(X(x), Y(y)) for x, y in ((14,12),(122,12),(122,91),(14,91),(14,74),
                                  (26,74),(26,62),(14,62))], "#B8CAC7", "#F7F8F4")
plan_box(26, 21.7, 114, 84.7, "#FFF4DA", "#C29652", 6)
plan_box(21, 63, 26, 73, "#65948F", "#477873", 1)
plan_box(-7, 22, 143, 49, "#A0B3B9", "#667F87", 1)
for x in (5, 122):
    plan_box(x, 16, x+9, 22, "#65948F", "#477873", 1)
plan_box(3, 30, 133, 42, "#1B5556", None, 2)
for x in (3, 121):
    plan_box(x, 42, x+12, 86, "#1B5556", None, 2)
for x in (7.5, 128.5):
    plan_box(x-2.8, 61.5, x+2.8, 66.5, "#E4F5F0", None, 3)
for x in (36, 100):
    plan_box(x-7, 94, x+7, 109, "#65948F", "#477873", 2)
    plan_box(x-1, 89, x+1, 114, "#46636A")
    plan_box(x-2.7, 84.3, x+2.7, 88.6, "#46636A", None, 1)
    plan_box(x-3.1, 112, x+3.1, 115, "#46636A", None, 1)
line(X(19), Y(22), X(119.8), Y(22), ORANGE, 1.85, [4, 2])
line(X(21), Y(15), X(117), Y(15), ORANGE)
line(X(117), Y(15), X(114), Y(13.3), ORANGE)
line(X(117), Y(15), X(114), Y(16.7), ORANGE)
for x, y, n in ((83,105,1),(67,36,2),(20,53,3),(91,9,4)):
    badge(X(x), Y(y), n)
label(X(48), Y(66), "CARTE", 10, "#7D501D", True)
legend = [(1, "Vis de réglage", "Un réglage par extrémité."),
          (2, "Presse-règle", "Appuie sur la règle en acier."),
          (3, "Butée de longueur", "Aligne le petit côté."),
          (4, "Trajet de coupe", "La lame longe l’acier.")]
for i, (n, title, copy) in enumerate(legend):
    y = 173 + i*51
    badge(403, y-3, n)
    label(419, y, title, 9.6, INK, True)
    paragraph(419, y+13, copy, 123, size=8.5, color=MUTED, leading=11)
label(53, 415, "Le bord à couper se trouve du côté ouvert du socle.", 8.8, MUTED)

label(37, 456, "Impression et quincaillerie", 15, INK, True)
paragraph(37, 477, "Imprimer le plateau 3MF ou les 4 STL à 100 %, avec 2 patins. PLA ou PETG, couches de 0,20 mm, 4 parois, 30 % de remplissage. Conserver l’orientation fournie. Les deux petits passages de vis du socle se pontent sans supports.", 520)
paragraph(37, 524, "Prévoir une règle plate en acier de 150 mm ou plus (largeur 22 à 32 mm), un cutter de précision, du bristol dense de 0,8 à 1,0 mm et du ruban adhésif. Visserie M4 au pas de 0,7 mm : 2 vis de 40 mm filetées jusqu’à la tête, 4 écrous hexagonaux, 2 vis de 25 mm à tête hexagonale, 2 rondelles et 2 écrous papillon.", 520)

label(37, 595, "Assemblage", 15, INK, True)
step(619, 1, "Monter les butées", "Glisser un écrou M4 dans chaque logement ouvert au-dessus du socle. Visser les M4 × 40 depuis l’arrière, avec un contre-écrou à l’extérieur. Visser un patin sur chaque pointe côté carte jusqu’au fond du trou borgne, sans forcer.")
step(678, 2, "Installer le fond et le presse-règle", "Découper le bristol avec le patron de la page 2. Le fixer bien à plat. Engager les vis M4 × 25 sous le socle. Retourner le presse-règle, patins d’appui vers le bas et talons à l’arrière, puis ajouter les rondelles et les écrous papillon.")
step(737, 3, "Poser la règle", "Glisser la règle sous le presse-règle. Plaquer son bord de coupe contre les deux petits taquets à l’avant du socle. Le métal doit couvrir les deux zones d’appui du presse-règle.")
c.showPage()

head("Réglage et coupe", "Réglage de départ sur une carte test  •  Un quart de tour déplace une butée de 0,175 mm", 2)
step(130, 1, "Trouver le zéro pour ton paquet", "Soulever le presse-règle et retirer la règle. Poser la cale zéro sur le bristol, avec ses deux oreilles plaquées contre les taquets de la règle. Poser une carte contre la cale et contre la butée de longueur. Avancer les deux vis jusqu’au contact des patins, sans pousser la carte.")
step(193, 2, "Donner le biais", "Retirer la carte et la cale zéro. Avancer les deux vis d’un quart de tour, puis avancer celle de droite d’un quart de tour supplémentaire. Maintenir chaque vis en place en serrant son contre-écrou. Sur une carte de 88 mm, ce départ vise environ 0,15 mm d’un bout et 0,39 mm de l’autre.")
step(256, 3, "Couper une carte à la fois", "Remettre la règle contre les taquets. Glisser une carte sous la règle, jusqu’aux deux patins et à la butée de longueur. Serrer légèrement les deux papillons. Longer l’acier avec le cutter tenu droit, en passes légères, sur le bristol. Desserrer, retirer la carte et garder la même orientation pour le reste du paquet.")
box(37, 317, 521, 60, LIGHT, None, 8)
label(50, 336, "Vérifier sur deux cartes", 10, TEAL, True)
paragraph(50, 352, "Compare les extrémités au pied à coulisse et empile les deux cartes pour vérifier la répétabilité. Avance les deux vis de la même quantité pour retirer davantage de matière.", 495, size=9.6, leading=12.3)

label(37, 408, "Patron du bristol de coupe", 15, INK, True)
paragraph(37, 427, "Imprimer cette page en taille réelle (100 %). Mesurer le trait de 50 mm avant de découper. Sur le socle, l’encoche épouse la butée de carte et le bord marqué « AVANT » va vers le cutter.", 520, size=10)
T_X, T_Y = 136, 709
shape = [(0,0),(108,0),(108,79),(0,79),(0,62),(12,62),(12,50),(0,50)]
poly([(T_X+x*mm, T_Y-y*mm) for x, y in shape], INK)
label(T_X + 69, T_Y - 162, "BRISTOL 0,8 À 1,0 MM", 11, MUTED, True)
label(T_X + 89, T_Y - 144, "108 × 79 mm", 9, MUTED)
label(T_X + 135, T_Y - 12, "AVANT", 9, MUTED, True)
line(T_X + 29*mm, 736, T_X + 79*mm, 736, INK, 0.8)
for mark in (29, 79):
    line(T_X + mark*mm, 732, T_X + mark*mm, 740, INK)
label(T_X + 48.5*mm, 753, "50 mm", 9, INK, True)
label(37, 778, "Remplacer le bristol dès qu’une rainure de coupe se creuse.", 9, MUTED)
c.showPage()
c.save()


# Check the fence geometry and spindle travel at the ends of the stated format range.
lead = 0.7
offset_1, offset_2 = lead / 4, lead / 2
gradient = (offset_2 - offset_1) / (100 - 36)
for length in (80, 88, 92):
    for width in (54, 66):
        origin, end = 26, 26 + length
        left = offset_1 + (origin - 36) * gradient
        right = offset_1 + (end - 36) * gradient
        assert 0.1 < left < right < 0.45
        assert 14 < 19 < origin < 36 < 100 < end < 120 < 122
        assert 22 + width - offset_2 + 40 - 2 >= 109 + 3.2 + 1
        assert 22 + width < 94
        assert 8.5 > 5 + 1.0 + 0.4 + 1.5
print(f"Biais nominal sur 88 mm : {gradient * 88:.3f} mm de différence; "
      f"{atan(gradient) * 180 / 3.14159265:.3f} degré")

archive_file = ROOT.parent / "Gabarit_cartes_biseautees.zip"
with ZipFile(archive_file, "w", ZIP_DEFLATED) as archive:
    for file in sorted(KIT.iterdir()):
        if file.suffix in {".stl", ".3mf", ".pdf"}:
            archive.write(file, file.name)
with ZipFile(archive_file) as archive:
    assert archive.testzip() is None
    assert len(archive.namelist()) == 6
    print(archive.namelist())
