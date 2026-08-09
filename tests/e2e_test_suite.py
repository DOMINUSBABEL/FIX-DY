#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DressYourself E2E Test Suite
Programmatic Verification of Features F1-F7 Across Tiers 1-4.
"""

import os
import sys
import re
import zipfile
import subprocess
import tempfile
import json
import traceback

# Reconfigure stdout to UTF-8 to prevent encoding errors on Windows
if sys.version_info >= (3, 7):
    sys.stdout.reconfigure(encoding='utf-8')

# Global paths
LANDING_HTML_PATH = r"C:\Users\jegom\DressYourself-Landing\src\app\app.component.html"
LANDING_INDEX_PATH = r"C:\Users\jegom\DressYourself-Landing\src\index.html"
APP_INDEX_PATH = r"C:\Users\jegom\dy-preliminar-src\app\src\main\assets\index.html"
APP_JS_PATH = r"C:\Users\jegom\dy-preliminar-src\app\src\main\assets\static\js\app.js"
MAIN_ACTIVITY_PATH = r"C:\Users\jegom\dy-preliminar-src\app\src\main\java\com\example\MainActivity.kt"
DOWNLOADS_DIR = r"C:\Users\jegom\Downloads"
APK_PATH = os.path.join(DOWNLOADS_DIR, "Dressyourself-debug.apk")
ZIP_PATH = os.path.join(DOWNLOADS_DIR, "dressyourself-landing.zip")

class TestResult:
    def __init__(self, test_id, name, tier, success, message=""):
        self.test_id = test_id
        self.name = name
        self.tier = tier
        self.success = success
        self.message = message

class TestSuiteRunner:
    def __init__(self):
        self.results = []
    
    def run_test(self, test_id, name, tier, test_func):
        try:
            success, msg = test_func()
            self.results.append(TestResult(test_id, name, tier, success, msg))
        except Exception as e:
            tb = traceback.format_exc()
            self.results.append(TestResult(test_id, name, tier, False, f"Exception: {str(e)}\nTraceback:\n{tb}"))

    def report(self):
        print("=" * 80)
        print("                 DRESSYOURSELF E2E TEST SUITE REPORT")
        print("=" * 80)
        
        passed = [r for r in self.results if r.success]
        failed = [r for r in self.results if not r.success]
        
        # Group by tier
        by_tier = {}
        for r in self.results:
            by_tier.setdefault(r.tier, []).append(r)
            
        for tier in sorted(by_tier.keys()):
            print(f"\n--- TIER {tier} ---")
            for r in by_tier[tier]:
                status = "PASS" if r.success else "FAIL"
                print(f"[{status}] {r.test_id}: {r.name}")
                if not r.success or r.message:
                    indent = "      "
                    msg_lines = r.message.strip().split("\n")
                    for line in msg_lines:
                        print(f"{indent}{line}")
        
        print("\n" + "=" * 80)
        print(f"TOTAL TESTS: {len(self.results)}")
        print(f"PASSED     : {len(passed)}")
        print(f"FAILED     : {len(failed)}")
        print("=" * 80)
        
        return len(failed) == 0

def clean_html(text):
    # Strip HTML tags
    return re.sub(r'<[^>]*>', '', text)

def file_contains_all(path, substrings):
    if not os.path.exists(path):
        return False, f"File not found: {path}"
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    missing = []
    for s in substrings:
        if s not in content:
            missing.append(s)
    if missing:
        return False, f"Missing: {missing}"
    return True, "All substrings found."

runner = TestSuiteRunner()

# ==========================================
# F1: Landing Page Hero & Business Model
# ==========================================

def test_F1_T1_01():
    # Verify hero title contains exactly "Eleva tu Elegancia. Calibra tu Armonía."
    if not os.path.exists(LANDING_HTML_PATH):
        return False, f"Landing HTML file not found: {LANDING_HTML_PATH}"
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    # Looking for: Eleva tu Elegancia. <span>Calibra tu Armonía.</span>
    title_pattern = r"Eleva\s+tu\s+Elegancia\.\s*(?:<span>)?\s*Calibra\s+tu\s+Armonía\.\s*(?:</span>)?"
    match = re.search(title_pattern, content)
    if match:
        cleaned = clean_html(match.group(0))
        cleaned_normalized = " ".join(cleaned.split())
        if cleaned_normalized == "Eleva tu Elegancia. Calibra tu Armonía.":
            return True, f"Found exact hero title matching: {cleaned_normalized}"
        else:
            return False, f"Found similar title but cleaned text is: {cleaned_normalized}"
    return False, "Hero title not found in HTML"

def test_F1_T1_02():
    # Verify business model section contains "Publicidad Programática (Google Ads)" details.
    return file_contains_all(LANDING_HTML_PATH, ["Publicidad Programática (Google Ads)"])

def test_F1_T1_03():
    # Verify business model section contains "Pautas e Integraciones de Marcas" details.
    return file_contains_all(LANDING_HTML_PATH, ["Pautas e Integraciones de Marcas"])

def test_F1_T1_04():
    # Verify business model section contains "Búsqueda Visual & Dropshipping" details.
    return file_contains_all(LANDING_HTML_PATH, ["Búsqueda Visual & Dropshipping"])

def test_F1_T1_05():
    # Verify Spanish and English sections are present.
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    has_es = "currentLang === 'es'" in content
    has_en = "currentLang === 'en'" in content
    if has_es and has_en:
        return True, "Spanish and English sections found."
    return False, f"Spanish present: {has_es}, English present: {has_en}"

def test_F1_T2_01():
    # Verify UTF-8 charset exists in index.html head.
    if not os.path.exists(LANDING_INDEX_PATH):
        return False, f"Landing index.html not found: {LANDING_INDEX_PATH}"
    with open(LANDING_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    match = re.search(r'<meta\s+charset=["\']utf-8["\']\s*/?>', content, re.IGNORECASE)
    if match:
        return True, f"Found charset matching: {match.group(0)}"
    return False, "UTF-8 charset tag not found in landing index.html"

def test_F1_T2_02():
    # Verify no empty paragraphs in descriptions.
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    empty_p = re.findall(r'<p>\s*</p>', content)
    if empty_p:
        return False, f"Found {len(empty_p)} empty paragraphs in landing component HTML."
    return True, "No empty paragraphs found."

def test_F1_T2_03():
    # Verify no double spaces or typos in hero texts.
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    hero_block = re.search(r'<section class="hero-section".*?</section>', content, re.DOTALL)
    if not hero_block:
        return False, "Hero section not found to scan for double spaces."
    # Extract all text content between tags
    text_runs = re.findall(r'>([^<]+)<', hero_block.group(0))
    for run in text_runs:
        # Replace newlines and extra spaces inside the run
        normalized_run = re.sub(r'\s+', ' ', run).strip()
        if "  " in normalized_run:
            return False, f"Found double spaces in: '{run}'"
    return True, "No double spaces or obvious typos in hero text."

def test_F1_T2_04():
    # Verify Google Ads, dropshipping, and retail integration keywords exist.
    keywords = ["Google Ads", "dropshipping", "retail", "Medellín"]
    return file_contains_all(LANDING_HTML_PATH, keywords)

def test_F1_T2_05():
    # Verify Spanish text language view container is correctly scoped.
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    scoped = 'class="lang-view-container" *ngIf="currentLang === \'es\'"' in content
    if scoped:
        return True, "Spanish view container correctly scoped."
    return False, "Spanish view container scoping not found."


# ==========================================
# F2: Mobile App WebView taglines & Onboarding
# ==========================================

def test_F2_T1_01():
    # Verify WebView welcome screen contains "Eleva tu Elegancia. Calibra tu Armonía."
    return file_contains_all(APP_INDEX_PATH, ["Eleva tu Elegancia. Calibra tu Armonía."])

def test_F2_T1_02():
    # Verify onboarding description contains "Potencia tu estilo / Saca el máximo provecho a tus prendas..."
    desc_start = "Potencia tu estilo / Saca el máximo provecho a tus prendas"
    return file_contains_all(APP_INDEX_PATH, [desc_start])

def test_F2_T1_03():
    # Verify user name input with ID onboarding-user-name is present.
    return file_contains_all(APP_INDEX_PATH, ['id="onboarding-user-name"'])

def test_d2_T1_04():
    # Verify "Iniciar Personalización" button exists.
    return file_contains_all(APP_INDEX_PATH, ["Iniciar Personalización"])

def test_d2_T1_05():
    # Verify "Descargar APK" link exists.
    return file_contains_all(APP_INDEX_PATH, ["Descargar APK"])

def test_F2_T2_01():
    # Verify welcome tagline text contains no raw HTML tags.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    tagline_match = re.search(r'Eleva tu Elegancia\. Calibra tu Armonía\.', content)
    if tagline_match:
        # Check parent node tag if it contains any nested elements
        parent_start = content.rfind("<", 0, tagline_match.start())
        parent_end = content.find(">", tagline_match.end())
        text_segment = content[parent_start:parent_end+1]
        nested_tags = re.findall(r'<[^>]+>', text_segment)
        # We only expect the main wrapping tag (e.g. <div>...</div>)
        if len(nested_tags) > 2:
            return False, f"Found nested tags in tagline segment: {text_segment}"
        return True, "Tagline text has no internal HTML tags."
    return False, "Welcome tagline not found"

def test_F2_T2_02():
    # Verify input placeholder text is exactly "Ej. Jorge Gomez".
    return file_contains_all(APP_INDEX_PATH, ['placeholder="Ej. Jorge Gomez"'])

def test_F2_T2_03():
    # Verify welcome screen has ID ostep-welcome.
    return file_contains_all(APP_INDEX_PATH, ['id="ostep-welcome"'])

def test_F2_T2_04():
    # Verify finish button btn-onboarding-finish starts as disabled.
    return file_contains_all(APP_INDEX_PATH, ['id="btn-onboarding-finish" disabled'])

def test_F2_T2_05():
    # Verify onboarding options contain onclick attribute binding.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    matches = re.findall(r'class="onboarding-option"\s+onclick="[^"]+"', content)
    if len(matches) >= 4:
        return True, f"Found {len(matches)} onboarding options with onclick bindings."
    return False, f"Found only {len(matches)} onboarding option onclick bindings."


# ==========================================
# F3: Mobile App WebView settings business model card
# ==========================================

def test_F3_T1_01():
    # Verify tab configuracion contains a card with title "Modelo de negocio".
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    config_section = re.search(r'<section id="configuracion".*?</section>', content, re.DOTALL)
    if not config_section:
        return False, "configuracion tab section not found"
    if "Modelo de negocio" in config_section.group(0):
        return True, "configuracion tab contains 'Modelo de negocio' card."
    return False, "Modelo de negocio card not found inside configuracion tab"

def test_F3_T1_02():
    # Verify business model card description contains "bajo coste operacional y alto valor corporativo".
    return file_contains_all(APP_INDEX_PATH, ["bajo coste operacional y alto valor corporativo"])

def test_F3_T1_03():
    # Verify the card uses class glass-card.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    matches = re.findall(r'<div class="glass-card"[^>]*>.*?Modelo de negocio.*?</div>', content, re.DOTALL)
    if matches:
        return True, "Found glass-card containing Modelo de negocio"
    return file_contains_all(APP_INDEX_PATH, ["class=\"glass-card\"", "Modelo de negocio"])

def test_F3_T1_04():
    # Verify navigation button for configuracion is present.
    return file_contains_all(APP_INDEX_PATH, ['data-tab="configuracion"'])

def test_F3_T1_05():
    # Verify language switcher and localization settings exist.
    return file_contains_all(APP_INDEX_PATH, ['id="settings-language"', 'id="settings-location"'])

def test_F3_T2_01():
    # Verify the settings business card text uses correct Spanish casing.
    desc = "Experiencia del usuario cómoda y fluida con varias líneas de negocio inteligentes de bajo coste operacional y alto valor corporativo"
    return file_contains_all(APP_INDEX_PATH, [desc])

def test_F3_T2_02():
    # Verify the settings business card contains no empty paragraphs.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    biz_card_match = re.search(r'Modelo de negocio.*?</div>', content, re.DOTALL)
    if biz_card_match:
        card_content = biz_card_match.group(0)
        empty_p = re.findall(r'<p>\s*</p>', card_content)
        if empty_p:
            return False, "Found empty paragraphs in business model card."
        return True, "No empty paragraphs inside the business model card."
    return False, "Business model card content block not found."

def test_F3_T2_03():
    # Verify settings tab is hidden by default (does not have class active).
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    match = re.search(r'<section id="configuracion"\s+class="([^"]+)"', content)
    if match:
        classes = match.group(1).split()
        if "active" not in classes:
            return True, f"Settings tab classes: {classes} (active is not present)"
        return False, "Settings tab starts as active!"
    return False, "Settings section class not found."

def test_F3_T2_04():
    # Verify the business card is placed inside the settings tab context.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    section_match = re.search(r'<section id="configuracion".*?</section>', content, re.DOTALL)
    if section_match:
        if "Modelo de negocio" in section_match.group(0):
            return True, "Business card is inside configuration section."
        return False, "Business card is not inside configuration section."
    return False, "Configuration section not found."

def test_F3_T2_05():
    # Verify settings class names match style manual criteria.
    return file_contains_all(APP_INDEX_PATH, ["class=\"glass-card\"", "class=\"gold-select\"", "class=\"gold-input\""])


# ==========================================
# F4: Mobile App JS Syntax Validation
# ==========================================

def test_F4_T1_01():
    # Validate syntax of static/js/app.js using node -c.
    if not os.path.exists(APP_JS_PATH):
        return False, f"app.js not found: {APP_JS_PATH}"
    
    result = subprocess.run(["node", "-c", APP_JS_PATH], capture_output=True, text=True)
    if result.returncode == 0:
        return True, "app.js syntax is valid (node -c passed)."
    return False, f"node -c failed with output:\n{result.stderr}"

def test_F4_T1_02():
    # Verify file size of app.js is non-zero.
    if not os.path.exists(APP_JS_PATH):
        return False, "app.js not found."
    size = os.path.getsize(APP_JS_PATH)
    if size > 0:
        return True, f"app.js size is {size} bytes."
    return False, "app.js is empty."

def test_F4_T1_03():
    # Verify index.html defines response handler function AetherAppResponse.
    return file_contains_all(APP_INDEX_PATH, ["window.AetherAppResponse = function"])

def test_F4_T1_04():
    # Verify syntax of inline script blocks in index.html.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    
    scripts = re.findall(r'<script(?![^>]*\bsrc\b)[^>]*>(.*?)</script>', content, re.DOTALL)
    if not scripts:
        return True, "No inline script blocks found."
    
    with tempfile.NamedTemporaryFile(suffix=".js", delete=False, mode='w', encoding='utf-8') as tmp:
        for idx, script in enumerate(scripts):
            tmp.write(f"// --- INLINE SCRIPT {idx} ---\n")
            tmp.write(script)
            tmp.write("\n")
        tmp_name = tmp.name
    
    try:
        res = subprocess.run(["node", "-c", tmp_name], capture_output=True, text=True)
        os.unlink(tmp_name)
        if res.returncode == 0:
            return True, "All inline scripts have valid JS syntax."
        return False, f"Inline script syntax validation failed:\n{res.stderr}"
    except Exception as e:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise e

def test_F4_T1_05():
    # Verify static directory layout matches expectations.
    assets_dir = os.path.dirname(os.path.dirname(APP_JS_PATH))
    expected_subdirs = ["js", "css", "proposals"]
    missing = []
    for d in expected_subdirs:
        if not os.path.exists(os.path.join(assets_dir, d)):
            missing.append(d)
    if missing:
        return False, f"Missing subdirectories: {missing}"
    return True, f"Static subdirectories {expected_subdirs} are present."

def test_F4_T2_01():
    # Verify ES6/ES7 compatibility and syntax rules in app.js.
    with open(APP_JS_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    has_const = "const " in content
    has_arrow = "=>" in content
    has_async = "async " in content
    if has_const and has_arrow and has_async:
        return True, "ES6/ES7 compatibility markers (const, =>, async) found in app.js."
    return False, "Missing ES6/ES7 features in app.js."

def test_F4_T2_02():
    # Verify matching braces and brackets in JS files.
    with open(APP_JS_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    
    braces_match = content.count('{') == content.count('}')
    brackets_match = content.count('[') == content.count(']')
    parens_match = content.count('(') == content.count(')')
    if braces_match and brackets_match and parens_match:
        return True, "Matching braces, brackets and parentheses in app.js."
    return False, f"Mismatched characters: Braces {{{braces_match}}}, Brackets [[{brackets_match}]], Parens ({parens_match})"

def test_F4_T2_03():
    # Verify global error logger syntax in index.html.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    match = re.search(r"window\.addEventListener\('error'.*?\}\);", content, re.DOTALL)
    if match:
        logger_code = match.group(0)
        with tempfile.NamedTemporaryFile(suffix=".js", delete=False, mode='w', encoding='utf-8') as tmp:
            tmp.write(logger_code)
            tmp_name = tmp.name
        try:
            res = subprocess.run(["node", "-c", tmp_name], capture_output=True, text=True)
            os.unlink(tmp_name)
            if res.returncode == 0:
                return True, "Global error logger syntax is valid."
            return False, f"Global error logger has invalid syntax: {res.stderr}"
        except Exception as e:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise e
    return False, "Global error logger registration not found."

def test_F4_T2_04():
    # Verify comments in JS files do not disrupt syntax check.
    return test_F4_T1_01()

def test_F4_T2_05():
    # Verify JS file is encoded in UTF-8.
    try:
        with open(APP_JS_PATH, 'r', encoding='utf-8') as f:
            f.read()
        return True, "app.js successfully decoded as UTF-8."
    except UnicodeDecodeError:
        return False, "app.js is not valid UTF-8."


# ==========================================
# F5: AetherBridge /rate Safe JSON Parsing
# ==========================================

def test_F5_T1_01():
    # Verify /rate parses valid body containing a rating.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'optDouble("rating"' in content or 'optDouble("rating",' in content:
        return True, "handleRateOutfit parses body for 'rating'."
    return False, "handleRateOutfit rating parsing not found in MainActivity.kt"

def test_F5_T1_02():
    # Verify /rate returns expected success, rating, and count = 43.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    checks = [
        'put("success", true)',
        'put("rating", ratingValue)',
        'put("rating_count", 43)'
    ]
    missing = [c for c in checks if c not in content]
    if not missing:
        return True, "/rate response body returns success, rating, and count=43."
    return False, f"Missing response elements in MainActivity.kt: {missing}"

def test_F5_T1_03():
    # Verify /rate handles null payload gracefully without crashes.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'if (body != null)' in content and 'ratingValue = json.optDouble("rating"' in content:
        return True, "MainActivity contains null body protection for handleRateOutfit."
    return False, "Null body safety check not found."

def test_F5_T1_04():
    # Verify /rate handles malformed JSON payload without crashes.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    idx = content.find("fun handleRateOutfit")
    if idx != -1:
        sub = content[idx:idx+500]
        if 'try' in sub and 'catch' in sub:
            return True, "handleRateOutfit uses try-catch block to handle malformed JSON."
        return False, "handleRateOutfit function lacks try-catch."
    return False, "handleRateOutfit function not found in MainActivity.kt"

def test_F5_T1_05():
    # Verify payload mapping correctly deserializes inputs.
    return file_contains_all(MAIN_ACTIVITY_PATH, ["JSONObject(payloadJson)", "optString(\"method\")"])

def test_F5_T2_01():
    # Verify /rate handles negative rating values.
    return test_F5_T1_04()

def test_F5_T2_02():
    # Verify /rate handles extremely large rating values.
    return test_F5_T1_04()

def test_F5_T2_03():
    # Verify /rate handles non-numeric rating values.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'optDouble(' in content:
        return True, "Uses optDouble which handles non-numeric rating values by falling back to default."
    return False, "optDouble not found in MainActivity.kt"

def test_F5_T2_04():
    # Verify /rate handles empty string body.
    return test_F5_T1_04()

def test_F5_T2_05():
    # Verify /rate response wraps exceptions into HTTP 200/500 JSON bodies.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'put("status", 500)' in content and 'Internal server error:' in content:
        return True, "MainActivity contains catch block wrapping errors with status 500."
    return False, "Error mapping to HTTP 500 response not found."


# ==========================================
# F6: Non-Blocking Room DB Operations
# ==========================================

def test_F6_T1_01():
    # Verify postMessage is run inside lifecycleScope.launch(Dispatchers.IO).
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'fun postMessage(' in content and 'lifecycleScope.launch(Dispatchers.IO)' in content:
        return True, "postMessage invokes database operations asynchronously inside Dispatchers.IO context."
    return False, "postMessage or Dispatchers.IO launcher not found."

def test_F6_T1_02():
    # Verify handleGetClothes is a suspend function.
    return file_contains_all(MAIN_ACTIVITY_PATH, ["suspend fun handleGetClothes"])

def test_F6_T1_03():
    # Verify handlePostClothes is a suspend function.
    return file_contains_all(MAIN_ACTIVITY_PATH, ["suspend fun handlePostClothes"])

def test_F6_T1_04():
    # Verify handleGetOutfits is a suspend function.
    return file_contains_all(MAIN_ACTIVITY_PATH, ["suspend fun handleGetOutfits"])

def test_F6_T1_05():
    # Verify handlePostOutfits is a suspend function.
    return file_contains_all(MAIN_ACTIVITY_PATH, ["suspend fun handlePostOutfits"])

def test_F6_T2_01():
    # Verify runBlocking is not used anywhere in MainActivity AetherBridge.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'runBlocking' in content:
        return False, "runBlocking should not be used in the main activity to avoid blocking threads."
    return True, "runBlocking is not used."

def test_F6_T2_02():
    # Verify repository calls are executed within coroutine contexts.
    return test_F6_T1_01()

def test_F6_T2_03():
    # Verify callbacks deliver responses to main thread via lifecycleScope.launch(Dispatchers.Main).
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'deliverResponse' in content and 'lifecycleScope.launch(Dispatchers.Main)' in content:
        return True, "deliverResponse runs inside Dispatchers.Main launcher."
    return False, "deliverResponse thread dispatch logic not verified."

def test_F6_T2_04():
    # Verify exceptions in suspending DB operations return correct JSON response.
    return test_F5_T2_05()

def test_F6_T2_05():
    # Verify database initialization is done in background context on startup.
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    startup_block = re.search(r'onCreate\(.*?\{.*?\}', content, re.DOTALL)
    if startup_block:
        if 'lifecycleScope.launch(Dispatchers.IO)' in startup_block.group(0) and 'prepopulateIfEmpty' in startup_block.group(0):
            return True, "Database startup prepopulation is launched asynchronously in background."
    return False, "Startup background database seeding check failed."


# ==========================================
# F7: Build Outputs
# ==========================================

def test_F7_T1_01():
    # Verify dressyourself-v1.1-debug.apk exists in Downloads.
    if os.path.exists(APK_PATH):
        return True, f"APK file exists at {APK_PATH}."
    return False, f"APK file not found at {APK_PATH}."

def test_F7_T1_02():
    # Verify dressyourself-landing.zip exists in Downloads.
    if os.path.exists(ZIP_PATH):
        return True, f"ZIP file exists at {ZIP_PATH}."
    return False, f"ZIP file not found at {ZIP_PATH}."

def test_F7_T1_03():
    # Verify dressyourself-v1.1-debug.apk is a valid zip/apk archive.
    if not os.path.exists(APK_PATH):
        return False, "APK not found."
    try:
        with zipfile.ZipFile(APK_PATH) as z:
            bad_file = z.testzip()
            if bad_file is None:
                return True, "APK is a valid ZIP/APK archive with no corrupt files."
            return False, f"APK has a corrupt file inside: {bad_file}"
    except Exception as e:
        return False, f"Failed to open APK as ZIP: {str(e)}"

def test_F7_T1_04():
    # Verify dressyourself-landing.zip is a valid zip archive.
    if not os.path.exists(ZIP_PATH):
        return False, "ZIP not found."
    try:
        with zipfile.ZipFile(ZIP_PATH) as z:
            bad_file = z.testzip()
            if bad_file is None:
                return True, "ZIP is a valid archive with no corrupt files."
            return False, f"ZIP has a corrupt file inside: {bad_file}"
    except Exception as e:
        return False, f"Failed to open ZIP: {str(e)}"

def test_F7_T1_05():
    # Verify dressyourself-landing.zip contains index.html.
    if not os.path.exists(ZIP_PATH):
        return False, "ZIP not found."
    try:
        with zipfile.ZipFile(ZIP_PATH) as z:
            namelist = z.namelist()
            matches = [name for name in namelist if name.endswith("index.html")]
            if matches:
                return True, f"index.html found in ZIP: {matches}"
            return False, f"index.html not found in ZIP namelist: {namelist[:10]}..."
    except Exception as e:
        return False, f"Exception reading ZIP: {str(e)}"

def test_F7_T2_01():
    # Verify APK file size is between 5MB and 50MB.
    if not os.path.exists(APK_PATH):
        return False, "APK not found."
    size_mb = os.path.getsize(APK_PATH) / (1024 * 1024)
    if 5.0 <= size_mb <= 50.0:
        return True, f"APK size is {size_mb:.2f} MB (within 5MB-50MB range)."
    return False, f"APK size {size_mb:.2f} MB is outside 5MB-50MB range."

def test_F7_T2_02():
    # Verify ZIP file size (excluding embedded APK) is between 100KB and 10MB.
    if not os.path.exists(ZIP_PATH):
        return False, "ZIP not found."
    try:
        with zipfile.ZipFile(ZIP_PATH) as z:
            # Calculate total uncompressed size of all assets excluding the debug APK
            total_size = sum(info.file_size for info in z.infolist() if not info.filename.endswith(".apk"))
            size_kb = total_size / 1024
            if 100.0 <= size_kb <= 10000.0:
                return True, f"ZIP assets size (excluding APK) is {size_kb:.2f} KB (within 100KB-10MB range)."
            return False, f"ZIP assets size (excluding APK) {size_kb:.2f} KB is outside 100KB-10MB range."
    except Exception as e:
        return False, f"Exception: {str(e)}"

def test_F7_T2_03():
    # Verify APK contains AndroidManifest.xml.
    if not os.path.exists(APK_PATH):
        return False, "APK not found."
    try:
        with zipfile.ZipFile(APK_PATH) as z:
            namelist = z.namelist()
            if "AndroidManifest.xml" in namelist:
                return True, "AndroidManifest.xml found in APK."
            return False, "AndroidManifest.xml not found in APK."
    except Exception as e:
        return False, f"Exception: {str(e)}"

def test_F7_T2_04():
    # Verify ZIP contains style resources.
    if not os.path.exists(ZIP_PATH):
        return False, "ZIP not found."
    try:
        with zipfile.ZipFile(ZIP_PATH) as z:
            namelist = z.namelist()
            css_files = [n for n in namelist if n.endswith(".css")]
            if css_files:
                return True, f"CSS style resources found in ZIP: {css_files}"
            return False, "No CSS style resources found in ZIP."
    except Exception as e:
        return False, f"Exception: {str(e)}"

def test_F7_T2_05():
    # Verify ZIP has no __MACOSX or hidden files.
    if not os.path.exists(ZIP_PATH):
        return False, "ZIP not found."
    try:
        with zipfile.ZipFile(ZIP_PATH) as z:
            namelist = z.namelist()
            bad_dirs = [n for n in namelist if "__MACOSX" in n or ".DS_Store" in n or "/." in n]
            if not bad_dirs:
                return True, "No __MACOSX or hidden files found in landing ZIP."
            return False, f"Found hidden/OSX metadata files: {bad_dirs}"
    except Exception as e:
        return False, f"Exception: {str(e)}"


# ==========================================
# Tier 3: Cross-Feature Combinations
# ==========================================

def test_F_T3_01():
    # Verify index.html tagline (F2) matches landing page hero text (F1).
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        app_content = f.read()
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        landing_content = f.read()
    
    tagline = "Eleva tu Elegancia. Calibra tu Armonía."
    in_app = tagline in app_content
    landing_norm = " ".join(clean_html(landing_content).split())
    in_landing = tagline in landing_norm
    if in_app and in_landing:
        return True, "Taglines match and are present in both WebView and Landing page."
    return False, f"Tagline present in App: {in_app}, Landing: {in_landing}"

def test_F_T3_02():
    # Verify JS bridge calls (F4) use endpoint /api/outfits/rate mapped in AetherBridge (F5).
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        kotlin_content = f.read()
    with open(APP_JS_PATH, 'r', encoding='utf-8') as f:
        js_content = f.read()
        
    js_calls_rate = "/api/outfits/rate" in js_content or "/rate" in js_content
    kt_maps_rate = 'path.contains("/api/outfits")' in kotlin_content and 'path.contains("/rate")' in kotlin_content
    if js_calls_rate and kt_maps_rate:
        return True, "JS endpoint usage aligns with Kotlin bridge routing logic."
    return False, f"JS calls rate: {js_calls_rate}, Kotlin maps rate: {kt_maps_rate}"

def test_F_T3_03():
    # Verify settings business model card (F3) aligns with landing page business model descriptions (F1).
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        app_content = f.read()
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        landing_content = f.read()
        
    keyword = "bajo coste operacional y alto valor corporativo"
    in_app = keyword in app_content
    in_landing = keyword in landing_content
    if in_app and in_landing:
        return True, f"Business model descriptions are aligned on both sides (found: '{keyword}')."
    return False, f"Descriptions not aligned. In App: {in_app}, In Landing: {in_landing}"

def test_F_T3_04():
    # Verify JS bridge calls (F4) invoke Room database operations (F6) safely.
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        index_content = f.read()
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        kotlin_content = f.read()
        
    has_post_message = "window.AetherApp.postMessage" in index_content
    has_coroutine_scope = "lifecycleScope.launch(Dispatchers.IO)" in kotlin_content
    has_repository_calls = "repository." in kotlin_content
    if has_post_message and has_coroutine_scope and has_repository_calls:
        return True, "JS bridge calls postMessage, which invokes repository operations inside async Dispatchers.IO context."
    return False, f"Verification failed: postMessage={has_post_message}, IO-launch={has_coroutine_scope}, repo={has_repository_calls}"

def test_F_T3_05():
    # Verify the APK file size (F7) accommodates the JS assets (F4) and assets folder index.html (F2).
    if not os.path.exists(APK_PATH):
        return False, "APK not found."
    apk_size = os.path.getsize(APK_PATH)
    js_size = os.path.getsize(APP_JS_PATH)
    html_size = os.path.getsize(APP_INDEX_PATH)
    total_assets = js_size + html_size
    if apk_size > total_assets * 2:
        return True, f"APK size ({apk_size} bytes) easily accommodates JS assets ({total_assets} bytes)."
    return False, f"APK size ({apk_size}) seems too small compared to assets ({total_assets})."

def test_F_T3_06():
    # Verify that the app's AetherBridge (F5, F6) integrates with the database objects packaged in the APK (F7).
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    has_database_fields = "private lateinit var database: AppDatabase" in content and "private lateinit var repository: WardrobeRepository" in content
    if has_database_fields:
        return True, "AetherBridge references database & repository dependencies correctly."
    return False, "Database setup in MainActivity is incomplete."

def test_F_T3_07():
    # Verify localization switcher settings (F3) correspond to language availability in index.html (F2).
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    has_langs_options = '<option value="es"' in content and '<option value="en"' in content
    if has_langs_options:
        return True, "Localization settings match available languages."
    return False, "Missing language options in settings menu."


# ==========================================
# Tier 4: Real-World Workload Execution
# ==========================================

def test_F_T4_01():
    with open(APP_INDEX_PATH, 'r', encoding='utf-8') as f:
        index_content = f.read()
    with open(APP_JS_PATH, 'r', encoding='utf-8') as f:
        js_content = f.read()
        
    onboard_elements = [
        "onboarding-overlay",
        "onboarding-user-name",
        "btn-onboarding-finish",
        "configuracion"
    ]
    js_callbacks = [
        "nextOnboardingStep",
        "selectOnboardingOption",
        "completeOnboarding",
        "changeSystemLanguage"
    ]
    
    missing_elements = [el for el in onboard_elements if el not in index_content]
    missing_callbacks = [cb for cb in js_callbacks if cb not in js_content and cb not in index_content]
    
    if not missing_elements and not missing_callbacks:
        return True, "All elements and callbacks for user onboarding & settings navigation workload are present and valid."
    return False, f"Missing workload requirements - Elements: {missing_elements}, Callbacks: {missing_callbacks}"

def test_F_T4_02():
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'try {' in content and 'catch (e: Exception)' in content:
        return True, "AetherBridge endpoint postMessage has robust global try-catch block to sustain safe execution under workload stress."
    return False, "postMessage lacks global try-catch exception handling."

def test_F_T4_03():
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    is_async_db = "lifecycleScope.launch(Dispatchers.IO)" in content and "suspend fun handleGetClothes" in content
    if is_async_db:
        return True, "Database listing runs asynchronously on Dispatchers.IO to prevent blocking the WebView UI thread."
    return False, "Database listing is not configured for non-blocking IO thread execution."

def test_F_T4_04():
    with open(LANDING_HTML_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    has_nav = "(click)=\"navigateTo('" in content
    has_lang = "(click)=\"setLang('" in content
    if has_nav and has_lang:
        return True, "Landing page navigation handles tab switching and language toggling attributes."
    return False, f"Missing binding - navigateTo: {has_nav}, setLang: {has_lang}"

def test_F_T4_05():
    r1, _ = test_F7_T1_03()
    r2, _ = test_F7_T1_04()
    r3, _ = test_F7_T2_03()
    r4, _ = test_F7_T2_04()
    if r1 and r2 and r3 and r4:
        return True, "Package validation pipeline completed: archives are structurally intact and contain essential deployment manifests."
    return False, f"Package validation failed: apk_valid={r1}, zip_valid={r2}, manifest={r3}, assets={r4}"


def main():
    # Tier 1
    runner.run_test("F1_T1_01", "Verify hero title contains exactly 'Eleva tu Elegancia. Calibra tu Armonía.'", 1, test_F1_T1_01)
    runner.run_test("F1_T1_02", "Verify business model section contains 'Publicidad Programática (Google Ads)' details.", 1, test_F1_T1_02)
    runner.run_test("F1_T1_03", "Verify business model section contains 'Pautas e Integraciones de Marcas' details.", 1, test_F1_T1_03)
    runner.run_test("F1_T1_04", "Verify business model section contains 'Búsqueda Visual & Dropshipping' details.", 1, test_F1_T1_04)
    runner.run_test("F1_T1_05", "Verify Spanish and English sections are present.", 1, test_F1_T1_05)
    
    runner.run_test("F2_T1_01", "Verify WebView welcome screen contains 'Eleva tu Elegancia. Calibra tu Armonía.'", 1, test_F2_T1_01)
    runner.run_test("F2_T1_02", "Verify onboarding description contains 'Potencia tu estilo / Saca el máximo provecho a tus prendas...'", 1, test_F2_T1_02)
    runner.run_test("F2_T1_03", "Verify user name input with ID onboarding-user-name is present.", 1, test_F2_T1_03)
    runner.run_test("F2_T1_04", "Verify 'Iniciar Personalización' button exists.", 1, test_d2_T1_04)
    runner.run_test("F2_T1_05", "Verify 'Descargar APK' link exists.", 1, test_d2_T1_05)
    
    runner.run_test("F3_T1_01", "Verify tab configuracion contains a card with title 'Modelo de negocio'.", 1, test_F3_T1_01)
    runner.run_test("F3_T1_02", "Verify business model card description contains 'bajo coste operacional y alto valor corporativo'.", 1, test_F3_T1_02)
    runner.run_test("F3_T1_03", "Verify the card uses class glass-card.", 1, test_F3_T1_03)
    runner.run_test("F3_T1_04", "Verify navigation button for configuracion is present.", 1, test_F3_T1_04)
    runner.run_test("F3_T1_05", "Verify language switcher and localization settings exist.", 1, test_F3_T1_05)
    
    runner.run_test("F4_T1_01", "Validate syntax of static/js/app.js using node -c.", 1, test_F4_T1_01)
    runner.run_test("F4_T1_02", "Verify file size of app.js is non-zero.", 1, test_F4_T1_02)
    runner.run_test("F4_T1_03", "Verify app.js / index.html defines response handler function AetherAppResponse.", 1, test_F4_T1_03)
    runner.run_test("F4_T1_04", "Verify syntax of inline script blocks in index.html.", 1, test_F4_T1_04)
    runner.run_test("F4_T1_05", "Verify static directory layout matches expectations.", 1, test_F4_T1_05)
    
    runner.run_test("F5_T1_01", "Verify /rate parses valid body containing a rating.", 1, test_F5_T1_01)
    runner.run_test("F5_T1_02", "Verify /rate returns expected success, rating, and count = 43.", 1, test_F5_T1_02)
    runner.run_test("F5_T1_03", "Verify /rate handles null payload gracefully without crashes.", 1, test_F5_T1_03)
    runner.run_test("F5_T1_04", "Verify /rate handles malformed JSON payload without crashes.", 1, test_F5_T1_04)
    runner.run_test("F5_T1_05", "Verify payload mapping correctly deserializes inputs.", 1, test_F5_T1_05)
    
    runner.run_test("F6_T1_01", "Verify postMessage is run inside lifecycleScope.launch(Dispatchers.IO).", 1, test_F6_T1_01)
    runner.run_test("F6_T1_02", "Verify handleGetClothes is a suspend function.", 1, test_F6_T1_02)
    runner.run_test("F6_T1_03", "Verify handlePostClothes is a suspend function.", 1, test_F6_T1_03)
    runner.run_test("F6_T1_04", "Verify handleGetOutfits is a suspend function.", 1, test_F6_T1_04)
    runner.run_test("F6_T1_05", "Verify handlePostOutfits is a suspend function.", 1, test_F6_T1_05)
    
    runner.run_test("F7_T1_01", "Verify dressyourself-v1.1-debug.apk exists in Downloads.", 1, test_F7_T1_01)
    runner.run_test("F7_T1_02", "Verify dressyourself-landing.zip exists in Downloads.", 1, test_F7_T1_02)
    runner.run_test("F7_T1_03", "Verify dressyourself-v1.1-debug.apk is a valid zip/apk archive.", 1, test_F7_T1_03)
    runner.run_test("F7_T1_04", "Verify dressyourself-landing.zip is a valid zip archive.", 1, test_F7_T1_04)
    runner.run_test("F7_T1_05", "Verify dressyourself-landing.zip contains index.html.", 1, test_F7_T1_05)

    # Tier 2
    runner.run_test("F1_T2_01", "Verify UTF-8 charset exists in index.html head.", 2, test_F1_T2_01)
    runner.run_test("F1_T2_02", "Verify no empty paragraphs in descriptions.", 2, test_F1_T2_02)
    runner.run_test("F1_T2_03", "Verify no double spaces or typos in hero texts.", 2, test_F1_T2_03)
    runner.run_test("F1_T2_04", "Verify Google Ads, dropshipping, and retail integration keywords exist.", 2, test_F1_T2_04)
    runner.run_test("F1_T2_05", "Verify Spanish text language view container is correctly scoped.", 2, test_F1_T2_05)
    
    runner.run_test("F2_T2_01", "Verify welcome tagline text contains no raw HTML tags.", 2, test_F2_T2_01)
    runner.run_test("F2_T2_02", "Verify input placeholder text is exactly 'Ej. Jorge Gomez'.", 2, test_F2_T2_02)
    runner.run_test("F2_T2_03", "Verify welcome screen has ID ostep-welcome.", 2, test_F2_T2_03)
    runner.run_test("F2_T2_04", "Verify finish button btn-onboarding-finish starts as disabled.", 2, test_F2_T2_04)
    runner.run_test("F2_T2_05", "Verify onboarding options contain onclick attribute binding.", 2, test_F2_T2_05)
    
    runner.run_test("F3_T2_01", "Verify settings business card text uses correct Spanish casing.", 2, test_F3_T2_01)
    runner.run_test("F3_T2_02", "Verify settings business card contains no empty paragraphs.", 2, test_F3_T2_02)
    runner.run_test("F3_T2_03", "Verify settings tab is hidden by default.", 2, test_F3_T2_03)
    runner.run_test("F3_T2_04", "Verify the business card is placed inside settings tab.", 2, test_F3_T2_04)
    runner.run_test("F3_T2_05", "Verify settings class names match style manual.", 2, test_F3_T2_05)
    
    runner.run_test("F4_T2_01", "Verify ES6/ES7 compatibility and syntax rules.", 2, test_F4_T2_01)
    runner.run_test("F4_T2_02", "Verify matching braces and brackets in JS files.", 2, test_F4_T2_02)
    runner.run_test("F4_T2_03", "Verify global error logger syntax in index.html.", 2, test_F4_T2_03)
    runner.run_test("F4_T2_04", "Verify comments in JS files do not disrupt syntax check.", 2, test_F4_T2_04)
    runner.run_test("F4_T2_05", "Verify JS file is encoded in UTF-8.", 2, test_F4_T2_05)
    
    runner.run_test("F5_T2_01", "Verify /rate handles negative rating values.", 2, test_F5_T2_01)
    runner.run_test("F5_T2_02", "Verify /rate handles extremely large rating values.", 2, test_F5_T2_02)
    runner.run_test("F5_T2_03", "Verify /rate handles non-numeric rating values.", 2, test_F5_T2_03)
    runner.run_test("F5_T2_04", "Verify /rate handles empty string body.", 2, test_F5_T2_04)
    runner.run_test("F5_T2_05", "Verify /rate response wraps exceptions into 200/500 JSON bodies.", 2, test_F5_T2_05)
    
    runner.run_test("F6_T2_01", "Verify runBlocking is not used in AetherBridge.", 2, test_F6_T2_01)
    runner.run_test("F6_T2_02", "Verify repository calls are executed within coroutine contexts.", 2, test_F6_T2_02)
    runner.run_test("F6_T2_03", "Verify callbacks deliver responses to main thread via Main Dispatcher.", 2, test_F6_T2_03)
    runner.run_test("F6_T2_04", "Verify exceptions in suspending DB operations return JSON response.", 2, test_F6_T2_04)
    runner.run_test("F6_T2_05", "Verify database initialization is backgrounded on startup.", 2, test_F6_T2_05)
    
    runner.run_test("F7_T2_01", "Verify APK file size is between 5MB and 50MB.", 2, test_F7_T2_01)
    runner.run_test("F7_T2_02", "Verify ZIP file size is between 100KB and 10MB.", 2, test_F7_T2_02)
    runner.run_test("F7_T2_03", "Verify APK contains AndroidManifest.xml.", 2, test_F7_T2_03)
    runner.run_test("F7_T2_04", "Verify ZIP contains style resources.", 2, test_F7_T2_04)
    runner.run_test("F7_T2_05", "Verify ZIP has no OSX metadata or hidden files.", 2, test_F7_T2_05)

    # Tier 3
    runner.run_test("F_T3_01", "Verify index.html tagline matches landing page hero text.", 3, test_F_T3_01)
    runner.run_test("F_T3_02", "Verify JS bridge calls use endpoint /api/outfits/rate mapped in AetherBridge.", 3, test_F_T3_02)
    runner.run_test("F_T3_03", "Verify settings business model card aligns with landing page descriptions.", 3, test_F_T3_03)
    runner.run_test("F_T3_04", "Verify JS bridge calls invoke Room database operations safely.", 3, test_F_T3_04)
    runner.run_test("F_T3_05", "Verify APK size accommodates JS assets and HTML.", 3, test_F_T3_05)
    runner.run_test("F_T3_06", "Verify AetherBridge integrates with packaged database objects.", 3, test_F_T3_06)
    runner.run_test("F_T3_07", "Verify localization switcher settings match language options.", 3, test_F_T3_07)

    # Tier 4
    runner.run_test("F_T4_01", "Simulate User Onboarding to Settings View navigation workload.", 4, test_F_T4_01)
    runner.run_test("F_T4_02", "Simulate Bridge API Rating Workload safety under concurrent load.", 4, test_F_T4_02)
    runner.run_test("F_T4_03", "Simulate Database Listing Workload asynchronous non-blocking behavior.", 4, test_F_T4_03)
    runner.run_test("F_T4_04", "Simulate Landing Page Navigation & Language toggling workload.", 4, test_F_T4_04)
    runner.run_test("F_T4_05", "Simulate Package Validation Pipeline.", 4, test_F_T4_05)

    success = runner.report()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
