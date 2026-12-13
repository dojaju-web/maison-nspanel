"""Génère le dashboard (maison_dashboard.yaml) à partir du modèle et des réglages.

Le modèle contient des repères (__SECTIONS__, __LIGHTS_JS__ …) remplacés par :
- les sections d'éclairage choisies dans Configurer,
- l'entité de climatisation choisie (préfixe d'entités Sensibo).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

DEFAULT_CLIMATE = "climate.sejour_climatisation"
DEFAULT_PREFIX = "sejour_climatisation"  # préfixe commun aux entités Sensibo du modèle

FRAGMENTS = {
    "__VAC_NAV__": "aspirateur_nav.yaml",
    "__VAC_NAVB__": "aspirateur_navb.yaml",
    "__VAC_PAGE__": "aspirateur_page.yaml",
}
# Page « Sapin » (Govee) : fragments injectés seulement si un sapin est détecté ou choisi
FRAGMENTS_SAPIN = {
    "__SAPIN_NAV__": "sapin_nav.yaml",
    "__SAPIN_PAGE__": "sapin_page.yaml",
}
SAPIN_KEYS = {"light": "__SAPIN_LIGHT__", "scene": "__SAPIN_SCENE__", "diy": "__SAPIN_DIY__", "music": "__SAPIN_MUSIC__", "effect": "__SAPIN_EFFECT__", "sens": "__SAPIN_SENS__", "refresh": "__SAPIN_REFRESH__"}
# Capteurs facultatifs de l'aspirateur : clé de réglage -> repère du modèle
VAC_SENSORS = {
    "vac_battery": "__VAC_BATTERY__",
    "vac_fan": "__VAC_FAN__",
    "vac_area": "__VAC_AREA__",
    "vac_time": "__VAC_TIME__",
    "vac_alert": "__VAC_ALERT__",
    "vac_mode": "__VAC_MODE__",
    "vac_water": "__VAC_WATER__",
    "vac_drain": "__VAC_DRAIN__",
    "vac_status": "__VAC_STATUS__",
}

MENU_TABS = (
    ("accueil", "Accueil", "mdi:home"),
    ("lumieres", "Lumières", "mdi:lightbulb-group"),
    ("climat", "Climat", "mdi:air-conditioner"),
    ("aspirateur", "Aspirateur", "mdi:robot-vacuum"),
    ("sapin", "Sapin", "mdi:pine-tree"),
)
_STY = "states['sensor.maison_nspanel_rappels']"
_LIQ = f"({_STY} && {_STY}.attributes.style === 'liquid')"
# Reflets « Liquid Glass » : verre dépoli, bord clair et lueur interne
LG_BLUR = "blur(12px) saturate(1.6)"
LG_EDGE = "0 8px 24px rgba(0,0,0,.40)"
LG_ACCENT = "64,156,255"



_WX = "(states['sensor.maison_nspanel_previsions'] && states['sensor.maison_nspanel_previsions'].attributes.weather_entity) || 'weather.forecast_maison'"


def _tab_color(path: str, vacuum: str | None) -> str:
    """Expression JS : couleur « R,V,B » de l'état de l'élément, ou null s'il est inactif."""
    if path == "accueil":
        return "'0,145,255'"
    if path == "lumieres":
        return "([__LIGHTS_JS__].some(i => states[i] && states[i].state === 'on') ? '255,214,0' : null)"
    if path == "climat":
        return ("((states['climate.sejour_climatisation'] && ({cool:'60,211,254',heat:'255,146,48',dry:'0,218,195',"
                "fan_only:'142,142,147',heat_cool:'48,209,88',auto:'48,209,88'})[states['climate.sejour_climatisation'].state]) || null)")
    if path == "sapin":
        return "((states['__SAPIN_LIGHT__'] && states['__SAPIN_LIGHT__'].state === 'on') ? '74,222,128' : null)"
    if path == "aspirateur":
        return (f"((states['{vacuum}'] && ({{cleaning:'60,211,254',returning:'109,124,255',paused:'255,214,0',"
                f"error:'255,66,69'}})[states['{vacuum}'].state]) || null)")
    return (f"((states[{_WX}] && ({{sunny:'251,191,36',partlycloudy:'251,191,36',rainy:'96,165,250',pouring:'96,165,250',"
            "lightning:'96,165,250','lightning-rainy':'96,165,250',snowy:'125,211,252'})[states[" + _WX + "].state]) ? "
            "({sunny:'251,191,36',partlycloudy:'251,191,36',rainy:'96,165,250',pouring:'96,165,250',lightning:'96,165,250',"
            "'lightning-rainy':'96,165,250',snowy:'125,211,252'})[states[" + _WX + "].state] : null)")


