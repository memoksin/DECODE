'use strict';

/*
  DECODE (DEC-70): the server side of an eye-tracking session inside a meeting.

  The Interviewer (presenter) starts a session for one Developer. After consent the Developer's browser gets
  permission to upload one video file (MiroTalk's /recSync, DEC-82). When reading is over, the list of screen
  events is saved next to the video and the analysis runs (src/analysis/analyze_session.py). Then the
  report goes to the Interviewer and the video is deleted, as the consent text says.

  A video never outlives that promise: at the latest 90 minutes after its analysis ended it is deleted. Without
  an analysis the 90 minutes start when the recording ends. An analysis that waits or runs keeps its video, but
  is aborted after 12 hours. A marker file next to the video keeps this rule over a restart.
  TEMPORARY: the "team recording" option (keeps the team's own test videos) must be removed before release.
  The same development servers offer "analysis off" for one session: it saves the battery in a demo.

  Server.js creates one DecodeSessions object and passes the socket events to it. Everything about a person
  (name, role, room) comes from the server's own data, never from the message.

  Settings (environment variables):
    DECODE_ANALYSIS=false     only record; the analysis is started by hand
    DECODE_PYTHON             Python with the analysis packages; default: src/analysis/.venv
    DECODE_CHROME             Chrome or Edge, to print the report as PDF; default: the usual places
    EMAIL_HOST, EMAIL_PORT, EMAIL_USERNAME, EMAIL_PASSWORD, EMAIL_FROM    MiroTalk's own mail settings;
                              DECODE_MAIL_FILE overrides these for the demo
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
const RETENTION_MS = 90 * 60 * 1000; // the consent text promises this (src/web/consent.js)
const ANALYSIS_LIMIT_MS = 12 * 60 * 60 * 1000; // a hung analysis must not keep a face video forever
const DELETE_RETRY_MS = 60 * 1000;
const MARKER_SUFFIX = '.retention.json'; // video.webm -> video.webm.retention.json
const CHROME_PATHS = [
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
];

/** Use the gaze-nc environment unless the operator supplied an interpreter. */
function analysisPython() {
    if (process.env.DECODE_PYTHON) return process.env.DECODE_PYTHON;
    const inside = process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python';
    return path.join(REPO, 'src/analysis/.venv', inside);
}

/** Runs the analysis. Resolves when the result and the report are next to the video. The signal stops it. */
function analyseVideo(videoPath, { signal } = {}) {
    const script = path.join(REPO, 'src/analysis/analyze_session.py');
    const env = { ...process.env, PYTHONIOENCODING: 'utf-8' };
    return runProgram(analysisPython(), [script, videoPath], { env, maxBuffer: 1e8, signal });
}

/**
 * Writes the retention marker of a video. Written aside and renamed: a crash must not leave half a marker,
 * because a broken one is ignored.
 *
 * @param {string} videoPath
 * @param {{finished: boolean, delete_at: ?number, limit_pending: (boolean|undefined)}} marker delete_at is in
 *     ms since 1970; null: no time set. limit_pending: the time is still to come, so a restart must set it.
 *     A finished team recording has neither and stays.
 */
function writeMarker(videoPath, marker) {
    const markerPath = videoPath + MARKER_SUFFIX;
    fs.mkdirSync(path.dirname(markerPath), { recursive: true });
    fs.writeFileSync(`${markerPath}.tmp`, JSON.stringify(marker));
    fs.renameSync(`${markerPath}.tmp`, markerPath);
}

/** Prints the HTML report as a PDF. Never attach HTML or a stale PDF. */
async function printReport(htmlPath) {
    const chrome = process.env.DECODE_CHROME || CHROME_PATHS.find((candidate) => fs.existsSync(candidate));
    if (!chrome) throw new Error('Missing PDF renderer');
    if (!fs.statSync(htmlPath).size) throw new Error('Empty report');
    const pdfPath = htmlPath.replace(/\.html$/, '.pdf');
    if (fs.existsSync(pdfPath)) throw new Error('PDF already exists');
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
    const pdf = fs.readFileSync(pdfPath);
    if (!pdf.subarray(0, 5).equals(Buffer.from('%PDF-')) || !pdf.subarray(-256).includes('%%EOF')) {
        throw new Error('Invalid PDF');
    }
    return pdfPath;
}

function validAddress(value) {
    if (typeof value !== 'string' || value.length > 254 || /\s/.test(value) || !Validator.isValidEmail(value)) return false;
    const [local, domain] = value.split('@');
    return local.length <= 64 && !local.startsWith('.') && !local.endsWith('.') && !value.includes('..') &&
        domain.split('.').every((part) => part.length <= 63 && !part.startsWith('-') && !part.endsWith('-'));
}

