"""Maison NSPanel : rappels modifiables, prévisions 7 jours et images météo."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant

from .const import CONF_CLIMATE, CONF_SAPIN, CONF_SECTIONS, CONF_STYLE, CONF_VAC_SENSORS, CONF_VACUUM, DEFAULT_STYLE, DOMAIN, STATIC_URL
from .dashboard import sync
from .panel import async_refresh_lovelace, async_register_panel, async_unregister_panel
from .vacuum import pick

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor"]


async def _async_register_images(hass: HomeAssistant) -> None:
    """Sert les images météo du dossier « meteo » à /maison_nspanel/meteo/."""
    store = hass.data.setdefault(DOMAIN, {})
    if store.get("static_registered"):
        return
    path = str(Path(__file__).parent / "meteo")
    try:
        from homeassistant.components.http import StaticPathConfig

        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, path, True)]
        )
    except ImportError:  # Home Assistant plus ancien
        hass.http.register_static_path(STATIC_URL, path, True)
    store["static_registered"] = True


def _vacuum(hass: HomeAssistant, entry: ConfigEntry) -> str | None:
    """Aspirateur choisi dans les réglages, sinon le premier détecté (ou None)."""
    chosen = entry.options.get(CONF_VACUUM)
    if chosen:
        return chosen
    found = sorted(hass.states.async_entity_ids("vacuum"))
    return found[0] if found else None


def detect_vacuum(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str]:
    """Aspirateur et capteurs devinés (affichés comme « Auto » dans les réglages)."""
    vac = _vacuum(hass, entry)
    found: dict[str, str] = {}
    if not vac:
        return found
    found["vacuum"] = vac
    try:
        from homeassistant.helpers import entity_registry as er

        reg = er.async_get(hass)
        ent = reg.async_get(vac)
        if ent and ent.device_id:
            rows = []
            for e in er.async_entries_for_device(reg, ent.device_id):
                st = hass.states.get(e.entity_id)
                rows.append(
                    {
                        "entity_id": e.entity_id,
                        "device_class": e.device_class or e.original_device_class,
                        "name": e.name or e.original_name,
                        "unit": (st.attributes.get("unit_of_measurement") if st else None) or e.unit_of_measurement,
                    }
                )
            found.update(pick(rows))
    except Exception as err:  # noqa: BLE001 - la détection est un confort
        _LOGGER.debug("Détection des capteurs de l'aspirateur impossible : %s", err)
    return found


_SAPIN_WORDS = ("sapin", "noel", "noël", "christmas", "xmas")


def _txt(hass: HomeAssistant, entity_id: str, name: str | None = None) -> str:
    st = hass.states.get(entity_id)
    return " ".join([entity_id, name or "", (st.attributes.get("friendly_name") if st else "") or ""]).lower()


def detect_sapin(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str]:
    """Lumière du sapin (choisie, sinon nom évocateur) et commandes Govee voisines : scène, musique, effet, sensibilité."""
    light = entry.options.get(CONF_SAPIN)
    cands = [] if light else [e for e in hass.states.async_entity_ids("light") if any(w in _txt(hass, e) for w in _SAPIN_WORDS) and "segment" not in _txt(hass, e)]
    if not light and not cands:
        return {}
    reg = None
    try:
        from homeassistant.helpers import entity_registry as er

        reg = er.async_get(hass)
    except Exception as err:  # noqa: BLE001 - la détection est un confort
        _LOGGER.debug("Registre des entités indisponible : %s", err)

    def siblings(lt: str) -> list[tuple[str, str | None]]:
        sibs: list[tuple[str, str | None]] = []
        ent = reg.async_get(lt) if reg else None
        if reg and ent and ent.device_id:
            sibs = [(e.entity_id, e.name or e.original_name) for e in er.async_entries_for_device(reg, ent.device_id)]
        if not sibs:  # pas d'appareil : entités dont l'identifiant commence par celui de la lumière
            stem = lt.split(".", 1)[1]
            sibs = [(e, None) for dom in ("select", "switch", "number") for e in hass.states.async_entity_ids(dom) if e.split(".", 1)[1].startswith(stem)]
        return sibs

    if not light:
        # plusieurs lumières « sapin » possibles : on garde celle qui porte les commandes Govee (scène, musique…), puis la plus simple
        light = min(cands, key=lambda e: (-sum(1 for x, _ in siblings(e) if x.split(".", 1)[0] in ("select", "switch", "number")), len(e), e))
    found = {"light": light}
    try:
        sibs = siblings(light)
        for eid, name in sorted(sibs):
            dom, t = eid.split(".", 1)[0], _txt(hass, eid, name)
            music = any(w in t for w in ("music", "musi", "musique"))
            if dom == "select" and not music and "diy" in t:
                found.setdefault("diy", eid)
            elif dom == "select" and not music and any(w in t for w in ("scene", "scène", "sc_ne")):
                found.setdefault("scene", eid)
            elif dom == "select" and music:
                found.setdefault("effect", eid)
            elif dom in ("switch", "input_boolean") and music:
                found.setdefault("music", eid)
            elif dom == "button" and "refresh" in t and any(w in t for w in ("scene", "scène")):
                found.setdefault("refresh", eid)
            elif dom == "number" and any(w in t for w in ("sensib", "sensitiv")):
                found.setdefault("sens", eid)
    except Exception as err:  # noqa: BLE001 - la détection est un confort
        _LOGGER.debug("Détection des commandes du sapin impossible : %s", err)
    return found


def _vac_cfg(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str]:
    """Capteurs de l'aspirateur : réglage manuel, sinon détection automatique."""
    auto = detect_vacuum(hass, entry)
    return {k: entry.options.get(k) or auto.get(k) or "" for k in CONF_VAC_SENSORS}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Démarre l'intégration."""
    await _async_register_images(hass)
    try:
        await async_register_panel(hass)
    except Exception as err:  # noqa: BLE001 - le panneau est facultatif
        _LOGGER.warning("Panneau Éclairage indisponible : %s", err)
    # Régénère le dashboard avec l'entité de climatisation choisie (dossier « dashboard »)
    try:
        changed = await hass.async_add_executor_job(
            sync,
            Path(__file__).parent / "dashboard",
            entry.options.get(CONF_CLIMATE),
            entry.options.get(CONF_SECTIONS),
            _vacuum(hass, entry),
            _vac_cfg(hass, entry),
            entry.options.get(CONF_STYLE) or DEFAULT_STYLE,
            detect_sapin(hass, entry),
        )
        if changed:
            _LOGGER.info("Dashboard régénéré pour %s", entry.options.get(CONF_CLIMATE))
            if await async_refresh_lovelace(hass):
                _LOGGER.info("Dashboard actualisé sans redémarrage")
    except OSError as err:
        _LOGGER.warning("Impossible de régénérer le dashboard : %s", err)
    if _vacuum(hass, entry) is None and hass.state is not CoreState.running:
        # Les aspirateurs arrivent parfois après nous au démarrage : on réessaie une fois.
        async def _retry(_event) -> None:
            if _vacuum(hass, entry) is not None:
                await hass.config_entries.async_reload(entry.entry_id)

        entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _retry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_change))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Arrête l'intégration."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Retire le panneau quand l'intégration est supprimée."""
    async_unregister_panel(hass)


async def _async_reload_on_change(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Recharge quand les rappels ou l'entité météo sont modifiés."""
    await hass.config_entries.async_reload(entry.entry_id)
