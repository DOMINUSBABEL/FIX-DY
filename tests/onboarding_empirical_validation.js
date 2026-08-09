const fs = require('fs');
const path = require('path');

// Read app.js content - relative path from tests/
const appJsPath = path.join(__dirname, '..', 'app', 'src', 'main', 'assets', 'static', 'js', 'app.js');
const appJsContent = fs.readFileSync(appJsPath, 'utf8');

// Set up Mock DOM Environment in global
global.localStorage = {
    store: {},
    getItem(key) {
        return this.store[key] || null;
    },
    setItem(key, value) {
        this.store[key] = String(value);
    },
    clear() {
        this.store = {};
    }
};

global.mockToastCalls = [];

// Mock document.body
const bodyClassList = new Set();
global.documentBody = {
    classList: {
        add(...classes) {
            classes.forEach(cls => bodyClassList.add(cls));
        },
        remove(...classes) {
            classes.forEach(cls => bodyClassList.delete(cls));
        },
        contains(cls) {
            return bodyClassList.has(cls);
        }
    },
    appendChild(child) {
        this.children = this.children || [];
        this.children.push(child);
    }
};

// Mock Elements registry
global.elements = {};
function createMockElement(id, tagName = 'div') {
    const elClassList = new Set();
    const mockEl = {
        id,
        tagName,
        value: '',
        disabled: false,
        style: {},
        classList: {
            add(...classes) { classes.forEach(cls => elClassList.add(cls)); },
            remove(...classes) { classes.forEach(cls => elClassList.delete(cls)); },
            contains(cls) { return elClassList.has(cls); }
        },
        querySelectorAll(selector) {
            if (selector === '.onboarding-option') {
                return this.onboardingOptions || [];
            }
            return [];
        },
        appendChild(child) {
            this.children = this.children || [];
            this.children.push(child);
        }
    };
    global.elements[id] = mockEl;
    return mockEl;
}

// Pre-create known elements
const nameInput = createMockElement('onboarding-user-name', 'input');
const stepWelcome = createMockElement('ostep-welcome');
const stepStyle = createMockElement('ostep-style');
const stepColor = createMockElement('ostep-color');
const stepBrand = createMockElement('ostep-brand');
const btnNext1 = createMockElement('btn-onboarding-next-1');
const btnNext2 = createMockElement('btn-onboarding-next-2');
const btnFinish = createMockElement('btn-onboarding-finish');
const overlay = createMockElement('onboarding-overlay');
const settingsUsername = createMockElement('settings-username', 'input');
const settingsLanguage = createMockElement('settings-language', 'select');
const settingsLocation = createMockElement('settings-location', 'select');
const settingsColorSeason = createMockElement('settings-color-season', 'select');

// Step options mocks
function createMockOption(id, onclickVal) {
    const classes = new Set();
    return {
        id,
        classList: {
            add(cls) { classes.add(cls); },
            remove(cls) { classes.delete(cls); },
            contains(cls) { return classes.has(cls); }
        },
        getAttribute(name) {
            if (name === 'onclick') return onclickVal;
            return null;
        }
    };
}

const styleOptions = [
    createMockOption('opt-style-1', "window.selectOnboardingOption(event, 'style', 'Quiet Luxury')"),
    createMockOption('opt-style-2', "window.selectOnboardingOption(event, 'style', 'Inner Fashion')")
];
stepStyle.onboardingOptions = styleOptions;

const colorOptions = [
    createMockOption('opt-color-1', "window.selectOnboardingOption(event, 'color', 'Invierno')"),
    createMockOption('opt-color-2', "window.selectOnboardingOption(event, 'color', 'Primavera')")
];
stepColor.onboardingOptions = colorOptions;

const brandOptions = [
    createMockOption('opt-brand-1', "window.selectOnboardingOption(event, 'brand', 'Dior')"),
    createMockOption('opt-brand-2', "window.selectOnboardingOption(event, 'brand', 'Chanel')")
];
stepBrand.onboardingOptions = brandOptions;

const toastContainer = createMockElement('toast-container');
toastContainer.appendChild = (child) => {
    global.mockToastCalls.push({
        message: child.innerHTML || "",
        type: child.style.borderColor === '#e25c5c' ? 'error' : 'success'
    });
};

