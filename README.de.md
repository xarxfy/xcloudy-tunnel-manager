[English](README.md) · **Deutsch**

# xCloudy Tunnel Manager für Home Assistant

Verwalte die Routen (Public Hostnames) deiner **Cloudflare Tunnel** direkt aus Home Assistant – mit eigener Dashboard-Karte, Aktionen für Automationen und Sensoren für den Tunnel-Status.

<p align="center">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/card-light.png" width="48%" alt="Dashboard card, light theme">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/card-dark.png" width="48%" alt="Dashboard card, dark theme">
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/dialog-add-light.png" width="48%" alt="Add route dialog">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/dialog-edit-dark.png" width="48%" alt="Edit route dialog, dark theme">
</p>

## Funktionen

- **Dashboard-Karte** `custom:xcloudy-card`: zeigt Status und Routen eines Tunnels. Über **+** öffnet sich ein Dialog zum Anlegen; ein Tipp auf eine Route öffnet sie zum Bearbeiten, Verschieben oder Löschen. Die Karte wird automatisch geladen – keine Ressource nötig.
- **Aktionen** `xcloudy.add_route`, `xcloudy.update_route`, `xcloudy.delete_route`, `xcloudy.move_route` – nutzbar in Skripten, Automationen und per Sprachassistent.
- **DNS inklusive**: Der CNAME auf `<tunnel-id>.cfargotunnel.com` wird automatisch angelegt, beim Umbenennen umgezogen und beim Löschen entfernt.
- **Pro Tunnel ein Gerät** mit den Entitäten *Verbunden*, *Status*, *Verbindungen* und *Routen*. Neue Tunnel erscheinen automatisch.

## Feste Domain pro Tunnel

Unter **Konfigurieren → Tunnel → Domain festlegen** kannst du jedem Tunnel eine Domain zuweisen, z.B. `example.com`.

- In der Karte gibst du dann nur noch die **Subdomain** ein – `.example.com` steht fest dahinter. Leer lassen = die Domain selbst. Über *„Andere Domain verwenden“* geht im Einzelfall trotzdem ein vollständiger Hostname.
- In Aktionen reicht `hostname: app` (wird zu `app.example.com`), `hostname: "@"` steht für die Domain selbst. Vollständige Hostnamen funktionieren weiterhin.

## Tunnel ein- und ausschalten

Läuft `cloudflared` auf einem eigenen Rechner/LXC, kann Home Assistant ihn per SSH starten und stoppen:

1. **Einstellungen → Geräte & Dienste → xCloudy → Konfigurieren**, Tunnel wählen → *Ein/Aus-Steuerung & Timer*.
2. *Steuerung aktivieren*, SSH-Host, Benutzer und Pfad zum privaten Schlüssel eintragen (z.B. `/config/.ssh/ha_cloudflared`, ohne Passwort). Start-/Stopp-Befehl sind mit `systemctl start|stop cloudflared` vorbelegt.
3. Beim Speichern wird die Verbindung getestet; der Host-Schlüssel wird beim ersten Verbinden gespeichert.

Danach gibt es pro Tunnel den Schalter `switch.<tunnel>_tunnel`. Sein Zustand folgt dem echten Tunnel-Status bei Cloudflare; bis Cloudflare die Änderung meldet, zeigt er *Wird gestartet/gestoppt*. In der Karte erscheint der Schalter oben rechts – vor dem Ausschalten kommt eine Rückfrage.

> **Achtung:** Erreichst du Home Assistant selbst über diesen Tunnel, sperrst du dich beim Ausschalten von unterwegs aus.

## Automatisch ausschalten (Timer)

Für Tunnel mit eingerichteter Steuerung läuft ab dem Einschalten ein Timer – egal ob über die Karte, eine Automation oder direkt auf dem Server eingeschaltet. **Standard: 2 Stunden.**

| Entität | Bedeutung |
|---|---|
| `number.<tunnel>_automatisch_aus_nach` | Dauer in Minuten, `0` = nie automatisch ausschalten. Änderungen gelten auch für einen laufenden Timer. |
| `sensor.<tunnel>_schaltet_aus_um` | Zeitpunkt des Ausschaltens (leer, wenn kein Timer läuft). Übersteht Neustarts. |

In der Karte erscheint bei laufendem Timer eine Zeile *„Aus um 18:45 · noch 1 h 23 min“* mit **+30 min** und ✕ (Timer stoppen, Tunnel bleibt an).