def _tab_rgb(path: str, vacuum: str | None) -> str:
    return f"\"[[[ const r = {_tab_color(path, vacuum)}; return r ? 'rgb(' + r + ')' : 'rgb(255,255,255)' ]]]\""



def gen_menu(has_vacuum: bool, active: str = "accueil", vacuum: str | None = None, has_sapin: bool = False) -> tuple[str, str]:
    """Menu flottant « Liquid Glass » (barre d'onglets iOS) pour l'accueil.

    Renvoie (champ personnalisé, style de zone), à l'indentation zéro. La barre flotte
    au-dessus du contenu (position absolue), n'apparaît que dans le thème Liquid Glass,
    et ne compte que des onglets de navigation à libellé court (aucun n'est masqué).
    """
    tabs = [t for t in MENU_TABS if (has_vacuum or t[0] != "aspirateur") and (has_sapin or t[0] != "sapin")]
    ids = [f"t{i}" for i in range(len(tabs))]
    out = [
        "menu:",
        "  card:",
        "    type: custom:button-card",
        "    show_icon: false",
        "    show_name: false",
        "    show_label: false",
        "    triggers_update: [sensor.maison_nspanel_rappels]",
        "    custom_fields:",
    ]
    for (path, name, icon), tid in zip(tabs, ids):
        on = path == active
        out += [
            f"      {tid}:",
            "        card:",
            "          type: custom:button-card",
            f"          icon: {icon}",
            "          show_icon: true",
            "          show_name: true",
            f"          name: {name}",
            "          tap_action:",
            "            action: navigate",
            f"            navigation_path: \"[[[ return '/' + window.location.pathname.split('/')[1] + '/{path}'; ]]]\"",
            "          styles:",
            "            grid:",
            "              - grid-template-areas: '\"i\" \"n\"'",
            "              - grid-template-rows: 30px auto",
            "              - justify-items: center",
            "              - align-content: center",
            "              - row-gap: 2px",
            "            card:",
            "              - height: 64px",
            "              - padding: 0",
            "              - border-radius: 34px",
            f"              - background: {'rgba(28,28,30,.85)' if on else 'transparent'}",
            f"              - border: {'1px solid transparent'}",
            f"              - box-shadow: {'none'}",
            "            img_cell:",
            "              - width: 30px",
            "              - height: 30px",
            "              - margin: 0",
            "              - overflow: visible",
            "            icon:",
            "              - width: 30px",
            "              - height: 30px",
            f"              - color: {_tab_rgb(path, vacuum)}",
            "            name:",
            "              - font-family: \"-apple-system,'SF Pro Text','Inter',Roboto,sans-serif\"",
            "              - font-size: 12px",
            "              - font-weight: 500",
            "              - letter-spacing: .1px",
            f"              - color: {_tab_rgb(path, vacuum)}",
            "              - white-space: nowrap",
        ]
    out += [
        "    styles:",
        "      grid:",
        f"        - grid-template-areas: '\"{' '.join(ids)}\"'",
        f"        - grid-template-columns: repeat({len(tabs)}, 1fr)",
        "        - column-gap: 2px",
        "        - align-items: stretch",
        "      card:",
        "        - padding: 4px",
        "        - border-radius: 38px",
        "        - background: linear-gradient(180deg, rgba(58,58,60,.74), rgba(44,44,46,.74))",
        f"        - backdrop-filter: {LG_BLUR}",
        f"        - -webkit-backdrop-filter: {LG_BLUR}",
                "        - border: 1px solid",
        "        - border-color: rgba(255,255,255,.30) rgba(255,255,255,.10) rgba(255,255,255,.10) rgba(255,255,255,.30)",
        f"        - box-shadow: {LG_EDGE}",
        "      custom_fields:",
    ]
    for tid in ids:
        out += [f"        {tid}:", "          - grid-area: " + tid, "          - width: 100%"]
    style = [
        "menu:",
        "  - position: absolute",
        "  - left: 14px",
        "  - right: 14px",
        "  - bottom: 16px",
        "  - z-index: 5",
        f"  - display: \"[[[ return {_LIQ} ? 'block' : 'none' ]]]\"",
    ]
    return "\n".join(out) + "\n", "\n".join(style) + "\n"


FAN_TAP_SELECT = """tap_action:
  action: perform-action
  perform_action: select.select_next
  target:
    entity_id: {sel}
  data:
    cycle: true
"""
FAN_TAP_VACUUM = """tap_action:
  action: perform-action
  perform_action: vacuum.set_fan_speed
  target:
    entity_id: {vac}
  data:
    fan_speed: >
      [[[
        const list = entity.attributes.fan_speed_list || [];
        if (!list.length) return entity.attributes.fan_speed;
        const i = list.indexOf(entity.attributes.fan_speed);
        return list[(i + 1) % list.length];
      ]]]
"""