global.document = {
    body: global.documentBody,
    addEventListener(event, callback) {},
    getElementById(id) {
        return global.elements[id] || null;
    },
    createElement(tagName) {
        const elClassList = new Set();
        return {
            tagName,
            style: {},
            classList: {
                add(...classes) { classes.forEach(cls => elClassList.add(cls)); },
                remove(...classes) { classes.forEach(cls => elClassList.delete(cls)); },
                contains(cls) { return elClassList.has(cls); }
            },
            appendChild(child) {
                this.children = this.children || [];
                this.children.push(child);
            },
            remove() {},
            getBoundingClientRect() {
                return { left: 100, top: 100, width: 50, height: 50 };
            }
        };
    },
    querySelectorAll(selector) {
        if (selector === '.onboarding-step') {
            return [stepWelcome, stepStyle, stepColor, stepBrand];
        }
        return [];
    },
    querySelector(selector) {
        if (selector === '.onboarding-step.active') {
            if (stepWelcome.classList.contains('active')) return stepWelcome;
            if (stepStyle.classList.contains('active')) return stepStyle;
            if (stepColor.classList.contains('active')) return stepColor;
            if (stepBrand.classList.contains('active')) return stepBrand;
        }
        return null;
    }
};

global.window = {
    checkOnboardingStartup: null,
    nextOnboardingStep: null,
    selectOnboardingOption: null,
    applyColorSeasonTheme: null,
    changeSystemColorSeason: null,
    completeOnboarding: null,
    addEventListener(event, callback) {},
};

global.setTimeout = (fn, delay) => { fn(); }; // run synchronously
global.requestAnimationFrame = (callback) => { callback(); }; // run synchronously

// Mock the event object for selectOnboardingOption
global.event = {
    currentTarget: {
        classList: {
            add(cls) {
                if (global.lastSelectedElement) {
                    global.lastSelectedElement.classList.add(cls);
                }
            }
        }
    }
};

// Evaluate the app.js code in this context
try {
    const runInGlobal = new Function(appJsContent);
    runInGlobal();
} catch (e) {
    console.error("Error evaluating app.js:", e.stack);
    process.exit(1);
}

// Override createGoldParticleBurst to track calls
global.createGoldParticleBurst = () => {
    global.goldParticleBurstCalled = true;
};

// Add references to window functions in local variables for easier calls
const checkOnboardingStartup = global.window.checkOnboardingStartup;
const nextOnboardingStep = global.window.nextOnboardingStep;
const selectOnboardingOption = global.window.selectOnboardingOption;
const applyColorSeasonTheme = global.window.applyColorSeasonTheme;
const changeSystemColorSeason = global.window.changeSystemColorSeason;
const completeOnboarding = global.window.completeOnboarding;

// --- Test Assertions ---
let testsRun = 0;
let testsPassed = 0;

function assert(condition, message) {
    testsRun++;
    if (condition) {
        testsPassed++;
        console.log(`[PASS] ${message}`);
    } else {
        console.error(`[FAIL] ${message}`);
    }
}

console.log("\n==================================================");
console.log("     ONBOARDING SCREEN & THEME EMPIRICAL TESTS     ");
console.log("==================================================\n");

// 1. Initial State
stepWelcome.classList.add('active');
btnNext1.disabled = true;
btnNext2.disabled = true;
btnFinish.disabled = true;

// Test 1: Empty input on name validation
nameInput.value = "";
nextOnboardingStep(1);
assert(stepWelcome.classList.contains('active'), "Onboarding should not advance with empty name input.");
assert(global.mockToastCalls.some(t => t.message.includes("Por favor ingresa tu nombre") && t.type === 'error'), "Toast should display error for empty name.");

// Test 2: Whitespace only input
global.mockToastCalls.length = 0;
nameInput.value = "     ";
nextOnboardingStep(1);
assert(stepWelcome.classList.contains('active'), "Onboarding should not advance with whitespace-only name input.");
assert(global.mockToastCalls.some(t => t.message.includes("Por favor ingresa tu nombre") && t.type === 'error'), "Toast should display error for whitespace name.");

// Test 3: Valid name input
global.mockToastCalls.length = 0;
nameInput.value = "Jorge Gomez";
nextOnboardingStep(1);
assert(!stepWelcome.classList.contains('active'), "Onboarding step welcome should no longer be active.");
assert(stepStyle.classList.contains('active'), "Onboarding step style should now be active.");
assert(global.window.onboardingData.name === "Jorge Gomez", "Name should be stored in onboardingData.");