Aktionen: `xcloudy.extend_timer` (optional `minutes`) und `xcloudy.cancel_timer`.
Warnzeit (Standard 15 min) und Verlängerung (Standard 30 min) stellst du unter **Konfigurieren** ein.

Ereignisse für eigene Automationen:

| Ereignis | Wann |
|---|---|
| `xcloudy_auto_off_warning` | X Minuten vor dem Ausschalten |
| `xcloudy_auto_off` | Tunnel wurde automatisch ausgeschaltet |
| `xcloudy_auto_off_failed` | Ausschalten hat nicht geklappt (z.B. SSH-Fehler) |

Daten: `tunnel_id`, `tunnel_name`, `off_at`, `minutes_left`, `extend_minutes`, `switch_entity_id`.

### Benachrichtigung aufs Handy (Blueprint)

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxarxfy%2Fxcloudy-tunnel-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxcloudy%2Fauto_off_notify.yaml)

Schickt kurz vor dem Ausschalten eine Benachrichtigung an die Home-Assistant-App mit den Buttons **Verlängern** und **Jetzt ausschalten**. Nach dem Import eine Automation daraus erstellen und das Handy auswählen.

## Voraussetzungen

- Home Assistant 2025.1 oder neuer
- Ein **remote-managed** Cloudflare Tunnel (im Dashboard angelegt)
- Ein Cloudflare-API-Token ([hier erstellen](https://dash.cloudflare.com/profile/api-tokens)) mit:
  - Account › **Cloudflare Tunnel** › Bearbeiten
  - Zone › **DNS** › Bearbeiten
  - Zone › **Zone** › Lesen

## Installation über HACS

1. HACS → ⋮ → **Benutzerdefinierte Repositories** → URL dieses Repos, Typ **Integration**.
2. *xCloudy Tunnel Manager* installieren und Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → xCloudy Tunnel Manager**, Token einfügen.

Manuell: Ordner `custom_components/xcloudy` nach `/config/custom_components/` kopieren und neu starten.

## Dashboard-Karte

Im Dashboard **Karte hinzufügen → xCloudy Tunnel** wählen, oder per YAML:

```yaml
type: custom:xcloudy-card
entity: sensor.homelab_routen   # Routen-Sensor des Tunnels
title: Homelab                  # optional
show_search: true               # optional, Standard: ab 7 Routen automatisch
show_control: true              # optional, Ein/Aus-Schalter anzeigen (Standard: an, sofern Steuerung eingerichtet)
```

### Aussehen des Dialogs

Der Dialog der Karte ist milchig-transparent und übernimmt die Farben deines Themes. Im Theme anpassbar:

```yaml
xcloudy-dialog-opacity: 90%          # Deckkraft der Grundfläche (Standard 82%)
xcloudy-dialog-blur: blur(28px)      # Weichzeichner, "none" zum Abschalten
xcloudy-dialog-tint: rgba(…)         # Farbschleier über der Fläche
```

## Aktionen

```yaml
action: xcloudy.add_route
data:
  tunnel: homelab                 # Name oder ID
  hostname: app.example.com
  service: http://192.168.1.20:8080
  no_tls_verify: false            # optional
  path: ^/api                     # optional
```

```yaml
action: xcloudy.update_route
data:
  tunnel: homelab
  hostname: app.example.com       # bestehende Route
  service: http://192.168.1.21:8080   # nur angegebene Felder werden geändert
```

```yaml
action: xcloudy.delete_route
data:
  tunnel: homelab
  hostname: app.example.com
  keep_dns: false
```

Alle Aktionen liefern optional eine Antwort (`response_variable`) mit einem Protokoll der durchgeführten Schritte.

### Beispiel: Benachrichtigung, wenn ein Tunnel offline geht

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.homelab_verbunden
    to: "off"
    for: "00:02:00"
actions:
  - action: notify.notify
    data:
      message: "Cloudflare Tunnel homelab ist offline."
```

## Hinweise

- Die Routen-Liste steht im Attribut `routes` des Routen-Sensors und wird nicht in der Datenbank gespeichert.
- Tunnel, die lokal per `config.yml` konfiguriert sind, können nicht über die API verwaltet werden – die Karte weist darauf hin.
- Abfrageintervall: 60 Sekunden. Änderungen über die Karte oder Aktionen sind sofort sichtbar.