MODELE = "modele.yaml"
CIBLE = "maison_dashboard.yaml"

# Sections d'éclairage proposées au départ (modifiables dans Configurer)
DEFAULT_SECTIONS: list[dict[str, Any]] = [
    {
        "nom": "SÉJOUR",
        "lumieres": [
            {"entity": "switch.outlet_1", "nom": "Interrupteur Cuisine", "icone": "mdi:light-switch", "couleur": "45,212,191"},
            {"entity": "light.sejour_cuisine", "nom": "Lampe Cuisine", "icone": "mdi:ceiling-light"},
            {"entity": "light.sejour_mur_tv", "nom": "Mur TV", "icone": "mdi:ceiling-light"},
            {"entity": "light.sejour_mur_sdb", "nom": "Mur Salle de bain", "icone": "mdi:ceiling-light"},
        ],
    },
    {
        "nom": "JARDIN",
        "lumieres": [
            {"entity": "light.jardin_jardin", "nom": "Lampes Jardin", "icone": "mdi:outdoor-lamp", "couleur": "74,222,128"},
        ],
    },
]


def prefix_of(entity_id: str | None) -> str:
    """« climate.salon_clim » -> « salon_clim »."""
    if not entity_id or "." not in entity_id:
        return DEFAULT_PREFIX
    return entity_id.split(".", 1)[1]


def normalize_sections(sections: Any) -> list[dict[str, Any]]:
    """Nettoie la liste de sections ; None -> sections par défaut."""
    if sections is None:
        sections = DEFAULT_SECTIONS
    out = []
    for sec in sections:
        nom = str(sec.get("nom", "")).strip()
        lumieres = []
        seen = set()
        for lum in sec.get("lumieres", []):
            if isinstance(lum, str):
                lum = {"entity": lum}
            ent = str(lum.get("entity", "")).strip()
            if "." not in ent or ent in seen:
                continue
            seen.add(ent)
            lumieres.append({k: v for k, v in lum.items() if v not in (None, "")} | {"entity": ent})
        out.append({"nom": nom, "lumieres": lumieres})
    return out


def all_entities(sections: list[dict[str, Any]]) -> list[str]:
    """Toutes les entités des sections (sans doublon, ordre conservé)."""
    seen: dict[str, None] = {}
    for sec in sections:
        for lum in sec["lumieres"]:
            seen.setdefault(lum["entity"], None)
    return list(seen)


def light_entities(sections: list[dict[str, Any]]) -> list[str]:
    """Seulement les lumières (domaine light) : les interrupteurs ne sont pas comptés."""
    return [e for e in all_entities(sections) if e.startswith("light.")]


