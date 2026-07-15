# Samsung AC Display Light

Exposes the LED display of Samsung SmartThings air conditioners as a Home
Assistant `light` entity, so it can be automated (e.g. turn the display off
at bedtime, or re-disable it after a power outage). Also exposes the beeper
as a `switch` entity ("Sounds"), so confirmation beeps can be muted.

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

### HACS (recommended)

1. HACS → three-dot menu → **Custom repositories** → add
   `https://github.com/thefreymaster/ha-samsung-display-lighting`,
   type **Integration**.
2. Search HACS for "Samsung AC Display Light" and install it.
3. Restart Home Assistant.
4. Settings → Devices & Services → Add Integration → "Samsung AC Display Light".
5. Per discovered AC: one `light.<ac_name>_display_light` entity and one
   `switch.<ac_name>_sounds` entity.

### Manual

1. Copy `custom_components/samsung_ac_light/` into `<config>/custom_components/`
   (final path: `<config>/custom_components/samsung_ac_light/manifest.json`).
2. Continue from step 3 above.

State is polled every 30 seconds; toggles update optimistically and are
verified ~5 seconds after each command.
