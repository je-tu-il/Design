# Silence S01 · V3 à glissière

Téléphone en paysage sous le compteur. Il descend par le haut dans un
berceau bordé sur trois côtés. Une traverse ferme l’entrée sur toute
la largeur et sa lèvre retient le haut de la coque côté écran.
Les colliers, bras, vis et écrous sont imprimés. Les garnitures souples
des colliers sont des pièces imprimées en TPU.

## Essayer d’abord le petit plateau

Ouvrir `S01_V3_plateau_essai.3mf` dans Bambu Studio. Il comprend une
section de la glissière, une vis de 31 mm, un écrou et une cale de dos
de 2 mm à présenter sur la coque. Imprimer à 100 %, en millimètres.

La coque annoncée mesure environ **150 × 80 × 17 mm**, boutons inclus.
Le passage du berceau mesure **151,3 × 81,5 mm**, et il y a **18,3 mm**
entre le plan d’appui arrière et le dessous des lèvres. Faire passer le
téléphone sur toute sa largeur dans le gabarit, avec la coque. Vérifier
en particulier le bloc photo et les boutons en faisant défiler la coque.
Vérifier aussi que la vis s’engage dans l’écrou à la main sur au moins
trois tours complets.

## Imprimer les pièces

| Modèle | Quantité à imprimer |
|---|---:|
| 01 Berceau et 02 Traverse haute | 1 chacun |
| 03 Collier gauche et 04 Collier droit | 1 chacun |
| 05 Chapeau de collier | 2 |
| 06 Bras indexé | 2 si un bras suffit de chaque côté, sinon 4 |
| 07 Équerre 90° | À ajouter selon l’orientation des pattes de rétro |
| 08 Écrou molette et 09 Vis imprimée | Selon les assemblages ci-dessous |
| Cales et garnitures | Selon l’ajustement |

Le plateau `S01_V3_plateau_coque.3mf` regroupe le berceau et la traverse.
En STL, garder l’orientation d’export. Les gorges des colliers sont vers
le haut et les vis se posent sur leur tête. Prévoir des supports locaux
sous les lèvres du berceau et dans les passages horizontaux concernés,
selon l’aperçu du trancheur. Nettoyer ces surfaces avant les essais.
Pour ce prototype, privilégier un matériau rigide de type PETG pour les
pièces et les vis, et du TPU pour les garnitures et les cales latérales.

## Régler le maintien du téléphone

1. Glisser la coque dans le berceau depuis le haut, côté écran vers les
   lèvres. Les deux longues lèvres latérales et celle du bas empêchent
   la sortie vers l’avant. Le dos ajouré laisse de la place au bloc photo.
   L’évidement intérieur en haut et en bas dégage les boutons loin des
   coins. Vérifier leur course sur le téléphone avant de poser les cales.
2. Reprendre le jeu en profondeur avec une **cale de dos de 1 à 4 mm**,
   emboîtée dans les deux logements de la traverse centrale. Choisir
   l’épaisseur qui laisse coulisser la coque avec une légère résistance.
   Si nécessaire, glisser **une cale latérale en L de 0,6 mm** le long
   d’un rail. Les cales plus épaisses servent si la cote réelle est plus
   faible que la mesure approximative.
3. Présenter la traverse haute en face du berceau et la plaquer vers
   l’arrière par ses deux oreilles. Elle se centre autour des parois.
   Une vis imprimée de **43 mm** traverse les trous centraux, avec une
   molette-écrou côté arrière. Serrer à la main. Si la coque peut encore
   monter et descendre, ajouter aux extrémités de la traverse ses **deux
   cales hautes de 1 ou 1,5 mm**, dans les logements qui font face au
   téléphone. Choisir l’épaisseur en laissant la traverse se plaquer
   sans précharger les boutons.
4. Pour retirer le téléphone, dévisser la molette en tenant la vis,
   retirer la traverse et faire coulisser le téléphone vers le haut.
   En position fermée, vérifier que les quatre bords retiennent la coque
   et que la traverse reste serrée.

## Monter sur les deux rétros

1. Monter une patte de chaque côté, pointée vers le milieu du guidon,
   avec son chapeau et deux fixations imprimées par rétro. La gorge
   reprend le profil de l’essai à 42 couches. Insérer dans chaque gorge
   une garniture TPU imprimée. Essayer **1,5 mm par moitié** pour une tige
   proche de 8 mm. Choisir parmi les trois épaisseurs pour serrer la tige
   en gardant un léger jour entre les deux faces du collier.
2. Relier la patte gauche à l’oreille gauche du berceau et la patte droite
   à l’oreille droite. Chaque bras a des trous tous les **30 mm**. Pour
   allonger, superposer deux bras tête-bêche et les réunir par **deux
   fixations** espacées d’au moins 30 mm. Les portées théoriques d’axe
   à axe sont de **30, 60, 90 ou 120 mm** avec un bras et de **90 à
   210 mm par pas de 30** avec deux bras assemblés. Faire pivoter les
   bras à vide pour les présenter. Les équerres permettent de réorienter
   l’axe de fixation lorsque la géométrie du scooter le demande.
   Les faces d’appui doivent porter à plat, sans forcer les bras.
3. Prendre une vis de **31 mm** pour fermer un collier avec un écrou.
   Utiliser **37 mm** pour les assemblages bras/patte ou bras/berceau.
   Un empilement de deux bras prend une vis de **37 mm** avec un écrou.
   Pour un contre-écrou imprimé, choisir **43 mm** sur les colliers et
   **49 mm** sur deux bras ou bras/berceau. Vérifier que chaque écrou
   prend plusieurs filets et que les extrémités ne touchent pas le
   carénage. La longueur indiquée se mesure sous la tête.
4. Positionner le berceau sous le compteur en le laissant assez avancé
   côté conducteur pour que la coque puisse monter d’environ **82 mm**
   le long de la glissière avant de sortir. Vérifier avec un lest, scooter
   à l’arrêt, que le berceau et la visserie dégagent compteur, câbles,
   leviers et carénages au braquage complet, et que ni les colliers ni
   les bras ne glissent. Effectuer ces essais à l’arrêt. La tenue des
   pièces imprimées en circulation reste à valider.

## Adapter une cote après le gabarit

Le générateur livré fonctionne avec Node.js. Il recrée les STL avec
les dimensions mesurées de la coque, dans l’ordre longueur, largeur,
épaisseur en mm. Le jeu nominal du passage s’ajoute automatiquement.

```powershell
node .\Generer_V3.cjs .\S01_coque_ajustee 150 80 17
```
