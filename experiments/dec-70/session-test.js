/*
  DEC-70: end-to-end check of the DECODE session inside MiroTalk, with two people in one meeting.

  Starts the MiroTalk server of this repo, opens headless Chrome pages and runs two meetings at the same time, to save
  time. Each has an Interviewer and a Developer:
    1. the Developer declines            -> no video on the server
       the camera is lost               -> the session ends, both people are told
       the Interviewer stops the session -> the uploaded part is deleted
    2. a complete session                -> video and events on the server, or with --analyse the report by e-mail

  Needs: npm install in app/mirotalk, app/mirotalk/app/src/config.js, Chrome, and playwright-core
  (npm i playwright-core in any folder, then NODE_PATH=<that folder>/node_modules).

    node session-test.js [--analyse] [--camera face.mjpeg] [--shots folder]

  The camera is a video file, not Chrome's built-in test picture: that one stopped in 10 of 40 tries on an empty
  page, a file in 0 of 48 (docs/dec-70-mirotalk-entegrasyon.md). Each person has a browser of their own, and the
  Interviewer has no camera, to keep the load low.

  Without --camera the video is a moving grey bar: no face, so an analysis cannot succeed.
  No real e-mail is sent: a small mail server in this file receives the report.
*/
const { spawn } = require('child_process');
const fs = require('fs');
const net = require('net');
const path = require('path');
const { chromium } = require('playwright-core');

const MIROTALK = path.join(__dirname, '../../app/mirotalk');
const REC = path.join(__dirname, 'rec/videos'); // not app/rec: a new server deletes the unfinished videos there
const PORT = 3070; // not MiroTalk's 3010: a server of your own may be running
const MAIL_PORT = 3071;
const URL = `https://localhost:${PORT}`;
const ANALYSIS_MS = 60 * 60 * 1000;

const option = (name) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : null);
const analyse = process.argv.includes('--analyse');
const shots = option('--shots');

function check(condition, text) {
    console.log(`${condition ? 'ok  ' : 'FAIL'} ${text}`);
    if (!condition) process.exitCode = 1;
}

/** Writes a short video for the camera: a light bar that moves over a dark background (Y4M, not compressed). */
function writeTestCamera(file) {
    const [width, height, frames] = [640, 360, 60];
    const parts = [`YUV4MPEG2 W${width} H${height} F30:1 Ip A1:1 C420jpeg\n`];
    for (let frame = 0; frame < frames; frame++) {
        const row = Buffer.alloc(width, 60);
        row.fill(200, frame * 10, frame * 10 + 40);
        const colour = Buffer.alloc((width * height) / 2, 128);
        parts.push('FRAME\n', ...Array(height).fill(row), colour);
    }
    fs.writeFileSync(file, Buffer.concat(parts.map((part) => Buffer.from(part))));
}

/** Accepts mails and keeps them as text. Just enough SMTP for nodemailer. */
function startMailServer(mails) {
    return net
        .createServer((socket) => {
            let mail = null;
            socket.write('220 test\r\n');
            socket.on('error', () => {});
            socket.on('data', (data) => {
                const text = data.toString();
                if (mail !== null) {
                    mail += text;
                    if (!mail.endsWith('\r\n.\r\n')) return;
                    mails.push(mail);
                    mail = null;
                    socket.write('250 ok\r\n');
                } else if (/^DATA/i.test(text)) {
                    mail = '';
                    socket.write('354 go\r\n');
                } else if (/^QUIT/i.test(text)) {
                    socket.end('221 bye\r\n');
                } else {
                    socket.write('250 ok\r\n');
                }
            });
        })
        .listen(MAIL_PORT, '127.0.0.1');
}

function startServer() {
    const server = spawn(process.execPath, ['app/src/Server.js'], {
        cwd: MIROTALK,
        env: {
            ...process.env,
            JWT_SECRET: require('crypto').randomBytes(32).toString('hex'),
            SERVER_LISTEN_IP: '127.0.0.1',
            SERVER_LISTEN_PORT: PORT,
            PORT,
            SFU_ANNOUNCED_IP: '127.0.0.1',
            RECORDING_ENABLED: 'true',
            RECORDING_DIR: path.relative(path.join(MIROTALK, 'app/src'), REC),
            STATS_ENABLED: 'false',
            DECODE_ANALYSIS: String(analyse),
            EMAIL_HOST: '127.0.0.1',
            EMAIL_PORT: MAIL_PORT,
            EMAIL_USERNAME: '',
            EMAIL_FROM: 'decode@example.com',
        },
    });
    const logFile = fs.createWriteStream(path.join(__dirname, 'rec', 'server.log'));
    server.stdout.pipe(logFile);
    server.stderr.pipe(logFile);
    return server;
}

