# Claude AIDEN design reference

Source: user-provided aiden.html (interactive HTML mockup). This document captures the visual specification; it is not an Android implementation or a copy of the original HTML.

## Palette
- Background #02050c
- Cards #0a1426
- Borders #17427a
- Accent #1e90ff
- Text #eef4ff
- Secondary text #9db2d0
- Bottom navigation #050b17

## Layout
- Arabic RTL, Tajawal font with system fallback; bundle font locally if used offline.
- Splash: AIDEN wordmark, BMW E34 image, loading progress.
- Home: AIDEN wordmark, E34 hero image, current vehicle and change action, Personal / Workshop toggle.
- Two-column section cards: DTC, fuses and relays, sensors and tests, wiring, technical maintenance, general information.
- Bottom navigation: Home, Favorites, History, Languages.
- Cards: rounded 14dp, 10dp grid spacing, blue borders, high-contrast text. Keep navigation and controls accessible.

## Integration constraints
- Preserve real offline vehicle selection, database, DTC and fuse content; do not replace with mockup placeholders or hardcode E34 as the only vehicle.
- Personal / Workshop must navigate to the existing real flows.
- No new features, paid actions, deployment or merge to main.
- Original HTML contains embedded images; transfer approved image assets locally before implementing the hero and splash. Do not depend on Google Fonts or network at runtime.
- Verify Android build and emulator flows (both modes, make/model/year/engine, save vehicle, DTC and fuses offline) before declaring success.
