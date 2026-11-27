# Undertaken: Into the Madness — Art Bible

**Version:** 1.0 · **Target look:** PS2-era Gothic survival horror with a modern frame rate and responsiveness.

## 1. Visual Identity

Think late-90s/early-2000s horror: low-poly silhouettes, painted textures, heavy fog, and strong color grading. The retro look is a deliberate style, not a compromise. Everything follows it, including the UI, animation, camera, and sound.

**Title treatment:** *UNDERTAKEN* in a Victorian funeral-card serif, with *Into the Madness* below in smaller, slightly uneven hand lettering, as if written by Anselm.

**Mood words:** fog, decay, brine, soot, candle-wax, lamplight, mourning-black, bruised crimson.

## 2. Palette

| Use | Color |
|---|---|
| Fog / sky | Desaturated blue-gray `#5E6670` → `#2B2F36` |
| Stone / cobble | Cold gray-green `#4A5048` |
| Gaslight | Sickly amber `#D9A441` |
| Electric light (rich districts) | Cold white-blue `#CFE3F2` |
| Blood / accents | Muted crimson `#7A1E1E` |
| Mourning cloth | Near-black `#14110F` |
| Parchment UI | `#D8CBA8` with ink `#2A2118` |

**Rule:** Saturation stays low everywhere except blood, gaslight, and the Imp. Madness gradually pushes saturation toward red.

## 3. Geometry Budgets (triangles)

Raised across the board on 2026-11-16 by the owner, after the Anselm v2 rebuild showed that the old caps, not the
phones, were holding the look back. Every character ships two files: the hero model and a LOD at about a quarter of
its triangles, for distance and crowds. (Switching to the LOD at distance is still to be added to the engine; as of 2026-11-16 the game loads one file per character.)

| Asset | Hero | LOD (distance, crowds) |
|---|---|---|
| Player (Anselm) | 18,000–24,000 | 5,000–6,000 |
| Key NPCs (Tobias, Wren, Hale, Clara, Moll…) | 12,000–20,000 | 3,500–5,000 |
| Common enemies / crowd | 5,000–10,000 | 1,500–3,000 |
| Vehicles | 10,000–20,000 (wheels separate) | 3,000–6,000 |
| Weapons | 800–3,000 | — |
| Props | 200–4,000 | — |
| Modular building piece | 800–5,000 | — |
| Prologue film (pre-rendered) | no cap: film models are built for the camera | — |

Reference: Anselm v2 is about 21,900 triangles hero and 5,800 LOD. On a phone, no more than about 6 hero-detail
characters are on screen at once; the rest use their LODs.

Silhouette first: if it reads in fog at 30 meters, it's done.

## 4. Textures

- Sizes (raised 2026-11-16): 256–1024 px for props; characters get a 1024 skin and a 1024–2048 clothing atlas (the player 2048, key NPCs 1024–2048, crowd 512–1024); 1024–2048 atlases per location kit.
- Hand-painted or photo-sourced, then **downscaled and color-reduced**. No PBR clutter needed: use base color plus occasional roughness. Lightmaps are baked.
- Texel density is consistent within a kit (about 128 px/m on the environment).
- Location kits may use one tiling texture per surface (brick, clapboard, slate) instead of a single atlas, which stays sharper at street level for a few extra draw calls.
- Formats: PNG source, KTX2 for shipping.

## 5. Lighting

- Baked lightmaps in Blender (Cycles bake) for all static environments. They ship inside the `.glb` as the emissive texture on `UVMap_LM`, and the game moves them to the lightmap slot.
- Characters are lit by soft vertex shading baked at build time, the way PS2 models were, plus the dynamic lights.
- Two to four dynamic lights maximum near the player: hand lantern, nearest gas lamps, vehicle lamps.
- Fog is mandatory and doubles as the view distance. Density differs by district (GDD §6). Exponential fog, not exp², so landmarks like the spire still show at distance.
- Each location sets its own lightmap gain, because a closed room bakes much darker than a street under open sky.
- Night is dark but readable. The player's lantern is the main light source.

## 6. Characters