async function waitForServer() {
    process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0'; // MiroTalk's own test certificate
    for (let attempt = 0; attempt < 60; attempt++) {
        try {
            await fetch(URL);
            return;
        } catch {
            await new Promise((resolve) => setTimeout(resolve, 500));
        }
    }
    throw new Error('the server did not start, see rec/server.log');
}

/** Runs in the page: keeps why each camera track ended, to explain a failed camera check. */
function rememberTrackEnds() {
    window.trackEnds = {};
    const stop = MediaStreamTrack.prototype.stop;
    MediaStreamTrack.prototype.stop = function () {
        window.trackEnds[this.id] ??= new Error('stopped by').stack;
        return stop.call(this);
    };
    const { mediaDevices } = navigator;
    const getUserMedia = mediaDevices.getUserMedia.bind(mediaDevices);
    mediaDevices.getUserMedia = async (constraints) => {
        const stream = await getUserMedia(constraints);
        for (const track of stream.getTracks()) {
            window.lastTrack = track;
            track.addEventListener('ended', () => (window.trackEnds[track.id] ??= 'ended by the browser'));
        }
        return stream;
    };
}

async function join(openBrowser, room, name) {
    const browser = await openBrowser();
    const context = await browser.newContext({
        ignoreHTTPSErrors: true,
        viewport: { width: 1536, height: 864 },
    });
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    await page.addInitScript(rememberTrackEnds);
    page.on('pageerror', (error) => console.log(`[${room} ${name}] page error:`, error.message));
    page.on('console', (message) => /DECODE/.test(message.text()) && console.log(`[${room} ${name}]`, message.text()));
    await page.goto(
        `${URL}/join?room=${room}&name=${name}&audio=0&video=${name === 'Developer' ? 1 : 0}&screen=0&notify=0`,
        {
            timeout: 60000, // MiroTalk's page also loads files from the internet
        }
    );
    await page.waitForFunction(() => typeof rc !== 'undefined' && rc?.socket?.connected, null, { timeout: 45000 });
    await page.waitForTimeout(2500);
    return page;
}

async function shoot(page, name) {
    if (shots) await page.screenshot({ path: path.join(shots, name + '.png') });
}

function videos(room) {
    if (!fs.existsSync(REC)) return [];
    return fs.readdirSync(REC).filter((file) => file.startsWith(`Rec_${room}_`) && file.endsWith('.webm'));
}

async function start(interviewer, developer) {
    if (analyse) await interviewer.fill('#email', 'interviewer@example.com'); // hidden when no report is made
    await interviewer.click('#start');
    await developer.waitForSelector('#accept');
}

async function accept(developer) {
    await developer.check('#agree');
    await developer.click('#accept');
    await developer.waitForSelector('#calibration-begin', { timeout: 20000 });
    await developer.click('#calibration-begin');
    await developer.waitForSelector('#target');
}

const status = (page, text, timeout = 15000) => page.waitForSelector(`#status:has-text("${text}")`, { timeout });

/** Two people in one meeting, with the Interviewer's panel open. The first one to join is the presenter. */
async function meet(openBrowser, room) {
    const interviewer = await join(openBrowser, room, 'Interviewer');
    const developer = await join(openBrowser, room, 'Developer');
    check(await interviewer.isVisible('#launcher'), 'the Interviewer has the DECODE button');
    check(!(await developer.isVisible('#launcher')), 'the Developer does not have it');
    const refused = await developer.evaluate(() => rc.socket.request('decodeStart', {}).catch(String));
    check(/Only the Interviewer/.test(refused), 'the server refuses a start by the Developer');
    await interviewer.click('#launcher');
    await interviewer.waitForSelector('#developer option:has-text("Developer")', {
        state: 'attached',
    });
    return { interviewer, developer };
}

async function runCancelled(openBrowser) {
    const room = 'dec70cancel';
    const { interviewer, developer } = await meet(openBrowser, room);
    await shoot(interviewer, '1-interviewer-panel');
    await start(interviewer, developer);
    await shoot(developer, '2-consent');
    await developer.click('#decline');
    await status(interviewer, 'declined');
    check(videos(room).length === 0, 'declined: no video on the server');
    await developer.click('#end-close');

    await start(interviewer, developer);
    await accept(developer);
    await developer.waitForTimeout(5000);
    await developer.evaluate(() => window.lastTrack.dispatchEvent(new Event('ended')));
    await developer.waitForSelector('#end-text:has-text("camera was disconnected")');
    await status(interviewer, 'interrupted');
    check(true, 'camera lost: the session ends and both people are told');
    await developer.click('#end-close');

    await start(interviewer, developer);
    await accept(developer);
    await developer.waitForTimeout(9000);
    check(videos(room).length === 1, 'the video is uploaded while it is recorded');
    await shoot(interviewer, '3-interviewer-running');
    await shoot(developer, '4-calibration');
    await interviewer.click('#stop');
    await status(interviewer, 'Stopped');
    await developer.waitForSelector('#end-title:has-text("Analysis stopped")');
    await developer.waitForTimeout(11000); // the server deletes a second time, for parts that were on their way
    check(videos(room).length === 0, 'stopped: the video is deleted');
}

