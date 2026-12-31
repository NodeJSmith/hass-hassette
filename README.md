# Hassette for Home Assistant

A Home Assistant custom integration for [Hassette](https://github.com/NodeJSmith/hassette), the async
automation framework. It connects Home Assistant to one hassette server and gives each hassette app a
device with three entities:

| Entity | Example | What it does |
|---|---|---|
| Switch | `switch.motion_lights` | On while the app runs. Turn it off to stop the app, on to start it. |
| Reload button | `button.motion_lights_reload` | Stops the app and starts it again. A stopped app stays stopped; a failed one is tried again. |
| Status sensor | `sensor.motion_lights_status` | The app's lifecycle status (below). |

All app devices sit under a **Hassette** hub device, which shows the server's version and links to
hassette's web UI. Each app device's **Visit** link opens that app's page in hassette.

## Requirements

- Home Assistant 2026.11.0 or newer
- Home Assistant's built-in **Marketplace** or [HACS](https://hacs.xyz)
- A hassette server that Home Assistant can reach over HTTP. hassette 0.73 or newer: an older hassette
  serves an API this integration can't use, and Home Assistant raises a repair telling you to upgrade.

## Install

Hassette isn't in the Marketplace catalog yet, so it's added from its GitHub link. This button opens it in
your Home Assistant and offers to add it. It opens the Marketplace on Home Assistant 2026.11 and newer,
and HACS on earlier versions:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=NodeJSmith&repository=hass-hassette&category=integration)

**Home Assistant 2026.11 and newer:**

1. Use the button, or go to **Settings → Marketplace → Add from link** and enter
   `https://github.com/NodeJSmith/hass-hassette`. Adding a repository from a link asks you to connect
   GitHub the first time.
2. Open **Hassette** and select **Install**. The integration's setup opens when the install finishes, with
   no restart. If you close it, add it later under **Settings → Devices & services → Add integration**.

**Earlier versions, with HACS:**

1. Use the button, or in HACS open the menu → **Custom repositories** and add
   `https://github.com/NodeJSmith/hass-hassette` with type **Integration**.
2. Find **Hassette** in HACS, download it, and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and pick **Hassette**.

