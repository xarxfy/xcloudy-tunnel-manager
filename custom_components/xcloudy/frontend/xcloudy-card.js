/* xCloudy Tunnel Manager – Lovelace card
 * Shows the routes of a Cloudflare tunnel and lets you add, edit, reorder and delete them.
 * Shipped and auto-loaded by the xcloudy integration.
 */
(() => {
  const CARD_VERSION = "1.5.5";

  const MDI = {
    cloud: "M6.5,20Q4.22,20 2.61,18.43Q1,16.85 1,14.58Q1,12.63 2.17,11.1Q3.35,9.57 5.25,9.15Q5.88,6.85 7.75,5.43Q9.63,4 12,4Q14.93,4 16.96,6.04Q19,8.07 19,11Q20.73,11.2 21.86,12.5Q23,13.78 23,15.5Q23,17.38 21.69,18.69Q20.38,20 18.5,20Z",
    plus: "M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z",
    open: "M14,3V5H17.59L7.76,14.83L9.17,16.24L19,6.41V10H21V3M19,19H5V5H12V3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V12H19V19Z",
    chevron: "M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z",
    alert: "M13,14H11V10H13M13,18H11V16H13M1,21H23L12,2L1,21Z",
    close: "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
    search: "M9.5,3A6.5,6.5 0 0,1 16,9.5C16,11.11 15.41,12.59 14.44,13.73L14.71,14H15.5L20.5,19L19,20.5L14,15.5V14.71L13.73,14.44C12.59,15.41 11.11,16 9.5,16A6.5,6.5 0 0,1 3,9.5A6.5,6.5 0 0,1 9.5,3M9.5,5C7,5 5,7 5,9.5C5,12 7,14 9.5,14C12,14 14,12 14,9.5C14,7 12,5 9.5,5Z",
    up: "M13,20H11V8L5.5,13.5L4.08,12.08L12,4.16L19.92,12.08L18.5,13.5L13,8V20Z",
    down: "M11,4H13V16L18.5,10.5L19.92,11.92L12,19.84L4.08,11.92L5.5,10.5L11,16V4Z",
    timer: "M12,20A7,7 0 0,1 5,13A7,7 0 0,1 12,6A7,7 0 0,1 19,13A7,7 0 0,1 12,20M19.03,7.39L20.45,5.97C20,5.46 19.55,5 19.04,4.56L17.62,6C16.07,4.74 14.12,4 12,4A9,9 0 0,0 3,13A9,9 0 0,0 12,22C17,22 21,17.97 21,13C21,10.88 20.26,8.93 19.03,7.39M11,14H13V8H11M15,1H9V3H15V1Z",
  };
  const icon = (name, cls = "") => `<svg class="ic ${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${MDI[name]}"/></svg>`;

  const I18N = {
    de: {
      add: "Route hinzufügen", newRoute: "Neue Route", editRoute: "Route bearbeiten",
      hostname: "Hostname", path: "Pfad", pathPh: "optional", service: "Ziel",
      serviceHint: "IP:Port oder interne Domain, z.B. 192.168.1.20:8080 oder nas.lan",
      otherOpt: "Andere …", otherHint: "Vollständige Angabe, z.B. http_status:404 oder unix:/run/app.sock",
      invalidTarget: "Bitte IP oder Hostname angeben, optional mit Port – z.B. 192.168.1.20:8080.",
      noTls: "TLS-Zertifikat nicht prüfen", noTlsHint: "Für selbstsignierte Zertifikate",
      advanced: "Erweitert", hostHeader: "HTTP-Host-Header", sni: "Origin Server Name (SNI)", unchanged: "unverändert",
      manageDns: "DNS-Eintrag automatisch verwalten", overwriteDns: "Bestehenden DNS-Eintrag überschreiben",
      overwriteHint: "Nötig, wenn der Hostname schon auf einen anderen Tunnel oder eine IP zeigt.",
      save: "Speichern", cancel: "Abbrechen", delete: "Löschen", deleteRoute: "Route löschen",
      confirmDelete: "Route löschen?", confirmText: "{route} wird aus dem Tunnel entfernt. Der DNS-Eintrag wird ebenfalls gelöscht.",
      keepDns: "DNS-Eintrag behalten", order: "Reihenfolge", up: "Nach oben", down: "Nach unten",
      saved: "Route gespeichert", deleted: "Route gelöscht", moved: "Reihenfolge geändert",
      empty: "Noch keine Routen", emptyHint: "Lege mit + die erste Route an.", noMatch: "Keine Treffer",
      search: "Suchen", others: "Alle übrigen Anfragen", connections: "Verbindungen", connection: "Verbindung",
      localWarn: "Dieser Tunnel wird lokal per config.yml verwaltet – Änderungen hier greifen nicht.",
      noEntity: "Keine xCloudy-Routen-Entität gefunden. Ist die Integration eingerichtet?",
      invalidHost: "Bitte einen gültigen Hostnamen angeben, z.B. app.example.com.",
      invalidService: "Der Service braucht ein Schema, z.B. http://192.168.1.20:8080.",
      openSite: "Im Browser öffnen", tlsTag: "TLS ungeprüft",
      status: { healthy: "Online", degraded: "Eingeschränkt", down: "Offline", inactive: "Inaktiv" },
      edEntity: "Tunnel", edTitle: "Titel (optional)", edSearch: "Suchfeld anzeigen",
      edControl: "Ein/Aus-Schalter anzeigen", edControlReady: "Steuerung per SSH ist eingerichtet ({entity}).",
      edControlMissing: "Für diesen Tunnel ist noch keine Steuerung eingerichtet. Richte sie unter Einstellungen → Geräte & Dienste → xCloudy → Konfigurieren ein – danach erscheint der Schalter automatisch.",
      edOpenSettings: "Integration öffnen",
      powerOn: "Tunnel einschalten", powerOff: "Tunnel ausschalten", confirmPowerOff: "Tunnel ausschalten?",
      powerOffText: "cloudflared auf {host} wird gestoppt. Alle Routen dieses Tunnels sind dann nicht mehr erreichbar – auch Home Assistant, falls du es über diesen Tunnel aufrufst.",
      switchOff: "Ausschalten", starting: "Wird gestartet …", stopping: "Wird gestoppt …",
      offAt: "Aus um {time}", left: "noch {d}", extend: "+{m} min", cancelTimer: "Timer stoppen – Tunnel bleibt an",
      extended: "Timer verlängert", timerStopped: "Timer gestoppt",
      subdomain: "Subdomain", subPh: "app", apexHint: "Leer lassen für {domain} selbst",
      fullHost: "Andere Domain verwenden", useSub: "Nur Subdomain von {domain}", invalidSub: "Ungültige Subdomain – erlaubt sind Buchstaben, Ziffern, Bindestriche und Punkte.",
    },
    en: {
      add: "Add route", newRoute: "New route", editRoute: "Edit route",
      hostname: "Hostname", path: "Path", pathPh: "optional", service: "Target",
      serviceHint: "IP:port or internal hostname, e.g. 192.168.1.20:8080 or nas.lan",
      otherOpt: "Other …", otherHint: "Full service, e.g. http_status:404 or unix:/run/app.sock",
      invalidTarget: "Please enter an IP or hostname, optionally with port – e.g. 192.168.1.20:8080.",
      noTls: "Skip TLS verification", noTlsHint: "For self-signed certificates",
      advanced: "Advanced", hostHeader: "HTTP Host header", sni: "Origin server name (SNI)", unchanged: "unchanged",
      manageDns: "Manage DNS record automatically", overwriteDns: "Overwrite existing DNS record",
      overwriteHint: "Required if the hostname already points to another tunnel or an IP.",
      save: "Save", cancel: "Cancel", delete: "Delete", deleteRoute: "Delete route",
      confirmDelete: "Delete route?", confirmText: "{route} will be removed from the tunnel. Its DNS record is deleted as well.",
      keepDns: "Keep DNS record", order: "Order", up: "Move up", down: "Move down",
      saved: "Route saved", deleted: "Route deleted", moved: "Order changed",
      empty: "No routes yet", emptyHint: "Use + to add the first route.", noMatch: "No matches",
      search: "Search", others: "All other requests", connections: "connections", connection: "connection",
      localWarn: "This tunnel is managed locally via config.yml – changes made here have no effect.",
      noEntity: "No xCloudy routes entity found. Is the integration set up?",
      invalidHost: "Please enter a valid hostname, e.g. app.example.com.",
      invalidService: "The service needs a scheme, e.g. http://192.168.1.20:8080.",
      openSite: "Open in browser", tlsTag: "TLS unverified",
      status: { healthy: "Healthy", degraded: "Degraded", down: "Down", inactive: "Inactive" },
      edEntity: "Tunnel", edTitle: "Title (optional)", edSearch: "Show search field",
      edControl: "Show on/off switch", edControlReady: "SSH control is set up ({entity}).",
      edControlMissing: "No control is set up for this tunnel yet. Set it up under Settings → Devices & services → xCloudy → Configure – the switch appears automatically afterwards.",
      edOpenSettings: "Open integration",
      powerOn: "Turn tunnel on", powerOff: "Turn tunnel off", confirmPowerOff: "Turn tunnel off?",
      powerOffText: "cloudflared on {host} will be stopped. All routes of this tunnel become unreachable – including Home Assistant if you access it through this tunnel.",
      switchOff: "Turn off", starting: "Starting …", stopping: "Stopping …",
      offAt: "Off at {time}", left: "{d} left", extend: "+{m} min", cancelTimer: "Cancel timer – tunnel stays on",
      extended: "Timer extended", timerStopped: "Timer cancelled",
      subdomain: "Subdomain", subPh: "app", apexHint: "Leave empty for {domain} itself",
      fullHost: "Use a different domain", useSub: "Subdomain of {domain} only", invalidSub: "Invalid subdomain – letters, digits, hyphens and dots only.",
    },
  };

  const HOST_RE = /^(\*\.)?([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$/i;
  const SUB_RE = /^(\*|[a-z0-9]([a-z0-9-]*[a-z0-9])?)(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$/i;
  const SCHEMES = ["http", "https", "ssh", "tcp", "rdp", "smb"];
  const TARGET_RE = /^(\[[0-9a-f:]+\]|[a-z0-9]([a-z0-9._-]*[a-z0-9])?)(:\d{1,5})?$/i;
  const SVC_RE = /^((https?|ssh|tcp|rdp|smb|unix|unix\+tls|socks5?):\/\/\S+|http_status:\d{3}|hello_world|bastion)$/i;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const routeSensors = (hass) =>
    Object.keys(hass?.states || {}).filter((eid) => {
      if (!eid.startsWith("sensor.")) return false;
      const a = hass.states[eid].attributes || {};
      const platformOk = !hass.entities || !hass.entities[eid] || hass.entities[eid].platform === "xcloudy";
      return platformOk && typeof a.tunnel_id === "string" && Array.isArray(a.routes);
    });

  /** switch.* entity of the same xcloudy device (exists only if SSH control is set up). */
  const findSwitch = (hass, routesEntity) => {
    const ents = hass?.entities;
    const own = ents?.[routesEntity];
    if (!own?.device_id) return undefined;
    return Object.values(ents).find((e) => e.device_id === own.device_id && e.platform === "xcloudy" && e.entity_id.startsWith("switch."))?.entity_id;
  };

  /** auto-off timestamp sensor of the same xcloudy device. */
  const findTimer = (hass, routesEntity) => {
    const own = hass?.entities?.[routesEntity];
    if (!own?.device_id) return undefined;
    return Object.values(hass.entities).find((e) => e.device_id === own.device_id && e.platform === "xcloudy"
      && e.entity_id.startsWith("sensor.") && hass.states[e.entity_id]?.attributes?.role === "auto_off")?.entity_id;
  };
  const fmtDuration = (ms) => {
    const m = Math.max(0, Math.ceil(ms / 60000));
    return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`;
  };

  const lang = (hass) => ((hass?.locale?.language || hass?.language || "en").toLowerCase().startsWith("de") ? "de" : "en");

  /* ------------------------------------------------------------------ styles */
  const STYLE = `
    :host { display: block; }
    * { box-sizing: border-box; }
    [hidden] { display: none !important; }
    .ic { width: 20px; height: 20px; fill: currentColor; flex: none; }
    ha-card { overflow: hidden; }
    .header { display: flex; align-items: center; gap: 12px; padding: 16px 16px 8px; }
    .badge { width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; flex: none;
      background: color-mix(in srgb, var(--xc-status) 18%, transparent); color: var(--xc-status); }
    .titles { flex: 1; min-width: 0; }
    .title { font-size: 16px; font-weight: 500; line-height: 1.3; color: var(--primary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .subtitle { font-size: 13px; color: var(--secondary-text-color); display: flex; align-items: center; gap: 6px; }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--xc-status); }
    .icon-btn { border: 0; background: none; color: var(--primary-text-color); width: 40px; height: 40px; border-radius: 50%;
      display: grid; place-items: center; cursor: pointer; flex: none; transition: background-color 150ms, transform 100ms; }
    .icon-btn:hover { background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
    .icon-btn:active { transform: scale(.94); }
    .icon-btn.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); width: 36px; height: 36px; }
    .icon-btn.primary:hover { filter: brightness(1.08); }
    .header .switch { margin-right: 4px; }
    .header .switch:disabled { opacity: .5; cursor: default; }
    .timer { display: flex; align-items: center; gap: 8px; margin: 2px 16px 8px; padding: 6px 6px 6px 12px; border-radius: 12px; font-size: 13px;
      background: color-mix(in srgb, var(--primary-color) 10%, transparent); color: var(--primary-text-color); }
    .timer .ic { width: 18px; height: 18px; color: var(--primary-color); }
    .timer .txt { flex: 1; min-width: 0; }
    .timer .txt small { color: var(--secondary-text-color); margin-left: 4px; }
    .timer.warn { background: color-mix(in srgb, var(--warning-color, #ff9800) 16%, transparent); }
    .timer.warn .ic { color: var(--warning-color, #ff9800); }
    .chip-btn { border: 0; cursor: pointer; font: inherit; font-size: 13px; font-weight: 500; height: 30px; padding: 0 12px; border-radius: 15px;
      background: var(--primary-color); color: var(--text-primary-color, #fff); transition: transform 100ms, filter 150ms; white-space: nowrap; }
    .chip-btn:hover { filter: brightness(1.08); }
    .chip-btn:active { transform: scale(.96); }
    .chip-btn:disabled { opacity: .5; }
    .timer .icon-btn { width: 30px; height: 30px; color: var(--secondary-text-color); }
    .timer .icon-btn .ic { color: inherit; width: 16px; height: 16px; }
    .pending { animation: pulse 1.4s ease-in-out infinite; }
    @keyframes pulse { 50% { opacity: .35; } }
    @media (prefers-reduced-motion: reduce) { .pending { animation: none; } }
    .warn { margin: 4px 16px 8px; padding: 10px 12px; border-radius: 10px; display: flex; gap: 8px; font-size: 13px;
      background: color-mix(in srgb, var(--warning-color, #ff9800) 15%, transparent); color: var(--primary-text-color); }
    .warn .ic { color: var(--warning-color, #ff9800); width: 18px; height: 18px; }
    .search { margin: 4px 16px 8px; display: flex; align-items: center; gap: 8px; padding: 0 12px; height: 38px; border-radius: 10px;
      background: color-mix(in srgb, var(--primary-text-color) 6%, transparent); color: var(--secondary-text-color); }
    .search .ic { width: 18px; height: 18px; }
    .search input { flex: 1; min-width: 0; border: 0; background: none; outline: none; font: inherit; font-size: 14px; color: var(--primary-text-color); }
    ul { list-style: none; margin: 0; padding: 0 0 8px; }
    li.row { display: flex; align-items: center; gap: 12px; padding: 10px 8px 10px 16px; min-height: 56px; cursor: pointer; position: relative;
      transition: background-color 150ms; -webkit-tap-highlight-color: transparent; }
    li.row:hover { background: color-mix(in srgb, var(--primary-text-color) 4%, transparent); }
    li.row:active { background: color-mix(in srgb, var(--primary-text-color) 9%, transparent); transition: none; }
    li.row:focus-visible { outline: 2px solid var(--primary-color); outline-offset: -2px; }
    li.row + li.row::before { content: ""; position: absolute; top: 0; left: 16px; right: 0; border-top: 1px solid var(--divider-color); }
    .main { flex: 1; min-width: 0; }
    .host { font-size: 14px; font-weight: 500; color: var(--primary-text-color); display: flex; gap: 8px; align-items: baseline; min-width: 0; }
    .host span:first-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .chip { font: 500 11px/1.6 var(--code-font-family, ui-monospace, Menlo, monospace); padding: 0 6px; border-radius: 5px; flex: none;
      background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); color: var(--secondary-text-color); }
    .svc { font: 12.5px/1.5 var(--code-font-family, ui-monospace, Menlo, monospace); color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .tags { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 4px; }
    .tag { font-size: 11px; font-weight: 500; padding: 0 7px; line-height: 18px; border-radius: 9px;
      background: color-mix(in srgb, var(--primary-color) 14%, transparent); color: var(--primary-color); }
    .open { color: var(--secondary-text-color); width: 34px; height: 34px; }
    .open .ic { width: 18px; height: 18px; }
    .chev { color: var(--disabled-text-color, var(--secondary-text-color)); width: 18px; height: 18px; }
    .empty { padding: 24px 16px 28px; text-align: center; color: var(--secondary-text-color); font-size: 14px; }
    .empty b { display: block; color: var(--primary-text-color); font-weight: 500; margin-bottom: 2px; }
    .footer { padding: 0 16px 14px; font-size: 12px; color: var(--secondary-text-color); }
    .footer code { font-family: var(--code-font-family, ui-monospace, Menlo, monospace); }

    /* ------------------------------------------------ dialog */
    dialog { border: 0; padding: 0; width: min(520px, calc(100vw - 32px)); max-height: calc(100dvh - 48px); overflow: auto;
      /* frosted surface: theme colours, but always dense enough to read – themes can override via --xcloudy-dialog-* */
      background:
        linear-gradient(var(--xcloudy-dialog-tint, color-mix(in srgb, var(--ha-dialog-surface-background, var(--mdc-theme-surface, var(--card-background-color, #fff))) 55%, transparent)), transparent),
        color-mix(in srgb, var(--primary-background-color, #fafafa) var(--xcloudy-dialog-opacity, 82%), transparent);
      -webkit-backdrop-filter: var(--xcloudy-dialog-blur, blur(28px) saturate(160%));
      backdrop-filter: var(--xcloudy-dialog-blur, blur(28px) saturate(160%));
      color: var(--primary-text-color);
      border: 1px solid color-mix(in srgb, var(--primary-text-color) 10%, transparent);
      border-radius: var(--ha-dialog-border-radius, 24px); box-shadow: 0 24px 64px rgba(0,0,0,.35);
      opacity: 0; transform: translateY(24px) scale(.98);
      transition: opacity 250ms cubic-bezier(.32,.72,0,1), transform 400ms cubic-bezier(.32,.72,0,1), overlay 400ms allow-discrete, display 400ms allow-discrete; }
    dialog[open] { opacity: 1; transform: none; }
    @starting-style { dialog[open] { opacity: 0; transform: translateY(24px) scale(.98); } }
    dialog::backdrop { background: rgba(0,0,0,0); transition: background-color 300ms, overlay 300ms allow-discrete, display 300ms allow-discrete; }
    dialog[open]::backdrop { background: var(--dialog-backdrop-color, rgba(0,0,0,.4)); }
    @starting-style { dialog[open]::backdrop { background: rgba(0,0,0,0); } }
    @media (max-width: 600px) {
      dialog { width: 100vw; max-width: 100vw; max-height: 92dvh; margin: auto 0 0; border-radius: 24px 24px 0 0; transform: translateY(100%); }
      dialog[open] { transform: none; }
      @starting-style { dialog[open] { transform: translateY(100%); } }
    }
    .d-head { display: flex; align-items: center; gap: 8px; padding: 18px 12px 6px 24px; }
    .d-head h2 { flex: 1; margin: 0; font-size: 22px; font-weight: 400; line-height: 1.3; }
    .d-sub { padding: 0 24px; margin-top: -2px; font-size: 13px; color: var(--secondary-text-color); }
    .d-body { padding: 12px 24px 8px; }
    .field { display: block; margin-top: 14px; }
    .field > span { display: block; font-size: 12px; font-weight: 500; color: var(--secondary-text-color); margin: 0 0 4px 2px; }
    .field input[type=text] { width: 100%; height: 48px; padding: 0 14px; border-radius: 10px; font: inherit; font-size: 15px;
      border: 1px solid var(--divider-color); background: var(--secondary-background-color, transparent); color: var(--primary-text-color); outline: none;
      transition: border-color 150ms, box-shadow 150ms; }
    .field input[type=text]:focus { border-color: var(--primary-color); box-shadow: 0 0 0 1px var(--primary-color); }
    .field.invalid input[type=text] { border-color: var(--error-color); box-shadow: 0 0 0 1px var(--error-color); }
    .field .hint { font-size: 12px; color: var(--secondary-text-color); margin: 4px 0 0 2px; }
    .field .err { font-size: 12px; color: var(--error-color); margin: 4px 0 0 2px; }
    .field .err:empty { display: none; }
    .hostwrap { display: flex; align-items: stretch; }
    .hostwrap input[type=text] { min-width: 0; flex: 1 1 0; width: auto; }
    .hostwrap.sub input[type=text] { border-top-right-radius: 0; border-bottom-right-radius: 0; }
    .suffix { display: none; align-items: center; padding: 0 12px; border: 1px solid var(--divider-color); border-left: 0; border-radius: 0 10px 10px 0;
      font-size: 15px; color: var(--secondary-text-color); white-space: nowrap; flex: 0 0 auto; max-width: 55%; overflow: hidden; text-overflow: ellipsis;
      background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); }
    .hostwrap.sub .suffix { display: flex; }
    .field.invalid .suffix { border-color: var(--error-color); }
    .link { border: 0; background: none; padding: 4px 2px; margin-top: 6px; cursor: pointer; font: inherit; font-size: 12.5px; color: var(--primary-color); }
    .link:hover { text-decoration: underline; }
    .host .dom { color: var(--secondary-text-color); font-weight: 400; }
    .svcwrap { display: flex; align-items: stretch; }
    .svcwrap select { flex: none; height: 48px; padding: 0 30px 0 12px; border: 1px solid var(--divider-color); border-right: 0; border-radius: 10px 0 0 10px;
      font: inherit; font-size: 15px; color: var(--primary-text-color); cursor: pointer; outline: none; appearance: none; -webkit-appearance: none;
      background: color-mix(in srgb, var(--primary-text-color) 5%, transparent) no-repeat right 10px center / 10px
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%238e8e93' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
      transition: border-color 150ms; }
    .svcwrap select:focus { border-color: var(--primary-color); }
    .svcwrap select option { color: var(--primary-text-color); background: var(--card-background-color, #fff); }
    .svcwrap input[type=text] { min-width: 0; border-top-left-radius: 0; border-bottom-left-radius: 0; }
    .field.invalid .svcwrap select { border-color: var(--error-color); }
    .row2 { display: grid; grid-template-columns: minmax(0, 1fr) 140px; gap: 10px; }
    .row2 > .field { min-width: 0; }
    @media (max-width: 420px) { .row2 { grid-template-columns: minmax(0, 1fr); } }
    .toggle { display: flex; align-items: center; gap: 12px; margin-top: 16px; cursor: pointer; }
    .toggle .txt { flex: 1; font-size: 15px; }
    .toggle .txt small { display: block; font-size: 12px; color: var(--secondary-text-color); }
    .switch { appearance: none; margin: 0; flex: none; width: 44px; height: 26px; border-radius: 13px; position: relative; cursor: pointer;
      background: color-mix(in srgb, var(--primary-text-color) 22%, transparent); transition: background-color 200ms; }
    .switch::after { content: ""; position: absolute; top: 3px; left: 3px; width: 20px; height: 20px; border-radius: 50%; background: #fff;
      box-shadow: 0 1px 3px rgba(0,0,0,.3); transition: transform 250ms cubic-bezier(.32,.72,0,1); }
    .switch:checked { background: var(--switch-checked-track-color, var(--primary-color)); }
    .switch:checked::after { transform: translateX(18px); }
    .switch:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
    details { margin-top: 18px; border-top: 1px solid var(--divider-color); padding-top: 10px; }
    summary { cursor: pointer; font-size: 14px; font-weight: 500; color: var(--secondary-text-color); padding: 4px 0; list-style: none; display: flex; align-items: center; gap: 6px; }
    summary::-webkit-details-marker { display: none; }
    summary .ic { width: 18px; height: 18px; transition: transform 250ms; }
    details[open] summary .ic { transform: rotate(90deg); }
    .order { display: flex; align-items: center; gap: 6px; margin-top: 18px; font-size: 14px; color: var(--secondary-text-color); }
    .order .label { flex: 1; }
    .order .icon-btn { width: 36px; height: 36px; border: 1px solid var(--divider-color); }
    .order .icon-btn:disabled { opacity: .35; cursor: default; }
    .order .ic { width: 18px; height: 18px; }
    .error-box { margin-top: 16px; padding: 10px 12px; border-radius: 10px; font-size: 13px; white-space: pre-line;
      background: color-mix(in srgb, var(--error-color) 12%, transparent); color: var(--error-color); }
    .error-box:empty { display: none; }
    .d-actions { display: flex; align-items: center; gap: 8px; padding: 16px 24px 20px; }
    .d-actions .spacer { flex: 1; }
    .btn { border: 0; cursor: pointer; font: inherit; font-size: 14px; font-weight: 500; height: 40px; padding: 0 18px; border-radius: 20px;
      background: none; color: var(--primary-color); position: relative; transition: background-color 150ms, transform 100ms; }
    .btn:hover { background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
    .btn:active:not(:disabled) { transform: scale(.97); }
    .btn.filled { background: var(--primary-color); color: var(--text-primary-color, #fff); }
    .btn.filled:hover { filter: brightness(1.08); }
    .btn.danger { color: var(--error-color); }
    .btn.danger:hover { background: color-mix(in srgb, var(--error-color) 10%, transparent); }
    .btn.danger.filled { background: var(--error-color); color: #fff; }
    .btn:disabled { opacity: .5; cursor: default; }
    .btn.loading { color: transparent !important; }
    .btn.loading::after { content: ""; position: absolute; inset: 0; margin: auto; width: 16px; height: 16px; border-radius: 50%;
      border: 2px solid var(--primary-color); border-right-color: transparent; animation: spin .8s linear infinite; }
    .btn.filled.loading::after { border-color: #fff; border-right-color: transparent; }
    .btn.danger.loading::after { border-color: var(--error-color); border-right-color: transparent; }
    .btn.danger.filled.loading::after { border-color: #fff; border-right-color: transparent; }
    @keyframes spin { to { transform: rotate(360deg); } }
    .confirm-text { font-size: 14px; line-height: 1.5; color: var(--secondary-text-color); margin: 4px 0 0; }
    .confirm-text code { color: var(--primary-text-color); font-family: var(--code-font-family, ui-monospace, Menlo, monospace); }
    @media (prefers-reduced-transparency: reduce) {
      dialog { background: var(--primary-background-color, #fafafa); -webkit-backdrop-filter: none; backdrop-filter: none; }
    }
    @media (prefers-reduced-motion: reduce) {
      dialog, dialog[open] { transform: none !important; transition-property: opacity, overlay, display; }
      @starting-style { dialog[open] { transform: none !important; } }
    }
  `;

  /* ================================================================== card */
  class XCloudyCard extends HTMLElement {
    static getConfigElement() { return document.createElement("xcloudy-card-editor"); }
    static getStubConfig(hass) { return { entity: routeSensors(hass)[0] || "" }; }

    setConfig(config) {
      this._config = { show_search: "auto", ...config };
      this._built && this._renderList(true);
    }

    set hass(hass) {
      const first = !this._hass;
      this._hass = hass;
      if (!this._built) this._build();
      const st = this._stateObj();
      const sw = this._switchState();
      const tm = this._timerState();
      if (first || st !== this._lastState || sw !== this._lastSwitch || tm !== this._lastTimer || this._lastLang !== lang(hass)) {
        this._lastState = st;
        this._lastSwitch = sw;
        this._lastTimer = tm;
        this._renderList(this._lastLang !== lang(hass));
      }
    }

    getCardSize() { return 2 + Math.min(this._routes().length, 8); }
    getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto", min_rows: 2 }; }

    _t(key, vars) {
      let s = (I18N[lang(this._hass)] || I18N.en)[key] ?? I18N.en[key] ?? key;
      if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
      return s;
    }
    _entityId() { return this._config?.entity || routeSensors(this._hass)[0]; }
    _stateObj() { const id = this._entityId(); return id ? this._hass?.states[id] : undefined; }
    _attrs() { return this._stateObj()?.attributes || {}; }
    _routes() { return this._attrs().routes || []; }

    /** The tunnel's on/off switch (only exists if SSH control is set up for this tunnel). */
    _switchId() {
      if (this._config?.show_control === false) return undefined;
      if (this._config?.switch_entity) return this._config.switch_entity;
      return findSwitch(this._hass, this._entityId());
    }
    _switchState() { const id = this._switchId(); return id ? this._hass?.states[id] : undefined; }
    _timerState() {
      if (this._config?.show_control === false) return undefined;
      const id = findTimer(this._hass, this._entityId());
      return id ? this._hass?.states[id] : undefined;
    }

    connectedCallback() {
      clearInterval(this._tick);
      this._tick = setInterval(() => { if (this._built && !this.$("timer").hidden) this._renderTimer(); }, 20000);
    }
    disconnectedCallback() { clearInterval(this._tick); }

    _renderTimer() {
      const $ = this.$, tm = this._timerState();
      const off = tm && !["unknown", "unavailable", ""].includes(tm.state) ? new Date(tm.state) : null;
      const sw = this._switchState();
      const visible = !!off && !isNaN(off) && !(sw && sw.state === "off");
      $("timer").hidden = !visible;
      if (!visible) return;
      const left = off - Date.now();
      const time = off.toLocaleTimeString(this._hass?.locale?.language || undefined, { hour: "2-digit", minute: "2-digit" });
      $("timerText").innerHTML = `${esc(this._t("offAt", { time }))}<small>${esc(this._t("left", { d: fmtDuration(left) }))}</small>`;
      $("timer").classList.toggle("warn", left <= (tm.attributes.warn_minutes || 15) * 60000);
      $("tExtend").textContent = this._t("extend", { m: tm.attributes.extend_minutes || 30 });
      $("tCancel").title = this._t("cancelTimer"); $("tCancel").setAttribute("aria-label", this._t("cancelTimer"));
    }

    async _timerAction(service, btn, okKey) {
      btn.disabled = true;
      try {
        await this._hass.callService("xcloudy", service, { tunnel: this._attrs().tunnel_id });
        this._notify(okKey);
      } catch (err) {
        this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message: await this._errorText(err) }, bubbles: true, composed: true }));
      } finally {
        btn.disabled = false;
      }
    }

    /* -------------------------------------------------------- build static DOM once */
    _build() {
      this._built = true;
      const root = this.attachShadow({ mode: "open" });
      root.innerHTML = `
        <style>${STYLE}</style>
        <ha-card>
          <div class="header">
            <div class="badge">${icon("cloud")}</div>
            <div class="titles"><div class="title" id="title"></div><div class="subtitle" id="subtitle"></div></div>
            <input type="checkbox" class="switch" id="power" hidden>
            <button class="icon-btn primary" id="add">${icon("plus")}</button>
          </div>
          <div class="timer" id="timer" hidden>${icon("timer")}<span class="txt" id="timerText"></span>
            <button class="chip-btn" id="tExtend"></button>
            <button class="icon-btn" id="tCancel">${icon("close")}</button>
          </div>
          <div class="warn" id="warn" hidden>${icon("alert")}<span id="warnText"></span></div>
          <label class="search" id="searchBox" hidden>${icon("search")}<input id="search" type="search"></label>
          <ul id="list"></ul>
          <div class="footer" id="footer"></div>
        </ha-card>

        <dialog id="dlg">
          <form id="form" method="dialog" novalidate>
            <div class="d-head"><h2 id="dTitle"></h2><button type="button" class="icon-btn" id="dClose">${icon("close")}</button></div>
            <div class="d-sub" id="dSub"></div>

            <div id="viewEdit">
              <div class="d-body">
                <div class="row2">
                  <label class="field" id="fHost"><span id="lHost"></span>
                    <div class="hostwrap" id="hostWrap"><input type="text" id="host" autocapitalize="off" spellcheck="false" inputmode="url"><span class="suffix" id="suffix"></span></div>
                    <div class="hint" id="hHost"></div><div class="err" id="eHost"></div></label>
                  <label class="field"><span id="lPath"></span><input type="text" id="path" autocapitalize="off" spellcheck="false"></label>
                </div>
                <button type="button" class="link" id="hostMode" hidden></button>
                <label class="field" id="fSvc"><span id="lSvc"></span>
                  <div class="svcwrap">
                    <select id="scheme">${SCHEMES.map((s) => `<option value="${s}">${s}://</option>`).join("")}<option value="other" id="optOther"></option></select>
                    <input type="text" id="svc" autocapitalize="off" spellcheck="false" inputmode="url">
                  </div>
                  <div class="err" id="eSvc"></div><div class="hint" id="hSvc"></div></label>
                <label class="toggle" id="tlsRow"><span class="txt"><span id="lTls"></span><small id="hTls"></small></span><input type="checkbox" class="switch" id="tls"></label>
                <details id="adv">
                  <summary>${icon("chevron")}<span id="lAdv"></span></summary>
                  <label class="field"><span id="lHH"></span><input type="text" id="hh" autocapitalize="off" spellcheck="false"></label>
                  <label class="field"><span id="lSni"></span><input type="text" id="sni" autocapitalize="off" spellcheck="false"></label>
                  <label class="toggle"><span class="txt" id="lDns"></span><input type="checkbox" class="switch" id="dns"></label>
                  <label class="toggle"><span class="txt"><span id="lOw"></span><small id="hOw"></small></span><input type="checkbox" class="switch" id="ow"></label>
                </details>
                <div class="order" id="order"><span class="label" id="lOrder"></span>
                  <button type="button" class="icon-btn" id="mvUp">${icon("up")}</button>
                  <button type="button" class="icon-btn" id="mvDown">${icon("down")}</button>
                </div>
                <div class="error-box" id="err" role="alert"></div>
              </div>
              <div class="d-actions">
                <button type="button" class="btn danger" id="del"></button>
                <span class="spacer"></span>
                <button type="button" class="btn" id="cancel"></button>
                <button type="submit" class="btn filled" id="save"></button>
              </div>
            </div>

            <div id="viewPower" hidden>
              <div class="d-body">
                <p class="confirm-text" id="pText"></p>
                <div class="error-box" id="pErr" role="alert"></div>
              </div>
              <div class="d-actions">
                <span class="spacer"></span>
                <button type="button" class="btn" id="pCancel"></button>
                <button type="button" class="btn danger filled" id="pOk"></button>
              </div>
            </div>

            <div id="viewConfirm" hidden>
              <div class="d-body">
                <p class="confirm-text" id="cText"></p>
                <label class="toggle"><span class="txt" id="lKeep"></span><input type="checkbox" class="switch" id="keep"></label>
                <div class="error-box" id="cErr" role="alert"></div>
              </div>
              <div class="d-actions">
                <span class="spacer"></span>
                <button type="button" class="btn" id="cCancel"></button>
                <button type="button" class="btn danger filled" id="cOk"></button>
              </div>
            </div>
          </form>
        </dialog>`;

      const $ = (id) => root.getElementById(id);
      this.$ = $;
      $("add").addEventListener("click", () => this._openEditor(null));
      $("search").addEventListener("input", () => this._renderList());
      $("list").addEventListener("click", (e) => {
        if (e.target.closest("a")) return;
        const row = e.target.closest("li.row");
        if (row) this._openEditor(this._routes()[+row.dataset.i]);
      });
      $("list").addEventListener("keydown", (e) => {
        const row = e.target.closest("li.row");
        if (row && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); this._openEditor(this._routes()[+row.dataset.i]); }
      });
      $("dClose").addEventListener("click", () => $("dlg").close());
      $("cancel").addEventListener("click", () => $("dlg").close());
      $("dlg").addEventListener("click", (e) => {            // tap on backdrop closes
        const r = $("dlg").getBoundingClientRect();
        if (e.target === $("dlg") && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) $("dlg").close();
      });
      $("form").addEventListener("submit", (e) => { e.preventDefault(); this._save(); });
      for (const id of ["host", "svc"]) {
        $(id).addEventListener("input", () => this._validate(false));
        $(id).addEventListener("blur", () => { if ($(id).value) { $(id).dataset.touched = "1"; this._validate(false); } });
      }
      $("del").addEventListener("click", () => this._showConfirm(true));
      $("scheme").addEventListener("change", () => { this._schemeChanged(); this._validate(false); $("svc").focus(); });
      $("svc").addEventListener("input", () => {             // pasted a full URL? split it up
        const m = /^([a-z0-9+]+):\/\/(.*)$/i.exec($("svc").value.trim());
        if (m && $("scheme").value !== "other" && SCHEMES.includes(m[1].toLowerCase())) {
          $("scheme").value = m[1].toLowerCase(); $("svc").value = m[2]; this._schemeChanged();
        }
      });
      $("hostMode").addEventListener("click", () => {
        const full = this._fullHost(), d = this._domain();
        if (this._hostMode === "sub") { this._setHostMode("full"); $("host").value = full; }
        else { this._setHostMode("sub"); $("host").value = full === d ? "" : full.endsWith("." + d) ? full.slice(0, -d.length - 1) : ""; }
        this._validate(false); $("host").focus();
      });
      $("cCancel").addEventListener("click", () => this._showConfirm(false));
      $("cOk").addEventListener("click", () => this._delete());
      $("mvUp").addEventListener("click", () => this._move("up"));
      $("mvDown").addEventListener("click", () => this._move("down"));
      $("power").addEventListener("click", (e) => { e.preventDefault(); this._onPower(); });
      $("tExtend").addEventListener("click", () => this._timerAction("extend_timer", $("tExtend"), "extended"));
      $("tCancel").addEventListener("click", () => this._timerAction("cancel_timer", $("tCancel"), "timerStopped"));
      $("pCancel").addEventListener("click", () => $("dlg").close());
      $("pOk").addEventListener("click", () => this._powerOff());
    }

    _applyStaticTexts() {
      const $ = this.$, t = (k) => this._t(k);
      $("add").title = t("add"); $("add").setAttribute("aria-label", t("add"));
      $("search").placeholder = t("search");
      $("lHost").textContent = t("hostname"); $("lPath").textContent = t("path"); $("path").placeholder = t("pathPh");
      $("lSvc").textContent = t("service"); $("optOther").textContent = t("otherOpt");
      $("lTls").textContent = t("noTls"); $("hTls").textContent = t("noTlsHint");
      $("lAdv").textContent = t("advanced"); $("lHH").textContent = t("hostHeader"); $("lSni").textContent = t("sni");
      $("hh").placeholder = t("unchanged"); $("sni").placeholder = t("unchanged");
      $("lDns").textContent = t("manageDns"); $("lOw").textContent = t("overwriteDns"); $("hOw").textContent = t("overwriteHint");
      $("lOrder").textContent = t("order"); $("mvUp").title = t("up"); $("mvDown").title = t("down");
      $("mvUp").setAttribute("aria-label", t("up")); $("mvDown").setAttribute("aria-label", t("down"));
      $("del").textContent = t("delete"); $("cancel").textContent = t("cancel"); $("save").textContent = t("save");
      $("lKeep").textContent = t("keepDns"); $("cCancel").textContent = t("cancel"); $("cOk").textContent = t("delete");
      $("dClose").setAttribute("aria-label", t("cancel"));
      $("pCancel").textContent = t("cancel"); $("pOk").textContent = t("switchOff");
    }

    /* -------------------------------------------------------- card content */
    _renderList(texts = false) {
      if (!this._built || !this._hass) return;
      const $ = this.$;
      if (texts || !this._textsDone) { this._applyStaticTexts(); this._textsDone = true; this._lastLang = lang(this._hass); }
      const st = this._stateObj();
      if (!st) {
        $("title").textContent = this._config?.title || "xCloudy";
        $("subtitle").textContent = "";
        $("add").hidden = true; $("searchBox").hidden = true; $("warn").hidden = true; $("footer").textContent = "";
        $("list").innerHTML = `<li class="empty">${esc(this._t("noEntity"))}</li>`;
        return;
      }
      const a = st.attributes;
      const status = a.tunnel_status || "unknown";
      const color = { healthy: "var(--success-color, #43a047)", degraded: "var(--warning-color, #ff9800)",
        down: "var(--error-color, #db4437)", inactive: "var(--error-color, #db4437)" }[status] || "var(--disabled-text-color, #9e9e9e)";
      this.style.setProperty("--xc-status", color);
      $("add").hidden = st.state === "unavailable";
      $("title").textContent = this._config.title || a.tunnel_name || "xCloudy";
      const conns = a.connections ?? 0;
      const sw = this._switchState();
      const pending = sw?.attributes?.pending;
      $("power").hidden = !sw;
      if (sw) {
        $("power").checked = sw.state === "on";
        $("power").disabled = sw.state === "unavailable" || !!pending;
        const label = this._t(sw.state === "on" ? "powerOff" : "powerOn");
        $("power").title = label; $("power").setAttribute("aria-label", label);
      }
      $("subtitle").innerHTML = pending
        ? `<span class="dot pending"></span>${esc(this._t(pending))}`
        : `<span class="dot"></span>${esc((I18N[lang(this._hass)].status[status]) || status)} · ${conns} ${esc(this._t(conns === 1 ? "connection" : "connections"))}`;
      this._renderTimer();
      $("warn").hidden = !a.config_src || a.config_src === "cloudflare";
      $("warnText").textContent = this._t("localWarn");

      const routes = a.routes || [];
      const showSearch = this._config.show_search === true || (this._config.show_search === "auto" && routes.length > 6);
      $("searchBox").hidden = !showSearch;
      const q = showSearch ? $("search").value.trim().toLowerCase() : "";
      const shown = routes.map((r, i) => [r, i]).filter(([r]) => !q || `${r.hostname} ${r.service} ${r.path || ""}`.toLowerCase().includes(q));

      if (!routes.length) {
        $("list").innerHTML = `<li class="empty"><b>${esc(this._t("empty"))}</b>${esc(this._t("emptyHint"))}</li>`;
      } else if (!shown.length) {
        $("list").innerHTML = `<li class="empty">${esc(this._t("noMatch"))}</li>`;
      } else {
        $("list").innerHTML = shown.map(([r, i]) => {
          const tags = [];
          if (r.no_tls_verify) tags.push(this._t("tlsTag"));
          if (r.http_host_header) tags.push(`Host: ${r.http_host_header}`);
          if (r.origin_server_name) tags.push(`SNI: ${r.origin_server_name}`);
          const url = `https://${r.hostname}${r.path && !/[\^$*+?\\[\]()|]/.test(r.path) ? r.path : ""}`;
          return `<li class="row" data-i="${i}" tabindex="0" role="button" aria-label="${esc(r.hostname)}">
              <div class="main">
                <div class="host"><span>${this._hostHtml(r.hostname)}</span>${r.path ? `<span class="chip">${esc(r.path)}</span>` : ""}</div>
                <div class="svc">${esc(r.service)}</div>
                ${tags.length ? `<div class="tags">${tags.map((x) => `<span class="tag">${esc(x)}</span>`).join("")}</div>` : ""}
              </div>
              <a class="icon-btn open" href="${esc(url)}" target="_blank" rel="noopener" title="${esc(this._t("openSite"))}" aria-label="${esc(this._t("openSite"))}">${icon("open")}</a>
              ${icon("chevron", "chev")}
            </li>`;
        }).join("");
      }
      $("footer").innerHTML = a.catch_all ? `${esc(this._t("others"))} → <code>${esc(a.catch_all)}</code>` : "";
    }

    /* -------------------------------------------------------- service (scheme + target) */
    _setService(svc) {
      const $ = this.$, m = /^([a-z0-9+]+):\/\/(.*)$/i.exec(svc || "");
      if (!svc) { $("scheme").value = "http"; $("svc").value = ""; }
      else if (m && SCHEMES.includes(m[1].toLowerCase())) { $("scheme").value = m[1].toLowerCase(); $("svc").value = m[2]; }
      else { $("scheme").value = "other"; $("svc").value = svc; }
      this._schemeChanged();
    }
    _schemeChanged() {
      const $ = this.$, s = $("scheme").value;
      $("svc").placeholder = s === "other" ? "http_status:404" : s === "ssh" ? "192.168.1.20:22" : s === "rdp" ? "192.168.1.30:3389" : "192.168.1.20:8080";
      $("hSvc").textContent = this._t(s === "other" ? "otherHint" : "serviceHint");
      $("tlsRow").hidden = !(s === "https" || s === "other" || $("tls").checked);
    }
    _serviceValue() {
      const s = this.$("scheme").value, v = this.$("svc").value.trim();
      return s === "other" ? v : `${s}://${v}`;
    }
    _serviceValid() {
      const s = this.$("scheme").value, v = this.$("svc").value.trim();
      return s === "other" ? SVC_RE.test(v) : TARGET_RE.test(v);
    }

    /* -------------------------------------------------------- domain handling */
    _domain() { return (this._attrs().domain || "").toLowerCase(); }
    _setHostMode(mode) {
      const $ = this.$, d = this._domain();
      this._hostMode = d ? mode : "full";
      const sub = this._hostMode === "sub";
      $("hostWrap").classList.toggle("sub", sub);
      $("suffix").textContent = d ? "." + d : "";
      $("lHost").textContent = this._t(sub ? "subdomain" : "hostname");
      $("host").placeholder = sub ? this._t("subPh") : "app.example.com";
      $("hHost").textContent = sub ? this._t("apexHint", { domain: d }) : "";
      $("hostMode").hidden = !d;
      $("hostMode").textContent = sub ? this._t("fullHost") : this._t("useSub", { domain: d });
    }
    _fullHost() {
      const v = this.$("host").value.trim().toLowerCase().replace(/\.+$/, "");
      if (this._hostMode !== "sub") return v;
      return v ? `${v}.${this._domain()}` : this._domain();
    }
    _hostValid() {
      const v = this.$("host").value.trim();
      if (this._hostMode === "sub" && v && !SUB_RE.test(v)) return false;
      return HOST_RE.test(this._fullHost());
    }
    _hostHtml(hostname) {
      const d = this._domain();
      if (d && hostname !== d && hostname.endsWith("." + d)) {
        return `${esc(hostname.slice(0, -d.length - 1))}<span class="dom">.${esc(d)}</span>`;
      }
      return esc(hostname);
    }

    /* -------------------------------------------------------- dialog */
    _openEditor(route) {
      const $ = this.$;
      this._editing = route || null;
      this._applyStaticTexts();
      $("dTitle").textContent = this._t(route ? "editRoute" : "newRoute");
      $("dSub").textContent = this._attrs().tunnel_name || "";
      const d = this._domain(), h = route?.hostname || "";
      if (d && (!route || h === d || h.endsWith("." + d))) {
        this._setHostMode("sub");
        $("host").value = !route || h === d ? "" : h.slice(0, -d.length - 1);
      } else {
        this._setHostMode("full");
        $("host").value = h;
      }
      $("path").value = route?.path || "";
      $("tls").checked = !!route?.no_tls_verify;
      this._setService(route?.service || "");
      $("hh").value = route?.http_host_header || "";
      $("sni").value = route?.origin_server_name || "";
      $("dns").checked = true;
      $("ow").checked = false;
      $("adv").open = !!(route?.http_host_header || route?.origin_server_name);
      delete $("host").dataset.touched; delete $("svc").dataset.touched;
      $("err").textContent = "";
      $("del").hidden = !route;
      $("order").hidden = !route || this._routes().length < 2;
      this._syncOrderButtons();
      this._showConfirm(false);
      this._validate(false);
      $("dlg").showModal();
      (route ? $("svc") : $("host")).focus();
    }

    _syncOrderButtons() {
      if (!this._editing) return;
      const routes = this._routes();
      const i = routes.findIndex((r) => r.hostname === this._editing.hostname && (r.path || "") === (this._editing.path || ""));
      this.$("mvUp").disabled = i <= 0;
      this.$("mvDown").disabled = i < 0 || i >= routes.length - 1;
    }

    _showConfirm(on) {
      const $ = this.$;
      $("viewEdit").hidden = on;
      $("viewConfirm").hidden = !on;
      $("viewPower").hidden = true;
      $("dTitle").textContent = on ? this._t("confirmDelete") : this._t(this._editing ? "editRoute" : "newRoute");
      if (on) {
        const r = this._editing;
        $("cText").innerHTML = esc(this._t("confirmText", { route: "\u0000" })).replace("\u0000", `<code>${esc(r.hostname)}${r.path ? " " + esc(r.path) : ""}</code>`);
        $("keep").checked = false;
        $("cErr").textContent = "";
        $("cCancel").focus();
      }
    }

    _validate(all) {
      const $ = this.$;
      let ok = true;
      for (const [id, re, msg, f] of [["host", HOST_RE, "invalidHost", "fHost"], ["svc", SVC_RE, "invalidService", "fSvc"]]) {
        const valid = id === "host" ? this._hostValid() : this._serviceValid();
        const show = !valid && (all || $(id).dataset.touched);
        const hostMsg = this._hostMode === "sub" ? "invalidSub" : msg;
        const svcMsg = $("scheme").value === "other" ? msg : "invalidTarget";
        $(id === "host" ? "eHost" : "eSvc").textContent = show ? this._t(id === "host" ? hostMsg : svcMsg) : "";
        $(f).classList.toggle("invalid", !!show);
        ok = ok && valid;
      }
      return ok;
    }

    async _call(service, data, btn, errEl) {
      btn.disabled = true; btn.classList.add("loading"); errEl.textContent = "";
      try {
        await this._hass.callService("xcloudy", service, data);
        return true;
      } catch (err) {
        errEl.textContent = await this._errorText(err);
        return false;
      } finally {
        btn.disabled = false; btn.classList.remove("loading");
      }
    }

    async _onPower() {
      const sw = this._switchState();
      if (!sw || sw.state === "unavailable" || sw.attributes?.pending) return;
      if (sw.state === "on") return this._openPowerConfirm();
      try {
        await this._hass.callService("switch", "turn_on", { entity_id: sw.entity_id });
      } catch (err) {
        this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message: await this._errorText(err) }, bubbles: true, composed: true }));
      }
    }

    _openPowerConfirm() {
      const $ = this.$;
      this._applyStaticTexts();
      $("viewEdit").hidden = true; $("viewConfirm").hidden = true; $("viewPower").hidden = false;
      $("dTitle").textContent = this._t("confirmPowerOff");
      $("dSub").textContent = this._attrs().tunnel_name || "";
      const host = this._switchState()?.attributes?.host || "";
      $("pText").innerHTML = esc(this._t("powerOffText", { host: "\u0000" })).replace("\u0000", `<code>${esc(host)}</code>`);
      $("pErr").textContent = "";
      $("dlg").showModal();
      $("pCancel").focus();
    }

    async _powerOff() {
      const $ = this.$, sw = this._switchState();
      if (!sw) return;
      $("pOk").disabled = true; $("pOk").classList.add("loading"); $("pErr").textContent = "";
      try {
        await this._hass.callService("switch", "turn_off", { entity_id: sw.entity_id });
        $("dlg").close();
      } catch (err) {
        $("pErr").textContent = await this._errorText(err);
      } finally {
        $("pOk").disabled = false; $("pOk").classList.remove("loading");
      }
    }

    /** Backend errors carry a translation key – localize them in the user's HA language. */
    async _errorText(err) {
      try {
        if (err?.translation_key && err.translation_domain === "xcloudy" && this._hass.loadBackendTranslation) {
          const localize = await this._hass.loadBackendTranslation("exceptions", "xcloudy");
          const msg = localize(`component.xcloudy.exceptions.${err.translation_key}.message`, err.translation_placeholders || {});
          if (msg) return msg;
        }
      } catch (_) { /* fall back to the raw message */ }
      return String(err?.message || err).replace(/^Validation error:\s*/, "");
    }

    _notify(key) {
      this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message: this._t(key) }, bubbles: true, composed: true }));
    }

    async _save() {
      const $ = this.$;
      if (!this._validate(true)) { this.shadowRoot.querySelector(".field.invalid input")?.focus(); return; }
      const tunnel = this._attrs().tunnel_id;
      const fields = {
        service: this._serviceValue(),
        no_tls_verify: $("tls").checked,
        http_host_header: $("hh").value.trim(),
        origin_server_name: $("sni").value.trim(),
        manage_dns: $("dns").checked,
        overwrite_dns: $("ow").checked,
      };
      const r = this._editing;
      const ok = r
        ? await this._call("update_route", { tunnel, hostname: r.hostname, path: r.path || "",
            new_hostname: this._fullHost(), new_path: $("path").value.trim(), ...fields }, $("save"), $("err"))
        : await this._call("add_route", { tunnel, hostname: this._fullHost(), path: $("path").value.trim(), ...fields }, $("save"), $("err"));
      if (ok) { $("dlg").close(); this._notify("saved"); }
    }

    async _delete() {
      const $ = this.$, r = this._editing;
      const ok = await this._call("delete_route", { tunnel: this._attrs().tunnel_id, hostname: r.hostname, path: r.path || "", keep_dns: $("keep").checked }, $("cOk"), $("cErr"));
      if (ok) { $("dlg").close(); this._notify("deleted"); }
    }

    async _move(direction) {
      const $ = this.$, r = this._editing;
      const btn = direction === "up" ? $("mvUp") : $("mvDown");
      const ok = await this._call("move_route", { tunnel: this._attrs().tunnel_id, hostname: r.hostname, path: r.path || "", direction }, btn, $("err"));
      if (ok) {
        // state arrives via websocket shortly; update buttons once it does
        setTimeout(() => this._syncOrderButtons(), 400);
        this._notify("moved");
      }
    }
  }

  /* ================================================================== editor */
  class XCloudyCardEditor extends HTMLElement {
    setConfig(config) { this._config = { ...config }; this._render(); }
    set hass(hass) { const first = !this._hass; this._hass = hass; if (first) this._render(); }

    _render() {
      if (!this._hass || !this._config) return;
      const L = I18N[lang(this._hass)];
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      const sensors = routeSensors(this._hass);
      const current = this._config.entity || sensors[0] || "";
      this.shadowRoot.innerHTML = `
        <style>
          label { display: block; margin-bottom: 16px; font-size: 12px; font-weight: 500; color: var(--secondary-text-color); }
          select, input[type=text] { display: block; width: 100%; box-sizing: border-box; margin-top: 4px; height: 44px; padding: 0 12px; border-radius: 8px;
            border: 1px solid var(--divider-color); background: var(--secondary-background-color, transparent); color: var(--primary-text-color); font: inherit; font-size: 15px; }
          .chk { display: flex; align-items: center; gap: 10px; font-size: 14px; font-weight: 400; color: var(--primary-text-color); }
          .note { margin: -6px 0 16px 28px; padding: 10px 12px; border-radius: 8px; font-size: 13px; line-height: 1.45; color: var(--primary-text-color);
            background: color-mix(in srgb, var(--warning-color, #ff9800) 14%, transparent); }
          .note.ok { background: color-mix(in srgb, var(--success-color, #43a047) 14%, transparent); }
          .note a { color: var(--primary-color); font-weight: 500; }
        </style>
        <label>${esc(L.edEntity)}
          <select id="entity">${sensors.map((eid) => {
            const a = this._hass.states[eid].attributes;
            return `<option value="${esc(eid)}" ${eid === current ? "selected" : ""}>${esc(a.tunnel_name || a.friendly_name || eid)} (${esc(eid)})</option>`;
          }).join("")}</select>
        </label>
        <label>${esc(L.edTitle)}<input type="text" id="title" value="${esc(this._config.title || "")}"></label>
        <label class="chk"><input type="checkbox" id="search" ${this._config.show_search === true ? "checked" : ""}> ${esc(L.edSearch)}</label>
        <label class="chk"><input type="checkbox" id="control" ${this._config.show_control !== false ? "checked" : ""}> ${esc(L.edControl)}</label>
        ${this._config.show_control !== false ? (() => {
          const sw = findSwitch(this._hass, current);
          return sw
            ? `<div class="note ok">${esc(L.edControlReady.replace("{entity}", sw))}</div>`
            : `<div class="note">${esc(L.edControlMissing)} <a href="/config/integrations/integration/xcloudy" target="_top">${esc(L.edOpenSettings)}</a></div>`;
        })() : ""}`;
      const emit = () => {
        const cfg = { ...this._config, entity: this.shadowRoot.getElementById("entity").value };
        const title = this.shadowRoot.getElementById("title").value.trim();
        if (title) cfg.title = title; else delete cfg.title;
        if (this.shadowRoot.getElementById("search").checked) cfg.show_search = true; else delete cfg.show_search;
        cfg.show_control = this.shadowRoot.getElementById("control").checked;
        this._config = cfg;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: cfg }, bubbles: true, composed: true }));
      };
      this.shadowRoot.getElementById("entity").addEventListener("change", emit);
      this.shadowRoot.getElementById("title").addEventListener("change", emit);
      this.shadowRoot.getElementById("search").addEventListener("change", emit);
      this.shadowRoot.getElementById("control").addEventListener("change", () => { emit(); this._render(); });
      this.shadowRoot.getElementById("entity").addEventListener("change", () => this._render());
    }
  }

  if (!customElements.get("xcloudy-card")) customElements.define("xcloudy-card", XCloudyCard);
  if (!customElements.get("xcloudy-card-editor")) customElements.define("xcloudy-card-editor", XCloudyCardEditor);
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === "xcloudy-card")) {
    window.customCards.push({
      type: "xcloudy-card",
      name: "xCloudy Tunnel",
      description: "View, add, edit and delete Cloudflare Tunnel routes.",
      preview: true,
      documentationURL: "https://github.com/xarxfy/xcloudy-tunnel-manager",
    });
  }
  console.info(`%c xCloudy Card %c ${CARD_VERSION} `, "background:#007aff;color:#fff;border-radius:4px 0 0 4px;padding:2px 6px", "background:#e5e5ea;color:#000;border-radius:0 4px 4px 0;padding:2px 6px");
})();