/** Only the demo launcher selects a private Gmail file. Tests use an explicit local SMTP host. */
function mailSettings(env) {
    if (env.DECODE_MAIL_FILE) {
        try {
            const { name, address, password } = JSON.parse(fs.readFileSync(env.DECODE_MAIL_FILE, 'utf8'));
            if (!validAddress(address) || !/@gmail\.com$/i.test(address) || typeof password !== 'string' ||
                !/^[a-zA-Z0-9]{16}$/.test(password.replace(/ /g, '')) ||
                typeof name !== 'string' || !name.trim() || /[\r\n]/.test(name)) return null;
            return {
                host: 'smtp.gmail.com', port: 465, secure: true,
                auth: { user: address, pass: password.replace(/ /g, '') },
                from: { name, address },
            };
        } catch {
            return null;
        }
    }
    const { EMAIL_HOST: host, EMAIL_USERNAME: user, EMAIL_PASSWORD: pass } = env;
    const port = Number(env.EMAIL_PORT || 587);
    const from = env.EMAIL_FROM || user;
    if (!host?.trim() || !validAddress(from) || !Number.isInteger(port) || port < 1 || port > 65535 ||
        (user && !pass) || (host === 'smtp.gmail.com' && !user)) return null;
    return { host, port, secure: port === 465, requireTLS: Boolean(user) && port !== 465,
        auth: user ? { user, pass } : undefined, from };
}