If hassette runs as the Home Assistant add-on, skip the setup form and see
[Pairing with the add-on](#pairing-with-the-add-on). Otherwise, fill in:

| Field | What to enter |
|---|---|
| URL | hassette's address with its port, such as `http://192.168.1.10:8126`. Include any path prefix if hassette sits behind a reverse proxy at a sub-path. Don't put a username or password in the URL. |
| API token | hassette's web API token: `web_api.auth_token` from hassette's config, or the contents of `<data_dir>/.web_api_token` that hassette writes on first start. |
| Verify SSL certificate | Leave on unless hassette serves HTTPS with a self-signed certificate. |

Only one hassette server can be added.

### Pairing with the add-on

The hassette add-on announces itself to Home Assistant, so there's nothing to type:

1. Install the integration as above. On 2026.11 and newer, close the setup form that opens; with HACS,
   restart Home Assistant after downloading.
2. Under **Settings → Devices & services**, Home Assistant shows a **Discovered** Hassette card.
3. Choose **Configure** and confirm. The add-on supplies hassette's address and token.

An integration paired this way follows the add-on: when hassette rejects the token or can't be reached,
the integration reads the add-on's current address and token and reconnects with them. That covers a
token the add-on rotated. Only the add-on it was paired with is read.

### Token or trusted proxy

You can leave the token blank if hassette lists Home Assistant's address in `web_api.trusted_proxies`.
hassette then admits any request from that address that carries no token. That means everything else
at Home Assistant's address (other add-ons, other containers sharing its IP) gets full access to
hassette's API too. A token limits access to what holds the token, so prefer it.

## Entities

Each app is a device, named after the app's display name, under a **Hassette** hub device. The
device and its entities are tied to the app's key in hassette's config (`app_key`), not to its name:

- Renaming the app's display name in hassette renames the device on the next poll. Entity ids keep
  the names they were created with, so automations keep working.
- Renaming the `app_key` makes it a different app to Home Assistant: a new device appears, and the
  old one stays with its entities unavailable until you delete it.
- Two apps with the same display name get entity ids with a `_2` suffix on the second one.

### Status sensor states

| State | Meaning |
|---|---|
| `running` | Every instance of the app is running. |
| `starting` | An instance of the app is starting. |
| `stopping` | An instance of the app is stopping. |
| `degraded` | Some instances run and at least one has failed. |
| `failed` | Every instance has failed. The `error_message` attribute holds the error. |
| `stopped` | The app isn't running: never started, or stopped. |
| `disabled` | The app is disabled in hassette's config, and none of its instances is running. |
| `blocked` | hassette prevented the app from starting, for example with its `--app` filter. |
| `unknown` | hassette reported a status newer than this integration knows. The raw value is in the `server_status` attribute. Update the integration. |

While an app is `failed` or `degraded`, the sensor's `error_message` attribute shows hassette's error
message, cut to 300 characters. Neither `error_message` nor `server_status` is stored in Home
Assistant's history.

### Switch and button

The switch is on for `running` and `degraded`, and off for `stopped` and `failed`. The switch and the
reload button are unavailable while the app is `disabled`, `blocked` or `unknown`, since hassette can't
start them from here, and while it is `starting` or `stopping`.

Reloading an app that was stopped or never started doesn't start it, and Home Assistant shows an error
saying so. Turn on the switch to start it. A failed app is tried again, unless you had stopped it.

A start, stop or reload first waits its turn behind any app that is starting or stopping, then for its
own app to finish, up to 2 minutes in all. If hassette doesn't answer in time, Home Assistant reports that the
outcome is unknown. The action can still go through, and the app's real state shows up on a later refresh.

### Updates

The integration listens to hassette's live updates, so a value your app sets on a declared sensor
or switch, and a change in an app's status, show up in Home Assistant within about a second. It
also polls hassette every 30 seconds, and again right after every switch or button action. One
failed poll is ignored; after two in a row, the app entities become unavailable until hassette
answers again.

If the live connection drops, nothing goes unavailable: values update with each poll instead, and
the integration reconnects after the next poll that reaches hassette. A proxy in front of hassette
has to pass WebSocket connections through for live updates to work.

If you turn off **Enable polling for changes** in the integration's system options, nothing polls
hassette, so a dropped live connection stays down until something refreshes the integration: a
`homeassistant.update_entity` action on one of its entities, or reloading it.

### Entities your apps declare

An app can declare its own buttons, switches, sensors and binary sensors with hassette's
`self.integration`. Each app instance that declares any gets its own device, named after the
instance (`living_room` shows as "Living room") and nested under the app's device, so Home Assistant
names its entities with the app and instance in front, like
`switch.motion_lights_living_room_occupied`. An entity id the app suggests is used when the entity
is first created.

- The entities follow what the instance declares: a new declaration adds an entity as soon as the instance starts (or on the next poll), and
  one the running instance stops declaring is removed, as is the instance's device once it declares
  nothing. Declare it again and it comes back with the entity id, name and area it had.
- They're available only while the instance is running. A stopped or failed instance keeps its
  entities, unavailable. The app can also mark a single entity unavailable, until it sets a value again.
- A switch shows the state the app set. Turning it on or off asks the app to change it.
- A binary sensor is on or off as the app set it. A value other than true or false shows as unknown,
  with a warning in the log, rather than as off.
- An icon the app declares is shown unless you set one for the entity in Home Assistant. An entity
  the app declares as `config` or `diagnostic` is listed under Configuration or Diagnostic on its
  device page; a change to that applies after the integration reloads.
- Attributes the app sets appear on the entity, except names Home Assistant sets itself, such as
  `device_class`, `icon`, `friendly_name`, or a sensor's `state_class` and `last_reset`. Those are
  left out with a warning in the log; declare the icon and the sensor's classes, unit and options instead.
- When an instance leaves hassette's config, its device can be deleted the same way as a removed app's.
  If hassette stops listing the instance at all, Home Assistant shows its entities as no longer provided.

## Actions

### `hassette.send`

Sends a message to your hassette apps by firing a `hassette_message` event on Home Assistant's event
bus. A dashboard button or a script can use it to trigger an app without a helper entity.

| Field | Required | Description |
|---|---|---|
| `name` | Yes | What the message is. Apps match on it to decide whether to act. |
| `data` | No | A mapping of extra values passed with the message. Defaults to `{}`. |

For example, a dashboard button. The outer `data` is the action's data; the inner `data` is the
field:

```yaml
type: button
name: Tracker done
tap_action:
  action: perform-action
  perform_action: hassette.send
  data:
    name: tracker_done
    data:
      room: kitchen
```

hassette receives it as a `hassette_message` event, on the topic `hass.event.hassette_message`, with
the data `{"name": ..., "data": ...}`. An app subscribes to a message by its name and gets the inner
`data` as a typed object:

```python
from dataclasses import dataclass

from hassette import App, D


@dataclass
class TrackerDone:
    room: str | None = None


class Tracker(App):
    async def on_initialize(self) -> None:
        await self.bus.on_hassette_message("tracker_done", handler=self.on_tracker_done, name="tracker.done")

    async def on_tracker_done(self, data: D.MessageData[TrackerDone]) -> None:
        room = data.room
        ...
```

Before it fires, the action reads hassette's health live and checks that hassette's websocket to
Home Assistant is up, since that connection is how hassette receives the event. It fails, and fires
nothing, while the integration isn't loaded, when hassette doesn't answer within a few seconds, or when
it answers that it's disconnected from Home Assistant. A call that returns without an error fired the
event while hassette was connected. It can still be lost if the connection drops right after the check,
and the action can't tell whether an app acted on it.

## Known limitations

- **A stop doesn't survive a hassette restart.** Stopping an app from Home Assistant stops it until
  hassette restarts, then hassette starts it again as its config says. To keep an app off, disable it
  in hassette's config.
- **Apps are controlled as a whole.** An app with several instances has one device, and the switch
  starts or stops all of them.
- **Removed apps keep their devices.** When an app leaves hassette's config, its device stays, with
  its entities unavailable, so a temporary config change doesn't lose your areas and customizations.
  To delete it, open the device and choose **Delete**. That option is offered only once hassette no
  longer has the app in its config. If the app comes back, it reuses its device.
- **While hassette starts up,** every app entity is unavailable until hassette lets apps start.
  Removing an app's device is also refused until then, and while hassette is unreachable, since its
  app list may be incomplete.

## Troubleshooting

**Can't receive hassette's live updates.** The integration couldn't open hassette's live connection,
so values update with each 30-second poll instead of within a second. Nothing goes unavailable. If
hassette is behind a reverse proxy, the proxy has to pass WebSocket connections through (in nginx,
the `Upgrade` and `Connection` headers on the `/api/ws` location). The integration retries after
each poll and logs again once it's receiving updates.

**hassette sent a live update this integration can't read.** hassette is newer than this
integration knows about. Values still update with each poll; update the integration.

**Failed to connect, or timed out connecting.** Check that the URL works from where Home Assistant
runs, not just from your browser. For Home Assistant OS, open the Terminal add-on and run
`curl -s <url>/api/health/live`.

**hassette's API redirected to ….** Something in front of hassette, usually a forward-auth proxy
such as Cloudflare Access, Authelia or Authentik, sent Home Assistant to its login page. hassette's
own token already guards the API, so add a bypass rule for the `/api/` path on that proxy, or point
the integration at an address that skips the proxy (hassette's LAN address). If the redirect target
is just the `https://` form of your URL, use that URL instead.

**Something other than hassette answered the request.** A switch or button press got back a page
that isn't hassette's JSON, typically a proxy's login page answering with success. The action may not
have run. Add the same `/api/` bypass as for a redirect, above.

**hassette's API refused the request (403).** A firewall or proxy rule in front of hassette is
blocking Home Assistant. hassette itself answers a bad token with 401, not 403.

**hassette rejected the token.** If the integration was paired with the add-on, it picks up the add-on's
current token by itself, and asks only if the add-on's token is rejected too. Otherwise Home Assistant asks
for a new token (**Reconfigure** or the re-authentication prompt). Copy the current one from hassette's
config or `.web_api_token` file.

**A "hassette is too old" repair.** Upgrade hassette. The integration retries on its own and clears
the repair once hassette answers with a supported version.

**More detail.** Open the integration's page and choose **Enable debug logging**. That covers the
integration and the `hassette_client` library. Reproduce the problem, then disable debug logging to
download the log.

## Changing the URL or token

Open the integration's page and choose **Reconfigure**. Your devices and their settings are kept.

An integration paired with the add-on doesn't need this when the add-on's token changes: it picks up the
new one by itself. Reconfiguring it with the same URL keeps that. Entering a different URL, such as a
reverse proxy's, ends the pairing: the integration then keeps the URL and token you entered, and a later
token change asks you for the new one.

## Remove

1. **Settings → Devices & services → Hassette →** the menu → **Delete**.
2. To remove the files too, open **Hassette** in the Marketplace and choose **Uninstall** from its menu
   (2026.11 and newer), or delete it in HACS and restart Home Assistant (earlier versions).

Nothing needs undoing on hassette's side, unless you added Home Assistant to `web_api.trusted_proxies`
for this integration.

## Development

The repo uses [mise](https://mise.jdx.dev), [uv](https://docs.astral.sh/uv/) and
[prek](https://prek.j178.dev):

```bash
mise install                              # Python, uv and prek at the pinned versions
uv sync                                   # dev and test dependencies, including Home Assistant
prek install -t pre-commit -t pre-push    # lint on commit; pyright, a secret scan and the size and duplication gates on push
uv run pytest
```

CI runs the tests against the newest Home Assistant and against the oldest one `hacs.json` claims,
plus hassfest and HACS validation. Releases are cut by release-please; each GitHub release carries the
`hassette.zip` that HACS installs.
