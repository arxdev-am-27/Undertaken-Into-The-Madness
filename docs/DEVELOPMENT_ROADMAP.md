# Undertaken: Into the Madness — Development Roadmap

**Version:** 1.0 · Each milestone ends with a playable build in the browser **and** on a real Android device.

## Working Agreement (three parallel workstreams)

- **Claude:** design, writing, balancing, specs, reviews.
- **Claude Code:** implementation, tests, builds, packaging.
- **You + Blender:** models, rigs, animations, lightmaps.
- **Script-built models:** Claude Code may also build specific models by script when asked. Pilot so far: the shovel and an unrigged Anselm in the sheet's coat.
- Placeholders (capsules and boxes) are fine until a system is proven.

### First Blender assets (only these four until M3 is done)
1. **Anselm Kovary** (rigged, shared humanoid skeleton, core animations)
2. **Grave shovel**
3. **Kovar & Sons** (exterior facade and one interior room)
4. **St. Ambrose** (gate, fence, gravestone set, one open-grave piece)

---

## Built Ahead of Order

At the owner's request, these landed before their milestones. Milestones resume in order. Each item still has to meet its own milestone's "done when".

- **From M5:** the Kovar parlor front room, as a set only.
- **From M7, in M5:** the Ashcombe interior, with Dr. Wren and the bursar.
- **From M7:** Mission 01's opening cutscene, Tobias's rigged model, and the cutscene system.
- **From M10:** the Arx Labz logo sting and opening credits.
- **From M10:** the audio system and a first set of synthesized sounds, needed for M3's heartbeat. The opening and all play have sound effects. The audio pass in M10 still stands.
- **From M8:** landscape lock, needed because the cutscene is framed for it.

## Status

- **M1, M2:** built and passing automated tests. Real-phone FPS and feel are unconfirmed; the owner chose to keep moving and test later.
- **M3:** built. Watchmen, constables and Moll's crew have their own models from the owner's sheets, and the saw, club, pick, hammer and pepperbox are modelled from the equipment sheets.
- **M4:** built. St. Ambrose is the real location and M3's fights happen there, so no separate test churchyard exists.
- **Rig upgrade:** Anselm's shovel clips are rebuilt from the owner's reference sheet, with finger bones, a shovel bone and solved arms and legs. Coat tails, cloak, hood and hair swing on spring bones with colliders.
- **M5:** built. Ashcombe College landed here, because Dr. Wren and the bursar need somewhere to stand. It was planned for M7. The whole cycle, from notice to tuition to reload, passes a browser test.
- **M6:** built. The hearse drives a ring around the Old Quarter and a loop up College Hill, with two roads to the college, a trestle on one of them, and a mounted constable who follows the hearse's own track.
- **M7:** built. Missions 01–05 run from the arrival to the first tuition, and one browser test plays them all. **Playtest with 3–5 people has not happened yet**, so "done when" is not met.
- **M8:** built. The signed release APK runs on an Android 16 emulator, and a save survived reinstalling over the top. A fresh real phone has not been tried. The website URL for the version check is empty until M9 has a home.
- **M9:** built and tested, including offline play. Hosted on the T5810 for the tailnet only, at `https://arx-tek-home-2.tail6083b6.ts.net:10000`. **Not public yet**, so "done when" is not met.
- **M10:** built: main menu, settings, key remapping, motion, flash and text options, credits roll, new sounds, bug sweep. **Not released:** a public release is the owner's decision, and no one has heard the sounds or tried it on a real phone.
- **Updates:** 35% is reached, so builds can go to the owner's phone.
- **Picture and look pass:** at the owner's request, High renders 720 lines and Medium 540, every preset is antialiased, and surface colours are matched to the concept art (`MATCHED` in `art/blender/env.py`). Low stays at 360 lines for weak phones.
- **Act I production:** built. See below. No one has played it on a real phone yet.
- **v0.4.0:** built from the owner's v0.3.0 playtest. See below.
- **Next:** the owner's phone, a playtest, then Act II. A public release stays the owner's decision.

## M1 — Foundation and Movement
**Build:** pnpm monorepo, Vite + Babylon + Havok, test scene (a small cobblestone street from primitives), third-person controller, collision-aware camera, sprint, one interactable (a door), keyboard/mouse and touch input, debug overlay. **Plus a Capacitor Android shell running this scene.**
**Done when:** movement and camera feel good at 60 FPS on desktop and 30+ on a mid-range Android phone. No camera clipping. Touch controls work one-handed for movement.

## M2 — Retro Look and First Real Assets
**Build:** retro render pipeline (low-res target, fog, grain, LUT), quality presets, first Blender assets: Anselm (rigged, core animations) and an Old Quarter street kit.
Also: thicken the Old Quarter's fog to read as the GDD's "permanent fog", and add the fog and smog plan to the GDD: sea fog at the Docks, coal smog on their warehouse side, thinner air on College Hill and Blackwater Hill.
**Done when:** the street looks like the Art Bible, the spire still shows through the fog, and Anselm walks, runs, and dodges with his real animations.

## M3 — Stamina Combat and Madness
**Build:** combat module per Technical Architecture §6. Shovel first, then the amputation saw. Light and heavy attacks (one each per weapon), dodge with i-frames, simple parry (blocking weapons), stamina with regen delay and Exhausted state, Resolve (rally), stagger, one contextual finisher, health and hit reactions, lock-on and touch target assist. Enemies: watchman (club, alarm bell) and rival resurrectionist (flanks, flees), both with readable telegraphs and morale. Madness system with heartbeat audio and state effects, plus one Perverse Execution. Combat events emitted for Suspicion and Evidence.
**Done when:** the player can fight a watchman and a rival in a test churchyard, survive a few mistakes, manage stamina deliberately, and still feel that escaping would have been smarter. It works on touch on a mid-tier phone.