async function runComplete(openBrowser, mails) {
    const room = 'dec70full';
    const { interviewer, developer } = await meet(openBrowser, room);
    await start(interviewer, developer);
    await accept(developer);
    await developer.waitForSelector('#calibration-continue', { timeout: 60000 });
    await shoot(developer, '5-calibration-done');
    await developer.click('#calibration-continue');
    await developer.waitForSelector('#code-panel');
    await status(interviewer, 'reading the code');
    await developer.waitForTimeout(8000);
    await shoot(developer, '6-code');
    check(!(await developer.isVisible('#code-view button')), 'the Developer has no button to end the reading');
    await shoot(interviewer, '6-interviewer-reading');
    await interviewer.click('#end-analysis');
    await status(interviewer, 'last dots');
    await developer.waitForSelector('#end-title:has-text("Thank you")', {
        timeout: 60000,
    });
    await shoot(developer, '7-end');
    await developer.click('#end-close');
    const callCamera = await developer.evaluate(() => {
        const track = rc.localVideoStream.getVideoTracks()[0];
        return track.readyState === 'live' ? 'live' : String(window.trackEnds[track.id]);
    });
    check(callCamera === 'live', `the camera of the call still works (${callCamera})`);
    const [video] = videos(room);
    const recording = JSON.parse(fs.readFileSync(path.join(REC, video.replace('.webm', '.json')), 'utf8'));
    check(recording.screen.width > 0 && recording.camera.width > 0, 'the recording knows the screen and the camera');
    const dots = recording.events.filter(({ type }) => type === 'dot_end').length;
    check(dots === 17, `complete session: ${video}, ${dots} dots, ${fs.statSync(path.join(REC, video)).size} bytes`);

    if (!analyse) {
        await status(interviewer, 'analysis is switched off');
        for (const file of [video, video.replace('.webm', '.json'), `${video}.retention.json`])
            fs.rmSync(path.join(REC, file));
        return;
    }
    await status(interviewer, 'analysis has started');
    await shoot(interviewer, '8-interviewer-analysing');
    await interviewer.waitForSelector('#status:not(:has-text("analysis has started"))', { timeout: ANALYSIS_MS });
    const outcome = await interviewer.textContent('#status');
    check(/The report was sent to/.test(outcome), `the Interviewer reads: ${outcome}`);
    await shoot(interviewer, '9-interviewer-reported');
    check(mails.length === 1 && /report\.pdf/.test(mails[0]), 'the PDF report arrived by e-mail');
    check(videos(room).length === 0, 'the video is deleted after the analysis');
}

(async () => {
    fs.mkdirSync(REC, { recursive: true });
    if ([...videos('dec70cancel'), ...videos('dec70full')].length) throw new Error(`old test videos in ${REC}`);
    const mails = [];
    const mailServer = startMailServer(mails);
    const server = startServer();
    const browsers = [];
    try {
        await waitForServer();
        const testCamera = path.join(__dirname, 'rec', 'test-camera.y4m');
        if (!option('--camera')) writeTestCamera(testCamera);
        const camera = path.resolve(option('--camera') || testCamera);
        const fakeCamera = [
            '--use-fake-ui-for-media-stream',
            '--use-fake-device-for-media-stream',
            `--use-file-for-fake-video-capture=${camera}`,
        ];
        const openBrowser = async () => {
            const browser = await chromium.launch({ channel: 'chrome', headless: true, args: fakeCamera });
            browsers.push(browser);
            return browser;
        };
        await Promise.all([runCancelled(openBrowser), runComplete(openBrowser, mails)]);
    } catch (error) {
        const pages = browsers.flatMap((browser) => browser.contexts().flatMap((context) => context.pages()));
        for (const [index, page] of pages.entries()) {
            const file = path.join(__dirname, 'rec', `failed-${index}.png`);
            await page.screenshot({ path: file }).catch(() => {}); // the page itself may be the problem
            console.log('at the failure:', page.url(), file);
        }
        throw error;
    } finally {
        await Promise.race([
            Promise.all(browsers.map((browser) => browser.close())),
            new Promise((resolve) => setTimeout(resolve, 5000)), // Chrome sometimes closes without an answer
        ]);
        server.kill();
        mailServer.close();
    }
    process.exit(); // a browser without an answer would keep this program running
})().catch((error) => {
    console.error(error);
    process.exit(1);
});