- Slightly elongated Gothic proportions (around 8 heads tall), sharp shoulders, gaunt faces.
- Clothing reads class instantly: Anselm's European tailoring vs. dock wool vs. Blackwater silk.
- **Anselm has two outfits that matter for gameplay:** day suit (clean, tailored) and night gear (the long weathered coat, gloves, digging boots). Dirt and blood decals show on both. The night gear has a hooded cloak he can put on over the coat at any time, so both night sheets are canon: one is the coat, the other is the coat with the cloak on.
- **The Failures:** the shared humanoid skeleton with a separate animation set (twitching, wrong-jointed, puppet-like). Asylum gowns, surgical scars and stitching, a few Kovary-style incision marks. Each needs a plain "ordinary" body variant (patient or orderly) for the unreliable aftermath swap.
- **The final Failure:** the hunched body, long clawed arms and ruined face from its sheet, dressed in a tattered, blood-stained version of the regular Failure outfit. It does not wear the skirt, waistcoat, tool belt or bowler on that sheet, which were borrowed from Moll by accident.
- **The Imp:** Anselm's model with pale skin, too-wide grin, slight shader distortion, and wrong-feeling animations (frames skipped, head tilts).
- Faces: simple geometry, painted features, limited blendshapes (blink, jaw, a few expressions).

## 7. Environments

- **Modular kits** per district (walls, windows, doors, roofs, fences, lamp posts, gravestones). Snap grid of 1 m.
- Old Quarter: narrow brick and clapboard, leaning gables, wet cobblestone, church spire.
- St. Ambrose Churchyard: iron fence, yews, mausolea, fresh mounds, watch-house.
- Kovar Parlor: faded Victorian luxury, peeling wallpaper, the embalming room in white tile.
- College Hill: Ashcombe College in red brick and sandstone Collegiate Gothic, as `ashcombe_college_exterior.jpg` has it (pointed windows with mullions and hood moulds, buttresses, gabled wings, a clock tower with turrets and a spire, the double stair). Its green behind follows Brown University's Main Green: Georgian brick halls with white trim, a cupola, a Doric temple front, elms over lawns. Early electric lamps.
- Trees are elms built by script: a trunk forking into a vase of limbs, and loose clumps of turning leaves at the ends. October, so the branches show.

## 8. Vehicles

- Built to look plausible for 1898: tall chassis, spoked wheels, tiller or wheel steering, brass fittings.
- The **Kovar Electric Hearse**: black lacquer, etched glass sides, brass lamps, a coffin bay with a hidden false floor (modeled as a separate mesh for the upgrade).
- Upgrades are swappable attachment meshes: grille ram, smoke valve, lamp shutters.
- **Horses** are built to move: a barrel, deep chest and rounded quarters, an arched neck and head that nod together (`neck`), and four legs jointed at shoulder or hip (`leg_*`) and at knee or hock (`shin_*`). A carriage's cabin hangs on its springs as its own piece (`cabin`), and shafts run from the front axle to the collar. Coats: black in the shafts, bay under a rider, grey for tradesmen. Drivers and riders are people from the crowd, seated where the model's `seat_*` empty says.
- Everything faces -z in the game, the way the glTF arrives, and the game turns it half round to its heading. A model that comes out backward is the code's fault, not the model's.

## 9. Animation

- Hand-authored keyframes. Slightly limited frame feel is fine.
- **One shared humanoid skeleton** for all human characters so animations can be retargeted.
- Core set for MVP: idle, walk, run, sprint, dodge (4-direction or forward plus back), light ×2, heavy, block, parry (and parried-enemy stagger), hit react, stagger, exhausted (hands on knees), knocked down and get-up, finisher, death, dig loop, carry sack, enter/exit vehicle, interact.
- **Combat readability:** windups are exaggerated and hold for a beat. Enemies show a clear pose before every attack and grab. Anselm's swings feel heavy and a little clumsy, never acrobatic. His forward dodge is the one exception, and even that is a plain somersault, not a stunt.
- Add animation events (`hit_start`, `hit_end`, `footstep`) on attack and locomotion clips.
- Background people use `stroll` (shorter steps than Anselm's walk, about 1.5 m a second, played at the speed they move so feet don't slide), `sit`, `sit_write`, `sit_reins` and `ride`. Dr. Wren lectures with `lecture`.

### Anselm and the Shovel

