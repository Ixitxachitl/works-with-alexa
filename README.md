<!--
Copyright © 2026 frozenmartini.
This README is not licensed under the MIT License.
See NOTICE.md for permitted uses.
-->

<center>

<p align="center">
<img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/custom_components/works_with_alexa/brand/icon.png" alt="Works with Alexa integration for Home Assistant: icon" width="150" height="150">
</p>

<h1 align="center">Works with Alexa</h1>

<p align="center">
  Works with <b>Alexa</b>? Now it works with <b>Home Assistant</b>.
</p>

<p align="center">
  <a href="https://github.com/frozenmartini/works-with-alexa/releases/latest"><img src="https://img.shields.io/github/downloads/frozenmartini/works-with-alexa/latest/total?label=installs&logo=home-assistant&color=41BDF5" alt="Installs"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5" alt="Home Assistant 2026.3 or later">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
</p>

<p align="center">
  <sub>Unofficial. Not affiliated with or endorsed by Amazon.</sub>
</p>

</center>

<center><div align="center">
<picture><source media="(min-width:626px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/showcase-stack-wide-dark.svg"><source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/showcase-stack-wide-light.svg"><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/showcase-stack-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/showcase-stack-light.svg" alt="The Alexa app beside Home Assistant, one device at a time: a fan, a colour light, a thermostat and a list of scenes. Each control in the Alexa app has its own entity in Home Assistant, on the same line, and a change shows on both sides at once. The fan's power, fan speed, direction, auto and set temperature; the light's power, brightness, colour and colour temperature; the thermostat's setpoints and mode; and each Alexa scene as a button."></picture>
</div></center>

<br>

## From Alexa to raw entities

Bring your Alexa smart home devices into Home Assistant as raw entities, one per feature. Power becomes a `switch` and a mode becomes a `select`. Brightness, color and set temperature become `number` entities.

You choose which devices to import, and which scenes from linked Alexa skills.

<center><div align="center">
<picture><source media="(min-width:626px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/supported-wide-dark.svg"><source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/supported-wide-light.svg"><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/supported-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/supported-light.svg" alt="Supported: your Alexa smart home devices, such as a fan, a smart plug, a thermostat, a smart lock and a light bulb. Not supported: Amazon Echo devices, such as Echo smart speakers and Echo displays."></picture>
</div></center>

<br>

## Updates come through Amazon’s cloud

Amazon can change or block its unofficial Alexa API at any time. Home Assistant checks the cloud every 2 minutes by default and shows what Alexa reports. There is no local control.

<br>

## Craft the device however you like

Works with Alexa does not assemble a `fan`, `climate` or `cover` entity. You can build one from the raw entities with Home Assistant’s template entities, or use Kitbash to build the device for Apple HomeKit.

<br>

## Build Apple HomeKit devices with Kitbash

<center><div align="center">
<picture><source media="(min-width:626px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-wide-dark.svg"><source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-wide-light.svg"><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-light.svg" alt="Three devices built from Home Assistant entities with Kitbash, shown in Apple’s Home app (HomeKit) one at a time: a ceiling fan with its light, a thermostat with a switch and a fan, and a power strip with a button per outlet."></picture>
</div></center>

Kitbash is a companion integration for Apple HomeKit. It combines a device’s raw entities into one tile in the Home app.

[Kitbash on GitHub →](https://github.com/frozenmartini/kitbash)<br>
[Kitbash in the Marketplace →](https://my.home-assistant.io/redirect/marketplace_repository/?owner=frozenmartini&repository=kitbash&category=integration)

<br>

## Install in three steps

On Home Assistant 2026.11 or newer, use the Marketplace.

<p><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=frozenmartini&amp;repository=works-with-alexa&amp;category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open this repository in the Marketplace on your Home Assistant"></a></p>

1. Select the button above, or open **Settings**, then **Marketplace**, and search for
   **Works with Alexa**.
2. Select **Install**.
3. Restart Home Assistant.

<center><div align="center">
<picture><source media="(min-width:626px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/password-wide-dark.svg"><source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/password-wide-light.svg"><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/password-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/works-with-alexa/main/protected-assets/readme/password-light.svg" alt="Works with Alexa never stores your Amazon email or password. You sign in on Amazon’s own page. Works with Alexa exchanges the one-time sign-in code for a token from Amazon, and uses that token to stay signed in."></picture>
</div></center>

<br>

<details><summary><b>More about installing and signing in</b></summary>

### If the Marketplace search does not find the integration

<p>Open the ⋮ menu and choose <b>Custom repositories</b>. Select <b>Add from link</b>, paste <code>https://github.com/frozenmartini/works-with-alexa</code> into <b>GitHub link</b> and select <b>Add</b>. You can do this without a GitHub account.</p>

For HACS or manual installation, see [Install →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#install).

### Sign in and choose your devices and scenes

Open **Settings**, then **Devices & services**. Select **Add integration** and search for **Works with Alexa**.

1. Pick your Amazon Alexa server.
2. Sign in on Amazon’s own page and keep Home Assistant open. Afterwards, **expect a “page not found” or a blank page.** That is normal. Copy the full address from the address bar and paste it into Home Assistant. Keep it private, because it contains your sign-in code.
3. Pick your devices and scenes, then select **Finish**.

[Setup →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#setup)

</details>

<br>

## Full guide

[Read the user guide →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md)

[Setup →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#setup) · [Entities →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#entities) · [Scenes →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#scenes) · [Options →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#options) · [Troubleshooting →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#troubleshooting) · [Known limitations →](https://github.com/frozenmartini/works-with-alexa/blob/main/docs/user_guide.md#known-limitations)

[Release notes](https://github.com/frozenmartini/works-with-alexa/releases) · [Issues](https://github.com/frozenmartini/works-with-alexa/issues)

<br>

## Acknowledgements

Thank you to [superbeetle1973](https://github.com/superbeetle1973) and
[alexapy-secure](https://github.com/superbeetle1973/alexapy-secure), a fork of
[alexapy](https://gitlab.com/keatontaylor/alexapy) that signs in without storing a password.
Its way of signing in, on Amazon's own page and then pasting back the address Amazon lands
on, is the sign-in this integration uses. works_with_alexa doesn't depend on either library;
it implements the sign-in itself.

<br>

## License and trademarks

- The source code is licensed under the [MIT License](https://github.com/frozenmartini/works-with-alexa/blob/main/LICENSE).
- This README and everything in [`brand/`](https://github.com/frozenmartini/works-with-alexa/tree/main/custom_components/works_with_alexa/brand),
  [`protected_assets/`](https://github.com/frozenmartini/works-with-alexa/tree/main/custom_components/works_with_alexa/protected_assets)
  and [`protected-assets/`](https://github.com/frozenmartini/works-with-alexa/tree/main/protected-assets) are not licensed
  under the MIT License. The original project materials among them are Copyright © 2026 frozenmartini. They may be
  displayed and copied as needed to use, install, develop and contribute to this project, but may not be reused as
  the documentation or branding of a derivative or independently distributed project without permission. See
  [NOTICE.md](https://github.com/frozenmartini/works-with-alexa/blob/main/NOTICE.md).
- Amazon, Alexa and Echo are trademarks of Amazon.com, Inc. or its affiliates. This project is not
  affiliated with, authorised by, or endorsed by Amazon.
