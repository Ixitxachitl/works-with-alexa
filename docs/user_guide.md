# Works with Alexa: user guide

The full guide. For the short overview, see the [README](../README.md).

## Contents

- [What it does](#what-it-does)
- [Requirements](#requirements)
- [Install](#install)
- [Setup](#setup)
  - [Sign in and choose your devices](#sign-in-and-choose-your-devices)
  - [Which devices are offered](#which-devices-are-offered)
- [Sign-in and what is stored](#sign-in-and-what-is-stored)
- [Entities](#entities)
- [Scenes](#scenes)
- [Options](#options)
  - [Commands and polling](#commands-and-polling)
- [Whole devices with Kitbash](#whole-devices-with-kitbash)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [For developers](#for-developers)
  - [What is verified](#what-is-verified)
- [Acknowledgements](#acknowledgements)
- [License and trademarks](#license-and-trademarks)

---

## What it does

If your smart device shows up in the Alexa app, has no Home Assistant integration of its own and
can be reached only through your Amazon account, Works with Alexa can bring it into Home Assistant.
It signs in to your Amazon account the way the iOS Alexa app does. You choose which devices to
bring in.

A *feature* is one thing Alexa reports that a device can do, such as turn on, change speed or
measure temperature. Each feature gives you a raw entity with Alexa's own labels, options and limits.
Home Assistant groups these entities under one device.
For example, a fan might give you a power switch, a speed dropdown and a direction dropdown.
You can use each one in dashboards, automations and scripts. The integration leaves the work of
assembling them into a fan to you or to [Kitbash](#whole-devices-with-kitbash).

This integration is for your Alexa smart home devices. **Amazon Echo devices are not supported.**
The integration does not play music or make announcements on Echo speakers or displays, and it does
not expose Home Assistant devices to Alexa.
If your device has its own Home Assistant integration, that integration is the better choice.

Works with Alexa uses Amazon's unofficial Alexa account API, the interface the Alexa app uses.
It does not use the official Smart Home Skill API. Amazon can change or block the account API at
any time.

## Requirements

You need Home Assistant **2026.3.0** or newer and an Amazon account with your devices already set
up in the Alexa app. You also need internet access because the integration connects to your
devices through Amazon's cloud.

The Marketplace and HACS check your Home Assistant version when you install. If you install
manually, check the version yourself. You do not need an add-on or any Python packages beyond
those included with Home Assistant.

## Install

### Marketplace (Home Assistant 2026.11 or newer)

1. Open **Settings**, then **Marketplace**, and search for **Works with Alexa**.
2. Select **Install**.
3. Restart Home Assistant.

If the search does not find the integration, open the ⋮ menu, choose **Custom repositories** and
select **Add from link**. You can also select the link icon beside the search box. Paste
`https://github.com/frozenmartini/works-with-alexa` into **GitHub link** and select **Add**. You
can do this without a GitHub account.

### HACS (Home Assistant before 2026.11)

1. Open HACS and search for **Works with Alexa**.
2. Download the integration.
3. Restart Home Assistant.

If the search does not find the integration, open the ⋮ menu in HACS and choose **Custom repositories**. Add this repository with the type **Integration**.

### Manually

Copy `custom_components/works_with_alexa/` into `<config>/custom_components/` and restart Home
Assistant.

After you restart Home Assistant, continue with [Setup](#setup).

## Setup

### Sign in and choose your devices

1. Open **Settings**, then **Devices & services**. Select **Add integration** and search for
   **Works with Alexa**. If you have already set up one Amazon account and want to add another,
   select **Add hub** on the integration's page.
2. On Home Assistant 2026.11 or newer, the first page shows what the integration does. Submit it
   to continue.
3. **Step 1 of 3:** Pick your Amazon Alexa server, the regional Amazon site you use for this
   account.
4. **Step 2 of 3:** Select **Go to Amazon's own sign-in page** and keep Home Assistant open. Sign
   in and complete any verification on Amazon's page. Your password and verification codes stay
   on Amazon.
5. Expect a page with a dog and the message **"SORRY, we couldn't find that page"**, or a blank
   page. Either one means your sign-in worked. Tap or click the address bar to reveal the full
   address, which starts with `https://www.amazon.<domain>/ap/maplanding`. Copy the whole address,
   paste it into Home Assistant and submit it. Keep the address private because it contains your
   sign-in code.

   <picture>
     <source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/custom_components/works_with_alexa/protected_assets/setup_pictures/signin-copy-desktop.svg">
     <img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/custom_components/works_with_alexa/protected_assets/setup_pictures/signin-copy-phone.svg" alt="Amazon's page with a dog and the words SORRY, we couldn't find that page. The browser's address bar is circled in red.">
   </picture>

6. **Step 3 of 3:** Open **Devices** and tick the ones you want. If you want scenes as buttons,
   open **Scenes** and tick those too. Submitting a list brings you back to this page, which shows
   how many you chose. You can open either list again.
7. Select **Finish**. You can change your choices later in [Options](#options).

If Amazon rejects the address you pasted, tick **Start a new sign-in** to get a fresh link. If
Home Assistant cannot reach Amazon, paste the same address again and submit it.

If a list cannot be read, its page says so. Submit that page to return to Step 3, then open the
list to try again. You can also finish without it. The integration adds only what you ticked.

You can set up each Amazon account once. Home Assistant refuses a second setup of the same account.

### Which devices are offered

The list includes a device if Alexa's server reports at least one supported feature for it.
[Entities](#entities) explains what each supported feature becomes.
The same rule applies regardless of the manufacturer or the category you see in the Alexa app,
including Other. An app or service that Alexa lists as a device can qualify if it has power
controls. An Echo that reports a temperature can supply a sensor. If a device supplies only sensors
or binary sensors, the list marks it as read-only.

Scene triggers never appear in the device list. They have [their own list](#scenes), described in
the Scenes section. All devices and scenes start unticked. Neither setup nor selecting a device
sends a command to it.

If you have trouble with sign-in or your device list, see [Troubleshooting](#troubleshooting).

## Sign-in and what is stored

### What is stored

Home Assistant saves a refresh token that lets the integration renew its sign-in. The entry for
your account also stores `macDms`, a device serial, your Amazon server, and when and how you
signed in. It keeps your device and scene choices too, along with the names of the scenes you
chose. This lets the integration create the scene buttons without asking Amazon.

The entry stores neither your email address nor your password. It identifies your account by a
one-way SHA-256 key calculated from your email address. The integration uses that key to
recognise your account when you sign in again and to prevent a second setup of the same account.
Someone who already knows an email address can check whether it matches the key. The key itself
cannot be converted back into the address.

Version 0.1.0 stored the email address. The integration converts entries from that version the
first time they load. On every start, it rebuilds the access tokens, cookies and CSRF token it
uses to make requests. It never saves those items or deletes stored credentials because of an
error.

### Replacing a sign-in

Open [Options](#options) and select **Amazon sign-in**. The sign-in page opens for the Amazon
server you already use. To change the server, tick **Start a new sign-in**.

If Amazon rejects the stored sign-in, Home Assistant asks you to sign in again. Home Assistant
calls this *reauthentication*. Its prompt under **Settings**, then **Devices & services**, opens
the same page. The prompt goes away if you replace the sign-in from Options instead.

Use the same Amazon account. The integration refuses a sign-in to a different account. Your device
and scene selections and your polling interval stay in place, and the entry keeps its device
serial.

If Amazon accepts the sign-in but Home Assistant temporarily cannot verify the account, submit
the form again without starting another sign-in. This applies during setup as well as
reauthentication.

## Entities

### What each Alexa feature becomes

Each device you select gets an entity for each supported feature. Where Alexa reports several
settings for a feature, such as the components of a colour, you get a separate control for each
setting.

| Alexa feature | Home Assistant entity | What you see |
|---|---|---|
| `power`, `toggle` | `switch` | The power switch is named "Power". A toggle uses Alexa's label, such as Auto, Mute or Oscillate. |
| `mode` | `select` | The dropdown uses Alexa's labels. One device might offer Low, Medium, High and Turbo. Another might offer Exhaust and Direct, or Auto, Natural, Normal and Sleep. |
| Writable `range` | `number` | The device supplies the limits and step. For example, Alexa might report a range of 0–6, 60–90 or 0–100 Percent. |
| Writable `brightness`, `percentage`, `powerLevel` | `number` | Alexa defines these settings as whole numbers from 0 to 100. Devices do not declare their own range for them. Brightness and percentage use %. |
| Writable `colorTemperature` | `number` | Alexa allows 1,000–10,000 K. A bulb with a narrower range goes to the nearest value it supports. |
| Writable `color` | Three `number` entities | "Color Hue" ranges from 0 to 360. "Color Saturation" and "Color Brightness" each range from 0 to 1. Alexa defines these limits. Changing one component sends all three, so a command fails until Alexa has reported all three. Each component shows the value Alexa reports even when the light is off. |
| `thermostat` | Setpoint `number` entities and a "Thermostat Mode" `select` | Each temperature setting the device reports (target, lower or upper) has its own number. Setting the lower or upper one also sends the other unchanged. The dropdown lists the modes Alexa reports. The numbers use Alexa's allowed range when the device supplies one. The defaults are 40–120 °F in steps of 1, 5–50 °C in steps of 0.1, or 278–323 K in steps of 0.1. |
| `lock` | `lock` | The lock can show locked, unlocked or jammed. |
| `motionSensor` | `binary_sensor` | The integration reads motion at each poll. The sensor is on when Alexa reports DETECTED. |
| Other read-only features with a value | `sensor` | Temperatures use °F, °C or K as Alexa reports them. Percentage readings, such as a vacuum's filter or brush level, use %. A vacuum can report IDLE or RUNNING as its action status. Other examples include speaker volume and a security panel's arm and siren states. A light sensor's reading has no unit because Alexa supplies none. |
| Scene | `button` | Press the button to ask Alexa to run the scene. See [Scenes](#scenes). |

For example, speed can be a `select` on one fan and a `number` on another. The entity you get
depends on how the fan reports its speed to Alexa.

### Names and devices

Each Alexa device appears as one Home Assistant device with the name, manufacturer and model
Alexa reports. All its entities sit under that device.

An entity uses Alexa's label for its feature, such as Fan Speed, Direction, Opening or Mute. If
Alexa supplies no label, the entity uses a readable form of Alexa's feature name, such as Power,
Temperature Sensor or Robot Clean. A lock uses the device's name.

### Values are shown as Alexa reports them

The integration shows what Alexa reports, whether the device is on or off. If an automation
needs the last setting from before the device was switched off, the automation must keep that
value itself. The same applies to anything else that uses the raw entities.

Some devices report `0` for every setting while off. A number then shows `0` even if its minimum
is higher. A mode dropdown shows unknown whenever the reported value is outside its list of
options, and that includes `0`. A switch shows on for `ON`, off for `OFF` and unknown for anything
else.

A range number has no unit in Home Assistant, even if Alexa supplies one. For example, if Alexa
says "Degrees", the integration does not guess whether it means Celsius or Fahrenheit. A
thermostat setpoint uses Celsius if its scale is anything other than Celsius, Fahrenheit or
Kelvin.

A device can report to Alexa directly or through its maker's cloud using a linked Alexa skill.
Its maker decides what it reports. For a skill-linked device, Alexa relays the last values and
reachability its maker's cloud supplied. Even a device that has been unplugged for a long time
can still show its last state.

### Attributes

Device entities carry the following attributes. If Alexa sends nothing for an attribute, the
integration leaves it out.

| Attribute | Meaning |
|---|---|
| `reachable` | This is Alexa's connectivity flag. It is independent of entity availability and cannot confirm that the device is live. |
| `alexa_value` | This is Alexa's last reported value for what the entity shows, before Home Assistant maps it to an entity state. Examples include a mode's `"0"` and a lock state that Home Assistant has no name for. A pending command never changes this attribute. On numbers and sensors it repeats the state, so it stays on the entity but is excluded from Home Assistant's history. |
| `alexa_reporters` | This lists the sources Alexa says report the device. Alexa may report `SKILL` for a linked skill that uses the maker's cloud, `AAA` for a device registered directly with Amazon, or `ALEXABRIDGE`. A device can have several sources. Home Assistant keeps the list on the entity but excludes it from history. |
| `reported_unit` | This gives Alexa's own unit for a numeric sensor when Alexa does not declare the scale. |
| `wwa_feature` | This describes the entity for other integrations. See [The `wwa_feature` attribute](#the-wwa_feature-attribute). |

## Scenes

Alexa lists the third-party scenes that a linked skill provides. Routines do not appear in this
list. You can choose scenes in the last step of setup or in [Options](#options). Scenes also start
unticked on installations that existed before the integration supported them.

The integration reads the list from Alexa only when you open it. The buttons work without it. If
you rename a scene in Alexa, its button keeps the old name until you open the list in Options and
submit it.

Each scene you select becomes a `button` on a single device card named **Scenes**. You can press
the button or use it in an automation to ask Alexa to run the scene. The button has no on/off
state.

If you press a button while the integration cannot reach Alexa, Home Assistant shows "This Alexa
scene is unavailable". If Alexa refuses the request, the message is "Alexa scene activation
failed". When Amazon accepts a request, its reply does not say whether
the device acted.

## Options

Open **Settings**, then **Devices & services**, then **Works with Alexa**, and select the gear.

The gear opens the same page as the last step of setup. Each row shows your current choice, and each
page saves and closes when you submit it.

- Select **Devices** to see the account's devices with your current choices ticked. The row says
  **All** for an older installation that never stored a choice. It uses every supported device.
- Select **Scenes** to see your scenes in the same way. A scene that no longer exists in Alexa does
  not appear, and its button goes when you submit the list.
- Select **Polling interval** to change only how often the integration asks Alexa for device
  states. The default is 2 minutes and the minimum is 1 minute.
- Select **Amazon sign-in** to replace your sign-in. See
  [Replacing a sign-in](#replacing-a-sign-in).

Unticking a device or scene removes its entities from Home Assistant. If a list cannot be read, the
page says so and your saved choices are kept.

If you change a setting and save it, Home Assistant reloads the integration without asking you
to sign in again.

### Commands and polling

The integration does not listen for live updates from Alexa. It asks for device states on a timer.
These regular checks are called *polling*. Each poll sends one query, only for the devices you
chose. If you chose no devices, the integration does not poll. The default interval is 2 minutes
and the minimum is 1 minute. If you change something on the device or in the maker's app, Home
Assistant shows the change at the next poll after Alexa receives it.

A poll reads only values. The integration reads names, models, options, ranges, supported
operations and who reports a device once, when Home Assistant starts or the integration reloads.
If one of these changes in Alexa, reload the integration. Reload it too if a device you chose was
missing from that first read.

At the Alexa team's request, polls and commands identify Works with Alexa to Amazon.

When you use a switch, dropdown, number, thermostat setting or lock in Home Assistant, the
control shows the requested value before the integration sends the command. The integration asks
Alexa for the state about 5 seconds after a command, and commands sent close together share that
read. A matching value confirms the change. If the value is still not confirmed after 15 seconds,
the integration asks once more.

If an automation calls `homeassistant.update_entity`, the new state also arrives about 5 seconds
later. Add a short wait before the automation reads it.

If the command fails, the control rolls back the change without overwriting a newer request.
If Alexa has not confirmed the value after 30 seconds, the control goes back to what Alexa
reports, whatever polling interval you set. Sensors always show the value Alexa reported.

If a poll fails, the integration tries again after a minute. If that fails too, it returns to the
usual interval. If Amazon says "too many requests" twice in a row, the integration waits 5 minutes
between tries, or your interval if that is longer, until Amazon answers again. Entities are
unavailable in the meantime.

## Whole devices with Kitbash

This integration stops at raw entities on purpose. If you want a fan to appear as one tile in Apple
Home, [Kitbash](https://github.com/frozenmartini/kitbash) can assemble its raw power switch, speed
dropdown and oscillation switch into a fan with those controls. Kitbash is a companion integration.
It reads the entities through Home Assistant without calling Alexa.

Works with Alexa also runs on its own. You can use Home Assistant's template entities to build
on the raw entities yourself, or use them in your own automations.

## Troubleshooting

**Amazon shows "SORRY, we couldn't find that page" after I sign in.**  
Your sign-in worked. Copy the page's full address and paste it into Home Assistant as described
in [Setup](#setup).

**Home Assistant does not accept the address I pasted.**  
Check that you copied the full `https://` address of the final `/ap/maplanding` page, including
its code, and that it belongs to the Amazon Alexa server you picked. If Amazon rejected the sign-in
itself, tick **Start a new sign-in** to get a fresh link and sign in again.

**"Could not reach Amazon. Check your connection, paste the same address again and submit. Start a new sign-in only if Amazon then rejects it."**  
Home Assistant could not reach Amazon when you submitted the address. Your sign-in on Amazon may
still be good, so try the same address first.

**"A sign-in for this Amazon account is already open. Finish or cancel it first."**  
Another sign-in form is open for the same account. Finish or close that form.

**"This Amazon account is already set up."**  
Your account already has an entry. To sign in again, select the gear, then **Amazon sign-in**.

**"That sign-in was for a different Amazon account."**  
Sign in with the Amazon account you used to set up this entry.

**Home Assistant asks me to sign in again.**  
Amazon rejected the stored sign-in. Follow [Replacing a sign-in](#replacing-a-sign-in) to
complete reauthentication and keep your device and scene choices.

**A device is missing from the list.**  
Check whether Alexa reports a supported feature for it. See
[Which devices are offered](#which-devices-are-offered).

**"The integration inventory is unavailable. Load or reload the integration, then try again."**  
The integration must be loaded before Options can list devices. Reload it and open Options
again. Your saved choices are kept.

**A number reads 0, or a dropdown reads unknown, while the device is off.**  
Some devices report `0` to Alexa while off. See
[Values are shown as Alexa reports them](#values-are-shown-as-alexa-reports-them).

**A change made at the device shows up late.**  
Home Assistant picks up the change by polling Alexa. You can shorten the polling interval in
[Options](#options), down to 1 minute.

**A device I unplugged still shows its last state.**  
Alexa is still reporting that state. The `reachable` attribute shows Alexa's own connectivity flag,
which does not prove that the device is live.

**A scene button did nothing.**  
Check whether the scene runs when you ask Alexa, for example "Alexa, turn on <scene name>".
Pressing the button asks Alexa to run the same scene. Amazon's reply does not say whether the
device acted.

## Known limitations

- Commands and updates depend on Amazon's cloud. There is no local connection to the device.
  Amazon can change or block the unofficial API without notice.
- The integration shows what Alexa reports. The maker decides what a device reports while it is
  off, unplugged or unreachable. Changes you make outside Home Assistant appear at the next poll
  after Alexa receives them.
- The integration creates no assembled `fan`, `climate`, `cover` or `vacuum` entities. See
  [Whole devices with Kitbash](#whole-devices-with-kitbash).
- A feature whose protocol the integration does not support is left out until support is added.
  A command name alone cannot identify a supported control.
- Outside amazon.com, sign-in has been verified live only on amazon.it. See
  [What is verified](#what-is-verified).

## For developers

### How features are matched

`features.py` defines the rules that the device list, entity platforms and tests all use,
including the rules for read-only sensors. Change a rule in that file so that every caller uses
the same definition.

The integration matches each feature against the commands, options, bounds or values that Alexa
reports for it.

- A `power` or `toggle` feature becomes a switch if it has both on and off commands.
- A `mode` feature becomes a dropdown if it has `setMode` and advertises options. The dropdown
  preserves Alexa's labels.
- A `range` feature becomes a number if it has `setRangeValue` and declares bounds. The number
  preserves the bounds and step.
- A `brightness`, `colorTemperature`, `percentage` or `powerLevel` feature becomes a number
  if it has its set command. The number uses Alexa's fixed bounds.
- A `color` feature with `setColor` produces a separate number for hue, saturation and brightness.
- A `thermostat` feature with `setTargetSetpoint` produces a number for each target, lower or
  upper setpoint the device reports. If the feature has `setThermostatMode` and lists supported
  modes, it produces the Thermostat Mode dropdown.
- A `lock` feature becomes a lock if it supports the lock and unlock commands.
- Read-only motion becomes a binary sensor. Other read-only values and action status become
  sensors. A read-only feature without a reported value produces no entity. Neither
  `connectivity` nor endpoint health produces a sensor. The `reachable` attribute carries
  reachability.

[Which devices are offered](#which-devices-are-offered) explains how these rules affect the
device list.

### The `wwa_feature` attribute

Each device entity exposes a dictionary named `wwa_feature` in its Home Assistant state
attributes. Kitbash and other integrations can find these entities through Home Assistant's
entity and device registries and read their state metadata. Kitbash can do this without
importing Works with Alexa or calling Alexa.

Treat the metadata as optional. Older installations and other integrations may omit it, and
consumers should ignore unfamiliar fields. Scene buttons represent separate account automations
and do not carry the dictionary.

| Field | Meaning |
|---|---|
| `key` | This is the existing stable Alexa feature key, such as `power`, `mode/1` or `range/Fan.Speed`. |
| `type` | This is the original feature name, such as `power`, `range`, `mode`, `toggle`, `thermostat` or `temperatureSensor`. |
| `instance` | This holds the original instance, which can be numeric, or `null` if there is none. |
| `label` | This gives Alexa's feature label or the existing readable fallback when Alexa supplies no label. Renaming the entity in Home Assistant leaves this field unchanged. |
| `operations` | This sorted list contains the operation names Alexa advertises. It can include operations the entity does not implement. |
| `writable` | This tells you whether the individual entity supports writes with its advertised commands. It is always `false` for sensors and binary sensors, including action-status sensors. |
| `ordered` | This is `true` for an explicitly ORDERED mode and `false` for an explicitly UNORDERED mode. It is `null` if the order is unknown or the feature is not a mode. |
| `property` | This identifies a thermostat setting (`targetSetpoint`, `lowerSetpoint`, `upperSetpoint` or `thermostatMode`) or a colour component (`hue`, `saturation` or `brightness`). Otherwise it is `null`. |
| `role` | This optional hint describes what the entity does. The integration includes it only when the capability, original label or meaning of the instance supports it. It omits the field when the evidence is uncertain or conflicting. |

For example, a number that controls oscillation angle can publish the following dictionary.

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

Role hints include `power`, `brightness`, `color_temperature`, `hue`, `saturation`, `speed`,
`oscillate`, `oscillation_angle`, `direction`, `mode`, `temperature`, `setpoint`, `heating`,
`cooling`, `lock`, `contact`, `motion`, `light` and `cover`. A colour's brightness component
(0–1) has no role, so consumers do not mistake it for the `brightness` feature (0–100).

The manufacturer, model, device name, device category, numeric instance and dropdown option labels
do not determine roles. An ordered mode alone does not establish speed, and an unordered mode is
not a speed scale. A range that sets the angle of oscillation is distinct from a toggle that
turns oscillation on or off.

Thermostat entities share their parent feature's `key` and `label`. Identify each entity through
the Home Assistant registry and use `property` to distinguish settings that share the same key.
The target setpoint carries `role: "setpoint"`, the lower setpoint carries `role: "heating"` and
the upper setpoint carries `role: "cooling"`. The Thermostat Mode dropdown carries `role: "mode"`.

Temperature sensors come from separate `temperatureSensor` features and carry
`role: "temperature"`. The integration does not assume a temperature role for a whole read-only
thermostat feature.

The dictionary appears alongside existing attributes such as `reachable`, `alexa_value`,
`alexa_reporters` and `reported_unit`. It contains no credentials or raw account data from
Amazon. Adding it leaves entity unique IDs, device grouping, dropdown labels, numeric bounds,
units and commands unchanged.

If an endpoint disappears, its entities become unavailable. Home Assistant omits extra state
attributes for unavailable entities, so `wwa_feature` and the other attributes disappear from
state until the endpoint returns. Check availability before writing to an entity.

### Renewal

When a session renews its credentials, the new credentials belong to that session. If you have
already replaced a sign-in, a late response from the older session cannot overwrite it.

If scheduled renewal runs into a recoverable cookie or CSRF error, the integration tries again
after 60 seconds. It doubles the wait after each further failure, up to one hour. During
scheduled renewal, it asks you to sign in again only if Amazon confirms that it has rejected
the underlying credential.

### Development logs

A development installation can write JSONL logs when its private `.dev-install` marker specifies
`evidence_log_dir`. The directory is relative to Home Assistant's configuration directory.
Installations without this marker use Home Assistant's standard logging.

- `works_with_alexa.jsonl` covers all integration modules. It records API request timing, scene
  acknowledgements, failures, polling and option changes. It rotates at 5 MB and keeps five
  backups.
- `auth.jsonl` records sign-in, refresh and reauthentication events. This log is kept in full
  without rotation.

Network requests and their acknowledgements share a request ID. The logs exclude credentials,
headers and raw response bodies. The authentication log keeps redacted summaries of Amazon's
responses and one-way fingerprints of tokens. It never records the tokens themselves.

### Code and tests

The code that handles parsing, classification, protocols and registration has no Home Assistant
imports. The test suite runs against fixtures captured from a live account. It is maintained
alongside the repository. The integration does not include the suite.

### What is verified

| Operation | What was verified |
|---|---|
| Device discovery and feature classification | Live read-only queries verified device discovery and feature classification. |
| Browser sign-in, phone verification and token refresh | Live tests used separate experimental storage to verify direct browser sign-in, two-factor authentication by phone and token refresh. Outside amazon.com, the sign-in link (`/ap/signin` with the marketplace handle) was verified live only on amazon.it. |
| Scene activation | A button asks Alexa to run a scene just as a voice request does, so a scene Alexa runs by voice should also run from its button. In a live test, pressing a shade's scene button physically moved the shade. Amazon's reply did not report whether it moved. |
| Scene buttons, options and development logs | Live tests verified scene buttons, adding, editing and removing devices and scenes, and scene acknowledgements in the development logs. |
| Feature mapping, pending commands and expiry | Live tests verified feature mapping and confirmation of pending values after Home Assistant Core restarts. Automated tests verified how the integration handles failures when commands overlap. |
| Fan controls | Live tests verified power on and off, speed as a mode, direction, toggles and range numbers. |
| Thermostat setpoints and mode | In a live test from Home Assistant, the next poll confirmed the mode and the lower and upper setpoints on a thermostat. In AUTO, setting the target moved both lower and upper setpoints on the device. Alexa does not report the target back. |
| Lock and unlock | In a live test from Home Assistant, a smart lock accepted both commands, the door actuated, and the next poll confirmed the state. |
| Robot vacuum | Live tests verified the power switch and the sensors for cleaning and dock status. The integration reads Alexa's cleaning actions as status and does not send them as commands. |
| Shower system listed as Other in Alexa | A live test verified that every entity came from the features the shower system reported. |

## Acknowledgements

Thank you to [superbeetle1973](https://github.com/superbeetle1973) and
[alexapy-secure](https://github.com/superbeetle1973/alexapy-secure), a fork of
[alexapy](https://gitlab.com/keatontaylor/alexapy) that signs in without storing a password. Its
way of signing in, on Amazon's own page and then pasting back the address Amazon lands on, is the
sign-in this integration uses. works_with_alexa doesn't depend on either library; it implements
the sign-in itself.

## License and trademarks

The source code is licensed under the [MIT License](../LICENSE).

The repository-root README and everything in `custom_components/works_with_alexa/brand/`,
`custom_components/works_with_alexa/protected_assets/` and `protected-assets/` are not licensed under the MIT License; see [NOTICE.md](../NOTICE.md) for what they may be used for.

Amazon, Alexa and Echo are trademarks of Amazon.com, Inc. or its affiliates. This project is not
affiliated with, authorised by, or endorsed by Amazon, and is not a supported product.