Follow `art/reference/Characters and Movement/Anselm/anselm_shovel_movement_sheet.jpg` for how he holds and swings it. Our model stays the shovel: straight wooden haft, no D-handle. The D-handled shovels on the other sheets don't count.

**The rule that matters most: the haft runs across his fists, never along his forearms.** Pointing the shovel down the arm turns it into a spear. The shovel leads and the arms follow, so a clip poses the shovel first, then reaches both hands to it.

- **Sides:** the blade points where he faces. His left hand is the lead hand, near the blade. His right hand is the rear hand, near the butt.
- **Grip points on the haft, in shovel coordinates:** rear hand +0.27, lead hand -0.27, so about 0.55 m apart. The butt sticks out a little behind the rear fist. In the upright guard the hands close up to about 0.3 m. Otherwise they don't slide, and they never let go during a swing.
- **Hands:** closed fists, with fingers wrapped fully round the haft and the thumb closing over them. The rear hand sits knuckles up, and the lead hand wraps from underneath. Hands look big and bony, with visible knuckles, and the skin matches the face. The coat cuff and a line of white shirt cuff show at each wrist.
- **Idle:** one-handed in the left hand, gripped near the butt at hip height. The haft angles down and out, and the blade hangs at shin height, clear of the ground. The right hand hangs empty, half curled.
- **Upright guard:** haft nearly vertical in front of the left shoulder, blade beside or just above the head with its face outward, butt at knee height. Lead hand at the collarbone, rear hand at the sternum, elbows out. He looks past the blade.
- **Ready poses:** either the haft level at hip height with arms bent and shoulders hunched, or tilted about 15° with the blade above the head and the butt at the thigh.
- **Stance, always in combat:** feet wide and staggered, knees bent, weight low. The head stays steady while the body moves under it.
- **Light swing:** from level at the hip, the blade rises in front to head height, then sweeps down and across to knee height. It stays in front of his body.
- **Heavy swing:** the blade goes back over the rear shoulder with the haft diagonal across the chest, then comes down into the ground ahead. He hinges forward at the hips about 30°, hands finish near the knees, the rear leg drives straight, and the coat flares behind. Dirt or sparks kick up where it lands.
- **Weight:** he commits his whole body from the legs and hips. This is digging labour, not swordplay.

**How it's built:** `art/blender/armed.py`. A clip names where the shovel is, and two-bone IK solves both arms to the grip points and plants the feet in a stance. The shovel is skinned to a `weapon` bone, and two finger bones and a thumb bone on each hand close the fist. Other two-handed weapons should reuse this. Because our shovel is longer than the sheet's, the idle grip sits a little further down the haft, or the blade would reach the ground.

### Reference Sheets

Every reference is indexed by district and character in `art/reference/README.md`. These drive the character and animation work:

| File | Shows |
|---|---|
| `Main Cast/undertaken_style_and_character_sheet.png` | The whole cast, props and palette. `art/blender/character.py` samples faces from it |
| `Anselm/anselm_shovel_movement_sheet.jpg` | Shovel: idle, guards, swings, hand grip |
| `The Imp/imp_movement_sheet.jpg` | The Imp: hunched stance, clawed spread fingers, low lunges with a hand to the ground, taunts, grin close-up |
| `Anselm/anselm_day_clothes_sheet.jpg` | Anselm's day clothes, faces, materials |
| `Anselm/anselm_night_coat_sheet.jpg` | Night outfit: long weathered coat, fingerless gloves, lantern |
| `Anselm/anselm_night_hooded_cloak_sheet.jpg` | Night outfit: hooded cloak over the coat, leather gloves, lantern |
| `Law Enforcement/law_enforcement_sheet.png` | Watchman, constable, sergeant, detective, Inspector Hale |
| `The Failures/failures_sheet.png` | Incomplete, Contorted, Heavy and Masked Failures |
| `Rival Crew/moll_garrity_sheet.jpg`, `rival_crew_member_sheet.jpg`, `rival_bruiser_sheet.jpg` | Moll and her men |
| `Equipment/*.jpg` | Tools, the watch's kit and asylum restraints |

All of these sit under `art/reference/Characters and Movement/`. `art/reference/Studio/arx_labz_logo.png` is the Arx graffiti logo, which `art/blender/logo_cutout.py` lifts off its wall for the logo sting.