/** A resolved SMTP transaction must include the single intended recipient. */
async function emailReport({ from, ...settings }, address, reportPath) {
    const transport = nodemailer.createTransport(settings);
    const info = await transport.sendMail({
        from,
        to: address,
        subject: 'DECODE: classification report',
        text: 'The classification report of your interview is attached.\n\nExtra insight only. Not a hiring decision.',
        attachments: [{ filename: 'report.pdf', path: reportPath, contentType: 'application/pdf' }],
    });
    if (info.accepted?.length !== 1 || info.accepted[0] !== address || info.rejected?.length) {
        throw new Error('SMTP acceptance not confirmed');
    }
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
     * @param {boolean} [options.allowTeamRecording] Development only: a session may keep its video or skip the analysis.
     * @param {(room) => string} [options.shareUrl] Link of a meeting for the Developer; empty when it has none.
     */
    constructor({
        recDir,
        canRecord,
        issueUpload,
        isPresenter,
        log,
        steps = {},
        allowTeamRecording = false,
        shareUrl = () => '',
    }) {
        Object.assign(this, { recDir, canRecord, issueUpload, isPresenter, log, allowTeamRecording, shareUrl });
        const mail = mailSettings(process.env);
        this.steps = { analyse: analyseVideo, print: printReport, email: emailReport.bind(null, mail), ...steps };
        this.canAnalyse = process.env.DECODE_ANALYSIS !== 'false';
        this.canEmail = this.canAnalyse && Boolean(mail);
        this.sessions = new Map(); // room id -> latest session of the room
        this.closedFiles = new Set(); // videos that take no more parts
        this.timers = new Map(); // video path -> the timer that will delete it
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
        // The Interviewer's page was reloaded: it has a new id. Another presenter only looks.
        if (session && !room.getPeer(session.interviewerId)) session.interviewerId = peer.id;
        const { canAnalyse, canEmail, allowTeamRecording: canRecordTeam } = this;
        return {
            developers,
            canAnalyse,
            canEmail,
            canRecordTeam,
            shareUrl: this.shareUrl(room),
            session: session ? this.describe(session) : null,
        };
    }

    /** Invites a Developer. Nothing is recorded before they accept. */
    start(room, peer, { developerId, code, email, teamRecording, skipAnalysis } = {}) {
        this.requirePresenter(room, peer);
        const isTeamRecording = teamRecording === true;
        if (isTeamRecording && !this.allowTeamRecording) {
            throw new Error('Team recordings are only possible on a development server.');
        }
        if (skipAnalysis === true && !this.allowTeamRecording) {
            throw new Error('The analysis can only be switched off on a development server.');
        }
        if (!this.canRecord) throw new Error('Recording is switched off on this server.');
        if (!CODES.includes(code)) throw new Error('Choose one of the two codes.');
        const developer = room.getPeer(developerId);
        if (!developer || developer.id === peer.id || developer.peer_lobby === true) {
            throw new Error('This Developer is not in the meeting.');
        }
        if (RUNNING_STAGES.includes(this.sessions.get(room.id)?.stage))
            throw new Error('A session is already running.');
        if ((this.canEmail || email) && !validAddress(email)) throw new Error('This e-mail address is not valid.');
        const session = {
            room,
            interviewerId: peer.id,
            developerId: developer.id,
            developer: developer.peer_name,
            code,
            email: (this.canEmail && skipAnalysis !== true && email) || '',
            emailed: false,
            fileName: null,
            stage: 'invited',
            teamRecording: isTeamRecording,
            willAnalyse: this.canAnalyse && skipAnalysis !== true,
        };
        this.sessions.set(room.id, session);
        const invite = isTeamRecording ? { code, teamRecording: true } : { code };
        room.sendTo(developer.id, 'decodeInvite', invite);
        return this.describe(session);
    }

    /** Stops a running session and deletes its video. */
    stop(room, peer) {
        this.requirePresenter(room, peer);
        this.cancel(room, 'stopped');
    }

    /** The Interviewer is gone (DecodeRooms.js): nothing more may be recorded. It does not start again by itself. */
    interrupt(room) {
        this.cancel(room, 'interrupted');
    }

    /** Ends a running session on both sides. */
    cancel(room, stage) {
        const session = this.sessions.get(room.id);
        if (!RUNNING_STAGES.includes(session?.stage)) return;
        room.sendTo(session.developerId, 'decodeStop', { reason: stage });
        this.discard(session, stage);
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
        // Before the first part arrives: a server that crashes during the recording must find a trace.
        writeMarker(path.resolve(this.recDir, upload.fileName), { finished: false, delete_at: null });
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
        const description = {
            ...recording,
            developer: session.developer,
            room: room.id,
            code: session.code,
            team_recording: session.teamRecording || undefined, // left out of the JSON for a normal session
        };
        fs.writeFileSync(videoPath.replace(/\.webm$/, '.json'), JSON.stringify(description, null, 2));
        writeMarker(videoPath, { finished: true, delete_at: null, limit_pending: !session.teamRecording });
        if (!session.willAnalyse) this.startRetention(session, videoPath);
        this.setStage(session, session.willAnalyse ? 'analysing' : 'not_analysed');
        if (session.willAnalyse) this.queue = this.queue.then(() => this.analyse(session, videoPath));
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

    // ---------- retention ----------

    /** Runs one task later for this video. It replaces the task that was waiting for the same video. */
    schedule(videoPath, delayMs, task) {
        clearTimeout(this.timers.get(videoPath));
        const timer = setTimeout(task, delayMs);
        timer.unref();
        this.timers.set(videoPath, timer);
    }

    /** No analysis will delete this video any more: the 90 minutes start now. A team recording stays. */
    startRetention(session, videoPath) {
        if (session.teamRecording) return;
        this.deleteAfter(videoPath, RETENTION_MS, () => this.showExpired(session));
    }

    /** Deletes the video after a delay. The marker holds the time, so a restart does not extend it. */
    deleteAfter(videoPath, delayMs, onDeleted) {
        this.schedule(videoPath, delayMs, () => this.expire(videoPath, onDeleted));
        try {
            writeMarker(videoPath, { finished: true, delete_at: Date.now() + delayMs });
        } catch (error) {
            // Must not break the analysis queue. The timer above still deletes the video.
            this.log.warn('[DECODE] Marker not written', { video: videoPath, error: error.message });
        }
    }

    /** Deletes a video that must not stay. Tries again every minute until it is gone. */
    expire(videoPath, onDeleted = () => {}) {
        if (this.deleteRecording(videoPath)) onDeleted();
        else this.schedule(videoPath, DELETE_RETRY_MS, () => this.expire(videoPath, onDeleted));
    }

    /** Deletes the video, then its marker. False when one of them is still there. */
    deleteRecording(videoPath) {
        if (!this.deleteVideo(videoPath)) return false;
        try {
            fs.rmSync(videoPath + MARKER_SUFFIX, { force: true });
        } catch (error) {
            this.log.warn('[DECODE] Marker not deleted', { video: videoPath, error: error.message });
            return false;
        }
        clearTimeout(this.timers.get(videoPath));
        this.timers.delete(videoPath);
        return true;
    }

    /** Tells the Interviewer, unless the panel already shows a newer running session. */
    showExpired(session) {
        const latest = this.sessions.get(session.room.id);
        if (latest !== session && RUNNING_STAGES.includes(latest?.stage)) return;
        this.setStage(session, 'expired');
    }

    /** Called once when the server starts: applies the rule to the videos of the run before. */
    restoreVideos() {
        if (!fs.existsSync(this.recDir)) return;
        for (const name of fs.readdirSync(this.recDir)) {
            // The video is named by the marker's own file name, never by its content.
            if (name.endsWith(`.webm${MARKER_SUFFIX}`)) {
                this.restoreVideo(path.resolve(this.recDir, name.slice(0, -MARKER_SUFFIX.length)));
            }
        }
    }

    /** Deletes one marked video now or later. A broken marker is ignored. */
    restoreVideo(videoPath) {
        let marker;
        try {
            marker = JSON.parse(fs.readFileSync(videoPath + MARKER_SUFFIX, 'utf8'));
        } catch (error) {
            this.log.warn('[DECODE] Marker not readable', { video: videoPath, error: error.message });
            return;
        }
        if (marker?.finished === false) {
            this.expire(videoPath); // the recording can no longer be finished
            return;
        }
        if (marker?.finished !== true) return;
        if (marker.limit_pending === true) {
            this.deleteAfter(videoPath, RETENTION_MS); // the restart ended the analysis
            return;
        }
        // A finished team recording has no delete_at: it stays.
        if (!Number.isFinite(marker.delete_at)) return;
        // Never longer than the limit, also when the clock of the computer was set back.
        const remainingMs = Math.min(marker.delete_at - Date.now(), RETENTION_MS);
        if (remainingMs <= 0) this.expire(videoPath);
        else this.schedule(videoPath, remainingMs, () => this.expire(videoPath));
    }

    // ---------- analysis and report ----------

    /** Never throws: a failed analysis must not stop the ones that wait behind it. */
    async analyse(session, videoPath) {
        try {
            await this.analyseWithLimit(videoPath);
        } catch (error) {
            // The video stays for 90 minutes, so the analysis can be started again by hand.
            this.log.error('[DECODE] Analysis failed', { video: videoPath, error: error.stderr || error.message });
            this.startRetention(session, videoPath);
            this.setStage(session, 'analysis_failed');
            return;
        }
        const deleted = !session.teamRecording && this.deleteRecording(videoPath);
        if (!deleted && !session.teamRecording) this.deleteAfter(videoPath, DELETE_RETRY_MS);
        this.log.info('[DECODE] Analysis finished', { video: videoPath, deleted });
        const status = await this.deliver(session, videoPath.replace(/\.webm$/, '-report.html'));
        this.setStage(session, status);
    }

    /** Runs the analysis step. Aborts and rejects after 12 hours, also when the step never settles. */
    async analyseWithLimit(videoPath) {
        const controller = new AbortController();
        let timer;
        const timeLimit = new Promise((_resolve, reject) => {
            timer = setTimeout(() => {
                // Reject before the abort: a step that resolves on abort must not count as a success.
                reject(new Error('The analysis took longer than 12 hours.'));
                controller.abort();
            }, ANALYSIS_LIMIT_MS);
            timer.unref();
        });
        try {
            await Promise.race([this.steps.analyse(videoPath, { signal: controller.signal }), timeLimit]);
        } finally {
            clearTimeout(timer);
        }
    }

    /** Do not retry an uncertain SMTP transaction: the server may already have accepted it. */
    async deliver(session, htmlPath) {
        let reportPath;
        try {
            reportPath = await this.steps.print(htmlPath);
        } catch {
            this.log.error('[DECODE] PDF generation failed');
            return 'pdf_failed';
        }
        if (!session.email) return 'mail_unconfigured';
        try {
            await this.steps.email(session.email, reportPath);
            session.emailed = true;
            return 'reported';
        } catch {
            this.log.error('[DECODE] SMTP acceptance not confirmed');
            return 'smtp_failed';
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
        if (this.sessions.get(session.room.id) !== session) return;
        session.room.sendTo(session.interviewerId, 'decodeStatus', this.describe(session));
    }

    /** Ends a session without a result and deletes the video that was uploaded so far. */
    discard(session, stage) {
        this.setStage(session, stage);
        if (!session.fileName) return;
        this.closedFiles.add(session.fileName);
        const videoPath = this.videoPath(session);
        this.deleteVideo(videoPath);
        // The marker stays until this second delete: a restart in between still finds a late part.
        this.schedule(videoPath, LATE_UPLOAD_MS, () => this.expire(videoPath));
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
    describe({ developer, stage, email, emailed, teamRecording }) {
        const description = { developer, stage, email, emailed };
        return teamRecording ? { ...description, teamRecording: true } : description;
    }
}

module.exports = { DecodeSessions, mailSettings, validAddress };
