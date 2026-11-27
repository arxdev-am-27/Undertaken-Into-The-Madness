# Device Test Log

Results from real devices, per Technical Architecture §10. Toggle the debug overlay with three taps in the top-left corner to read FPS, then record the build and what happened.

| Date | Build | Device | Tier | Android / WebView | FPS (street) | Result |
|---|---|---|---|---|---|---|
| 2026-11-04 | M1 debug | Emulator (Android 16 x86_64, software GL) | n/a | WebView 133 | 59, not a hardware figure | Boots, renders, stick and sprint work through Android touch input. No console errors. Proves the shell only. |
| 2026-11-04 | M1 debug v1 | Owner's Android phone (version not yet known) | ? | ? | n/a | Install failed with "problem parsing the package". The same file installs on Android 9 and 16 emulators. |
| 2026-11-04 | M1 debug v2 | Emulator (Android 16 x86_64, software GL) | n/a | WebView 133 | Not a hardware figure | Boots, live frames, Android swipe moves the player, no console errors. |
| 2026-11-04 | M1 debug (es2019 test build) | Emulator (Android 10 x86_64, stock image) | n/a | WebView 74 | n/a | Installs. Havok's WASM fails to compile: it needs SIMD, so WebView 91 is the floor. Real phones update WebView through the Play Store. |
| 2026-11-04 | M1 debug v2 | Owner's Android phone | ? | ? | Not reported | Installed and ran. Owner reviewed the city as promising. |
| 2026-11-04 | Opening v3 | Emulator (Android 16 x86_64, software GL) | n/a | WebView 133 | Not a hardware figure | Opens in landscape, cutscene plays through into the parlor on time, skip reaches play, Android swipe moves Anselm, no console errors. |
| 2026-11-04 | M2 v4 | Emulator (Android 16 x86_64, software GL) | n/a | WebView 133 | 9–11, not a hardware figure | Opens in landscape, cutscene plays, skip reaches play, frame-time watch settled on Low (799×360), Dodge button works by Android tap, alone and mid-walk, no console errors. |

## 2026-11-05, v0.1.0 (versionCode 8)

Android 16 emulator, 2400x1080, software GL on the T5810, Low preset. Frame rates here say nothing about a phone. Draw calls and triangles are the peaks from the browser budget test, on the same Low preset.

| Location | Result | Draw calls (budget 150) | Triangles (budget 150k) | Emulator FPS |
|---|---|---|---|---|
| Kovar parlor and back rooms | Loads | 18 | 16k | 57 |
| Ashcombe | Loads | 14 | 20k | 50 |
| City roads | Loads | 24 | 7k | 54 |
| St. Ambrose | Loads | 24 | 34k | 47 |
| Old Quarter | Loads | 16 | 21k | 50 |

Saves written through `CapacitorStore` survived reinstalling the app over itself. A real phone has not been tried yet.

## 2026-11-08, v0.5.0 (versionCode 12)

Installed over v0.4.0 on the owner's NUU N20 (model S6603L, Android 15) by wireless debugging, release-signed, saves kept. It launched and kept running with no fatal errors in the log. Frame rate not yet read: three taps in the top-left corner show it.
