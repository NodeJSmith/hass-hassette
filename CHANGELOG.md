# Changelog

## [0.10.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.9.0...v0.10.0) (2026-11-30)


### Features

* add a diagnostics download reporting the /ws stream's health ([#97](https://github.com/NodeJSmith/hass-hassette/issues/97)) ([36b2a13](https://github.com/NodeJSmith/hass-hassette/commit/36b2a136c6f4fccaaec4dce60d0177a56cb4b36f))
* add binary sensors that app instances declare ([#101](https://github.com/NodeJSmith/hass-hassette/issues/101)) ([476685f](https://github.com/NodeJSmith/hass-hassette/commit/476685f0f8eff7f516b76d5ee0143639a886e347))
* apply declared entities' icon, entity category and app-set availability ([#100](https://github.com/NodeJSmith/hass-hassette/issues/100)) ([e5e3a3f](https://github.com/NodeJSmith/hass-hassette/commit/e5e3a3f8a8e92fe9b28c200f22f163166d276a84))


### Bug Fixes

* let a declared entity take over a leftover set_state entity id instead of registering &lt;id&gt;_2 ([#95](https://github.com/NodeJSmith/hass-hassette/issues/95)) ([949276e](https://github.com/NodeJSmith/hass-hassette/commit/949276ee792d95f7cf7745fe0a1a1372efe40b0e))

## [0.9.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.8.0...v0.9.0) (2026-11-24)

### Breaking Changes

- **Requires hassette 0.66 or newer and Home Assistant 2026.11.0 or newer.** The integration now uses hassette-client 0.66.0, which needs the API schema first served by hassette 0.66.0. Each app instance's entities sit on a Home Assistant child device, which needs Home Assistant 2026.11. Upgrade your hassette server first (the add-on updates on its own), then update the integration. With an older server, Home Assistant raises a repair asking you to upgrade it. (#77, #79)

### You Can Now Delete

- **Helper entities that exist only to show or drive an app:** an `input_boolean`, `input_button` or template sensor that your app reads or writes, or a sensor your app creates with `self.api.set_state`. An app instance can now declare its own buttons, switches and sensors, with stable unique IDs, on the instance's own device. (#79)

### Features

- **Entities your app instances declare.** An app instance can declare Home Assistant buttons, switches and sensors through hassette's `self.integration`. Each instance that declares any gets its own device under its app's device, named after the instance (`living_room` shows as "Living room"), with entity ids like `switch.motion_lights_living_room_occupied`. Pressing a button or toggling a switch runs the instance's handler. The entities are available only while the instance runs. One the running instance stops declaring is removed, and its device goes once it declares nothing; declare it again and it comes back with its entity id, name and area. (#79)
- **Live updates from hassette.** A value your app sets on a declared sensor or switch, and a change in an app's status, now reach Home Assistant within about a second instead of on the next 30-second poll. Polling continues alongside, and if the live connection drops, nothing goes unavailable: values update with each poll until it reconnects. A reverse proxy in front of hassette has to pass WebSocket connections through (in nginx, the `Upgrade` and `Connection` headers on the `/api/ws` location); otherwise the log warns once and values update with each poll. With **Enable polling for changes** turned off in the integration's system options, a dropped connection stays down until something refreshes the integration. (#86)
- **The app status sensor shows Starting and Stopping.** hassette 0.66 reports these while an app starts or stops. The app's switch and reload button are unavailable during them. (#79)

## [0.8.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.7.0...v0.8.0) (2026-11-17)

### Breaking Changes

- **`hassette.send` fires a `hassette_message` event instead of `hassette_action`.** Your hassette apps now receive messages on the topic `hass.event.hassette_message`. Any app or automation listening for `hassette_action`, or on `hass.event.hassette_action`, stops receiving messages until you change it to the new name. The action itself, its `name` and `data` fields, and your dashboard buttons and scripts that call it stay the same. The README's Actions example now uses hassette's typed message API (`bus.on_hassette_message`), which needs hassette 0.65.0 or later. (#76)

## [0.7.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.6.0...v0.7.0) (2026-11-14)

### Features

- **`hassette.send` fails when hassette isn't connected to Home Assistant.** Before it fires, the action checks hassette's health live and fails, firing nothing, when hassette doesn't answer within a few seconds or reports that its connection to Home Assistant is down. A call that returns without an error fired the event while hassette was connected. (#65)

## [0.6.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.5.0...v0.6.0) (2026-11-14)

### Features

- **New `hassette.send` action.** A dashboard button, script or automation can now message your hassette apps without a helper entity. It takes a `name` and an optional `data` mapping, and fires them as a `hassette_action` event, which apps receive on the topic `hass.event.hassette_action`. The action fails while the integration isn't loaded, but it doesn't check that hassette is connected, so a message sent while hassette's connection to Home Assistant is down is lost. See the README's Actions section for an example. (#62)
- **App descriptions show on their devices.** When an app has a description in hassette, its device shows the description as its model, with the class name as the model ID. Adding, changing or removing a description updates the device on the next poll. (#44)

### Bug Fixes

- **Clearer error behind a proxy.** When something other than hassette answers the configured URL, typically a proxy's login page, the config flow and the integration now say so and point you at letting Home Assistant reach hassette's `/api/` through the proxy, instead of reporting "cannot connect" or "invalid response". (#56)
- **Unexpected poll errors are logged with their cause.** A poll failure without a specific message (a plain 500 or 404, say) is now logged once at warning with its traceback, instead of only at debug, so the log says what went wrong behind "Unexpected error from hassette". (#58)

### Documentation

- **Install steps for the Home Assistant 2026.11 Marketplace.** The README covers installing, pairing and removing the integration through the Marketplace, with the HACS steps kept for earlier versions. (#15)

## [0.5.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.4.1...v0.5.0) (2026-11-03)

### Breaking Changes

- **Requires hassette 0.62 or newer.** hassette 0.62 addresses app instances by name, and earlier integration releases can't read its responses, so their entities stay unavailable against it. The integration now uses hassette-client 0.62.0, which needs the API schema first served by hassette 0.62.0. Upgrade your hassette server first (the add-on updates on its own), then update the integration. With an older server, Home Assistant raises a repair asking you to upgrade it. (#33, #39)

## [0.4.1](https://github.com/NodeJSmith/hass-hassette/compare/v0.4.0...v0.4.1) (2026-10-29)


### Bug Fixes

- **A refused app action now says to restart hassette.** hassette 0.61 refuses to start or reload an app instance that needs a hassette restart (a timed-out hook may have left its old work running). Turning such an app's switch on or pressing its reload button showed a generic unknown error and logged "Unexpected error from a hassette app action". It now shows "Restart hassette before acting on this app", naming the refused instance. Still works with hassette 0.60. (#30)

## [0.4.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.3.0...v0.4.0) (2026-10-26)

### Breaking Changes

- **Requires hassette 0.60 or newer.** The integration now uses hassette-client 0.60.0, which needs the API schema first served by hassette 0.60.0. Upgrade your hassette server before updating the integration. With an older server, Home Assistant raises a repair asking you to upgrade it. (#26)

## [0.3.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.2.0...v0.3.0) (2026-10-19)

### Breaking Changes

- **Requires hassette 0.58 or newer.** hassette 0.59 stopped sending the `role` field in its health response, which v0.2.0 required, so setup failed with `cannot_connect` against hassette 0.59. The integration now uses hassette-client 0.59.0, which reads the new response, and needs the API schema first served by hassette 0.58.0. With an older server, Home Assistant raises a repair asking you to upgrade it. (#21)

## [0.2.0](https://github.com/NodeJSmith/hass-hassette/compare/v0.1.0...v0.2.0) (2026-10-17)

### Features

- **Pair with the hassette add-on in one step.** On Home Assistant OS, the hassette add-on announces itself through Supervisor discovery, so a **Discovered** card appears and you pair with one confirmation instead of typing a hostname and token. After pairing, the integration follows the add-on: if the add-on's URL or token changes, it picks up the new connection without any input from you. Entries you set up by hand never contact Supervisor. (#13)

### Bug Fixes

- Updated the hassette client to 0.57.0. (#11)

## [0.1.0](https://github.com/NodeJSmith/hass-hassette/releases/tag/v0.1.0) (2026-10-09)

### Features

- **First release.** Connect Home Assistant to a hassette server and each hassette app appears as a device, with sensor, switch, and button entities kept current by a single polling request per interval. Server errors show as actionable Home Assistant messages instead of raw tracebacks. Installable through HACS. (#2)
