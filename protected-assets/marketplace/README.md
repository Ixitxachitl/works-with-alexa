<!--
Copyright © 2026 frozenmartini.
This README is not licensed under the MIT License.
See NOTICE.md for permitted uses.
-->

<center>

<p align="center">
<img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/custom_components/works_with_alexa/brand/icon.png" alt="Works with Alexa icon" width="150" height="150">
</p>

<h1 align="center">Works with Alexa</h1>

<p align="center">
  Bring the devices that only work with <b>Alexa</b> into <b>Home Assistant</b>.
</p>

<p align="center">
  <a href="https://analytics.home-assistant.io/"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json&query=%24.works_with_alexa.total&label=installs&logo=home-assistant&color=41BDF5" alt="Installs"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5" alt="Home Assistant 2026.3 or later">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
</p>

<p align="center">
  <sub>Unofficial. Not affiliated with or endorsed by Amazon.</sub>
</p>

</center>

<p align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/entities-dark.png"><img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/entities-light.png" width="440" alt="A tower fan that only works with Alexa, as Home Assistant shows it. Five entities, one for each feature Alexa reports: Power, from power, is a switch. Fan Speed, from mode, is a dropdown set to High. Oscillate, from toggle, is a switch. Oscillation Angle, from range, is a number at 90. Temperature Sensor, from temperatureSensor, is a sensor reading 72 °F."></picture>
</p>

## What it is

Some smart devices have no Home Assistant integration. Their maker supports Alexa and little
else, so the Alexa app is the only place they show up.

Works with Alexa signs in to your Amazon account the way the Alexa app does, and brings those
devices into Home Assistant. From there they work in dashboards, automations and scripts like
everything else in your home.

## Who it's for

- You own a device that works in the Alexa app but has no Home Assistant integration: a fan, a
  set of shades, a lock, a thermostat, a robot vacuum.
