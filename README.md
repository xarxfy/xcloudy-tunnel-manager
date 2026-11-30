# xCloudy Tunnel Manager für Home Assistant

Verwalte die Routen (Public Hostnames) deiner **Cloudflare Tunnel** direkt aus Home Assistant – mit eigener Dashboard-Karte, Aktionen für Automationen und Sensoren für den Tunnel-Status.

## Funktionen

- **Dashboard-Karte** `custom:xcloudy-card`: zeigt Status und Routen eines Tunnels. Über **+** öffnet sich ein Dialog zum Anlegen; ein Tipp auf eine Route öffnet sie zum Bearbeiten, Verschieben oder Löschen. Die Karte wird automatisch geladen – keine Ressource nötig.
- **Aktionen** `xcloudy.add_route`, `xcloudy.update_route`, `xcloudy.delete_route`, `xcloudy.move_route` – nutzbar in Skripten, Automationen und per Sprachassistent.
- **DNS inklusive**: Der CNAME auf `<tunnel-id>.cfargotunnel.com` wird automatisch angelegt, beim Umbenennen umgezogen und beim Löschen entfernt.
- **Pro Tunnel ein Gerät** mit den Entitäten *Verbunden*, *Status*, *Verbindungen* und *Routen*. Neue Tunnel erscheinen automatisch.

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
