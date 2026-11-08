# CLAUDE.md — Undertaken: Into the Madness

Gothic third-person action-RPG / taboo crime sim set in 1898 New England. Babylon.js + TypeScript + Vite, browser-first, packaged for Android with Capacitor.

## Source of Truth
Read these before making design or architecture decisions:
- `docs/GAME_DESIGN_DOCUMENT.md` — story, systems, scope
- `docs/TECHNICAL_ARCHITECTURE.md` — stack, structure, budgets, saves
- `docs/ART_BIBLE.md` — visual rules and the Blender export conventions
- `docs/DEVELOPMENT_ROADMAP.md` — current milestone and acceptance criteria

If a request conflicts with these docs, say so and ask before deviating.

## Rules
- Work only on the **current milestone**. Don't build ahead.
- Keep a playable build at all times.
- Systems implement `GameSystem` and talk through the `EventBus`. No cross-system internals.
- Content (weapons, specimens, buyers, missions) lives in JSON under `packages/shared/data`.
- Madness, Suspicion, and Evidence are separate systems. Never use the term "Heat."
- Combat rules are pure TypeScript (state machine, stamina, rally) with hit detection by attack windows, never mesh intersection.
- Calendar time advances only through explicit actions, never from real-time play. The clock face (`DayClock.ts`) runs in real time and moves the sky, but it stops short of a phase's end and never moves the calendar.
- Characters use the custom kinematic controller. Havok is for selected props only.
- Every location has a `manifest.json`. Load and dispose by manifest.
- Game over (unpaid tuition, failed grades, failed mission, arrest) reloads a save and never deletes one.
- Keep combat and skills simple: one light, one heavy, dodge, simple parry, finisher, and 3×4 linear skills.
- Autosave must never overwrite the only valid save. A bad save must never block launch.
- Load one location at a time. Never build a single continuous world.
- Use primitive placeholders until Blender `.glb` assets are provided. Don't generate complex 3D assets in game code. Blender models are built by scripts in `art/blender`, and only the ones the owner asks for.
- Respect the performance budgets on the Low preset and mobile.
- Test on Android (Capacitor) at every milestone, not only at the end.
- Strict TypeScript. Write unit tests for pure systems logic (Vitest).
- No backend, accounts, multiplayer, or ads unless the docs change.

## Owner Decisions
- This is an official Arx Labz Production. It opens with the logo sting (`art/blender/build_logo_sting.py`), and credits live in `packages/shared/data/credits.json`. Edgar Allan Poe is always credited.
- Poe nods are data in `packages/shared/data/curios.json`, and the list is in GDD §6. Add more as locations are built.
- No voice acting, ever. Dialogue and response choices are text.
- 35% is reached, so builds can go to the owner's phone. A public release is still the owner's call.
- Both night outfits are canon: the long coat, and the same coat with a hooded cloak over it.
- The forward dodge is a plain somersault covering 3 m. The back dodge is 2.7 m, 1.5 of Anselm's height, so it clears attacks.
- Inspector Hale wears a plain suit. The helmet and tunic belong to constables. The newspaper is the *Chronicle*, the moored ship is the *Margarita*, and Clara's home is on College Hill.
- The final Failure wears a tattered, blood-stained version of the regular Failure outfit, not the clothes on its sheet.
- Only front doors have a prompt. Rooms and stairs are crossed by walking through a `Threshold`.
- Exams test preparation, not knowledge: study at the attic desk and sleep, and every answer is right. Otherwise every answer is wrong.
- Lessons are taught once, by a character, when they first matter (`guides.json`). Jobs come from people, not a board (`jobs.json`): Tobias offers recovery jobs, debts and pickups from homes and crime scenes.
- The Kovar building is the pointed gable with the oval attic window and the stone garage, from `kovar_exterior_gable_garage.jpg`, at the same spot on the street.
- Music and recorded sound are CC0 or credited CC-BY, and every source is listed in `credits.json`.
- Shovel poses and swings follow "Anselm and the Shovel" in `docs/ART_BIBLE.md`. The haft crosses his fists and never runs along his forearms.
- Lectures are real-time cutscenes in the anatomy theatre, with students on the tiers. The first morning's leads into the demonstration.
- The college green behind Ashcombe is modelled on Brown University's Main Green, reached by gates off the street after the Van Wickle Gates. The college front follows `ashcombe_college_exterior.jpg` in red brick and sandstone.
- The amputation saw comes from Edmund Pike's errand on the college green (`errands.json`), not from Pruitt's. Talking to him plays a cutscene.
- Tobias explains the screen on the first evening and hands over a card of every control (`ControlsScreen`), which Settings reopens.
- Traffic and passers-by move by the standard of L.A. Noire and Bloodborne: vehicles keep right, curve round corners, ease in and out of speed and keep a gap; horses walk in four beats; walkers pause, turn and step aside. The rules live in `world/traffic.ts`.

