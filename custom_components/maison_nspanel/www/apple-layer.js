/* Maison NSPanel — couche « Apple Design » (style Apple Design uniquement).
 *
 * Principes appliqués (WWDC « Designing Fluid Interfaces », « Principles of Great Design ») :
 *  - Réponse : le retour visuel démarre à l'appui (:active), pas au relâchement ; retour doux (courbe .22,1,.36,1).
 *  - Aucune animation d'entrée ni transformation géométrique : elles faisaient clignoter les pages et décalaient la zone d'appui.
 *  - Matières : les tuiles sont des plaques translucides (backdrop-filter) avec un bord supérieur lumineux ;
 *    jamais de matière claire empilée sur une autre.
 *  - Typographie : police système, interlettrage adapté à la taille, casse « phrase » plutôt que capitales.
 *  - Accessibilité : prefers-reduced-motion (fondu seul), prefers-reduced-transparency (matière pleine),
 *    prefers-contrast (bordure marquée).
 * Les cartes sont dans des shadow roots : la feuille de style est injectée dans chaque <button-card>.
 */
(() => {
  if (window.__maisonAppleLayer) return;
  window.__maisonAppleLayer = true;
  const SENSOR = 'sensor.maison_nspanel_rappels';

  const CSS = `
:host(.ap-tile) ha-card {
  background: linear-gradient(180deg, rgba(255,255,255,.10), rgba(255,255,255,.02) 55%), rgba(18,24,34,.46) !important;
  -webkit-backdrop-filter: blur(24px) saturate(175%); backdrop-filter: blur(24px) saturate(175%);
  border-top-color: rgba(255,255,255,.26) !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.14), 0 8px 24px rgba(0,0,0,.26) !important;
  transition: filter .38s cubic-bezier(.22,1,.36,1), border-color .3s ease !important;
  touch-action: manipulation;                         /* pas de zoom au double appui : un appui = un clic */
}
:host(.ap-tile:not(.ap-glass)) ha-card {
  background: rgba(26,32,44,.94) !important; -webkit-backdrop-filter: none; backdrop-filter: none;
}
:host(.ap-tile) ha-card:active { filter: brightness(.82); opacity: 1 !important; transition-duration: .06s !important; }
:host(.ap-tile) #name, :host(.ap-tile) #label, :host(.ap-tile) #state {
  font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', Roboto, system-ui, sans-serif !important;
}
:host(.ap-tile) #name { text-transform: none !important; letter-spacing: -.012em !important; font-weight: 700 !important; font-size: 13px !important; }
:host(.ap-tile) #label { letter-spacing: .005em !important; }
@media (prefers-reduced-motion: reduce) {
  :host(.ap-tile) ha-card { transition: none !important; }
}
@media (prefers-reduced-transparency: reduce) {
  :host(.ap-tile) ha-card { background: rgb(26,32,44) !important; -webkit-backdrop-filter: none; backdrop-filter: none; }
}
@media (prefers-contrast: more) {
  :host(.ap-tile) ha-card { border: 1px solid rgba(255,255,255,.6) !important; }
}`;

  let sheet = null;
  try { sheet = new CSSStyleSheet(); sheet.replaceSync(CSS); } catch (e) { sheet = null; }
  if (!sheet) return;                                    // navigateur sans feuilles constructibles : on reste sur le style de base

  const conf = () => {
    const h = document.querySelector('home-assistant'), s = h && h.hass && h.hass.states[SENSOR];
    const a = (s && s.attributes) || {};
    return { apple: a.style === 'apple', glass: !(a.beta && a.beta.materiaux === false) };
  };

  // Application SYNCHRONE à la création de chaque carte, avant son premier affichage : plus de « premier thème » corrigé
  // une demi-seconde plus tard, et plus aucun balayage périodique de la page (coûteux sur le NSPanel).
  // Les cartes plein écran (l'accueil, qui porte la maison animée) ne sont pas des tuiles.
  function adopt(host) {
    try {
      const c = conf(), sr = host.shadowRoot;
      if (!c.apple || !sr || sr.adoptedStyleSheets.includes(sheet)) return;
      const cfg = host._config || host.config || {};
      sr.adoptedStyleSheets = [...sr.adoptedStyleSheets, sheet];
      const full = () => { const g = host._config || host.config || {}; return !!((g.custom_fields && g.custom_fields.diorama) || (g.variables && g.variables.full)); };
      if (!full()) host.classList.add('ap-tile');
      host.classList.toggle('ap-glass', c.glass);
      if (!Object.keys(cfg).length) queueMicrotask(() => { if (full()) host.classList.remove('ap-tile'); });   // configuration arrivée après la connexion
    } catch (e) { /* le style de base reste en place */ }
  }

  customElements.whenDefined('button-card').then(() => {
    const BC = customElements.get('button-card'), orig = BC.prototype.connectedCallback;
    BC.prototype.connectedCallback = function () { const r = orig ? orig.apply(this, arguments) : undefined; adopt(this); return r; };
    const walk = (root) => { for (const el of root.querySelectorAll('*')) { if (el.localName === 'button-card') adopt(el); if (el.shadowRoot) walk(el.shadowRoot); } };
    walk(document);                                      // une seule fois : cartes déjà créées avant le chargement de ce fichier
  });
})();
