# DressYourself E2E Test Infrastructure Playbook

This document describes the automated E2E testing infrastructure developed for the DressYourself project, encompassing both the web-based landing page and the native Android hybrid container application.

## 1. Prerequisites & Environment

To run the test suite, ensure the following environment dependencies are installed:
- **Python 3.7+**: The main test runner and assertion framework are written in Python.
- **Node.js**: Required to programmatically validate the syntax of static and inline JavaScript blocks via the `node -c` subprocess command.

## 2. Infrastructure Architecture

The testing framework is built as an offline-first, opaque-box programmatic validation runner. Instead of relying on heavy browser automation or network mock servers, it executes high-fidelity checks against the actual codebase files, Kotlin bridge definitions, database coroutine contexts, and final build outputs.

- **Test Suite Location**: `C:\Users\jegom\dy-preliminar-src\tests\e2e_test_suite.py`
- **Verification Targets**:
  1. **Angular Landing Page**: Validates hero headers, business copy translations (ES/EN), UTF-8 encoding, and router/language binding markup.
  2. **WebView Mobile UI**: Asserts welcome taglines, onboarding flows, settings menus, and CSS styling elements inside `index.html`.
  3. **AetherBridge Bridge**: Checks path routing, exception wrappers, and safe JSON parsing in `MainActivity.kt`.
  4. **Non-Blocking Room DB**: Asserts database query threads are dispatched asynchronously on background worker threads (`Dispatchers.IO`) and callback UI updates are on `Dispatchers.Main`.
  5. **Build Outputs**: Validates structural ZIP/APK integrity, sizing boundaries, file layouts, and manifest properties in `C:\Users\jegom\Downloads\`.

## 3. E2E Test Inventory Coverage

The suite contains **82 distinct assertions** organized into four progression tiers:
- **Tier 1 (Feature Coverage)**: 5 cases per feature (F1–F7) verifying standard functionality.
- **Tier 2 (Boundary & Corner Cases)**: 5 cases per feature verifying resilience (null bodies, malformed JSON, empty blocks, sizing constraints, missing folders).
- **Tier 3 (Cross-Feature Integration)**: Verifies consistency between Landing Page and WebView, JS-to-Kotlin bridge endpoints mapping, and assets packaging inside the final APK.
- **Tier 4 (Real-World Workloads)**: Simulates complex user scenarios, database query loads, and APK signature/integrity pipelines.

## 4. Execution Playbook

Execute the test suite from the root of the source directory by running:
```powershell
python tests/e2e_test_suite.py
```

### Exit Codes:
- `0`: All 82 tests passed successfully.
- `1`: One or more tests failed. Inspect the detailed terminal report for line numbers and traceback details.