## Narrative Canon
- Follow GDD §3.4 and §7. The story is inherited sin, not a revenge mystery. The *Aurelia* was an accident.
- Never reveal which letter Matthias meant to send, or what the Imp really is.
- The Failures are living Valdemar subjects, never raised dead. The aftermath swap at high Madness stays unexplained.

## Commands
- `pnpm dev` — run the game locally
- `pnpm build` — production web build
- `pnpm test` — unit tests
- `pnpm test:e2e` — build, then Playwright smoke, camera and performance tests
- `pnpm typecheck` — strict TypeScript check
- `pnpm apk` — debug APK; `pnpm apk release` signs with the release key; prints the output path
- `pnpm site` — build the website into `apps/website/dist`, with the game at `/play` and the APK at `/download`
- `pnpm cap:android` — build, sync, and open the Android project
- `pnpm assets` — copy `art/exports` into the game and regenerate location manifests (`pnpm build` runs this)
- `pnpm audio` — regenerate every sound effect and ambience (needs ffmpeg)
- `blender -b -P art/blender/build_anselm.py` — rebuild an asset's `.blend`, texture and `.glb` (same for every `build_*.py`: characters, locations, vehicles)
- `python3 art/blender/paint_signs.py` — repaint every sign (needs `env_brick.png` to exist, for the ghost sign)
- `blender -b -P art/blender/validate_export.py` — check the exported `.glb` files against the Art Bible budgets
- `cd apps/game && node record-cutscene.mjs <preview-url> <frames-dir>` — render the opening frame by frame on a fixed clock, then join the frames with ffmpeg. `record-tour.mjs` does the same for a short tour of play

