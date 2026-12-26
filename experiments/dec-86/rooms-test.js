/*
  DEC-86: browser check of meetings that are opened with a button and shared with a link.

  Two headless Chromes, one for each person, in five meetings at the same time:
    share     the Developer joins with the link and sees the Interviewer's picture; a stranger's room is refused
    leave     the Interviewer leaves: everybody is out, the link is dead
    reload    the Interviewer reloads during a recording: it stops at once, the meeting goes on
    lost      the Interviewer does not come back: the meeting closes after 30 s
    relay     media only through coturn over TCP, as from another network (needs turnserver)

  Needs the same things as experiments/dec-70/session-test.js. Uses port 3072 and a temporary folder.
    NODE_PATH=<folder with playwright-core>/node_modules node experiments/dec-86/rooms-test.js [--shots folder]
*/
const { spawn } = require('child_process');
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { chromium } = require('playwright-core');
const { localAddress, turnSettings } = require('../../src/server/open');

const MIROTALK = path.join(__dirname, '../../app/mirotalk');
const PORT = 3072;
const URL = `http://localhost:${PORT}`;
const TURN_PORT = 3478;
const LIMIT_MS = 75 * 1000;
const shots = process.argv.includes('--shots') ? process.argv[process.argv.indexOf('--shots') + 1] : null;
const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'decode-rooms-'));
const browsers = [];

function check(condition, text) {
    console.log(`${condition ? 'ok  ' : 'FAIL'} ${text}`);
    if (!condition) process.exitCode = 1;
}

function startPrograms() {
    const secret = crypto.randomBytes(32).toString('hex');
    const settingsFile = path.join(folder, 'turnserver.conf');
    fs.writeFileSync(settingsFile, turnSettings({ address: localAddress(), secret, folder }), { mode: 0o600 });
    const log = fs.openSync(path.join(folder, 'server.log'), 'w');
    const turnLog = fs.openSync(path.join(folder, 'turn.log'), 'w');
    const env = {
        ...process.env,
        NODE_ENV: 'production',
        JWT_SECRET: crypto.randomBytes(32).toString('hex'),
        SERVER_LISTEN_PORT: PORT,
        SFU_ANNOUNCED_IP: localAddress(),
        SFU_MIN_PORT: 41000, // not the ports of a server that may be running
        SFU_MAX_PORT: 41100,
        SFU_NUM_WORKERS: 2,
        RECORDING_ENABLED: 'true',
        RECORDING_DIR: path.relative(path.join(MIROTALK, 'app/src'), folder), // never the real recordings
        STATS_ENABLED: 'false',
        CREATE_ROOM_RATE_LIMIT_MAX: '100', // all test meetings come from one address
        DECODE_ANALYSIS: 'false',
        DECODE_ONLY_OPENED: 'true',
        DECODE_PUBLIC_URL: URL,
        DECODE_TURN_URL: `turn:127.0.0.1:${TURN_PORT}?transport=tcp`,
        DECODE_TURN_SECRET: secret,
    };
    return [
        spawn(process.execPath, ['app/src/Server.js'], { cwd: MIROTALK, env, stdio: ['ignore', log, log] }),
        spawn('turnserver', ['-c', settingsFile], { stdio: ['ignore', turnLog, turnLog] }),
    ];
}

async function waitForServer() {
    for (let attempt = 0; attempt < 60; attempt++) {
        if (await fetch(URL).catch(() => null)) return;
        await new Promise((resolve) => setTimeout(resolve, 500));
    }
    throw new Error(`the server did not start, see ${folder}/server.log`);
}

async function openPerson({ relayOnly = false } = {}) {
    const args = ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'];
    const browser = await chromium.launch({ channel: 'chrome', headless: true, args });
    browsers.push(browser);
    const context = await browser.newContext({ viewport: { width: 1440, height: 810 } });
    if (relayOnly) {
        await context.addInitScript(() => {
            const Original = window.RTCPeerConnection;
            window.connections = [];
            window.RTCPeerConnection = class extends Original {
                constructor(settings, ...rest) {
                    super({ ...settings, iceTransportPolicy: 'relay' }, ...rest);
                    window.connections.push(this);
                }
            };
        });
    }
    const page = await context.newPage();
    page.setDefaultTimeout(30000);
    return page;
}

const joined = (page) =>
    page.waitForFunction(
        () => typeof rc !== 'undefined' && rc?.socket?.connected && rc._isConnected !== false && rc.producerTransport,
        null,
        {
            timeout: 45000,
        }
    );

/** The Interviewer opens a meeting with the button, joins it, and the Developer follows the link. */
async function meet(options) {
    const [interviewer, developer] = await Promise.all([openPerson(options), openPerson(options)]);
    await interviewer.goto(`${URL}/decode/open.html`);
    await interviewer.click('#open');
    await interviewer.waitForSelector('#opened:not([hidden])');
    const link = await interviewer.inputValue('#link');
    if (shots && !options) await interviewer.screenshot({ path: path.join(shots, 'open.png') });
    await interviewer.click('#join');
    await joined(interviewer);
    await developer.goto(link);
    await joined(developer);
    await interviewer.waitForSelector('#launcher');
    return { interviewer, developer, link };
}

