#!/usr/bin/env python3
import os
import sys
import time
import subprocess
import shutil

# Configure stdout to UTF-8 to prevent charmap errors on Windows
if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

# Paths
SDK_ROOT = r"C:\Users\jegom\AppData\Local\Android\Sdk"
ADB_PATH = os.path.join(SDK_ROOT, "platform-tools", "adb.exe")
EMULATOR_PATH = os.path.join(SDK_ROOT, "emulator", "emulator.exe")
WORKSPACE_ROOT = r"C:\Users\jegom\dy-preliminar-src"
APK_PATH = os.path.join(WORKSPACE_ROOT, "app", "build", "outputs", "apk", "debug", "app-debug.apk")
PACKAGE_NAME = "com.aistudio.dressyourself.kbpyqr"
ACTIVITY_NAME = "com.example.MainActivity"

# Set JAVA_HOME if not present to ensure Gradle compilations succeed
if "JAVA_HOME" not in os.environ:
    os.environ["JAVA_HOME"] = r"C:\Program Files\Android\Android Studio\jbr"

def run_cmd(args, cwd=None, check=True, timeout=None):
    print(f"Running: {' '.join(args)}")
    res = subprocess.run(args, cwd=cwd, check=check, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8', errors='ignore', timeout=timeout)
    return res

def is_emulator_running():
    try:
        res = subprocess.run([ADB_PATH, "devices"], stdout=subprocess.PIPE, encoding='utf-8', errors='ignore')
        for line in res.stdout.strip().split("\n")[1:]:
            if "emulator" in line and "device" in line:
                return True
    except Exception:
        pass
    return False

def check_boot_completed():
    try:
        res = subprocess.run([ADB_PATH, "shell", "getprop", "sys.boot_completed"], stdout=subprocess.PIPE, encoding='utf-8', errors='ignore', timeout=5)
        return res.stdout.strip() == "1"
    except Exception:
        return False

def start_emulator():
    if is_emulator_running():
        print("Emulator is already running.")
        return
    
    print("Terminating existing emulator/qemu processes to clear lock files...")
    subprocess.run(["taskkill", "/F", "/T", "/IM", "emulator.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["taskkill", "/F", "/T", "/IM", "qemu-system-x86_64.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    avd_dir = r"C:\Users\jegom\.android\avd\Medium_Phone.avd"
    locks = ["multiinstance.lock", "hardware-qemu.ini.lock"]
    for lock in locks:
        lock_path = os.path.join(avd_dir, lock)
        if os.path.exists(lock_path):
            print(f"Removing lock: {lock_path}")
            try:
                if os.path.isdir(lock_path):
                    shutil.rmtree(lock_path)
                else:
                    os.remove(lock_path)
            except Exception as e:
                print(f"Error removing lock {lock}: {e}")
                
    print("Starting emulator Medium_Phone_API_36.1...")
    # Use -no-snapshot-load for cold boot to bypass corrupted snapshots
    subprocess.Popen([EMULATOR_PATH, "-avd", "Medium_Phone_API_36.1", "-no-snapshot-load"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def wait_for_boot():
    print("Waiting for emulator to boot...")
    start_time = time.time()
    while time.time() - start_time < 300: # 5 minutes max
        if check_boot_completed():
            print("Emulator booted successfully!")
            return True
        time.sleep(5)
    raise TimeoutError("Emulator boot timed out.")

def build_and_install_apk():
    print("Building debug APK...")
    gradlew = os.path.join(WORKSPACE_ROOT, "gradlew.bat")
    run_cmd([gradlew, "assembleDebug"], cwd=WORKSPACE_ROOT)
    
    if not os.path.exists(APK_PATH):
        raise FileNotFoundError(f"Built APK not found at: {APK_PATH}")
        
    print("Installing APK...")
    run_cmd([ADB_PATH, "install", "-r", APK_PATH])

def clear_and_grant_permissions():
    print("Clearing application data...")
    run_cmd([ADB_PATH, "shell", "pm", "clear", PACKAGE_NAME])
    
    permissions = [
        "android.permission.ACCESS_FINE_LOCATION",
        "android.permission.ACCESS_COARSE_LOCATION",
        "android.permission.CAMERA"
    ]
    print("Granting permissions...")
    for perm in permissions:
        run_cmd([ADB_PATH, "shell", "pm", "grant", PACKAGE_NAME, perm])

def tap(x, y):
    run_cmd([ADB_PATH, "shell", "input", "tap", str(x), str(y)])

def type_text(text):
    run_cmd([ADB_PATH, "shell", "input", "text", text])

def take_screenshot(filename):
    print(f"Capturing screenshot: {filename}")
    device_path = f"/sdcard/{filename}"
    local_path = os.path.join(WORKSPACE_ROOT, filename)
    run_cmd([ADB_PATH, "shell", "screencap", "-p", device_path])
    run_cmd([ADB_PATH, "pull", device_path, local_path])
    # Delete from device
    run_cmd([ADB_PATH, "shell", "rm", device_path])

def run_automation():
    print("Launching Main Activity...")
    run_cmd([ADB_PATH, "shell", "am", "start", "-n", f"{PACKAGE_NAME}/{ACTIVITY_NAME}"])
    
    print("Waiting 12 seconds for app to load...")
    time.sleep(12)
    
    # 1. Onboarding screenshot (before user inputs name)
    take_screenshot("onboarding.png")
    
    # 2. Input name "Jorge"
    print("Entering name 'Jorge'...")
    tap(540, 1530)
    time.sleep(3)
    type_text("Jorge")
    time.sleep(2)
    
    # Dismiss keyboard logic
    print("Checking if software keyboard is visible...")
    try:
        res = subprocess.run([ADB_PATH, "shell", "dumpsys", "input_method"], stdout=subprocess.PIPE, encoding='utf-8', errors='ignore', timeout=5)
        if res.stdout and "mInputShown=true" in res.stdout:
            print("Keyboard is visible. Running 'adb shell input keyevent 4' (BACK)...")
            run_cmd([ADB_PATH, "shell", "input", "keyevent", "4"])
        else:
            print("Keyboard is not visible. Sending escape keyevent 111...")
            run_cmd([ADB_PATH, "shell", "input", "keyevent", "111"])
    except Exception as e:
        print(f"Error checking or dismissing keyboard: {e}")
    time.sleep(2)
    
    # 3. Start personalization
    print("Starting personalization...")
    tap(350, 1780)
    time.sleep(3)
    
    # 4. Step 1 Quiet Luxury
    print("Step 1 Selection...")
    tap(540, 980)
    time.sleep(1)
    tap(540, 1780)
    time.sleep(2)
    
    # 5. Step 2 Invierno
    print("Step 2 Selection...")
    tap(540, 980)
    time.sleep(1)
    tap(540, 1780)
    time.sleep(2)
    
    # 6. Step 3 Dior
    print("Step 3 Selection...")
    tap(540, 980)
    time.sleep(1)
    tap(540, 1780)
    time.sleep(5)
    
    # 7. Clima screenshot
    print("Taking clima screenshot...")
    take_screenshot("clima.png")
    
    # 8. Closet Tab
    print("Navigating to Closet...")
    tap(324, 2330)
    time.sleep(3)
    take_screenshot("closet_grid.png")
    
    # 9. Probador Tab
    print("Navigating to Probador...")
    tap(756, 2330)
    time.sleep(3)
    take_screenshot("probador.png")
    
    print("Automation complete!")

def main():
    try:
        # Check emulator
        start_emulator()
        # Wait for boot
        wait_for_boot()
        # Build and install APK
        build_and_install_apk()
        # Clear and grant permissions
        clear_and_grant_permissions()
        # Automate UI
        run_automation()
        print("Success! Screenshots generated successfully.")
    except Exception as e:
        print(f"Error during automation: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