def _q(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def gen_sections(sections: list[dict[str, Any]], indent: int = 10) -> str:
    """YAML des sections (titre + grille de tuiles) pour la page Éclairage."""
    pad = " " * indent
    out: list[str] = []
    for sec in sections:
        out += [
            f"{pad}- type: custom:button-card",
            f"{pad}  template: section_title",
            f"{pad}  variables:",
            f"{pad}    text: {_q(sec['nom'].upper())}",
            "",
        ]
        if not sec["lumieres"]:
            continue
        cols = 2 if len(sec["lumieres"]) > 1 else 1
        out += [f"{pad}- type: grid", f"{pad}  columns: {cols}", f"{pad}  square: false", f"{pad}  cards:"]
        for lum in sec["lumieres"]:
            out += [
                f"{pad}    - type: custom:button-card",
                f"{pad}      template: tile_light",
                f"{pad}      entity: {lum['entity']}",
            ]
            if lum.get("nom"):
                out.append(f"{pad}      name: {_q(str(lum['nom']))}")
            if lum.get("icone"):
                out.append(f"{pad}      icon: {_q(str(lum['icone']))}")
            if lum.get("couleur"):
                out += [f"{pad}      variables:", f"{pad}        rgb: {_q(str(lum['couleur']))}"]
        out.append("")
    return "\n".join(out).lstrip(" ").rstrip("\n")


def _inject(text: str, token: str, block: str) -> str:
    """Remplace la ligne du repère par le bloc, indenté comme le repère (ou la supprime)."""

    def repl(m: re.Match) -> str:
        if not block.strip():
            return ""
        pad = m.group("pad")
        return "\n".join(pad + ln if ln.strip() else ln for ln in block.rstrip("\n").split("\n")) + "\n"

    return re.sub(rf"^(?P<pad>[ ]*){re.escape(token)}[ ]*\n", repl, text, flags=re.M)


def render(
    text: str,
    climate_entity: str | None = None,
    sections: Any = None,
    vacuum: str | None = None,
    fragments: dict[str, str] | None = None,
    vac_cfg: dict[str, str] | None = None,
    theme: str | None = None,
    sapin: dict[str, str] | None = None,
) -> str:
    """Remplace les repères du modèle, puis le préfixe d'entités de climatisation.

    Avec `theme`, le style choisi est écrit en dur dans les gabarits JavaScript : la première image
    affichée est directement la bonne (plus de style par défaut qui se corrige une fois le capteur lu,
    et ~700 lectures du capteur en moins à chaque rafraîchissement d'une carte).
    """
    secs = normalize_sections(sections)
    lights = light_entities(secs)
    trig = all_entities(secs) or ["sun.sun"]
    if vacuum:
        cfg = vac_cfg or {}
        for token, block in (fragments or {}).items():
            text = _inject(text, token, block)
        fan = cfg.get("vac_fan")
        text = _inject(text, "__VAC_FAN_TAP__", FAN_TAP_SELECT.format(sel=fan) if fan else FAN_TAP_VACUUM.format(vac=vacuum))
        ids = [vacuum] + [cfg[k] for k in VAC_SENSORS if cfg.get(k)]
        text = text.replace("__VAC_TRIG__", ", ".join(json.dumps(e) for e in dict.fromkeys(ids)))
        for key, token in VAC_SENSORS.items():
            text = text.replace(token, str(cfg.get(key) or ""))
        text = text.replace("__VACUUM__", vacuum)
    else:
        for token in FRAGMENTS:
            text = _inject(text, token, "")
    sap = sapin if sapin and sapin.get("light") else None
    for token in FRAGMENTS_SAPIN:
        text = _inject(text, token, (fragments or {}).get(token, "") if sap else "")
    if sap:
        text = text.replace("__SAPIN_TRIG__", ", ".join(json.dumps(e) for e in dict.fromkeys(v for v in sap.values() if v)))
    text = text.replace("__NAVCOLS__", str(2 + bool(vacuum) + bool(sap)))
    field, style = gen_menu(bool(vacuum), vacuum=vacuum, has_sapin=bool(sap))
    text = _inject(text, "__MENU__", field)
    text = _inject(text, "__MENU_STYLE__", style)
    pages = ["lumieres", "climat", "previsions"] + (["aspirateur"] if vacuum else []) + (["sapin"] if sap else [])
    text = text.replace("__WARM_PAGES__", json.dumps(pages))
    text = text.replace("__SECTIONS__", gen_sections(secs))
    text = text.replace("__LIGHTS_IDS__", json.dumps(lights))
    text = text.replace("__LIGHTS_TRIG__", json.dumps(trig))
    text = text.replace("__LIGHTS_JSQ__", ", ".join(f"''{e}''" for e in lights))
    text = text.replace("__LIGHTS_JS__", ", ".join(f"'{e}'" for e in lights))
    if sap:
        for key, token in SAPIN_KEYS.items():
            text = text.replace(token, str(sap.get(key) or ""))
    text = text.replace(DEFAULT_PREFIX, prefix_of(climate_entity))
    return bake_style(text, theme) if theme else text


_STYLE_READS = (
    # lecture dans un gabarit entre guillemets doublés (chaîne YAML entre apostrophes), puis forme courante, puis variable « a »
    (re.compile(r"states\[''sensor\.maison_nspanel_rappels''\]\.attributes\.style"), "''{s}''"),
    (re.compile(r"states\['sensor\.maison_nspanel_rappels'\]\.attributes\.style"), "'{s}'"),
    (re.compile(r"\ba\.style\b"), "'{s}'"),
)


def bake_style(text: str, style: str) -> str:
    """Remplace les lectures de l'attribut « style » du capteur par la valeur choisie."""
    for pat, tpl in _STYLE_READS:
        text = pat.sub(tpl.format(s=style), text)
    return text


def sync(
    folder: Path,
    climate_entity: str | None,
    sections: Any = None,
    vacuum: str | None = None,
    vac_cfg: dict[str, str] | None = None,
    style: str | None = None,
    sapin: dict[str, str] | None = None,
) -> bool:
    """Écrit maison_dashboard.yaml si son contenu doit changer. True si réécrit."""
    modele = folder / MODELE
    cible = folder / CIBLE
    if not modele.exists():
        return False
    fragments = {}
    if vacuum:
        for token, name in FRAGMENTS.items():
            f = folder / name
            fragments[token] = f.read_text(encoding="utf-8") if f.exists() else ""
    if sapin and sapin.get("light"):
        for token, name in FRAGMENTS_SAPIN.items():
            f = folder / name
            fragments[token] = f.read_text(encoding="utf-8") if f.exists() else ""
    new = render(modele.read_text(encoding="utf-8"), climate_entity, sections, vacuum, fragments, vac_cfg, style, sapin)
    if cible.exists() and cible.read_text(encoding="utf-8") == new:
        return False
    cible.write_text(new, encoding="utf-8")
    return True