## Environment Notes
- `scripts/build-apk.sh` builds a mirror under the Android toolchain, keeping Gradle output out of the Arx Cloud index.
- The game needs Chrome or Android System WebView 91+, because Havok's WASM uses SIMD. Stock emulator images below Android 12 ship older WebViews and can't run it. The APK's `minSdkVersion` is 26 for now, for device testing; the supported tier in the docs is still Android 9+.
- Cutscenes are data: `packages/shared/data/cutscenes/*.json`, played by `CutscenePlayer`. No voice acting; captions must stay readable (a unit test checks the pace).
- Loaded meshes must keep `hasVertexAlpha = false`. Blender exports RGBA vertex colours, and alpha sends a mesh down the transparent path, which skips depth writes.
- Standard materials clamp lighting at the texture's colour, so raise `diffuseTexture.level` to brighten dark cloth; more light won't do it.
- Presets render 480, 720 or 1080 lines at most, always bilinear and antialiased, the owner's call for smoothness over the old chunky look.
- Debug URLs: `?location=<id>` skips the opening, `?quality=low|medium|high` forces a preset, `?test` installs the Playwright hook. Browser tests run on Low, the preset the budgets are set for.
- Loaded glTF copies must stay under the model's root. Its mirroring keeps faces pointing outward, and unparented copies get culled.
- Anselm's shovel and hooded cloak are part of `chr_anselm.glb`, skinned to his rig and toggled by mesh. `art/blender/armed.py` solves the shovel clips: a clip says where the shovel is, and hands and feet are solved to it. `art/blender/review_shovel.py` renders them for comparison with the reference sheet.
- Bones named `sp_` are cloth and hair. Clips never drive them: `ClothRig.ts` swings them after the animation runs. New loose clothing should add `sp_` bones, and tuning lives in its `GROUPS` table, in swings per second (`hz`) and `damping`. Keep the solver in `SpringBones.ts` free of per-frame constants: frames are uneven on phones, and that's what made the cloth shake before 0.2.1.
- Enemy clips come from the shared rig, so any character can use any clip. `enemy_light` and `enemy_heavy` have later strikes than the player's swings to match enemy windups.
- The retro LUT must keep anisotropic filtering off. Neighbouring pixels can land in different slices of the strip, and anisotropy smears that jump into red speckles.
- Lightmaps ship inside the `.glb` as the emissive texture on `UVMap_LM`, because the exporter drops UV sets no texture uses. `retroMaterials.ts` moves them to the lightmap slot.
- Capacitor stays on 7.x and Vitest on 4.x while this machine runs Node 20. Capacitor 7 compiles with JDK 21.
- `apps/game/tests/shoot.mjs` takes review screenshots in the real renderer against a running preview. Game x and z are Blender -x and -y.
- Arx Cloud can't open a folder with an apostrophe in its name, so nothing in this repo should have one (hence `Merchants Row`).
- New surfaces take their colour and contrast from the owner's art through `MATCHED` in `art/blender/env.py`, keeping their own brightness because each room's lights were set against it. Sample crops away from street lamps.
- Common enemies are decimated to 2,900 triangles with `crowd_tris`. Tousled hair doesn't survive that, so they use `slick` or a hat.
- Before `pnpm test:e2e` on this machine: `export PLAYWRIGHT_BROWSERS_PATH=/mnt/arx_primary/Archives/playwright-browsers`.
- Attic and cellar sit off to the sides of `env_kovar_house.glb` and are reached by `Threshold`s that teleport, because interaction only looks at plan position.
- The HUD's art is cut from the owner's sheets by `art/tools/cut_ui.py` into `apps/game/public/ui`. `art/tools/paint_sky.py` paints the sky textures into `apps/game/public/sky`.
- `Atmosphere.ts` owns fog, sky, moon, skyline, lamp halos and mist outdoors, and scales the baked light with the hour. Lamps are `LAMP_` empties: add to `e.lamps` in a builder.
- Don't name a GLSL variable `flat`: Babylon compiles to GLSL ES 3, where it's reserved.
- Rooms' walls must not share a plane with a neighbour's: the bake goes black. Keep a gap, and keep ceilings off the tops of wall strips.
- `Env.finish` softens every location: hard edges get a small bevel, shallow angles shade smooth, then the bake runs on those normals. It roughly doubles triangles and costs nothing else at runtime. Set `e.bevel = 0` to turn it off.
- Windows seen from inside use `mat_view`, a painted street that `WindowView.ts` tints to the hour. Add `mat_view` to a builder's `MATERIALS` and every `mat_glass` becomes one.
- Location size is capped at 15 MB; watch `pnpm assets`. Baked locations export with `kit.export(..., baked=True)`: no normals, JPEG images.
- No two surfaces may share a plane, in any builder: it flickers in play. Set facings a few centimetres proud, and end walls short of the building they meet.
- Vehicle and horse models face -z in game space; the code sets `rotation.y = heading + Math.PI`. Horses have `neck`, `leg_*` and `shin_*` nodes, carriages a `cabin`, and `seat_driver` or `seat_rider` empties where a crowd model sits.
- `build_college_hill.py` builds pieces facing -x and turns them into place with `place()`; far scenery goes in a second Env with `bevel = 0`, joined by `D.finish(..., also=[far])`.
- Crowd models (`chr_student`, `chr_townsman`) take their faces from the students in `ashcombe_anatomy_theater.jpg`, which are small; a student sheet from the owner would give them better ones.
- Lightmaps are sampled at full size only (no mipmaps), so thin bevel strips don't change colour with distance.
- `bmesh.ops.bevel` in `Env.soften` must pass `material=-1`. Without it, Blender 5 gives every bevel face material slot 0, and every rounded edge wore the first material in the builder's list (a sign, brick, the window view): the flickering lines along edges up to v0.3.0.
- Moving parts of vehicles (legs, shins, neck, wheels) use a single material each, so each is one draw call.
- Touch controls show only under `body.touch-ui`, set by the last device used. `Gamepad.ts` handles any controller, and `padMenu.ts` moves through menus.
- `?test` turns off character lessons. Add `&guides` to see them.
- Story steps end on signals (`use:<station>`, `enter:<location>`, `night:ended`, and so on). A station whose use belongs to the story checks `wants(state, signal)`. StorySystem defers `use:` signals to a microtask so the station sees the step before it ends.
- `?story` starts Mission 01 without the opening, and `?seed=N` fixes the campaign seed. Debug entry through `?location=` skips the story and sets its flags.
- WebView debugging: Playwright can't attach to a WebView. Use raw DevTools over `adb forward` to `webview_devtools_remote_<pid>`, on a debug build.
- The website runs on the T5810 from `apps/website/dist`, so `pnpm site` updates it live. `undertaken-site.service` (systemd user unit) serves it on 127.0.0.1:8095, and Tailscale Serve publishes that on :10000, tailnet only. It's a user unit, so it runs while the owner is logged in. Going public means Funnel on :10000. Never touch Funnel :443, which belongs to Arx Cloud.
- This machine renders in software, so its frame rates say nothing about real hardware. Use a real phone for FPS and feel, and log results in `docs/DEVICES.md`.

## Asset Conventions
- Concept art lives in `art/reference`, by district and character. `art/reference/README.md` indexes every image and lists its open questions. Add a row when adding one.
- `.glb`, 1 unit = 1 m, transforms applied.
- `COL_` collision meshes, `INT_` interaction empties, `SPAWN_` spawn empties.
- Lightmaps on UV channel `UVMap_LM`.
