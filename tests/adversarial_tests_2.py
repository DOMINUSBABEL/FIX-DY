#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DressYourself Adversarial Test Suite 2
Verify robustness boundary cases, error handling and constraints.
"""

import os
import sys
import re
import traceback

# Reconfigure stdout to UTF-8 to prevent encoding errors on Windows
if sys.version_info >= (3, 7):
    sys.stdout.reconfigure(encoding='utf-8')

# Paths
MAIN_ACTIVITY_PATH = r"C:\Users\jegom\dy-preliminar-src\app\src\main\java\com\example\MainActivity.kt"
ENTITIES_PATH = r"C:\Users\jegom\dy-preliminar-src\app\src\main\java\com\example\data\Entities.kt"

class TestResult:
    def __init__(self, test_id, name, success, message=""):
        self.test_id = test_id
        self.name = name
        self.success = success
        self.message = message

class TestSuiteRunner:
    def __init__(self):
        self.results = []
    
    def run_test(self, test_id, name, test_func):
        try:
            success, msg = test_func()
            self.results.append(TestResult(test_id, name, success, msg))
        except Exception as e:
            tb = traceback.format_exc()
            self.results.append(TestResult(test_id, name, False, f"Exception: {str(e)}\nTraceback:\n{tb}"))
            
    def report(self):
        print("=" * 80)
        print("                 DRESSYOURSELF ADVERSARIAL TEST REPORT 2")
        print("=" * 80)
        
        passed = [r for r in self.results if r.success]
        failed = [r for r in self.results if not r.success]
        
        print("\n--- RESULTS ---")
        for r in self.results:
            status = "PASS (ROBUST)" if r.success else "FAIL (VULNERABILITY EXPOSED)"
            print(f"[{status}] {r.test_id}: {r.name}")
            if r.message:
                indent = "      "
                msg_lines = r.message.strip().split("\n")
                for line in msg_lines:
                    print(f"{indent}{line}")
        
        print("\n" + "=" * 80)
        print(f"TOTAL ADVERSARIAL TESTS: {len(self.results)}")
        print(f"ROBUST (PASSED)        : {len(passed)}")
        # If any vulnerability is exposed, they fail to show the bug needs fixing.
        print(f"VULNERABLE (FAILED)    : {len(failed)}")
        print("=" * 80)
        
        # If any vulnerability was exposed, exit with non-zero to alert the CI/CD pipeline.
        return len(failed) == 0

# --- ADVERSARIAL TEST CASES ---

def test_adv_parameter_leakage_500():
    """
    ADV_01: Verify that AetherBridge post endpoints do not leak client parameter errors as HTTP 500 status codes.
    If required parameters are missing or invalid, the API should return a 400 Bad Request status code.
    """
    if not os.path.exists(MAIN_ACTIVITY_PATH):
        return False, "MainActivity.kt not found"
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Check if there is any HTTP 400 status returned in the AetherBridge postMessage routing
    has_status_400 = 'put("status", 400)' in content or 'status = 400' in content or '"status", 400' in content
    
    # Check if handlePostClothes or handlePostOutfits directly calls json.getString without local validation or mapping
    has_getString_clothes = re.search(r'fun handlePostClothes\(.*?\).*?json\.getString\("name"\)', content, re.DOTALL)
    has_getString_outfits = re.search(r'fun handlePostOutfits\(.*?\).*?json\.getString\("name"\)', content, re.DOTALL)
    
    if not has_status_400 and (has_getString_clothes or has_getString_outfits):
        return False, (
            "VULNERABILITY EXPOSED:\n"
            "MainActivity AetherBridge lacks HTTP 400 error status mapping for invalid client payloads.\n"
            "Missing parameters trigger a raw JSONException which is caught by the global handler\n"
            "and returned as HTTP 500 'Internal server error', leaking parser exceptions to the client."
        )
    return True, "Robust parameter checking and HTTP 400 error mapping confirmed."

def test_adv_broken_references_outfits():
    """
    ADV_02: Verify that SavedOutfits database/bridge enforces referential integrity for top_id, bottom_id, footwear_id, etc.
    The database should declare foreign keys or the API must verify that referenced items exist before insertion.
    """
    if not os.path.exists(ENTITIES_PATH):
        return False, "Entities.kt not found"
    if not os.path.exists(MAIN_ACTIVITY_PATH):
        return False, "MainActivity.kt not found"
        
    with open(ENTITIES_PATH, 'r', encoding='utf-8') as f:
        entities_content = f.read()
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        ma_content = f.read()
        
    # Check if foreign keys are defined in the saved_outfits table definition
    has_foreign_keys = "foreignKeys" in entities_content and "saved_outfits" in entities_content
    
    # Check if handlePostOutfits checks if clothes exist before inserting the outfit
    # Verify sequence: repository.insertOutfit(...) comes before any repository.getClotheById(...)
    # within the scope of handlePostOutfits
    idx_post_outfits = ma_content.find("fun handlePostOutfits")
    if idx_post_outfits == -1:
        return False, "handlePostOutfits method not found in MainActivity.kt"
        
    sub_post = ma_content[idx_post_outfits:idx_post_outfits+1500]
    
    idx_insert = sub_post.find("repository.insertOutfit")
    idx_get_clothe = sub_post.find("repository.getClotheById")
    
    verify_after_insert = False
    if idx_insert != -1 and idx_get_clothe != -1:
        if idx_insert < idx_get_clothe:
            verify_after_insert = True
            
    if not has_foreign_keys and verify_after_insert:
        return False, (
            "VULNERABILITY EXPOSED:\n"
            "SavedOutfit entity lacks foreignKeys database constraints, and handlePostOutfits\n"
            "inserts the outfit record prior to verifying that referenced clothing item IDs exist.\n"
            "This allows polluting the database with broken outfit configurations (missing top/bottom/footwear)."
        )
    return True, "Referential integrity is properly enforced in database schema or insertion bridge."

def test_adv_category_mismatch_recommendations():
    """
    ADV_03: Verify that clothing categories are cased and matched case-insensitively.
    If category checks are case-sensitive but insertions allow arbitrary casing, registered items can be silently excluded from recommendations.
    """
    if not os.path.exists(MAIN_ACTIVITY_PATH):
        return False, "MainActivity.kt not found"
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Check if English/lowercase categories in handlePostClothes default to raw category string
    has_else_category = "else -> category" in content
    
    # Check if handleGetRecommendations filters categories using case-sensitive check
    has_case_sensitive_check = (
        'it.category == "Top"' in content and
        'it.category == "Bottom"' in content
    )
    
    if has_else_category and has_case_sensitive_check:
        return False, (
            "VULNERABILITY EXPOSED:\n"
            "Case-sensitive mismatch in clothing categories. Registering 'top' or 'footwear' preserves\n"
            "lowercase casing, but the recommendation engine filters exactly by 'Top', 'Bottom', 'Footwear', etc.\n"
            "This leads to silent recommendation exclusion of newly posted garments using English or lowercase inputs."
        )
    return True, "Garment categories are normalized or queried case-insensitively."

def test_adv_delete_nonexistent_outfit():
    """
    ADV_04: Verify that handleDeleteOutfit returns proper error status (e.g. 404 or 400) for nonexistent or malformed IDs.
    Returning 200 OK with success: true unconditionally violates API state correctness.
    """
    if not os.path.exists(MAIN_ACTIVITY_PATH):
        return False, "MainActivity.kt not found"
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
        
    idx_delete = content.find("fun handleDeleteOutfit")
    if idx_delete == -1:
        return False, "handleDeleteOutfit function not found"
        
    sub = content[idx_delete:idx_delete+1000]
    
    has_404 = 'status", 404' in sub or 'put("status", 404)' in sub
    has_400 = 'status", 400' in sub or 'put("status", 400)' in sub
    
    unconditional_success = 'put("ok", true)' in sub and 'put("status", 200)' in sub and 'put("success", true)' in sub
    
    if not (has_404 or has_400) and unconditional_success:
        return False, (
            "VULNERABILITY EXPOSED:\n"
            "handleDeleteOutfit unconditionally returns status 200 OK and success: true.\n"
            "It does not validate if the outfit existed in the repository prior to deletion, and returns success\n"
            "even if the request URI ID path is malformed (e.g., non-numeric /api/outfits/invalid_id)."
        )
    return True, "Delete operations validate target existence and return appropriate error status."

def test_adv_unbounded_ratings():
    """
    ADV_05: Verify that rating values are constrained to standard boundaries (1.0 to 5.0).
    The bridge must validate or clamp incoming ratings to prevent extreme or negative values.
    """
    if not os.path.exists(MAIN_ACTIVITY_PATH):
        return False, "MainActivity.kt not found"
    with open(MAIN_ACTIVITY_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
        
    idx_rate = content.find("fun handleRateOutfit")
    if idx_rate == -1:
        return False, "handleRateOutfit function not found"
        
    sub = content[idx_rate:idx_rate+500]
    
    has_clamping = "coerceIn" in sub or "maxOf" in sub or "minOf" in sub or "ratingValue >" in sub or "ratingValue <" in sub or "ratingValue =" in sub and ("5.0" in sub and "1.0" in sub and "rating" in sub)
    
    if not has_clamping:
        return False, (
            "VULNERABILITY EXPOSED:\n"
            "handleRateOutfit does not validate or clamp the ratingValue (e.g., no .coerceIn(1.0, 5.0)).\n"
            "This allows passing arbitrary double values like -999.0 or 1000.0, returning them in the response."
        )
    return True, "Rating inputs are constrained to standard ranges (1.0 to 5.0)."

def main():
    runner = TestSuiteRunner()
    
    runner.run_test("ADV_01", "Client Parameter Validation & HTTP 500 Leakage", test_adv_parameter_leakage_500)
    runner.run_test("ADV_02", "Broken Reference Pollution in Saved Outfits", test_adv_broken_references_outfits)
    runner.run_test("ADV_03", "Silent Category Mismatch in Recommendations", test_adv_category_mismatch_recommendations)
    runner.run_test("ADV_04", "Idempotency & Silent Failure in Deletion", test_adv_delete_nonexistent_outfit)
    runner.run_test("ADV_05", "Unbounded Rating Input Values", test_adv_unbounded_ratings)
    
    all_robust = runner.report()
    sys.exit(0 if all_robust else 1)

if __name__ == "__main__":
    main()
