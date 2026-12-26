/*
  DEC-88: what happens to the webcam video, compared with the consent text.

  Runs the real src/server/Decode.js with a fake room, a fake video file, no mail and no analysis. Nothing is
  recorded and only files in a new temporary folder are touched. It prints the behaviour; it does not judge it.
  Run it again after a change in Decode.js and compare the output with docs/dec-88-kayit-protokolu.md.

  Run from any folder, no packages needed: node experiments/dec-88/retention-check.js
*/
'use strict';

const fs = require('fs');
const Module = require('module');
const os = require('os');
const path = require('path');

// MiroTalk's packages are not needed here: no mail is sent, and no address is checked.
const loadModule = Module._load;
Module._load = function load(request, ...rest) {
    if (request === 'nodemailer') return {};
    if (request.endsWith('app/src/Validator')) return { isValidEmail: () => true };
    return loadModule.call(this, request, ...rest);
};
const { DecodeSessions } = require('../../src/server/Decode');

const INTERVIEWER = { id: 'interviewer', peer_name: 'I1' };
const DEVELOPER = { id: 'developer', peer_name: 'K1' }; // a person code, as the protocol asks

/** One session in its own temporary folder, up to the reading of the code. */
function startReading(analyse) {
    const recDir = fs.mkdtempSync(path.join(os.tmpdir(), 'dec-88-'));
    const people = new Map([INTERVIEWER, DEVELOPER].map((person) => [person.id, person]));
    const room = {
        id: 'demo',
        getPeers: () => people,
        getPeer: (id) => people.get(id),
        getPeersCount: () => people.size,
        sendTo() {},
    };
    const sessions = new DecodeSessions({
        recDir,
        canRecord: true,
        issueUpload: () => ({ fileName: 'Rec_K1.webm', token: 'token' }),
        isPresenter: (_room, peer) => peer.id === INTERVIEWER.id,
        log: { info() {}, warn() {}, error() {} },
        steps: { analyse, print: async (htmlPath) => htmlPath, email: async () => {} },
    });
    sessions.start(room, INTERVIEWER, { developerId: DEVELOPER.id, code: 'A' });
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

/** Name of the case -> what is done with a session that is in the reading step. */
const CASES = {
    'analysis succeeds': [works, finish],
    'analysis fails': [fails, finish],
    'analysis switched off': [
        works,
        (session) => {
            session.sessions.canAnalyse = false;
            return finish(session);
        },
    ],
    'Interviewer stops': [works, ({ room, sessions }) => sessions.stop(room, INTERVIEWER)],
    'Developer loses the connection': [works, ({ room, sessions }) => sessions.leave(room, DEVELOPER.id)],
    'Interviewer loses the connection': [
        works,
        ({ room, sessions }) => {
            room.getPeers().delete(INTERVIEWER.id);
            sessions.leave(room, INTERVIEWER.id);
        },
    ],
    'server stops during the recording': [works, () => {}],
};

async function main() {
    for (const [name, [analyse, action]] of Object.entries(CASES)) {
        const session = startReading(analyse);
        await action(session);
        const video = fs.existsSync(session.video) ? 'KEPT' : 'deleted';
        const stage = session.sessions.sessions.get(session.room.id).stage;
        console.log(`${name.padEnd(36)} video ${video.padEnd(8)} stage ${stage}`);
        fs.rmSync(session.recDir, { recursive: true, force: true });
    }
}

main();
