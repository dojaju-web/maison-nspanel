# Maison NSPanel

Complément Home Assistant pour le dashboard « verre sombre » du Sonoff NSPanel 86 (480×480).

- **Rappels modifiables dans l'interface** (ex. « Sortir les poubelles » le lundi) : plus besoin de toucher au code.
- **Images météo** fournies par l'intégration (aucune copie dans `/config/www`).
- **Prévisions 7 jours** : capteur `sensor.maison_nspanel_previsions`, sans template à écrire.
- Le dashboard complet (Accueil, Lumières, Climat, Prévisions) est livré dans `dashboard/maison_dashboard.yaml`.

## Prérequis
- HACS : `button-card` et `kiosk-mode`
- Intégration **Heure et date** (capteur `sensor.time`)
- `sun.sun` (par défaut) et une entité `weather.*`

## Installation

### Avec HACS (recommandé)
[![Ouvrir dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=dojaju-web&repository=maison-nspanel&category=integration)

HACS > ⋮ > *Dépôts personnalisés* > `https://github.com/dojaju-web/maison-nspanel` (catégorie *Intégration*) > Télécharger, puis redémarrez Home Assistant.

### À la main
1. Copiez le dossier `custom_components/maison_nspanel` dans `/config/custom_components/`.
2. Redémarrez Home Assistant.
3. **Paramètres > Appareils et services > Ajouter une intégration > Maison NSPanel**, puis choisissez votre entité météo.
4. Une notification donne le bloc à ajouter dans `configuration.yaml` :

```yaml
lovelace:
  mode: storage
  dashboards:
    maison-nspanel:
      mode: yaml
      title: Maison
      icon: mdi:home
      show_in_sidebar: true
      filename: custom_components/maison_nspanel/dashboard/maison_dashboard.yaml
```
5. Redémarrez une dernière fois.

## Modifier les rappels
**Paramètres > Appareils et services > Maison NSPanel > Configurer** : ajouter, modifier ou supprimer un rappel
(texte, icône mdi, jours, plage horaire, couleur). Le changement est visible dans la minute.

## Remarques
- Les entités du dashboard (lumières, Sensibo…) sont celles de ma maison : adaptez-les en tête du fichier YAML.
- Sans l'intégration, le fichier `maison_dashboard.yaml` fonctionne seul (variable `rappels`, images dans `/config/www/meteo/`).

## Utiliser Météo-France (ou une autre météo)
1. Ajoutez l'intégration officielle **Météo-France** (Paramètres > Appareils et services). Elle crée une entité `weather.<votre_ville>`.
2. **Maison NSPanel > Configurer > Météo** : choisissez cette entité. Le dashboard (accueil, images, prévisions) la suit automatiquement, sans modifier le YAML.

## Vigilance Météo-France
L'intégration Météo-France crée un capteur par département (ex. `sensor.84_weather_alert`, activé par défaut).
Le dashboard affiche une pastille « Vigilance JAUNE / ORANGE / ROUGE » avec les phénomènes concernés (orages, vent violent…) sur l'accueil et en haut des prévisions.

**Réglage dans l'interface** : Paramètres > Appareils et services > Maison NSPanel > Configurer > *Vigilance Météo-France*
- **Afficher à partir du niveau** : jamais / jaune (défaut) / orange / rouge / toujours (même vert).
- **Capteur de vigilance** : optionnel, laissez vide pour le détecter automatiquement.

L'intégration expose le résultat dans `sensor.maison_nspanel_vigilance` (état : vert, jaune, orange, rouge).

## Style du dashboard
**Configurer > Apparence** :
- **Verre sombre** (défaut) : cartes teintées, titres en capitales italiques, photo météo en fond d'accueil.
- **Ardoise** : cartes plates et très sombres sans bordure, éclairées d'un dégradé de couleur quand elles sont actives, petits sous-titres en capitales grises, titres en minuscules, pastilles d'icône sans halo, photo météo d'accueil conservée, boutons de l'accueil en larges tuiles horizontales (icône, sous-titre, titre, pastille d'état).

Le changement s'applique après rechargement de la page du panneau.


## Publier une nouvelle version (mainteneur)
Augmentez `version` dans `custom_components/maison_nspanel/manifest.json` puis poussez sur `main` :
l'action *Release* crée seule la release `vX.Y.Z`, ce qui permet à HACS de proposer la mise à jour.

## Réglages (catégories)
**Configurer** ouvre quatre catégories :
- **Rappels** : ajouter, modifier, supprimer.
- **Météo et vigilance** : entité météo, alerte Météo-France.
- **Climatisation et qualité de l'air** : entité de climatisation (les entités liées — ventilation, alerte de filtre, capteurs d'air — sont déduites de son nom, comme `switch.<nom>_climate_react`) et affichage de la qualité de l'air. Désactivée, la tuile « Air » disparaît et les deux tuiles de température prennent toute la largeur.
- **Apparence** : style « verre sombre », « ardoise » ou « iOS » (recommandations Apple : sur l'accueil, menu flottant en verre façon barre d'onglets — Accueil, Lumières, Climat et Aspirateur si détecté — et bulles, pastilles et heure en surfaces plates ; sur les autres pages, tuiles plates gris système, couleurs de la palette iOS, états lisibles sans la couleur seule, textes ≥ 11 px).
- Style « NSPanel-Beta » : accueil avec la maison isométrique en fond (date et informations au-dessus, menu en dessous) ; inspiré du Dashboard2-Demo — cartes bleu nuit translucides teintées par couleur d'accent, titres gras sans italique, petits sous-titres en capitales espacées, en-têtes de pages assortis. La maison est la carte `diorama-card` (jour/nuit, sol sec/mouillé/neige, pluie, neige, nuages, brouillard, foudre zigzagante et volets fermés la nuit), qui suit l’entité météo choisie dans Configurer > Météo.
  Réglages (panneau Maison NSPanel > Apparence, visibles quand NSPanel-Beta est choisi) : maison animée activée ou non, rappels sous la date, effets météo (automatique, complets, allégés, aucun), volets (fermés la nuit, toujours ouverts, toujours fermés), hauteur de la maison sur un écran en hauteur et taille de l'heure. Les animations se mettent en pause quand la page est cachée.

Le dashboard est régénéré à partir de `dashboard/modele.yaml` quand l'entité de climatisation change : **rechargez ensuite la page du panneau** (Home Assistant relit désormais le fichier tout seul ; si rien ne change, utilisez ⋮ > *Actualiser* sur le tableau de bord, sans redémarrage).

## Page Éclairage personnalisable

**Éditeur visuel** : voir « Panneau de réglages » ci-dessous (onglet Éclairage).

Dans **Configurer → Éclairage**, vous pouvez :
- **Ajouter une section** (nom + lumières ou interrupteurs) ;
- **Modifier une section** : renommer, ajouter ou retirer des lumières ;
- **Supprimer des sections**.

Seules les entités `light.*` sont comptées dans « allumées » sur l'accueil ; les interrupteurs (`switch.*`) s'affichent mais ne sont pas comptés. Après modification, rechargez la page du panneau (Home Assistant relit désormais le fichier tout seul ; si rien ne change, utilisez ⋮ > *Actualiser* sur le tableau de bord, sans redémarrage).

## Page Aspirateur robot

Si un aspirateur (`vacuum.*`) est trouvé, une page **Aspirateur** et un bouton sur l'accueil apparaissent automatiquement : état, batterie, puissance d'aspiration, alerte, et commandes (démarrer, pause, base, puissance, localiser, stop). Pour choisir un autre aspirateur : **Configurer → Aspirateur robot**. Sans aspirateur, la page et le bouton sont masqués.

## Panneau de réglages

Un panneau **Maison NSPanel** apparaît dans la barre latérale de Home Assistant (administrateurs). Tous les réglages y sont regroupés en onglets, enregistrés d'un seul clic :

- **Éclairage** : sections et lumières, glisser-déposer, renommage ;
- **Rappels** : texte, icône, jours, plage horaire, couleur, activation ;
- **Météo** : entité météo, capteur de vigilance, seuil d'affichage ;
- **Climatisation** : entité Sensibo, qualité de l'air ;
- **Aspirateur** : entité et capteurs (batterie, puissance, surface, durée, alerte) — laissés vides, ils sont détectés automatiquement ;
- **Apparence** : style « verre sombre » ou « ardoise », menu de navigation en bas de l'accueil (barre d'onglets : l'onglet actif s'élargit et affiche son nom).

