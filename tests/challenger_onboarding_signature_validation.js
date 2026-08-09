const fs = require('fs');
const path = require('path');

// Load app.js
const appJsPath = path.join(__dirname, '..', 'app', 'src', 'main', 'assets', 'static', 'js', 'app.js');
const appJsContent = fs.readFileSync(appJsPath, 'utf8');

// Global mock setup
global.localStorage = {
    store: {},
    getItem(key) { return this.store[key] || null; },
    setItem(key, value) { this.store[key] = String(value); },
    clear() { this.store = {}; }
};

global.mockToastCalls = [];

const bodyClassList = new Set();
global.documentBody = {
    classList: {
        add(...classes) { classes.forEach(cls => bodyClassList.add(cls)); },
        remove(...classes) { classes.forEach(cls => bodyClassList.delete(cls)); },
        contains(cls) { return bodyClassList.has(cls); }
    },
    appendChild(child) {
        this.children = this.children || [];
        this.children.push(child);
    }
};

// Elements registry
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

// Pre-create active step and elements
const stepStyle = createMockElement('ostep-style');
stepStyle.classList.add('active'); // make it active

const btnNext1 = createMockElement('btn-onboarding-next-1');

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

global.document = {
    body: global.documentBody,
    addEventListener(event, callback) {},
    getElementById(id) {
        return global.elements[id] || null;
    },
    querySelectorAll(selector) {
        if (selector === '.onboarding-step') {
            return [stepStyle];
        }
        return [];
    },
    querySelector(selector) {
        if (selector === '.onboarding-step.active') {
            return stepStyle;
        }
        return null;
    }
};

global.window = {
    onboardingData: {
        name: '',
        style: '',
        color: '',
        brand: ''
    },
    addEventListener(event, callback) {}
};

// Evaluate app.js content
const runInGlobal = new Function(appJsContent);
runInGlobal();

// Test suite variables
let run = 0;
let passed = 0;

function assert(cond, msg) {
    run++;
    if (cond) {
        passed++;
        console.log(`[PASS] ${msg}`);
    } else {
        console.error(`[FAIL] ${msg}`);
    }
}

console.log("==================================================");
console.log("   CHALLENGER SIGNATURE COMPATIBILITY TESTS");
console.log("==================================================\n");

// --- TEST CASE 1: Standard Signature ---
console.log("Running Case 1: Standard Signature (event, type, value)");
// Reset state
styleOptions[0].classList.remove('selected');
styleOptions[1].classList.remove('selected');
global.window.onboardingData.style = '';
btnNext1.disabled = true;

const mockEvent = {
    currentTarget: styleOptions[0]
};

global.window.selectOnboardingOption(mockEvent, 'style', 'Quiet Luxury');

assert(global.window.onboardingData.style === 'Quiet Luxury', "onboardingData.style should be updated to 'Quiet Luxury'");
assert(styleOptions[0].classList.contains('selected'), "styleOptions[0] should be selected");
assert(!styleOptions[1].classList.contains('selected'), "styleOptions[1] should not be selected");
assert(btnNext1.disabled === false, "Next button should be enabled");


// --- TEST CASE 2: Legacy Signature (string, string) ---
console.log("\nRunning Case 2: Legacy Signature (type, value)");
// Reset state
styleOptions[0].classList.remove('selected');
styleOptions[1].classList.remove('selected');
global.window.onboardingData.style = '';
btnNext1.disabled = true;
global.event = null; // No global event

global.window.selectOnboardingOption('style', 'Inner Fashion');

assert(global.window.onboardingData.style === 'Inner Fashion', "onboardingData.style should be updated to 'Inner Fashion'");
assert(!styleOptions[0].classList.contains('selected'), "styleOptions[0] should not be selected");
assert(styleOptions[1].classList.contains('selected'), "styleOptions[1] should be selected");
assert(btnNext1.disabled === false, "Next button should be enabled");


// --- TEST CASE 3: Legacy Signature with Global Event ---
console.log("\nRunning Case 3: Legacy Signature (type, value) with Global Event");
// Reset state
styleOptions[0].classList.remove('selected');
styleOptions[1].classList.remove('selected');
global.window.onboardingData.style = '';
btnNext1.disabled = true;

// Mock a global event
global.event = {
    currentTarget: styleOptions[0]
};

global.window.selectOnboardingOption('style', 'Quiet Luxury');

assert(global.window.onboardingData.style === 'Quiet Luxury', "onboardingData.style should be updated to 'Quiet Luxury'");
assert(styleOptions[0].classList.contains('selected'), "styleOptions[0] should be selected via currentTarget of global event");
assert(!styleOptions[1].classList.contains('selected'), "styleOptions[1] should not be selected");
assert(btnNext1.disabled === false, "Next button should be enabled");


// --- TEST CASE 4: Edge Case - No Active Step ---
console.log("\nRunning Case 4: No Active Step");
// Remove active class
stepStyle.classList.remove('active');
global.document.querySelector = (sel) => null; // return null for active step

styleOptions[0].classList.remove('selected');
global.window.onboardingData.style = '';

global.window.selectOnboardingOption('style', 'Quiet Luxury');

assert(global.window.onboardingData.style === '', "onboardingData.style should not be updated when no active step");
assert(!styleOptions[0].classList.contains('selected'), "styleOptions[0] should not be selected");

console.log("\n==================================================");
console.log(`TEST SUMMARY: ${passed} / ${run} PASSED`);
console.log("==================================================\n");

if (passed === run) {
    process.exit(0);
} else {
    process.exit(1);
}
