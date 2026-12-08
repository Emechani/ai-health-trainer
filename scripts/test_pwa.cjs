const assert = require('node:assert/strict');
const {test} = require('node:test');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../main/static/main/pwa/pwa.js'), 'utf8');

function boot(installed = false) {
    const events = {};
    const button = {hidden: true, disabled: false, addEventListener(name, fn) {this[name] = fn;}};
    const status = {textContent: ''};
    const methods = {scrollIntoView() {this.scrolled = true;}, focus() {this.focused = true;}};
    const document = {currentScript: {dataset: {}}, querySelectorAll: () => [button],
        querySelector: () => status, getElementById: () => methods};
    vm.runInNewContext(source, {document, navigator: {},
        matchMedia: () => ({matches: installed, addEventListener() {}}),
        window: {isSecureContext: true, addEventListener(name, fn) {events[name] = fn;}}});
    return {button, status, methods, events};
}

test('install button remains visible without browser prompt support', async () => {
    const ui = boot();
    assert.equal(ui.button.hidden, false);
    await ui.button.click();
    assert.match(ui.status.textContent, /메뉴를 통해/);
    assert.equal(ui.methods.scrolled, true);
    assert.equal(ui.methods.focused, true);
});

for (const outcome of ['accepted', 'dismissed']) {
    test(`browser prompt handles ${outcome} without losing manual guidance`, async () => {
        const ui = boot();
        let calls = 0;
        ui.events.beforeinstallprompt({preventDefault() {}, async prompt() {calls++;},
            userChoice: Promise.resolve({outcome})});
        await ui.button.click();
        assert.equal(calls, 1);
        assert.equal(ui.button.hidden, false);
        assert.equal(ui.button.disabled, false);
        assert.match(ui.status.textContent, outcome === 'accepted' ? /요청했습니다/ : /취소했습니다/);
        await ui.button.click();
        assert.match(ui.status.textContent, /메뉴를 통해/);
    });
}

test('standalone app reports installed mode without prompting again', () => {
    const ui = boot(true);
    assert.equal(ui.button.hidden, false);
    assert.equal(ui.button.disabled, true);
    assert.equal(ui.button.textContent, '앱으로 실행 중');
});

test('prompt failure keeps the manual installation route usable', async () => {
    const ui = boot();
    ui.events.beforeinstallprompt({preventDefault() {}, async prompt() {throw Error('unavailable');}});
    await ui.button.click();
    assert.match(ui.status.textContent, /브라우저별 안내/);
    assert.equal(ui.button.disabled, false);
});