// Test 4: Style selection
const oldEvent = global.event;
global.event = null; // force fallback path
selectOnboardingOption('style', 'Quiet Luxury');
global.event = oldEvent; // restore
assert(global.window.onboardingData.style === 'Quiet Luxury', "Style should be stored as 'Quiet Luxury'.");
assert(btnNext1.disabled === false, "Siguiente 1 button should be enabled after style selection.");
assert(styleOptions[0].classList.contains('selected'), "Style option 1 should be selected via fallback.");

// Test 5: Style navigation to color
nextOnboardingStep(2);
assert(!stepStyle.classList.contains('active'), "Style step should be inactive.");
assert(stepColor.classList.contains('active'), "Color step should be active.");

// Test 6: Color selection
global.event = null; // force fallback path
selectOnboardingOption('color', 'Invierno');
global.event = oldEvent; // restore
assert(global.window.onboardingData.color === 'Invierno', "Color should be stored as 'Invierno'.");
assert(btnNext2.disabled === false, "Siguiente 2 button should be enabled after color selection.");
assert(colorOptions[0].classList.contains('selected'), "Color option 1 should be selected via fallback.");

// Test 7: Color navigation to brand
nextOnboardingStep(3);
assert(!stepColor.classList.contains('active'), "Color step should be inactive.");
assert(stepBrand.classList.contains('active'), "Brand step should be active.");

// Test 8: Brand selection
global.event = null; // force fallback path
selectOnboardingOption('brand', 'Dior');
global.event = oldEvent; // restore
assert(global.window.onboardingData.brand === 'Dior', "Brand should be stored as 'Dior'.");
assert(btnFinish.disabled === false, "Finish button should be enabled after brand selection.");
assert(brandOptions[0].classList.contains('selected'), "Brand option 1 should be selected via fallback.");

// Test 9: Complete Onboarding and check storage and body class
completeOnboarding();
assert(localStorage.getItem('dy_user_name') === 'Jorge Gomez', "dy_user_name in localStorage should be 'Jorge Gomez'.");
assert(localStorage.getItem('dy_user_style') === 'Quiet Luxury', "dy_user_style in localStorage should be 'Quiet Luxury'.");
assert(localStorage.getItem('dy_user_color_season') === 'Invierno', "dy_user_color_season in localStorage should be 'Invierno'.");
assert(localStorage.getItem('dy_user_brand_focus') === 'Dior', "dy_user_brand_focus in localStorage should be 'Dior'.");
assert(localStorage.getItem('dy_onboarding_completed') === 'true', "dy_onboarding_completed in localStorage should be 'true'.");
assert(bodyClassList.has('theme-invierno'), "body classList should contain theme-invierno.");
assert(settingsUsername.value === 'Jorge Gomez', "settings-username value should be updated to 'Jorge Gomez'.");
assert(settingsColorSeason.value === 'Invierno', "settings-color-season selector should be set to 'Invierno'.");

// Test 10: Change season to Autumn (accented: Otoño)
changeSystemColorSeason('Otoño');
assert(localStorage.getItem('dy_user_color_season') === 'Otoño', "localStorage dy_user_color_season should be updated to 'Otoño'.");
assert(!bodyClassList.has('theme-invierno'), "body classList should no longer contain theme-invierno.");
assert(bodyClassList.has('theme-otono'), "body classList should contain theme-otono (accents stripped).");

// Test 11: Change season to Spring (Primavera)
changeSystemColorSeason('Primavera');
assert(localStorage.getItem('dy_user_color_season') === 'Primavera', "localStorage dy_user_color_season should be updated to 'Primavera'.");
assert(!bodyClassList.has('theme-otono'), "body classList should no longer contain theme-otono.");
assert(bodyClassList.has('theme-primavera'), "body classList should contain theme-primavera.");

// Test 12: Startup routine load saved settings
localStorage.clear();
bodyClassList.clear();
localStorage.setItem('dy_onboarding_completed', 'true');
localStorage.setItem('dy_user_color_season', 'Verano');
localStorage.setItem('dy_user_name', 'Elena Rosales');
checkOnboardingStartup();
assert(bodyClassList.has('theme-verano'), "Startup check should restore theme-verano to body classList.");
assert(settingsUsername.value === 'Elena Rosales', "Startup check should populate settings-username input with saved name.");
assert(settingsColorSeason.value === 'Verano', "Startup check should set settings-color-season selector to Verano.");

console.log("\n==================================================");
console.log(`TEST SUMMARY: ${testsPassed} / ${testsRun} PASSED`);
console.log("==================================================\n");

if (testsPassed === testsRun) {
    process.exit(0);
} else {
    process.exit(1);
}
