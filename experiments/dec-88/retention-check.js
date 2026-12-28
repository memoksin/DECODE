/*
  DEC-88: what happens to the webcam video, compared with the consent text.

  Runs the real src/server/Decode.js with a fake room, a fake video file, no mail and no analysis. Nothing is
  recorded and only files in a new temporary folder are touched. It prints the behaviour; it does not judge it.
  The clock is simulated, so the 90-minute limit is checked without waiting.
  Run it again after a change in Decode.js and compare the output with docs/dec-88-kayit-protokolu.md.

  Run from any folder, no packages needed: node experiments/dec-88/retention-check.js
*/
'use strict';

const fs = require('fs');
const Module = require('module');
const os = require('os');
const path = require('path');
const { mock } = require('node:test');

// MiroTalk's packages are not needed here: no mail is sent, and no address is checked.
const loadModule = Module._load;
Module._load = function load(request, ...rest) {
    if (request === 'nodemailer') return {};
    if (request.endsWith('app/src/Validator')) return { isValidEmail: () => true };
    return loadModule.call(this, request, ...rest);
};
const { DecodeSessions } = require('../../src/server/Decode');

const INTERVIEWER = { id: 'interviewer', peer_name: 'I1' };
const MINUTE_MS = 60 * 1000;
const DEVELOPER = { id: 'developer', peer_name: 'K1' }; // a person code, as the protocol asks

function createSessions(recDir, analyse) {
    return new DecodeSessions({
        recDir,
        canRecord: true,
        issueUpload: () => ({ fileName: 'Rec_K1.webm', token: 'token' }),
        isPresenter: (_room, peer) => peer.id === INTERVIEWER.id,
        log: { info() {}, warn() {}, error() {} },
        steps: { analyse, print: async (htmlPath) => htmlPath, email: async () => {} },
        allowTeamRecording: true,
    });
}

/** One session in its own temporary folder, up to the reading of the code. */
function startReading(analyse, options) {
    const recDir = fs.mkdtempSync(path.join(os.tmpdir(), 'dec-88-'));
    const people = new Map([INTERVIEWER, DEVELOPER].map((person) => [person.id, person]));
    const room = {
        id: 'demo',
        getPeers: () => people,
        getPeer: (id) => people.get(id),
        getPeersCount: () => people.size,
        sendTo() {},
    };
    const sessions = createSessions(recDir, analyse);
    sessions.start(room, INTERVIEWER, { developerId: DEVELOPER.id, code: 'A', ...options });
    sessions.grantUpload(room, DEVELOPER);
    const video = path.join(recDir, 'Rec_K1.webm');
    fs.writeFileSync(video, 'not a real video');
    sessions.reportStage(room, DEVELOPER, { stage: 'reading' });
    return { recDir, room, sessions, video };
}

function finish({ room, sessions }) {
    sessions.finish(room, DEVELOPER, { recording: { events: [{ t_ms: 0, type: 'code_start' }] } });
    return sessions.queue;
}

const works = async () => {};
const fails = async () => {
    throw new Error('simulated analysis error');
};

/** The server starts again: a new object with the same folder, as Server.js does. */
function restart({ recDir, sessions }) {
    for (const timer of sessions.timers.values()) clearTimeout(timer);
    createSessions(recDir, works).restoreVideos();
}

/** Name of the case -> what is done with a session that is in the reading step, and its start options. */
const CASES = {
    'analysis succeeds': { act: finish },
    'analysis fails': { analyse: fails, act: finish },
    'analysis switched off': { act: finish, options: { skipAnalysis: true } },
    'Interviewer stops': { act: ({ room, sessions }) => sessions.stop(room, INTERVIEWER) },
    'Developer loses the connection': { act: ({ room, sessions }) => sessions.leave(room, DEVELOPER.id) },
    // DecodeRooms.js calls interrupt() for both ways of leaving
    'Interviewer leaves or is cut off': { act: ({ room, sessions }) => sessions.interrupt(room) },
    'server restarts while recording': { act: restart },
    'server restarts after a failure': {
        analyse: fails,
        act: async (session) => {
            await finish(session);
            restart(session);
        },
    },
    'team recording': { act: finish, options: { teamRecording: true } },
};

async function main() {
    mock.timers.enable({ apis: ['setTimeout', 'Date'] });
    console.log(`${'case'.padEnd(36)}${'at once'.padEnd(10)}${'89 min'.padEnd(10)}90 min`);
    for (const [name, { analyse = works, act, options }] of Object.entries(CASES)) {
        const session = startReading(analyse, options);
        await act(session);
        const videoState = () => (fs.existsSync(session.video) ? 'KEPT' : 'deleted').padEnd(10);
        const states = [videoState()];
        for (const minutes of [89, 1]) {
            mock.timers.tick(minutes * MINUTE_MS);
            states.push(videoState());
        }
        console.log(`${name.padEnd(36)}${states.join('')}`.trimEnd());
        fs.rmSync(session.recDir, { recursive: true, force: true });
    }
}

main();
