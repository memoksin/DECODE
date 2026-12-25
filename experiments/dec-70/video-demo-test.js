// DEC-70: headless check of web/session.html. Needs playwright-core, Chrome, ffprobe and unzip.
//   node video-demo-test.js         with a running MiroTalk server (start command in docs/dec-70-video-demosu.md)
//   node video-demo-test.js file    the single file of build_standalone.py, opened from disk without a server
// The camera is a drawn canvas that is white in every even second, so the video shows its own clock.
// Checks: no camera before Accept or after Decline, the uploaded files, and the video clock against the JSON clock.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const FROM_FILE = process.argv[2] === 'file';
const SERVER_URL = `https://localhost:3010/decode/dec-70/session.html?room=dec70test${process.pid}&name=Test&read=5`;
const BUNDLE = path.join(__dirname, '../../local/dec-70/dec-70-session.zip');
const REC = path.join(__dirname, '../../app/mirotalk/app/rec');

/** Replaces the camera in every frame and reports each request for it. Sound goes to the browser's own check. */
function fakeCamera() {
    Element.prototype.requestFullscreen = async () => {};  // headless Chrome refuses full screen on every page
    const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async (constraints) => {
        if (constraints.audio) {
            const stream = await original(constraints);
            window.reportMicrophone();
            return stream;
        }
        window.reportCamera();
        const canvas = Object.assign(document.createElement('canvas'), { width: 640, height: 360 });
        const context = canvas.getContext('2d');
        setInterval(() => {
            const second = Math.floor((performance.timeOrigin + performance.now()) / 1000);
            context.fillStyle = second % 2 ? '#000' : '#fff';
            context.fillRect(0, 0, canvas.width, canvas.height);
        }, 5);
        return canvas.captureStream(30);
    };
}

/** Address of the page under test; the single file is unpacked to a temporary folder first. */
function pageUrl(folder) {
    if (!FROM_FILE) return SERVER_URL;
    execFileSync('unzip', ['-q', BUNDLE, '-d', folder]);
    return pathToFileURL(path.join(folder, 'decode-session.html')) + '?read=5';
}

/** Presses the download button and returns the path of the unpacked video; the JSON lies next to it. */
async function downloadRecording(page, folder) {
    const [download] = await Promise.all([page.waitForEvent('download'), page.locator('#download').click()]);
    const zip = path.join(folder, download.suggestedFilename());
    await download.saveAs(zip);
    execFileSync('unzip', ['-q', zip, '-d', folder]);
    return zip.replace(/\.zip$/, '.webm');
}

/** Median difference in ms between brightness flips in the video and full seconds on the JSON clock. */
function clockError(video, recorderStartEpoch, recordingStopped) {
    const output = execFileSync('ffprobe', ['-v', 'error', '-f', 'lavfi', '-i', `movie=${video},signalstats`,
        '-show_entries', 'frame=pts_time:frame_tags=lavfi.signalstats.YAVG', '-of', 'csv=p=0'], { encoding: 'utf8' });
    const frames = output.trim().split('\n').map((line) => line.split(',').map(Number));
    const errors = [];
    for (let i = 1; i < frames.length; i++) {
        if (frames[i][1] > 128 === frames[i - 1][1] > 128) continue;
        // The last video frame is taken as the moment the recorder stopped, as in analyze_video_demo.py.
        const epoch = recorderStartEpoch + recordingStopped + 1000 * (frames[i][0] - frames.at(-1)[0]);
        errors.push(epoch - 1000 * Math.round(epoch / 1000));
    }
    errors.sort((a, b) => a - b);
    const startError = 1000 * (frames.at(-1)[0] - frames[0][0]) - recordingStopped;
    return { startError, frames: frames.length, flips: errors.length, median: errors[errors.length >> 1], min: errors[0], max: errors.at(-1) };
}

(async () => {
    const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'dec70-'));
    const url = pageUrl(folder);
    const browser = await chromium.launch({ channel: 'chrome', headless: true,
        args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'] });
    try {
        const context = await browser.newContext({ ignoreHTTPSErrors: true, viewport: { width: 1536, height: 864 } });
        let cameraRequests = 0;
        await context.exposeFunction('reportCamera', () => { cameraRequests += 1; });
        let microphoneOpened = false;
        await context.exposeFunction('reportMicrophone', () => { microphoneOpened = true; });
        await context.addInitScript(fakeCamera);

        const declined = await context.newPage();
        await declined.goto(url);
        await declined.frameLocator('#consent').locator('#decline').click();
        await declined.waitForTimeout(2000);
        assert.equal(cameraRequests, 0, 'camera requested after Decline');
        assert.equal(await declined.locator('#room').count(), 0);
        await declined.close();

        const page = await context.newPage();
        page.on('console', (message) => message.type() === 'error' && console.log('[page]', message.text()));
        await page.goto(url);
        const consent = page.frameLocator('#consent');
        await consent.locator('#agree').check();
        await page.waitForTimeout(1000);
        assert.equal(cameraRequests, 0, 'camera requested before Accept');
        await consent.locator('#accept').click();
        await page.locator('#start').waitFor({ timeout: 40000 });
        await page.screenshot({ path: path.join(folder, 'start.png') });
        await page.locator('[name=name]').fill('Test');
        await page.locator('[name=glasses]').selectOption('none');
        await page.locator('[name=light]').selectOption('room light');
        await page.locator('#start button').click();
        await page.waitForFunction(() => /Finished|cannot/.test(document.getElementById('message').textContent), null, { timeout: 120000 });
        const recorderStartEpoch = await page.evaluate('performance.timeOrigin + recorderStart');
        const message = await page.locator('#message').textContent();
        console.log(message);
        assert.match(message, /Finished/);
        assert.equal(await page.locator('#room').count(), 0, 'room still open');

        assert.equal(microphoneOpened, false, 'microphone opened');

        const video = FROM_FILE ? await downloadRecording(page, folder) : path.join(REC, message.match(/Rec_\S+\.webm/)[0]);
        const session = JSON.parse(fs.readFileSync(video.replace(/\.webm$/, '.json'), 'utf8'));
        assert.equal(session.events.length, 17);
        assert.deepEqual(session.person, { name: 'Test', distance_cm: 60, glasses: 'none', light: 'room light' });
        assert.ok(video.includes(session.session_id));
        assert.ok(session.code.offset_ms - session.code.onset_ms >= 4990);
        const streams = execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', video], { encoding: 'utf8' });
        assert.equal(streams.trim(), 'video', 'the recording must hold no sound');
        console.log(video, folder);
        console.log('panel %', session.code.panel_pct, 'reading ms', session.code.onset_ms, session.code.offset_ms);
        console.log('clock error ms', clockError(video, recorderStartEpoch, session.recording_stopped_ms));
    } finally {
        await browser.close();
    }
})().catch((error) => {
    console.error(error);
    process.exit(1);
});
