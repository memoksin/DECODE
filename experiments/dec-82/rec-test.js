// DEC-82: headless check that a browser recording is synced to the MiroTalk server.
// Run: npm i playwright-core; start app/mirotalk with RECORDING_ENABLED=true HOST_ONLY_RECORDING=false; node rec-test.js
// Uses Chrome's fake camera, so no window opens and no real camera is needed.
const { chromium } = require('playwright-core');

(async () => {
    const browser = await chromium.launch({
        channel: 'chrome',
        headless: true,
        args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--ignore-certificate-errors'],
    });
    const page = await (await browser.newContext({ ignoreHTTPSErrors: true })).newPage();
    page.on('console', (m) => /sync|upload|Recording|error/i.test(m.text()) && console.log('[page]', m.text()));
    await page.goto('https://localhost:3010/join?room=dec82test&name=Yiğit Developer&audio=0&video=1&screen=0&notify=0');
    await page.waitForFunction(() => typeof rc !== 'undefined' && rc && rc.recording && rc.recording.recSyncServerRecording !== undefined, null, { timeout: 30000 });
    await page.waitForTimeout(3000);
    await page.evaluate(() => {
        rc.recording.recSyncServerRecording = true;
        document.getElementById('recordingTypeSelect').value = 'camera';
        rc.startRecording();
    });
    await page.waitForTimeout(12000);
    const fileName = await page.evaluate(() => {
        rc.stopRecording();
        return rc.recServerFileName;
    });
    await page.waitForTimeout(5000);
    console.log('FILE', fileName);
    await browser.close();
})().catch((e) => {
    console.error(e);
    process.exit(1);
});