### Cloth and Hair

Coat tails, the cloak, the hood and hair swing on spring bones, the way the best PS2 games did it. Bones named `sp_` get no animation. `ClothRig.ts` swings them each frame so they lag the body, overshoot and settle, with a light wind outdoors, and capsules on the legs and torso keep cloth out of the body. Keep it subtle. Heavy wet wool hangs and sways: it doesn't fly. A swing takes most of a second and settles with little overshoot, and each piece has a hard limit on how far it may stray.

Skin colour comes from the median of the whole face, and every skin area uses it, so scalp, neck and hands always match the portrait. Check heads close up in the review renders. A wide shot hides a mismatch.

## 10. UI

- Diegetic where possible: the journal, obituaries, ledger, and Hale's wanted notices are paper documents.
- HUD: minimal parchment-and-ink style. Health as a thin crimson ink line with the recoverable (Resolve) portion in faded ink, Stamina as a pale ink line beneath it, a heartbeat icon for Madness, and a lantern with a constable's eye for Suspicion (0–5 marks).
- Fonts: a Victorian display serif for titles and a readable serif for body text. Check licenses (Google Fonts is safe).
- Touch buttons are large, semi-transparent, and engraved-brass style.

## 11. Blender → Game Pipeline

| Rule | Spec |
|---|---|
| Units | 1 Blender unit = 1 meter |
| Orientation | Front facing −Y in Blender; the glTF exporter converts to Babylon |
| Transforms | Apply all (Ctrl+A) before export |
| Format | glTF 2.0 Binary `.glb` |
| Naming | `chr_anselm`, `env_oq_wall_brick_01`, `prop_shovel`, `veh_hearse_electric` |
| Collision | Separate simple meshes prefixed `COL_` (hidden in game) |
| Interaction points | Empties prefixed `INT_` (for example `INT_dig_spot`) |
| Spawn points | Empties prefixed `SPAWN_` |
| Lightmaps | Second UV channel `UVMap_LM` |
| Animations | Named actions: `anselm_run`, `anselm_dig_loop` |
| Sources | Keep `.blend` files in `art/blender/`, exports in `art/exports/`, final copies in `apps/game/public/assets/` |

**Claude Code doesn't generate complex 3D assets in game code.** It uses primitive placeholders until Blender assets exist, then integrates the `.glb` exports. When the owner asks for a specific model, Claude Code may build it with a repeatable script in `art/blender/`, following the rules above.

## 12. Audio Direction

- Heartbeat track layered by Madness state.
- Ambience: foghorns, bells, gulls, dripping, distant hooves, wind in the yews.
- Music: sparse strings, harmonium, music-box motifs (Anselm's homeland melody), detuned at high Madness.
- The vehicle motor's sound gives its type away: electric hum, gasoline clatter, steam hiss and chug.

## The Open Air

Fog is the first tool, and it does two jobs: it sets the mood and it hides what a phone can't draw. Every outdoor location has a sky with a moon after dark, two rings of distant skyline for the fog to swallow, halos on the lamps and mist on the ground. Keep lamps as islands of warm light, as in `old_quarter_streetcar_stop.jpg`, and keep spires breaking the skyline. Time of day moves all of this but not the baked shadows.

## The HUD

The chosen sheet is `UI/ui_hud_sheet_round_buttons.png`: brass meters with medallions, round buttons with a pressed state, and a turning compass. Buttons appear only while touch is in use, and driving controls replace combat ones in a vehicle.

## No Boxes

The target is the smoothest work of the PS2 and PS3 years, not chunky retro. Every location goes through the same pass: hard edges are bevelled, shallow angles shade smooth, round things have enough sides to read round, and light bakes at 2048. Budgets stay as they are, and the street still uses about a third of its triangles, so there's room for more detail. Model real things from real references: the streetcar and halt follow photographs of 1890s New England lines.

No two surfaces may share a plane. A sign, band, lawn or trim laid flush on another surface flickers as the camera moves, so set it a few centimetres proud and cut the wall behind it if it's an opening. The bake folds each bevel into the face beside it (`angle_limit` 66°) and leaves wide margins, and the game reads lightmaps at full size only, so edges don't strobe at a distance. Bevel faces take the material of the faces they join.