/** Width of the other person's moving picture, once it plays. */
const seesVideo = (page) =>
    page
        .waitForFunction(
            () =>
                [...document.querySelectorAll('video')].some(
                    (v) =>
                        v.id &&
                        v.srcObject &&
                        !v.muted === false &&
                        v.videoWidth &&
                        v.currentTime > 1 &&
                        rc.consumers?.size
                ),
            null,
            { timeout: 30000 }
        )
        .then(() => true)
        .catch(() => false);

const isOut = (page, timeout) =>
    page
        .waitForFunction(
            () => !location.pathname.startsWith('/join/') || typeof rc === 'undefined' || !rc.socket.connected,
            null,
            { timeout }
        )
        .then(() => true)
        .catch(() => false);

async function startRecording({ interviewer, developer }) {
    await interviewer.click('#launcher');
    await interviewer.waitForSelector('#developer option:has-text("Developer")', { state: 'attached' });
    await interviewer.click('#start');
    const status = await interviewer.waitForSelector('#status:not([hidden])');
    if (!/Waiting/.test(await status.textContent())) throw new Error(`start: ${await status.textContent()}`);
    await developer.check('#agree');
    await developer.click('#accept');
    await developer.waitForSelector('#calibration-begin');
}

async function share() {
    const { interviewer, developer, link } = await meet();
    check(
        /^http:\/\/localhost:\d+\/join\/decode-[0-9a-f]{16}\?name=Developer&notify=0$/.test(link),
        'share: the link has no key'
    );
    check((await seesVideo(developer)) && (await seesVideo(interviewer)), 'share: both see each other');
    check(!(await developer.isVisible('#launcher')), 'share: the Developer is not the presenter');
    await interviewer.click('#launcher');
    await interviewer.waitForSelector('#link-row:not([hidden])');
    if (shots) await interviewer.screenshot({ path: path.join(shots, 'panel.png') });
    const strange = await developer.evaluate(() =>
        rc.socket.request('createRoom', { room_id: 'strangers' }).catch(String)
    );
    check(/not open/.test(strange), `share: a room that was not opened with the button is refused (${strange})`);
    const response = await fetch(`${URL}/decode/open`, {
        method: 'POST',
        headers: { 'x-forwarded-for': '203.0.113.5' },
    });
    check(response.status === 403, 'share: nobody can open a session through the tunnel');
}

async function leave() {
    const { interviewer, developer, link } = await meet();
    await interviewer.evaluate(() => rc.socket.request('exitRoom'));
    check(await isOut(developer, 10000), 'leave: the Developer is out at once');
    const response = await fetch(link);
    check(response.status === 404 && /not open/.test(await response.text()), 'leave: the link is dead');
}

async function reload() {
    const people = await meet();
    await startRecording(people);
    const { interviewer, developer } = people;
    interviewer.on('dialog', (dialog) => dialog.accept());
    await interviewer.reload();
    await developer.waitForSelector('#end-text:has-text("lost the connection")', { timeout: 10000 });
    check(true, 'reload: the recording stops at once');
    await joined(interviewer);
    await interviewer.waitForSelector('#launcher');
    await developer.waitForTimeout(35000);
    check(await developer.evaluate(() => rc.socket.connected), 'reload: the meeting goes on after 30 s');
}

async function lost() {
    const { interviewer, developer } = await meet();
    await interviewer.context().browser().close();
    await developer.waitForTimeout(20000);
    check(await developer.evaluate(() => rc.socket.connected), 'lost: the meeting waits');
    check(await isOut(developer, 25000), 'lost: it closes after 30 s');
}

async function relay() {
    const { interviewer, developer } = await meet({ relayOnly: true });
    check(
        (await seesVideo(developer)) && (await seesVideo(interviewer)),
        'relay: both see each other through the relay'
    );
    const kinds = await developer.evaluate(async () => {
        const found = [];
        for (const connection of window.connections) {
            const stats = [...(await connection.getStats()).values()];
            const pair = stats.find((entry) => entry.type === 'candidate-pair' && entry.nominated);
            const local = stats.find((entry) => entry.id === pair?.localCandidateId);
            if (local) found.push(`${local.candidateType}/${local.relayProtocol}`);
        }
        return found;
    });
    check(
        kinds.length > 0 && kinds.every((kind) => kind === 'relay/tcp'),
        `relay: media goes over ${kinds.join(', ')}`
    );
}

(async () => {
    const programs = startPrograms();
    try {
        await waitForServer();
        const only = process.env.ONLY?.split(',');
        const runs = Object.entries({ share, leave, reload, lost, relay }).filter(
            ([name]) => !only || only.includes(name)
        );
        const inTime = (run) =>
            Promise.race([run(), new Promise((_, reject) => setTimeout(reject, LIMIT_MS, new Error('took too long')))]);
        const results = await Promise.allSettled(runs.map(([, run]) => inTime(run)));
        results.forEach(
            ({ reason }, index) => reason && check(false, `${runs[index][0]}: ${reason.message.split('\n')[0]}`)
        );
        if (process.exitCode) console.log(`logs: ${folder}`);
    } finally {
        await Promise.race([
            Promise.all(browsers.map((browser) => browser.close().catch(() => {}))),
            new Promise((resolve) => setTimeout(resolve, 5000)), // a page with an open question does not close
        ]);
        for (const program of programs) program.kill();
    }
    if (!process.exitCode) fs.rmSync(folder, { recursive: true, force: true });
    process.exit(); // the time limits still wait
})();
