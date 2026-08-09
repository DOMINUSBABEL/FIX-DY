#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DressYourself Adversarial Test Suite 1
Verifies the presence of codebase security and robustness flaws in AetherBridge and Room DB interactions.
"""

import os
import sys
import re

# Reconfigure stdout to UTF-8 to prevent encoding errors on Windows
if sys.version_info >= (3, 7):
    sys.stdout.reconfigure(encoding='utf-8')

MAIN_ACTIVITY_PATH = r"C:\Users\jegom\dy-preliminar-src\app\src\main\java\com\example\MainActivity.kt"

class TestResult:
    def __init__(self, test_id, name, success, message=""):
        self.test_id = test_id
        self.name = name
        self.success = success
        self.message = message

class AdversarialRunner:
    def __init__(self):
        self.results = []

    def run_test(self, test_id, name, test_func):
        try:
            success, msg = test_func()
            self.results.append(TestResult(test_id, name, success, msg))
        except Exception as e:
            self.results.append(TestResult(test_id, name, False, f"Exception: {str(e)}"))

    def report(self):
        print("=" * 80)
        print("                 DRESSYOURSELF ADVERSARIAL TEST REPORT")
        print("=" * 80)
        
        passed = [r for r in self.results if r.success]
        failed = [r for r in self.results if not r.success]
        
        for r in self.results:
            status = "PASS" if r.success else "FAIL"
            print(f"[{status}] {r.test_id}: {r.name}")
            if r.message:
                print(f"      Details: {r.message}")
        
        print("\n" + "=" * 80)
        print(f"TOTAL ADVERSARIAL TESTS: {len(self.results)}")
        print(f"PASSED                  : {len(passed)}")
        print(f"FAILED                  : {len(failed)}")
        print("=" * 80)
        
        return len(failed) == 0

runner = AdversarialRunner()

def get_code_content():
    if not os.path.exists(MAIN_ACTIVITY_PATH):
        raise FileNotFoundError(f"MainActivity.kt not found at: {MAIN_ACTIVITY_PATH}")
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        return f.read()

# ---------------------------------------------------------
# Test Cases
# ---------------------------------------------------------

def test_adv_01_js_injection_via_call_id():
    """
    Vulnerability: JS/XSS Injection via callId in deliverResponse.
    MainActivity does not escape or validate callId when building evaluateJavascript.
    If callId contains single quotes and parentheses (e.g. "'); maliciousCode(); //"),
    it can execute arbitrary JavaScript.
    """
    content = get_code_content()
    
    # Locate deliverResponse function block
    match = re.search(r"private fun deliverResponse\(([^)]+)\)\s*\{([^}]+)\}", content, re.DOTALL)
    if not match:
        return False, "deliverResponse function signature or body could not be located in MainActivity.kt"
    
    body = match.group(2)
    
    # Check if callId has any sanitation checks in the body
    has_sanitize = "cleanCallId" in body or "callId.replace" in body or "callId.matches" in body or "callId.filter" in body
    if has_sanitize:
        return True, "Mitigated: callId is sanitized before evaluateJavascript is called."
    else:
        return False, "Vulnerable: callId is concatenated directly into evaluateJavascript string literal without sanitization."

def test_adv_02_platform_type_npe():
    """
    Vulnerability: Platform Type NullPointerException in handlePostClothes.
    The code parses 'category' via json.optString("category", "Top"), which returns String!
    If 'category' is explicitly null in JSON, optString returns null.
    The code immediately calls category.lowercase() without a null check, causing an NPE crash.
    """
    content = get_code_content()
    
    # Find handlePostClothes function block
    idx = content.find("suspend fun handlePostClothes")
    if idx == -1:
        return False, "handlePostClothes function not found"
    
    sub = content[idx:idx+2500]
    
    has_category = 'val categoryRaw' in sub or 'val category = json.optString("category"' in sub or 'val category = json.optString("category",' in sub
    safe_call = 'categoryRaw' in sub or 'category?.lowercase()' in sub or 'if (category != null' in sub or 'if (category == null' in sub or 'isNull("category")' in sub
    
    if has_category and safe_call:
        return True, "Mitigated: category (platform type String!) is null-checked or safe-called."
    else:
        return False, "Vulnerable: category is converted to lowercase without null safety checking."

def test_adv_03_outfit_id_always_zero():
    """
    Vulnerability: Immutable Autoincrement ID returned as 0 on Outfit Creation.
    The SavedOutfit instance is created with ID 0. repository.insertOutfit(newOutfit) is void
    and does not mutate the newOutfit instance. The returned JSON uses newOutfit.id, which
    will always be 0.
    """
    content = get_code_content()
    
    # Find handlePostOutfits function block
    idx = content.find("suspend fun handlePostOutfits")
    if idx == -1:
        return False, "handlePostOutfits function not found"
        
    sub = content[idx:idx+3500]
    
    # Check if we capture the generated ID from insertOutfit
    has_insert = 'repository.insertOutfit(newOutfit)' in sub or 'val generatedId = repository.insertOutfit(newOutfit)' in sub or 'insertOutfit(newOutfit)' in sub
    has_returned_generated_id = 'put("id", generatedId)' in sub or 'put("id", newOutfit.id)' not in sub
    
    if has_insert and has_returned_generated_id:
        return True, "Mitigated: The response returned for a newly created outfit uses the generated DB ID."
    else:
        return False, "Vulnerable: The response returned for a newly created outfit returns 0 or uses newOutfit.id."

def test_adv_04_missing_post_clothes_validation():
    """
    Robustness issue: Missing validation on price and rating inputs in handlePostClothes.
    An attacker can pass negative values or extremely large values (infinity/overflow),
    which are stored directly in the database without any range validation.
    """
    content = get_code_content()
    
    # Find handlePostClothes function block
    idx = content.find("suspend fun handlePostClothes")
    if idx == -1:
        return False, "handlePostClothes function not found"
        
    sub = content[idx:idx+2500]
    
    price_val = 'coerceAtLeast' in sub or 'price < 0' in sub or 'price <= 0' in sub
    rating_val = 'coerceIn' in sub or 'rating <' in sub or 'rating >' in sub
    
    if price_val and rating_val:
        return True, "Mitigated: handlePostClothes has validation check logic on price and rating double values."
    else:
        return False, "Vulnerable: handlePostClothes lacks validation check logic on price and rating double values."

def test_adv_05_delete_outfit_silent_success():
    """
    Robustness issue: Silent Success on Non-Existent or Invalid ID deletion.
    handleDeleteOutfit(uri) returns 200 OK with success=true even if the ID is invalid (e.g. /abc)
    or the outfit is not found in the database.
    """
    content = get_code_content()
    
    # Find handleDeleteOutfit function block
    idx = content.find("suspend fun handleDeleteOutfit")
    if idx == -1:
        return False, "handleDeleteOutfit function not found"
        
    sub = content[idx:idx+1500]
    
    # Check if it returns 404 when not found or ID invalid
    has_error_status = 'put("status", 404)' in sub or 'status = 404' in sub
    
    if has_error_status:
        return True, "Mitigated: handleDeleteOutfit returns status 404 when deletion targets non-existent or invalid outfit IDs."
    else:
        return False, "Vulnerable: handleDeleteOutfit returns status 200 and success=true unconditionally."

def main():
    runner.run_test("ADV_01", "JS Injection via callId in deliverResponse", test_adv_01_js_injection_via_call_id)
    runner.run_test("ADV_02", "Platform Type NullPointerException in handlePostClothes", test_adv_02_platform_type_npe)
    runner.run_test("ADV_03", "Stale Outfit ID (Always 0) Returned on Creation", test_adv_03_outfit_id_always_zero)
    runner.run_test("ADV_04", "Missing Price/Rating Validation in handlePostClothes", test_adv_04_missing_post_clothes_validation)
    runner.run_test("ADV_05", "Silent Success on Invalid Outfit Deletion", test_adv_05_delete_outfit_silent_success)
    
    success = runner.report()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
