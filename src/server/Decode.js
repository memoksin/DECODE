'use strict';

/*
  DECODE (DEC-70): the server side of an eye-tracking session inside a meeting.

  The Interviewer (presenter) starts a session for one Developer. After consent the Developer's browser gets
  permission to upload one video file (MiroTalk's /recSync, DEC-82). When reading is over, the list of screen
  events is saved next to the video and the analysis runs (src/analysis/analyze_session.py). Then the
  report goes to the Interviewer and the video is deleted, as the consent text says.

  Server.js creates one DecodeSessions object and passes the socket events to it. Everything about a person
  (name, role, room) comes from the server's own data, never from the message.

  Settings (environment variables):
    DECODE_ANALYSIS=false     only record; the analysis is started by hand
    DECODE_PYTHON             Python with the analysis packages; default: src/analysis/.venv
    DECODE_CHROME             Chrome or Edge, to print the report as PDF; default: the usual places
    EMAIL_HOST, EMAIL_PORT, EMAIL_USERNAME, EMAIL_PASSWORD, EMAIL_FROM    MiroTalk's own mail settings;
                              without EMAIL_HOST no e-mail is sent and the report stays on the server
*/

const { execFile } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { pathToFileURL } = require('url');
const { promisify } = require('util');
const { createRequire } = require('node:module');
const requireMiroTalk = createRequire(path.resolve(__dirname, '../../app/mirotalk/package.json'));
const nodemailer = requireMiroTalk('nodemailer');
const Validator = requireMiroTalk('./app/src/Validator');

const runProgram = promisify(execFile);

const REPO = path.join(__dirname, '../..');
const CODES = ['A', 'B']; // the snippets of src/web/code.js
const RUNNING_STAGES = ['invited', 'calibrating', 'reading', 'checking'];
// Steps that the Developer's browser reports, and the step that the Interviewer sees.
const REPORTED_STAGES = { calibrating: 'calibrating', reading: 'reading', declined: 'declined', failed: 'interrupted' };
const MAX_EVENTS = 20000; // a session has about 60; every window change adds two
const LATE_UPLOAD_MS = 10000; // a part that was on its way when the session ended has arrived by then
const CHROME_PATHS = [
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
];

/** Python of the DEC-45 environment, which has the gaze model's packages. */
function analysisPython() {
    if (process.env.DECODE_PYTHON) return process.env.DECODE_PYTHON;
    const inside = process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python';
    const python = path.join(REPO, 'src/analysis/.venv', inside);
    const legacy = path.join(REPO, 'experiments/dec-45/.venv', inside);
    return !fs.existsSync(python) && fs.existsSync(legacy) ? legacy : python;
}

/** Runs the analysis. Resolves when the result and the report are next to the video. */
function analyseVideo(videoPath) {
    const script = path.join(REPO, 'src/analysis/analyze_session.py');
    const env = { ...process.env, PYTHONIOENCODING: 'utf-8' };
    return runProgram(analysisPython(), [script, videoPath], { env, maxBuffer: 1e8 });
}

/** Prints the HTML report as a PDF. Returns the file to send: the PDF, or the HTML when there is no Chrome. */
async function printReport(htmlPath) {
    const chrome = process.env.DECODE_CHROME || CHROME_PATHS.find((candidate) => fs.existsSync(candidate));
    if (!chrome) return htmlPath;
    const pdfPath = htmlPath.replace(/\.html$/, '.pdf');
    // Its own profile: a Chrome that is already open would take over the command and print nothing.
    const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'decode-chrome-'));
    try {
        const options = ['--headless=new', '--no-pdf-header-footer', `--user-data-dir=${profile}`];
        await runProgram(chrome, [...options, `--print-to-pdf=${pdfPath}`, pathToFileURL(htmlPath).href], {
            timeout: 60000,
        });
    } finally {
        fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
    }
    return fs.existsSync(pdfPath) ? pdfPath : htmlPath;
}

/** Sends the report as an attachment. */
function emailReport(address, reportPath) {
    const { EMAIL_HOST, EMAIL_PORT, EMAIL_USERNAME, EMAIL_PASSWORD, EMAIL_FROM } = process.env;
    const port = Number(EMAIL_PORT) || 587;
    const transport = nodemailer.createTransport({
        host: EMAIL_HOST,
        port,
        secure: port === 465,
        auth: EMAIL_USERNAME ? { user: EMAIL_USERNAME, pass: EMAIL_PASSWORD } : undefined,
    });
    return transport.sendMail({
        from: EMAIL_FROM || EMAIL_USERNAME,
        to: address,
        subject: 'DECODE: classification report',
        text: 'The classification report of your interview is attached.\n\nExtra insight only. Not a hiring decision.',
        attachments: [{ path: reportPath }],
    });
}

