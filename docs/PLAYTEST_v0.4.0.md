# v0.4.0 phone playtest, 2026-11-08

The owner played v0.4.0 on their Android phone and listed what must change. Nothing here is built yet.

## World
1. One overworld. Driving and walking must be the same streets, buildings and ground. Today they are two maps: walking off the alley beside Kovar & Sons leads to a flat white void, and a lit window floats in the air on the night drive.
2. Kovar & Sons stands on a street corner, laid out like `kovar_shopfront_with_cart_garage.jpg`: the shop, then the gabled garage for the funeral carts.
3. The Chronicle is rebuilt from `chronicle_building_exterior.jpg`, the newer sheet: a four-storey corner block, brick below and timber-framed above, the "Providence Chronicle" board, a centre stair with railings, and arched windows.
4. Lamp and telegraph poles stand on the pavement, never in the road.
5. Graphics still aren't good enough. Raise the budgets. The owner approved this, replacing the earlier "budgets stay" call.
6. Tone: `videoplayback (3).mp4` is 1900s New York (the harbour, Lower Broadway, Lower East Side, streetcars and crowds). The city should feel like that.

## Hearse
7. The hearse needs a visible way to charge. The garage art has a charging box on the wall beside the side door.

## Cutscenes and lectures
8. Every lecture is a full real-time cutscene showing the whole lecture.
9. Anselm answers Dr. Wren's questions inside the cutscene, with no prompt or toggle on screen. Whether he is right depends on whether he studied and slept, so studying and sleeping matter.
10. In the first lecture he gives Wren his name.
11. No HUD, objective or prompt text appears during a cutscene.

## On-screen text
12. Text that stays until tapped needs an indicator that says so.
13. Never two texts on screen at once.
14. Victorian styling, made for Undertaken.

## Interaction
15. One box per person or object. Everything that can be done there goes in the same interaction box: talk to Toby, ask him for work, or hand in a job. No separate prompts scattered at different spots and distances.

## Combat, movement and progression
16. Combat must be smooth, fluid and satisfying. Take movement and combat from the L.A. Noire reference, with no grappling hooks and no rooftop travel.
17. NPC horses must move their legs.
18. Skills improve with use. Striking raises melee; digging gets faster; carrying bodies gets faster. Show it when a skill improves.
19. Killing a guardsman or rival gives XP.
20. Loot bodies.
21. Hide bodies. A body that is found raises suspicion. A guard killed and left unhidden brings the police to Kovar & Sons, and the arrest is game over. A hidden body may still raise suspicion, but the police can't say when it happened or who did it, so there's no charge.
22. Graveyard watchmen raise the alarm if they aren't stopped. Being caught means a $15 fine for breaking curfew and trespassing, but the game goes on.
23. The rival attacks on sight.
24. Bodies come from more than the churchyard: add a city morgue.

## Characters
25. The cloak is too bulky. It should fit like real clothing.
26. New NPC sheets: `1794175486994.jpg` (labourer, seamstress, fisherman, nurse), `1794175491004.jpg` (carriage drivers A and B), and `1794175494470.jpg` (a boy and a girl).

## Audio
27. Sound effects and ambience are too loud.
28. Danse Macabre is for the imp and madness. Satie's Gnossienne No. 1 and "The Shadow's Bride" are for play, edited as needed. Licence check before any public release: the compositions by Saint-Saëns and Satie are public domain, but these recordings come from YouTube channels, and "The Shadow's Bride" is Peter Gundry's own work.

## Reference problems
- `videoplayback (1).mp4` (L.A. Noire, IGN) is 216 s long, but only the first 65 s decode. The upload was cut short.
- The tail of `videoplayback (3).mp4` is cut too, but the video plays to 1:42.

## Status in v0.5.0

Built: 1–4, 7–25 and 27–28. In part:
- 5: the location download cap is raised to 20 MB. The draw-call and triangle limits wait for a frame-rate reading from the owner's phone.
- 6: the 1900s New York footage set the crowds and lanes; more to do once the phone can take it.
- 26: three of the eight new townsfolk are built: Carriage Driver A as the townsman, Driver B as the carter on the carriage boxes, and the seamstress as the townswoman. The fisherman, the nurse and the two children are not.

Not reachable: the PS5 L.A. Noire video never finished uploading, the IGN one stops at 65 s, and no Dark Souls video arrived.
