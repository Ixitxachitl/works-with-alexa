<p align="center">
  <img src="../custom_components/works_with_alexa/brand/icon.png" width="150" height="150" alt="Works with Alexa icon">
</p>

<h1 align="center">Works with Alexa</h1>

<p align="center">
  Home Assistant integration for the devices that only work with <b>Alexa</b>.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5" alt="Home Assistant 2026.3 or later">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
</p>

<p align="center">
  <sub>Unofficial. Not affiliated with or endorsed by Amazon.</sub>
</p>

<p align="center">
  <sub>The full guide. For the short overview, see the <a href="../README.md">README</a>.</sub>
</p>

---

## Contents

**Start here**

- [What it does](#what-it-does)
- [Requirements](#requirements)
- [Install](#install)
- [Setup](#setup)

**Using it**

- [Entities](#entities)
- [Scenes](#scenes)
- [Options](#options)
- [Commands and polling](#commands-and-polling)
- [Whole devices with Kitbash](#whole-devices-with-kitbash)

**When something is wrong**

- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [What is verified](#what-is-verified)

**More**

- [Sign-in and what is stored](#sign-in-and-what-is-stored)
- [For developers](#for-developers)
- [Acknowledgements](#acknowledgements)
- [License and trademarks](#license-and-trademarks)

---

## What it does

It brings devices that only exist in Alexa into Home Assistant: things with no Home Assistant
integration of their own, reachable only through your Amazon account.

It signs in the way the iOS Alexa app does, reads the devices Alexa knows about, and turns each
thing a device can do into one Home Assistant entity.

- **One entity per feature.** Power is a switch, a mode is a dropdown, a level is a number, a lock
  is a lock, a reading is a sensor.
- **Raw.** Each entity is named as Alexa names it, with Alexa's own options and limits, and shows
  the value Alexa reports. Nothing is assembled, held or guessed.
- **You choose the devices.** Only the devices you tick come into Home Assistant.
- **Scenes.** Each Alexa scene you tick becomes a button.
- **Polled.** The integration does not listen for live updates. It asks on a timer, and only about
  the devices you chose. See [Commands and polling](#commands-and-polling).

Building whole devices from these entities (a fan from a power switch, a speed dropdown and a
direction dropdown, say) is left to you, or to the companion integration
[Kitbash](#whole-devices-with-kitbash).

> This uses Amazon's **unofficial** Alexa account API, the one the Alexa app uses, not the official
> Smart Home Skill API. Amazon can change or block it at any time. Nothing here is endorsed by
> Amazon.

## Requirements

- Home Assistant **2026.3.0** or newer, including support for the bundled integration icon.
- An Amazon account, with the devices already set up in the Alexa app.
- Internet access. Everything goes through Amazon's cloud.

There are no Python requirements beyond Home Assistant itself.

## Install

### Marketplace (Home Assistant 2026.11 or newer)

1. Open **Settings**, then **Marketplace**, and search for **Works with Alexa**.
2. Select **Install**.
3. Restart Home Assistant.

If it does not appear, open the ⋮ menu and choose **Custom repositories**. Paste
`https://github.com/frozenmartini/works-with-alexa` and choose the type **Integration**. Adding a
repository asks you to connect GitHub first.

### HACS (Home Assistant before 2026.11)

1. Open HACS and search for **Works with Alexa**.
2. Download it.
3. Restart Home Assistant.

If it does not appear, open the ⋮ menu in HACS, choose **Custom repositories**, and add this
repository with the type **Integration**.

### Manually

Copy `custom_components/works_with_alexa/` into `<config>/custom_components/` and restart Home
Assistant.

Whichever route you take, finish with [Setup](#setup).

## Setup

You sign in on Amazon, in your own browser. Passwords and verification codes stay on Amazon.

1. Open **Settings**, then **Devices & services**. Select **Add integration** and search for
   **Works with Alexa**.
2. On Home Assistant 2026.11 or newer, a first page shows what the integration does. Submit it.
3. **Step 1 of 3:** pick your Amazon Alexa server, the Amazon site your account is on.
4. **Step 2 of 3:** open **Go to Amazon's own sign-in page** and keep Home Assistant open. Complete
   sign-in and any verification on Amazon.
5. Amazon then shows a page that says **"SORRY, we couldn't find that page"**, with a dog.
   **That is correct, not an error: sign-in worked.** The page's address carries the code Home
   Assistant needs. Tap or click the address bar to show the full address (it starts with
   `https://www.amazon.<domain>/ap/maplanding`), copy all of it, paste it into Home Assistant and
   submit. Some browsers show a blank page instead; that is correct too.

   <img src="../protected-assets/screenshots/signin_landing_page_copy_address.jpg" alt="Amazon's SORRY page with a dog after sign-in, with the address bar outlined in red: copy this address" width="250">

6. **Step 3 of 3:** open **Devices** and tick the ones you want. Open **Scenes** if you want any as
   buttons. Each list returns to this page, which shows how many you chose, and you can open
   either one again. Nothing is ticked at first.
7. Select **Finish**. You can change all of it later in [Options](#options).

Good to know:

- **If Amazon rejects the pasted address**, tick **Start a new sign-in** to get a fresh link.
- **If Amazon cannot be reached** after you paste the address, paste the same address again and
  submit. Start a new sign-in only if Amazon then rejects it.
- **If a list cannot be read**, its page says so. Submit goes back to Step 3, and opening the list
  there tries again. You can also finish without it: only what you ticked is added.
- **The polling interval starts at 2 minutes.** Change it in [Options](#options).
- **One entry per Amazon account.** A second setup of the same account is refused.
- **Setup sends no commands.** Setting up the integration or ticking a device never controls
  anything.

What is kept after sign-in is in [Sign-in and what is stored](#sign-in-and-what-is-stored).

## Entities

### What each Alexa feature becomes

One entity per Alexa feature, for the devices you ticked:

| Alexa feature | Home Assistant entity | Notes |
|---|---|---|
| `power`, `toggle` | `switch` | Power is named "Power"; toggles take Alexa's label (Auto, Mute, Oscillate…) |
| `mode` | `select` | Options are Alexa's labels (Low/Medium/High/Turbo, Exhaust/Direct, Auto/Natural/Normal/Sleep) |
| `range`, writable | `number` | Bounds and step are the device's own (0–6, 60–90, 0–100 Percent…) |
| `brightness`, `percentage`, `powerLevel`, writable | `number` | Whole numbers 0–100, Alexa's own rule for these (no device declares a range); brightness and percentage in % |
| `colorTemperature`, writable | `number` | 1,000–10,000 K, Alexa's own rule; a bulb that covers less goes to its nearest value |
| `color`, writable | three `number`s: "Color Hue", "Color Saturation", "Color Brightness" | Alexa's own rule: hue 0–360, saturation and brightness 0–1. Setting one sends all three; shown as Alexa reports them, even while the light is off |
| `thermostat` | one `number` per setpoint + a "Thermostat Mode" `select` | Target, lower and upper setpoints as the device reports them; modes as Alexa lists them. Bounds are Alexa's allowed range when the device sends one, otherwise 40–120 °F step 1, 5–50 °C step 0.1, 278–323 K step 0.1 |
| `lock` | `lock` | Locked / unlocked / jammed |
| `motionSensor` | `binary_sensor` | Motion: on when Alexa reports DETECTED, read at each poll |
| anything else read-only with a value | `sensor` | Temperatures carry °F, °C or K as Alexa reports; a vacuum's action status reads IDLE / RUNNING; a speaker's volume, a light sensor's reading (no unit, since Alexa gives none), a security panel's arm state and its siren state |
| scene | `button` | See [Scenes](#scenes) |

Thus a fan's speed can be a `select` on one fan and a `number` on another, depending on how the
fan reports it to Alexa.

### Names and devices

- Each Alexa device is one Home Assistant device, with Alexa's name, manufacturer and model. All
  of its entities sit under it.
- An entity takes Alexa's label for the feature where Alexa gives one (Fan Speed, Direction,
  Opening, Mute…). Otherwise it takes a readable form of Alexa's own name for it: Power,
  Temperature Sensor, Robot Clean.
- A lock takes the device's name.

### Which devices are offered

Entities come only from the features Alexa's server reports for each device. The device type the
Alexa app shows plays no part: the Kohler Anthem Plus shower system, which the Alexa app lists as
Other, is mapped from its reported features like any other device.

- Only devices with at least one supported feature are offered, whatever their category or
  manufacturer.
- Devices that yield only sensors or binary sensors are marked read-only in the list.
- An application endpoint with power controls can be offered. An Echo Show with a temperature
  value can yield a sensor.
- Scene triggers are never offered as devices. Scenes have [their own list](#scenes).
- A feature of a kind the integration does not know is left out until it is implemented.

### Values are shown as Alexa reports them

Every value shows as Alexa reports it, whether the device is on or off.

- Some devices report `0` for every setting while off. A number then reads `0`, even below its
  minimum, and a mode select reads unknown, because `0` is not one of its options.
- A switch is on for `ON`, off for `OFF`, and unknown for anything else.
- Holding a last value while a device is off is left to whatever uses these entities.
- A number whose Alexa unit is plain "Degrees" has no unit in Home Assistant. Celsius or
  Fahrenheit is never guessed.

Alexa is itself a relay. A device reaches Alexa through its maker's cloud and a linked skill, or
directly, and its maker decides what it reports. A skill-linked device's values and reachability
are what its maker's cloud last told Alexa: a device unplugged for a long time can keep reporting
its last state.

### Attributes

Device entities also carry these attributes, each left out when Alexa sends nothing for it:

| Attribute | Meaning |
|---|---|
| `reachable` | Alexa's own connectivity flag. Not tied to availability, and not proof the device is live |
| `alexa_value` | Alexa's last reported value for what the entity shows, before Home Assistant's mapping (a mode's `"0"`, a lock state Home Assistant has no name for). Never a pending write. Not recorded on numbers and sensors, where it repeats the state |
| `alexa_reporters` | Who reports the device to Alexa, as Alexa sends it: `SKILL` (the maker's cloud, through a linked Alexa skill), `AAA` (registered with Amazon directly), `ALEXABRIDGE`. A list, since a few devices have several. Not recorded |
| `wwa_feature` | What the entity is, for other integrations to read. See [The `wwa_feature` attribute](#the-wwa_feature-attribute) |

## Scenes

Scenes have their own list: under **Scenes** in the last step of setup, and in Options.

- The list is read from Alexa only when you open it, never on a timer. The buttons work without it.
- A scene you rename in Alexa keeps its old name here until you open the list in Options and submit.
- They start entirely unticked, including on installations that existed before scenes were added.
  Ticking devices does not tick any scene.
- Each ticked scene becomes a `button` entity. All of them sit under one device card named
  **Scenes**.
- Pressing a button asks Alexa to run that scene. A button has no on/off state.
- A failed press shows an error. Amazon's reply does not say whether the device acted.

## Options

Open **Settings**, then **Devices & services**, then **Works with Alexa**, and select the gear. It
opens the same page as the last step of setup, with what is stored now under each row. Each page
saves and closes when you submit it.

- **Devices** reads the account's devices and shows them with your current choices ticked. The row
  says **All** for an older installation that never stored a choice: it uses every device.
- **Scenes** does the same for scenes. A scene that no longer exists in Alexa is not
  shown, and its button goes when you submit.
- If a list cannot be read, the page says so and your saved choices are kept.
- Unticking a device or a scene removes its entities from Home Assistant.
- **Polling interval** changes only how often Alexa is asked. See
  [Commands and polling](#commands-and-polling).
- **Amazon sign-in** opens the sign-in page and replaces the sign-in. See
  [Replacing a sign-in](#replacing-a-sign-in).

Saving reloads this integration, when anything changed, without signing in again.

## Commands and polling

The integration does not listen for live updates from Alexa. It asks for the state instead.

- **One question per interval.** Each poll is one query, about the devices you chose and nothing
  else. With no device chosen there is no poll. The interval is 2 minutes by default and 1 minute at
  least.
- **Only values are polled.** Names, models, options, ranges, supported operations and who reports a
  device are read once, when Home Assistant starts or the integration reloads. After a change to one
  of these in Alexa, reload the integration. Do the same if a device you chose was missing from that
  first read: it is not asked for again until then.
- **A read after a command.** Alexa is asked again about 5 seconds after a command. Commands sent
  close together share that read. A value still not confirmed after 15 seconds gets one more.
- **Longer waits while Amazon refuses.** After a failed read the next one follows a minute later. If
  that fails too, the usual interval applies again. If Amazon says "too many requests" twice in a
  row, the integration waits 5 minutes each time, or your interval if that is longer, until it is
  answered again. Entities are unavailable meanwhile.
- **Controls respond at once.** A switch, select, number, thermostat setting or lock shows its new
  value before the request leaves. The next poll that matches confirms it.
- **A failed command rolls back**, without overwriting a newer request.
- **An unconfirmed value expires after 30 seconds**, whatever the polling interval, and the entity
  goes back to what Alexa reports.
- **Sensors only ever show what Alexa reported.**

A change made at the device itself, or in the maker's app, shows in Home Assistant at the next
poll after Alexa has it.

## Whole devices with Kitbash

This integration stops at raw entities, on purpose. A fan arrives as a power switch, a speed
dropdown and an oscillate switch, not as a Home Assistant `fan`.

[Kitbash](https://github.com/frozenmartini/kitbash) is the companion integration that assembles
entities into whole devices for Apple Home: a fan's power switch, speed dropdown and oscillate
switch become one fan tile. The two are independent. Kitbash reads these entities through Home
Assistant and never calls Alexa, and this integration works without it.

You can also build on the raw entities yourself, with Home Assistant's template entities or your
own automations.

## Troubleshooting

**Amazon shows "SORRY, we couldn't find that page" after I sign in.**
That is the right page. Copy its full address and paste it into Home Assistant. See
[Setup](#setup).

**Home Assistant does not accept the address I pasted.**
Paste the full `https://` address of the final `/ap/maplanding` page, on your Amazon Alexa
server, including its code. If Amazon rejected the sign-in itself, tick **Start a new
sign-in** and sign in again.

**"This Amazon account is already set up."**
Each account has one entry. To sign in again, select the gear, then **Amazon sign-in**.

**"That sign-in was for a different Amazon account."**
Replacing a sign-in has to use the account the entry was set up with.

**A device is missing from the list.**
Only devices with a supported feature are listed. See
[Which devices are offered](#which-devices-are-offered).

**A number reads 0, or a dropdown reads unknown, while the device is off.**
The device reports `0` to Alexa while it is off, and the entity shows what Alexa reports. See
[Values are shown as Alexa reports them](#values-are-shown-as-alexa-reports-them).

**A change made at the device shows up late.**
State is polled. You can lower the polling interval in [Options](#options). Its limits are in
[Commands and polling](#commands-and-polling).

**A device I unplugged still shows its last state.**
Its maker's cloud is still reporting that state to Alexa. `reachable` is Alexa's flag, not proof
the device is live.

**A scene button did nothing.**
Check that the scene runs when you ask Alexa, for example "Alexa, turn on Open Vanes". The button
asks Alexa to run the same scene, and Amazon's reply does not say whether the device acted.

**Home Assistant asks me to sign in again.**
Amazon rejected the stored sign-in. Open the prompt from the integration in **Settings**, then
**Devices & services**: it opens on the sign-in page. Your device and scene choices are kept.

## Known limitations

- **The API is unofficial.** Amazon can change or block it without notice.
- **Cloud only.** There is no local path to any of these devices.
- **Polled, not pushed.** A change made outside Home Assistant shows at the next poll.
- **It shows what Alexa reports.** What a device reports while off, unplugged or unreachable is
  its maker's choice.
- **One entity per feature.** There are no `fan`, `climate`, `cover` or `vacuum` entities here.
  Assembling whole devices is [Kitbash](#whole-devices-with-kitbash)'s job.
- **Unknown features are left out.** A control of a kind the integration does not know is not
  imported until it is implemented. A command name alone is not enough to import it.
- **Sign-in outside amazon.com** is verified live on amazon.it only.

## What is verified

| Operation | Status |
|---|---|
| Discovery and capability classification | Verified with live read-only queries |
| Direct browser enrollment, phone 2FA and token refresh | Verified live in separate experimental storage. Outside amazon.com, the sign-in link (`/ap/signin` with the marketplace handle) is verified live on amazon.it only |
| Scene activation | Verified live. A scene button asks Alexa to run the scene, as asking Alexa by voice does, so a scene Alexa runs by voice should run from its button. Tested with ShadeAuto scenes: the vanes physically closed. Amazon's reply does not report whether the device acted |
| Scene buttons, options management and development logs | Verified live: scene buttons, adding, editing and removing devices and scenes, and scene acknowledgements in the development logs |
| Capability mapping and optimistic concurrency/expiry | Verified live: mapping and optimistic confirmation after Core restarts. Overlapping-failure handling is verified by automated tests |
| Fan on/off, speed (mode), direction, toggles, range numbers | Verified live |
| Thermostat setpoints and mode | Verified live from Home Assistant on an ecobee: mode, lower and upper setpoints confirmed by the next poll. In AUTO, a target-setpoint write moved both lower and upper on the device, and Alexa does not report the target back |
| Lock / unlock | Verified live from Home Assistant on a Lockly smart lock: both commands accepted, the door actuated, and the next poll confirmed the state |
| Vacuum (Roborock) | Verified live: the power switch, and cleaning and dock status as sensors. Alexa's cleaning actions are read as status, not sent |
| Kohler Anthem and Anthem Plus shower system (Alexa type Other) | Verified live: every entity mapped from their reported features |

## Sign-in and what is stored

### What is stored

Connection entries store the refresh token, `macDms`, a device serial, the marketplace, and when
and how you signed in.

- **No email address and no password is stored.**
- The account is recorded only as a one-way SHA-256 key of its email. That is how the integration
  recognises the same account at reauthentication and refuses a second setup of it. The key cannot
  be turned back into the email, but anyone who already knows an email can check whether it
  matches.
- Entries created by 0.1.0, which stored the email, are converted the first time they load.
- Access tokens, cookies and the CSRF token are rebuilt on every start and never saved.
- An authentication failure starts Home Assistant's reauthentication flow. Stored credentials are
  never deleted on an error.

### Replacing a sign-in

Select the gear, then **Amazon sign-in**. The sign-in page opens there, for the Amazon server you
already use. Home Assistant's own prompt to sign in again opens the same page, and goes away when
you replace the sign-in from the gear.

- To change the server, tick **Start a new sign-in**. The polling interval stays as it is.
- The integration checks that you signed in to the same account. A sign-in to a different account
  is refused.
- A new sign-in keeps your device and scene choices, and reuses the entry's device serial.
- If verification fails temporarily after Amazon accepted the sign-in, submit the form again
  without starting another sign-in.

### Renewal

Credential rotation belongs to the session that started it: a late refresh from an older session
cannot overwrite a completed replacement sign-in.

Scheduled renewal retries recoverable cookie and CSRF failures after 60 seconds, doubling the wait
after each further failure, up to an hour. For scheduled renewal, only a confirmed rejection of
the root credential asks you to sign in again.

## For developers

### How features are matched

`features.py` is the one place that decides what the device list offers and which entities the
platforms create. Read-only sensors follow the same rule, in the same file. Neither manufacturer
nor accessory category restricts it, except that scene triggers yield nothing. The rules:

- `power`/`toggle` with on and off commands → switch.
- `mode` with `setMode` and advertised options → select, preserving Alexa's labels.
- `range` with `setRangeValue` and bounds → number, preserving bounds and step.
- `brightness`, `colorTemperature`, `percentage`, `powerLevel` with their set command → number,
  with Alexa's fixed bounds.
- `color` with `setColor` → a number each for hue, saturation and brightness.
- Thermostat setpoints/modes → numbers/selects when their setters are advertised.
- `lock` with lock/unlock commands → lock.
- Read-only motion → binary sensor; other read-only values and action status → sensors.

Anthem and Anthem Plus expose their advertised power controls as switches even though Alexa
categorizes them as OTHER. Unknown protocols are omitted until implemented; an operation name
alone is insufficient to import an unsupported control. All entities still require selection
through the device list.

Change the rules in `features.py` and not at a call site: the platforms, the device list and the
tests all read them.

### The `wwa_feature` attribute

Device entities expose a namespaced `wwa_feature` dictionary in their Home Assistant state
attributes. Kitbash and other consumers can discover these entities through Home Assistant's
entity and device registries and state metadata. The integrations remain independent: Kitbash
does not need to import Works with Alexa or call Alexa. This metadata is optional for consumers;
ignore unfamiliar fields and do not assume older installations or other integrations provide it.
Scene buttons are separate account automations and do not carry it.

| Field | Meaning |
|---|---|
| `key` | Existing stable Alexa feature key, such as `power`, `mode/1`, or `range/Fan.Speed` |
| `type` | Original feature name/type, such as `power`, `range`, `mode`, `toggle`, `thermostat`, or `temperatureSensor` |
| `instance` | Original instance (including numeric values), or `null` |
| `label` | Alexa's feature label, with the existing readable fallback when absent; unaffected by HA entity renaming |
| `operations` | Advertised operation names, as a sorted list; these may include operations the entity does not implement |
| `writable` | Whether this specific entity supports writing with its advertised commands; always `false` for sensors and binary sensors, including action-status sensors |
| `ordered` | `true` for explicitly ORDERED mode features, `false` for explicitly UNORDERED ones; `null` when unknown or not a mode feature |
| `property` | Thermostat child property (`targetSetpoint`, `lowerSetpoint`, `upperSetpoint`, or `thermostatMode`), or colour component (`hue`, `saturation`, `brightness`); `null` otherwise |
| `role` | Optional semantic hint, published only when supported by the capability, original label, or semantic instance; omitted when uncertain or conflicting |

For example, an oscillation-angle number can publish:

```json
{
  "wwa_feature": {
    "key": "range/Fan.OscillationAngle",
    "type": "range",
    "instance": "Fan.OscillationAngle",
    "label": "Oscillation Angle",
    "operations": ["adjustRangeValue", "setRangeValue"],
    "writable": true,
    "ordered": null,
    "property": null,
    "role": "oscillation_angle"
  }
}
```

Hints include `power`, `brightness`, `color_temperature`, `hue`, `saturation`, `speed`,
`oscillate`, `oscillation_angle`, `direction`, `mode`, `temperature`, `setpoint`, `heating`,
`cooling`, `lock`, `contact`, `motion`, `light`, and `cover`. A colour's brightness (0–1) carries
no role, so it is never taken for the `brightness` feature (0–100). Manufacturer, model, device
name/category, numeric instances and select option labels do not determine roles. An ordered mode
alone does not establish speed, and an unordered mode is not a speed scale. A range measuring
oscillation angle is distinct from an oscillation on/off toggle.

Thermostat children share their parent's feature `key` and `label`, with `property`
distinguishing them. The target setpoint carries `role: "setpoint"`, the lower setpoint
`role: "heating"` and the upper setpoint `role: "cooling"`; the Thermostat Mode select carries
`role: "mode"`. Temperature sensors are separate `temperatureSensor` features, not thermostat
children, and carry `role: "temperature"`. A whole read-only thermostat feature has no assumed
temperature role. Consumers should identify an entity through the HA registry and use `property`
to distinguish thermostat children, rather than treating the feature key alone as an entity
identifier.

The dictionary merges with existing attributes such as `reachable`, `alexa_value`,
`alexa_reporters` and `reported_unit`. It contains no credentials or raw account payloads. It
does not change entity unique IDs, device grouping, select labels, numeric bounds, units, or
commands. If an endpoint disappears, its entities become unavailable, and Home Assistant leaves
out an unavailable entity's extra state attributes, so `wwa_feature` and the other attributes are
absent from state until the endpoint returns. Check availability before writing.

### Development logs

Development installs can write JSONL logs when their private `.dev-install` marker specifies
`evidence_log_dir`, relative to HA's configuration directory. `works_with_alexa.jsonl` covers all
integration modules, API request timing, scene acknowledgements, failures, polling and option
changes, rotating at 5 MB with five backups. `auth.jsonl` records sign-in, refresh and
reauthentication events and is kept whole, without rotation. Network requests and their
acknowledgements share request IDs. Credentials, headers and raw response bodies are excluded;
the authentication log keeps redacted summaries of Amazon's responses and one-way fingerprints of
tokens, never the tokens. Normal installations without this marker keep Home Assistant's standard
logging behavior.

### Code and tests

Pure logic (parsing, classification, protocol handling, registration) carries no Home Assistant
imports.

The test suite is maintained alongside this repository rather than inside it, and runs against
fixtures captured from a live account. It is not distributed with the integration.

## Acknowledgements

Thank you to [superbeetle1973](https://github.com/superbeetle1973) and
[alexapy-secure](https://github.com/superbeetle1973/alexapy-secure), a fork of
[alexapy](https://gitlab.com/keatontaylor/alexapy) that signs in without storing a password. Its
way of signing in, on Amazon's own page and then pasting back the address Amazon lands on, is the
sign-in this integration uses. works_with_alexa doesn't depend on either library; it implements
the sign-in itself.

## License and trademarks

The source code is licensed under the [MIT License](../LICENSE).

The repository-root README, everything in `custom_components/works_with_alexa/brand/` and everything in
`protected-assets/` are not licensed under the MIT License; see [NOTICE.md](../NOTICE.md) for what they may be used for.

Amazon, Alexa and Echo are trademarks of Amazon.com, Inc. or its affiliates. This project is not
affiliated with, authorised by, or endorsed by Amazon, and is not a supported product.