- You want that device in automations with the rest of your home, not only in Alexa routines.
- You want it in Apple Home too. The companion integration
  [Kitbash](https://github.com/frozenmartini/kitbash) takes it there.

It is not for playing music or making announcements on Echo speakers, and it does not expose Home
Assistant devices to Alexa. A device that already has its own Home Assistant integration is
better served by that one.

## What you get

**One entity for each thing a device can do**<br>
Power is a switch, a mode is a dropdown, a level is a number, a lock is a lock and a reading is a
sensor. Each is named as Alexa names it, with Alexa's own options and limits.<br>
<a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#entities">Every entity, with what it does →</a>

**You pick what comes in**<br>
Setup lists the devices on your Amazon account. Tick the ones you want, and change your mind
later without signing in again.<br>
<a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#options">Adding and removing devices →</a>

**Alexa scenes as buttons**<br>
Each scene you tick becomes a button in Home Assistant. Press it, or call it from an automation,
and Alexa runs the scene.<br>
<a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#scenes">Scenes, in detail →</a>

**Controls that respond at once**<br>
A switch or a slider shows its new value the moment you touch it. The next check with Alexa
confirms it, and a failed command rolls back.<br>
<a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#commands-and-polling">Commands and polling →</a>

**Sign-in that stays on Amazon**<br>
You sign in on Amazon's own page, in your own browser. Home Assistant never sees your password,
and stores neither your password nor your email address.<br>
<a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#sign-in-and-what-is-stored">What is stored →</a>

**Nothing else to install**<br>
No add-on and no extra Python packages. It needs only Home Assistant.

## Build whole devices with Kitbash

Works with Alexa stops at raw entities, on purpose. A fan arrives as a power switch, a speed
dropdown and an oscillate switch.

[Kitbash](https://github.com/frozenmartini/kitbash) is the companion integration that assembles
them into one device for Apple Home: one fan tile, with its speed and oscillation. You can use
Works with Alexa without it.

<a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#whole-devices-with-kitbash">How the two fit together →</a>

## Install

On Home Assistant 2026.11 or newer, install from the Marketplace. On an older version, use HACS,
which is covered in the details below.

<p><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=frozenmartini&amp;repository=works-with-alexa&amp;category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open this repository in the Marketplace on your Home Assistant"></a></p>

1. Select the button above, or open **Settings**, then **Marketplace**, and search for
   **Works with Alexa**.
2. Select **Install**.
3. Restart Home Assistant.

<details><summary><ins>Details</ins></summary>

<h4>If it does not appear in the Marketplace</h4>

<p>Open the ⋮ menu and choose <b>Custom repositories</b>. Paste <code>https://github.com/frozenmartini/works-with-alexa</code> and choose the type <b>Integration</b>. Adding a repository asks you to connect GitHub first.</p>

<h4>HACS, for Home Assistant before 2026.11</h4>

<p>Open HACS, search for <b>Works with Alexa</b>, download it and restart Home Assistant. If it does not appear, open the ⋮ menu in HACS, choose <b>Custom repositories</b>, and add this repository with the type <b>Integration</b>.</p>

<h4>Manual install</h4>

<p>Copy <code>custom_components/works_with_alexa/</code> into <code>&lt;config&gt;/custom_components/</code> and restart Home Assistant.</p>

<h4>Requirements</h4>

<p>Home Assistant <b>2026.3.0</b> or newer, an Amazon account with the devices already set up in the Alexa app, and internet access.</p>

<p><a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#install">Full details in the user guide →</a></p>

</details>

## Setup

Setup is one sign-in on Amazon, then a list of your devices to tick.

1. Open **Settings**, then **Devices & services**. Select **Add integration** and search for
   **Works with Alexa**.
2. Pick your Amazon Alexa server, open Amazon's own sign-in page and sign in there.
3. Copy the address of the page Amazon lands on, and paste it into Home Assistant.
4. Open **Devices** and tick the ones you want. Open **Scenes** if you want any. Then select
   **Finish**.

<details><summary><ins>Details</ins></summary>

<h4>The page Amazon lands on</h4>

<p>After sign-in, Amazon shows a page that says <b>"SORRY, we couldn't find that page"</b>, with a dog. <b>That is correct, not an error: sign-in worked.</b> The page's address carries the code Home Assistant needs. Tap or click the address bar to show the full address, copy all of it, and paste it into Home Assistant. Some browsers show a blank page instead; that is correct too.</p>

<p><img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/screenshots/signin_landing_page_copy_address.jpg" alt="Amazon's SORRY page with a dog after sign-in, with the address bar outlined in red: copy this address" width="250"></p>

<h4>If Amazon rejects the address</h4>

<p>Tick <b>Start a new sign-in</b> to get a fresh link.</p>

<h4>Changing things later</h4>

<p>Open the integration's options (the gear) to add or remove devices and scenes, change the polling interval, or replace the sign-in.</p>

<p><a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#setup">Full details in the user guide →</a></p>

</details>

## Good to know

These are the limits to know before you rely on this integration.

- It uses Amazon's unofficial Alexa API, the one the Alexa app uses. Amazon can change or block
  it at any time.
- Everything goes through Amazon's cloud. There is no local control.
- State is checked on a timer, every 2 minutes unless you change it. The integration does not
  listen for live updates.
- It shows what Alexa reports, as Alexa reports it. Some devices report `0` for every setting
  while they are off.
- It makes one entity per feature. There are no `fan`, `climate` or `cover` entities here.
  Assembling whole devices is Kitbash's job.

<a href="https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#known-limitations">Full details in the user guide →</a>

## Documentation

- [The user guide](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md)
  covers every entity and attribute, scenes, options, sign-in, troubleshooting, and the
  `wwa_feature` attribute other integrations can read.
- [Release notes](https://github.com/frozenmartini/works-with-alexa/releases) list what changed
  in each version.
- [Issues](https://github.com/frozenmartini/works-with-alexa/issues) is the place to report a
  problem or a device that does not import.

## Acknowledgements

Thank you to [superbeetle1973](https://github.com/superbeetle1973) and
[alexapy-secure](https://github.com/superbeetle1973/alexapy-secure), a fork of
[alexapy](https://gitlab.com/keatontaylor/alexapy) that signs in without storing a password.
Its way of signing in, on Amazon's own page and then pasting back the address Amazon lands
on, is the sign-in this integration uses. works_with_alexa doesn't depend on either library;
it implements the sign-in itself.

## License and trademarks

- The source code is licensed under the [MIT License](https://github.com/frozenmartini/works-with-alexa/blob/main/LICENSE).
- This README and everything in [`/brand/`](https://github.com/frozenmartini/works-with-alexa/tree/main/custom_components/works_with_alexa/brand)
  and [`protected-assets/`](https://github.com/frozenmartini/works-with-alexa/tree/main/protected-assets) are not licensed
  under the MIT License. The original project materials among them are Copyright © 2026 frozenmartini. They may be
  displayed and copied as needed to use, install, develop and contribute to this project, but may not be reused as
  the documentation or branding of a derivative or independently distributed project without permission. See
  [NOTICE.md](https://github.com/frozenmartini/works-with-alexa/blob/main/NOTICE.md).
- Amazon, Alexa and Echo are trademarks of Amazon.com, Inc. or its affiliates. This project is not
  affiliated with, authorised by, or endorsed by Amazon.
