# xCloudy Tunnel Manager for Home Assistant

**English** · [Deutsch](README.de.md)

Manage the routes (public hostnames) of your **Cloudflare Tunnels** straight from Home Assistant – with a dedicated dashboard card, actions for automations, and sensors for the tunnel status.

<p align="center">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/card-light.png" width="48%" alt="Dashboard card, light theme">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/card-dark.png" width="48%" alt="Dashboard card, dark theme">
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/dialog-add-light.png" width="48%" alt="Add route dialog">
  <img src="https://raw.githubusercontent.com/xarxfy/xcloudy-tunnel-manager/main/docs/images/dialog-edit-dark.png" width="48%" alt="Edit route dialog, dark theme">
</p>

## Features

- **Dashboard card** `custom:xcloudy-card`: shows the status and routes of a tunnel. **+** opens a dialog to add a route; tapping a route lets you edit, reorder or delete it. The card loads automatically – no resource needed.
- **Actions** `xcloudy.add_route`, `xcloudy.update_route`, `xcloudy.delete_route`, `xcloudy.move_route` – usable in scripts, automations and voice assistants.
- **DNS included**: the CNAME to `<tunnel-id>.cfargotunnel.com` is created automatically, moved when you rename a route, and removed when you delete it.
- **One device per tunnel** with the entities *Connected*, *Status*, *Connections* and *Routes*. New tunnels show up automatically.
- **Multiple tunnels** and multiple Cloudflare accounts.

## Fixed domain per tunnel

Under **Configure → Tunnel → Set domain** you can assign a domain to each tunnel, e.g. `example.com`.

- In the card you then only type the **subdomain** – `.example.com` is fixed behind it. Leave it empty for the domain itself. *"Use a different domain"* still lets you enter a full hostname for a single route.
- In actions `hostname: app` is enough (becomes `app.example.com`); `hostname: "@"` stands for the domain itself. Full hostnames keep working.

## Turning the tunnel on and off

If `cloudflared` runs on its own machine/LXC, Home Assistant can start and stop it over SSH:

1. **Settings → Devices & services → xCloudy → Configure**, pick the tunnel → *On/off control & timer*.
2. Enable *control*, enter SSH host, user and the path to a private key (e.g. `/config/.ssh/ha_cloudflared`, no passphrase). Start/stop commands default to `systemctl start|stop cloudflared`.
3. The connection is tested on save; the host key is remembered on first connect.

Each tunnel then gets a switch `switch.<tunnel>_tunnel`. Its state follows the real tunnel status at Cloudflare; until Cloudflare reports the change it shows *starting/stopping*. In the card the switch appears top right – turning it off asks for confirmation. You can hide it per card with `show_control: false`.

> **Careful:** if you reach Home Assistant itself through this tunnel, turning it off remotely locks you out.

## Auto-off timer

For tunnels with control set up, a timer starts whenever the tunnel is switched on – whether via the card, an automation, or directly on the server. **Default: 2 hours.**

| Entity | Meaning |
|---|---|
| `number.<tunnel>_auto_off_after` | Duration in minutes, `0` = never switch off automatically. Changes also apply to a running timer. |
| `sensor.<tunnel>_turns_off_at` | When the tunnel will be switched off (empty if no timer is running). Survives restarts. |

While a timer runs, the card shows *"Off at 6:45 PM · 1 h 23 min left"* with **+30 min** and ✕ (stop the timer, tunnel stays on).

Actions: `xcloudy.extend_timer` (optional `minutes`) and `xcloudy.cancel_timer`.
Warning time (default 15 min) and extension (default 30 min) are set under **Configure**.

Events for your own automations:

| Event | When |
|---|---|
| `xcloudy_auto_off_warning` | X minutes before switching off |
| `xcloudy_auto_off` | The tunnel was switched off automatically |
| `xcloudy_auto_off_failed` | Switching off failed (e.g. SSH error) |

Event data: `tunnel_id`, `tunnel_name`, `off_at`, `minutes_left`, `extend_minutes`, `switch_entity_id`.

### Phone notification (blueprint)

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxarxfy%2Fxcloudy-tunnel-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxcloudy%2Fauto_off_notify.yaml)

Sends a notification to the Home Assistant app shortly before the tunnel is switched off, with **Extend** and **Turn off now** buttons. After importing, create an automation from it and pick your phone.

## Requirements

- Home Assistant 2025.1 or newer
- A **remotely-managed** Cloudflare Tunnel (created in the Cloudflare dashboard)
- A Cloudflare API token ([create one here](https://dash.cloudflare.com/profile/api-tokens)) with:
  - Account › **Cloudflare Tunnel** › Edit
  - Zone › **DNS** › Edit
  - Zone › **Zone** › Read

## Installation via HACS

1. HACS → ⋮ → **Custom repositories** → URL of this repo, type **Integration**.
2. Install *xCloudy Tunnel Manager* and restart Home Assistant.
3. **Settings → Devices & services → Add integration → xCloudy Tunnel Manager**, paste your token.

Manual: copy the folder `custom_components/xcloudy` to `/config/custom_components/` and restart.

## Dashboard card

In your dashboard choose **Add card → xCloudy Tunnel**, or use YAML:

```yaml
type: custom:xcloudy-card
entity: sensor.homelab_routes   # the tunnel's Routes sensor
title: Homelab                  # optional
show_search: true               # optional, default: automatic from 7 routes
show_control: true              # optional, show the on/off switch (default: on if control is set up)
```

### Dialog appearance

The card's dialog is frosted and adapts to the colors of your theme. Tunable in the theme:

```yaml
xcloudy-dialog-opacity: 90%          # opacity of the surface (default 82%)
xcloudy-dialog-blur: blur(28px)      # blur, "none" to disable
xcloudy-dialog-tint: rgba(…)         # color veil over the surface
```

## Actions

```yaml
action: xcloudy.add_route
data:
  tunnel: homelab                 # name or ID
  hostname: app.example.com
  service: http://192.168.1.20:8080
  no_tls_verify: false            # optional
  path: ^/api                     # optional
```

```yaml
action: xcloudy.update_route
data:
  tunnel: homelab
  hostname: app.example.com       # existing route
  service: http://192.168.1.21:8080   # only the fields you give are changed
```

```yaml
action: xcloudy.delete_route
data:
  tunnel: homelab
  hostname: app.example.com
  keep_dns: false
```

All actions can optionally return a response (`response_variable`) with a log of the steps taken.

### Example: notify when a tunnel goes offline

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.homelab_connected
    to: "off"
    for: "00:02:00"
actions:
  - action: notify.notify
    data:
      message: "Cloudflare tunnel homelab is offline."
```

## Notes

- The route list lives in the `routes` attribute of the Routes sensor and is not stored in the database.
- Tunnels configured locally via `config.yml` cannot be managed through the API – the card points this out.
- Polling interval: 60 seconds. Changes made through the card or actions show up immediately.
- Translations: English and German (integration, card and errors follow your Home Assistant language).