## M4 — Churchyard and Digging
**Build:** St. Ambrose Churchyard location with its own fog, obituary → target grave link, digging interaction (timed, noisy), specimen pickup with attributes, carry-sack movement penalty, stealth (lantern shutter, crouch, noise), refilling the grave. Fog shortens how far watchmen can see, and how far the player can see them.
**Done when:** the player can sneak in, dig, extract, and leave, or get caught and fight. Thick fog makes sneaking easier but watchmen harder to spot.

## M5 — Parlor, Economy, Time
**Build:** Kovar Parlor (study, embalming lab, cellar, attic, carriage house, with the raven, purloined letter and pendulum clock nods), Dr. Wren as buyer, money, a shop (Merchant's Row counter, placeholder), Time system (day phases), the first term deadline, save/load and export/import.
Also: Insight and the skill screen (first 2 skills per track), the night shuffle generator for St. Ambrose (including each night's fog level, using M4's stealth rules), and game over screens with save reload.
**Done when:** a full cycle works: read obituary, rob grave at night, sell by day, pay tuition, save. Failing to pay or failing the mission triggers game over, and reloading works.

## M6 — Hearse, Suspicion, Evidence
**Build:** electric hearse (arcade driving, charge/range, cargo bay, enter/exit), Suspicion (levels 0–5 per district) and Evidence systems, one constable plus pursuit, a roadblock, hiding cargo. Fog tuned on driving routes, thinner on main roads if needed. Crimes record whether the hood was on, and taking it off afterward sheds some of that Suspicion.
**Done when:** escaping a pursuit in the hearse is tense and fun, the player can see far enough to steer at top speed, and hidden cargo can pass a checkpoint.

## M7 — Vertical Slice: Missions 01–05
**Build:** text dialogue with response choices (no voice acting anywhere in the game), where wearing the hood makes NPCs wary and harder to convince, then the 10-beat slice in GDD §8: arrival at Kovar & Sons, Tobias's lie, first Ashcombe day, Wren's offer, preparation, the first St. Ambrose retrieval, first Imp encounter, delivery, payment, first tuition paid. Plus the first Inspector Hale scene and the expulsion game-over screen.
**Done when:** a new player understands who Anselm is, why he's doing this, and wants to play the next night. Playtest with 3–5 people.

## M8 — Android Release Pipeline
**Build:** signed release APK, bundled assets, landscape lock, immersive mode, `CapacitorStore` saves, version check against `/version.json`.
**Done when:** a fresh phone installs from the website, plays offline, and keeps saves across app updates.

## M9 — Website
**Build:** landing page (Play in Browser / Download APK), `/play`, `/download` (version, size, checksum, instructions, changelog), `/updates`, `/about`. Gothic styling per the Art Bible.
**Done when:** the site is deployed and both paths work on desktop and Android.

## M10 — Polish and Public Demo
**Build:** audio pass, main menu with a full credits roll from `credits.json`, settings, accessibility (subtitles, remapping, motion and flash reduction), performance pass, bug bash.
**Done when:** Demo v0.1.0 is publicly released.

---

## After the Demo (Act I Production)

All built, and playable from Mission 05 to the end of Act I in one browser test.

1. Standing and day-life systems: lecture topics, the exam paper, calls on Clara, the wardrobe and scandal.
2. College Hill, Ashcombe Mansion, the Docks and Moll's warehouse, each with the GDD's air. Merchants Row replaces the old shop counter. Blackwater Hill follows in Act II.
3. Moll Garrity, her crew and bruiser, and her fence as a second buyer.
4. Gasoline runabout plus garage upgrades.
5. Masque Society buyer (Mr. Prosper), Missions 06 and 07, and the Act I finale.

**v0.3.0, from the owner's playtest of v0.2.0:** atmosphere and sky, the day clock, the Kovar rebuild and garage, thresholds between rooms, the HUD and compass, controller support, jobs, study and exams, character lessons, street life, music and recorded sound.

**v0.4.0, from the owner's playtest of v0.3.0:** lectures as real-time cutscenes in a full theatre; Ashcombe College rebuilt from its concept art; the college green after Brown's Main Green, with students and Edmund Pike's errand for the bone saw; the space behind the Ashcombe house and the station filled; traffic and passers-by that face and move like those in L.A. Noire and Bloodborne (curves, easing, gaps, four-beat horses, seated drivers); Tobias's controls card; the edge flicker fixed in every location; downloads halved.

**Not built yet:** the Rival lookout (no art yet), the sergeant and detective (art exists on the law enforcement sheet, but the GDD gives them no part yet), the church interior, pub and newspaper interiors (art exists, but no mission uses them in Act I), and the Failures and the final Failure (Act II). Building any of these needs a design decision first.

**Every milestone's "done when" that can be met without the owner is met.** What remains needs the owner: a real phone (M1, M3, M8, M10), a playtest with 3–5 people (M7), and public release (M9, M10).

## Definition of Done (every milestone)
- Runs in Chrome/Edge/Firefox desktop and Chrome Android.
- No console errors. Unit tests pass.
- Performance budget met on the Low preset (automated perf test passes).
- Location round trip shows no memory leak.
- Docs updated if any design changed.