class DecodeSessions {
    /**
     * @param {object} options
     * @param {string} options.recDir Folder of the recordings.
     * @param {boolean} options.canRecord MiroTalk's server recording is on (RECORDING_ENABLED).
     * @param {(room, peer) => {fileName: string, token: string}} options.issueUpload Permission for one file.
     * @param {(room, peer) => boolean} options.isPresenter
     * @param {object} options.log
     * @param {object} [options.steps] Replaces analyse, print or email in tests.
     */
    constructor({ recDir, canRecord, issueUpload, isPresenter, log, steps = {} }) {
        Object.assign(this, { recDir, canRecord, issueUpload, isPresenter, log });
        this.steps = { analyse: analyseVideo, print: printReport, email: emailReport, ...steps };
        this.canAnalyse = process.env.DECODE_ANALYSIS !== 'false';
        this.canEmail = this.canAnalyse && Boolean(process.env.EMAIL_HOST);
        this.sessions = new Map(); // room id -> latest session of the room
        this.closedFiles = new Set(); // videos that take no more parts
        this.queue = Promise.resolve(); // one analysis at a time: each one uses the whole CPU
    }

    // ---------- from the Interviewer ----------

    /** What the panel shows when it opens. The caller also becomes the one who gets the next steps. */
    getState(room, peer) {
        this.requirePresenter(room, peer);
        const developers = [...room.getPeers().values()]
            .filter((other) => other.id !== peer.id && other.peer_lobby !== true)
            .map((other) => ({ id: other.id, name: other.peer_name }));
        const session = this.sessions.get(room.id);
        // The Interviewer's page was reloaded: it has a new id. Another presenter only looks. MiroTalk can make the
        // Developer the presenter while the Interviewer is away: the steps still wait for the Interviewer.
        const isDeveloper = session?.developerId === peer.id;
        if (session && !isDeveloper && !room.getPeer(session.interviewerId)) session.interviewerId = peer.id;
        const { canAnalyse, canEmail } = this;
        return { developers, canAnalyse, canEmail, session: session ? this.describe(session) : null };
    }

    /** Invites a Developer. Nothing is recorded before they accept. */
    start(room, peer, { developerId, code, email } = {}) {
        this.requirePresenter(room, peer);
        if (!this.canRecord) throw new Error('Recording is switched off on this server.');
        if (!CODES.includes(code)) throw new Error('Choose one of the two codes.');
        const developer = room.getPeer(developerId);
        if (!developer || developer.id === peer.id || developer.peer_lobby === true) {
            throw new Error('This Developer is not in the meeting.');
        }
        if (RUNNING_STAGES.includes(this.sessions.get(room.id)?.stage))
            throw new Error('A session is already running.');
        if (email && !Validator.isValidEmail(email)) throw new Error('This e-mail address is not valid.');
        const session = {
            room,
            interviewerId: peer.id,
            developerId: developer.id,
            developer: developer.peer_name,
            code,
            email: (this.canEmail && email) || '',
            emailed: false,
            fileName: null,
            videoKept: false, // true when the video should be gone but could not be deleted
            stage: 'invited',
        };
        this.sessions.set(room.id, session);
        room.sendTo(developer.id, 'decodeInvite', { code });
        return this.describe(session);
    }

    /** Stops a running session and deletes its video. */
    stop(room, peer) {
        this.requirePresenter(room, peer);
        const session = this.sessions.get(room.id);
        if (!RUNNING_STAGES.includes(session?.stage)) return;
        room.sendTo(session.developerId, 'decodeStop', {});
        this.discard(session, 'stopped');
    }

    /** Ends the reading. The Developer still looks at the last validation dots, then the analysis starts. */
    endReading(room, peer) {
        this.requirePresenter(room, peer);
        const session = this.sessions.get(room.id);
        if (session?.stage !== 'reading') return;
        this.setStage(session, 'checking');
        room.sendTo(session.developerId, 'decodeEndReading', {});
    }

    // ---------- from the Developer ----------

    /** The Developer accepted: permission to upload one video, once per session. */
    grantUpload(room, peer) {
        const session = this.sessionOf(room, peer);
        if (session.fileName) throw new Error('The recording has already started.');
        const upload = this.issueUpload(room, peer);
        session.fileName = upload.fileName;
        return upload;
    }

    reportStage(room, peer, { stage } = {}) {
        const session = this.sessionOf(room, peer);
        if (!Object.hasOwn(REPORTED_STAGES, stage)) return;
        const shownStage = REPORTED_STAGES[stage];
        if (RUNNING_STAGES.includes(shownStage)) this.setStage(session, shownStage);
        else this.discard(session, shownStage);
    }

