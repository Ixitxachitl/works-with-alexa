# Works with Alexa, with battery sensors

An unofficial fork of [frozenmartini/works-with-alexa](https://github.com/frozenmartini/works-with-alexa),
a Home Assistant custom integration that brings your Alexa smart home devices into Home Assistant as
raw entities. It is not maintained or endorsed by the original project. Please report problems with
this fork here, not there.

What this fork adds:

- **Battery sensors.** A chosen device whose battery level Alexa knows, such as a battery camera, gets
  a Battery sensor in %. The level comes from Alexa along with the device's other values, so the
  integration never contacts the device itself. Alexa is asked for a fresh level every 15 minutes, and
  a level it stops sending stays at the last one.
- **Download diagnostics.** The last poll's result and the features Alexa reports for each device,
  without names, ids, serial numbers, credentials or values.

What it leaves out: the original's setup pictures, which may not be redistributed.

## Install

In the Home Assistant Marketplace or HACS, add `https://github.com/Ixitxachitl/works-with-alexa` as a
custom repository of type **Integration**, install it and restart Home Assistant. It replaces the
original integration and keeps its sign-in, devices and entities; the two cannot run side by side.

The [user guide](docs/user_guide.md) covers setup, options, entities and troubleshooting.

## License

[MIT](LICENSE), Copyright (c) 2026 frozenmartini.

It uses Amazon's unofficial Alexa account API, which Amazon can change or block at any time. Amazon,
Alexa and Echo are trademarks of Amazon.com, Inc. or its affiliates. This project is not affiliated
with or endorsed by Amazon.
