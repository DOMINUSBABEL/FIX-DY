# Project: Dressyourself

## Architecture
Dressyourself is a hybrid Android application:
- **Frontend**: Local web assets (HTML, CSS, JS) stored in `app/src/main/assets` loaded inside a WebView container.
- **Backend / Bridge**: A native Kotlin Android wrapper (`MainActivity.kt` containing `AetherBridge`) interfacing with a Room database to handle local persistence for clothes and outfits.
- **Data Flow**: The frontend web application communicates with the native Kotlin side via an asynchronous IPC bridge (`window.AetherApp.postMessage` mapped through `AetherBridge` which invokes Room repository suspending operations, delivering response back to WebView via `evaluateJavascript` on the Main Thread).

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| 1 | Milestone 1: Onboarding Simplification & Grid UI | Simplification of questionnaire text, viewport-responsive Grid UI layout, and linking preferences (style, color) to user session. | none | DONE |
| 2 | Milestone 2: Flat Lay Recommendation & Redirect | Post-onboarding redirect to Clima & Silhouette, Flat Lay canvas displaying suggestions (integrating the calibrated Fashion Score and recommendation algorithm including context/occasion, tone, and desired emotion), and online stores carousel. | M1 | DONE |
| 3 | Milestone 3: Database Persistencia & IPC Bridge | Corrigir memory leaks, platform exceptions, blocking bridge calls in MainActivity.kt / index.html, Room async persistence, and ensuring robust local on-device Visual Recognition Classification. | M2 | DONE |
| 4 | Milestone 4: Minimal Navigation UI | Nav Drawer and Bottom Nav redesign to 4 tabs, and grouping other features under "Más funciones". | M1, M2, M3 | DONE |
| 5 | Milestone 5: Verification & Hardening | Run entire E2E test suite, perform visual/functional verification. | M1, M2, M3, M4 | DONE |
| 6 | Milestone 6: Emulator Deployment & Logcat Bugfixing | Start Medium_Phone_API_36.1 emulator, install APK v2.1, run 13-module automated walkthrough with monkey/input tap, audit logcat errors, fix all bugs, rebuild final APK v2.1 and verify zero errors. | M1, M2, M3, M4, M5 | DONE |

## Critical Business Requirements
1. **Algoritmo de Reconocimiento Visual de Prendas (Local On-Device)**: Ensure classification logic (silhouettes, HSV colors, textures/materials, and style) is robust and labels accurately.
2. **Algoritmo de Calificación y Recomendación (Fashion Score)**: Calibrate compatibility calculations based on local weather, context (occasion/formality), tone (aesthetic/advisory), and user emotion/sentiment.

## Interface Contracts
### WebView (JS) ↔ MainActivity (Kotlin Bridge)
- `window.AetherApp.postMessage(payloadJson)`: JavaScript sends a JSON request with a method name and data.
- `window.AetherAppResponse(responseJson)`: Kotlin returns the response to the WebView.
- Mapped endpoints inside `AetherBridge` for clothes, outfits, ratings.
- Database operations must run on `Dispatchers.IO` and UI callbacks on `Dispatchers.Main`.

## Code Layout
- `app/src/main/assets/index.html` - WebView entrypoint containing UI markup.
- `app/src/main/assets/static/js/app.js` - JS logic, bridge request routing, and UI events.
- `app/src/main/assets/static/css/style.css` - UI layout and grid styling rules.
- `app/src/main/java/com/example/MainActivity.kt` - Kotlin bridge implementation and database access.
- `app/src/main/java/com/example/data/` - Room DB entities, DAOs, and repository.