Le menu **Configurer** de l'intégration renvoie simplement vers ce panneau.


## Version 2.0 — Apple Design (branche `apple-design`)

Nouveau style **Apple Design** (défaut sur cette branche) appliquant les principes Apple : plaques translucides au flou net avec bord supérieur lumineux, retour visuel dès l'appui et retour amorti sans rebond, matérialisation des tuiles, police système, interlettrage adapté à la taille, respect de `prefers-reduced-motion`, `prefers-reduced-transparency` et `prefers-contrast`. Il reprend la maison animée et les réglages NSPanel-Beta ; l'option « Plaques translucides » se décoche si l'écran du NSPanel rame. Les autres styles restent disponibles. Cette branche ne publie pas de release HACS : installer en copiant `custom_components/maison_nspanel` ou via HACS en choisissant la branche.

### Page « Sapin » (Govee)

Une page **Sapin** (tuile sur l'accueil, onglet du menu) apparaît dès qu'une lumière dont le nom contient *sapin, noël, christmas…* est trouvée, ou choisie dans Configurer → Sapin. Elle propose : allumer/éteindre, luminosité, scène Govee (et réapplication), mode musique, effet musical et sensibilité. Les commandes sont déduites de l'appareil Govee de la lumière ; celles qui n'existent pas sont masquées. Le sapin est un rendu 3D (images `meteo/sapin/`) : allumé, sa guirlande de 130 LED colorées clignote une à une (plus vite en mode musique) ; les positions des LED ont été détectées en comparant l'image éteinte et l'image allumée (`tools/sapin_leds.py`).
