# Samsung AC Display Light

Exposes the LED display of Samsung SmartThings air conditioners as a Home
Assistant `light` entity, so it can be automated (e.g. turn the display off
at bedtime, or re-disable it after a power outage).

## Why

The official SmartThings integration exposes the `samsungce.airConditionerLighting`
capability as a switch, but on most Samsung RAC firmware that capability is
read-only — commands are silently ignored and the toggle snaps back. The
SmartThings app actually controls the display through the OCF `execute`
capability with an inverted payload (`Light_On` = display OFF). This
integration sends that command.

## Auth

No token needed. It borrows the OAuth session from the official SmartThings
integration (new SmartThings PATs expire after 24 hours, so PATs are not
practical anymore). The official SmartThings integration must be set up first.

## Install

1. Copy the `samsung_ac_light` folder into `<config>/custom_components/`
   (final path: `<config>/custom_components/samsung_ac_light/manifest.json`).
2. Restart Home Assistant.
3. Settings → Devices & Services → Add Integration → "Samsung AC Display Light".
4. One `light.<ac_name>_display_light` entity is created per discovered AC.

State is polled every 30 seconds; toggles update optimistically and are
verified ~5 seconds after each command.