    /** The whole video is on the server: saves the event list next to it and starts the analysis. */
    finish(room, peer, { recording } = {}) {
        const session = this.sessionOf(room, peer);
        const videoPath = this.videoPath(session);
        if (!videoPath || !fs.existsSync(videoPath)) throw new Error('The video is not on the server.');
        if (!Array.isArray(recording?.events) || recording.events.length > MAX_EVENTS) {
            throw new Error('The list of events is not valid.');
        }
        this.closedFiles.add(session.fileName);
        const description = { ...recording, developer: session.developer, room: room.id, code: session.code };
        fs.writeFileSync(videoPath.replace(/\.webm$/, '.json'), JSON.stringify(description, null, 2));
        this.setStage(session, this.canAnalyse ? 'analysing' : 'not_analysed');
        if (this.canAnalyse) this.queue = this.queue.then(() => this.analyse(session, videoPath));
        return { saved: true };
    }

    /** A person left or lost the connection. Without the Developer the recording cannot be finished. */
    leave(room, peerId) {
        const session = this.sessions.get(room?.id);
        if (session?.developerId === peerId && RUNNING_STAGES.includes(session.stage)) {
            this.discard(session, 'interrupted');
        }
        if (room?.getPeersCount() === 0) this.sessions.delete(room.id); // a running analysis goes on without it
    }

    // ---------- analysis and report ----------

    /** Never throws: a failed analysis must not stop the ones that wait behind it. */
    async analyse(session, videoPath) {
        try {
            await this.steps.analyse(videoPath);
        } catch (error) {
            // The video stays, so the analysis can be started again by hand.
            this.log.error('[DECODE] Analysis failed', { video: videoPath, error: error.stderr || error.message });
            this.setStage(session, 'analysis_failed');
            return;
        }
        this.removeVideo(session);
        this.log.info('[DECODE] Analysis finished', { video: videoPath, deleted: !session.videoKept });
        await this.deliver(session, videoPath.replace(/\.webm$/, '-report.html'));
        this.setStage(session, 'reported');
    }

    /** Prints the report and sends it. The HTML report stays on the server when one of them fails. */
    async deliver(session, htmlPath) {
        try {
            const reportPath = await this.steps.print(htmlPath);
            if (!session.email) return;
            await this.steps.email(session.email, reportPath);
            session.emailed = true;
        } catch (error) {
            this.log.error('[DECODE] Report was not delivered', { report: htmlPath, error: error.message });
        }
    }

    // ---------- shared ----------

    requirePresenter(room, peer) {
        if (!this.isPresenter(room, peer)) throw new Error('Only the Interviewer can do this.');
    }

    /** The running session of this Developer. */
    sessionOf(room, peer) {
        const session = this.sessions.get(room.id);
        if (session?.developerId !== peer.id || !RUNNING_STAGES.includes(session.stage)) {
            throw new Error('There is no running session.');
        }
        return session;
    }

    videoPath(session) {
        return session.fileName ? path.resolve(this.recDir, session.fileName) : null;
    }

    setStage(session, stage) {
        session.stage = stage;
        this.sendStatus(session);
    }

    /** Tells the Interviewer the step. An analysis can end while the next session of the room is running. */
    sendStatus(session) {
        const earlier = this.sessions.get(session.room.id) !== session;
        session.room.sendTo(session.interviewerId, 'decodeStatus', { ...this.describe(session), earlier });
    }

    /** Ends a session without a result and deletes the video that was uploaded so far. */
    discard(session, stage) {
        if (session.fileName) {
            this.closedFiles.add(session.fileName);
            this.removeVideo(session);
        }
        this.setStage(session, stage);
    }

    /** Deletes the video now and once more later: a part may be on its way, or another program has the file open. */
    removeVideo(session) {
        const videoPath = this.videoPath(session);
        session.videoKept = !this.deleteVideo(videoPath);
        const deleteAgain = () => {
            const videoKept = !this.deleteVideo(videoPath);
            if (videoKept === session.videoKept) return;
            session.videoKept = videoKept;
            this.sendStatus(session);
        };
        setTimeout(deleteAgain, LATE_UPLOAD_MS).unref();
    }

    /** False while a part is still being written (Windows); the second call then deletes the file. */
    deleteVideo(videoPath) {
        try {
            fs.rmSync(videoPath, { force: true });
            return true;
        } catch (error) {
            this.log.warn('[DECODE] Video not deleted', { video: videoPath, error: error.message });
            return false;
        }
    }

    /** MiroTalk's upload asks this before it appends a part: an ended session must not get its video back. */
    isClosed(fileName) {
        return this.closedFiles.has(fileName);
    }

    /** What the Interviewer may know: the step, never the result. */
    describe({ developer, stage, email, emailed, videoKept }) {
        return { developer, stage, email, emailed, videoKept };
    }
}

module.exports = { DecodeSessions };
