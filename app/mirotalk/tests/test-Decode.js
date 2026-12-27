'use strict';

const should = require('should');

const fs = require('fs');
const os = require('os');
const path = require('path');
const { DecodeSessions, mailSettings } = require('../../../src/server/Decode');

describe('test-Decode', () => {
    const interviewer = { id: 'interviewer', peer_name: 'Ada' };
    const developer = { id: 'developer', peer_name: 'Grace' };
    const request = { developerId: 'developer', code: 'A', email: 'ada@example.com' };
    const recording = { events: [{ t_ms: 0, type: 'code_start' }] };
    const log = { info() {}, warn() {}, error() {} };

    let room, sessions, sent, emails, recDir, analyse;

    beforeEach(() => {
        sent = [];
        emails = [];
        analyse = async () => {};
        recDir = fs.mkdtempSync(path.join(os.tmpdir(), 'decode-test-'));
        const peers = new Map([interviewer, developer].map((peer) => [peer.id, peer]));
        room = {
            id: 'room1',
            getPeers: () => peers,
            getPeer: (id) => peers.get(id),
            getPeersCount: () => peers.size,
            sendTo: (id, event, data) => sent.push({ id, event, data }),
        };
        sessions = new DecodeSessions({
            recDir,
            canRecord: true,
            issueUpload: () => ({ fileName: 'video.webm', token: 'token' }),
            isPresenter: (_room, peer) => peer.id === 'interviewer',
            log,
            steps: {
                analyse: (videoPath) => analyse(videoPath),
                print: async (htmlPath) => htmlPath.replace('.html', '.pdf'),
                email: async (address, reportPath) => emails.push({ address, reportPath }),
            },
        });
        sessions.canEmail = true;
    });

    afterEach(() => fs.rmSync(recDir, { recursive: true, force: true }));

    const video = () => path.join(recDir, 'video.webm');
    const lastStage = () => sent.filter(({ event }) => event === 'decodeStatus').at(-1).data.stage;

    /** A session whose video is on the server, just before the Developer's browser says it is finished. */
    function record(options = {}) {
        sessions.start(room, interviewer, { ...request, ...options });
        sessions.grantUpload(room, developer);
        fs.writeFileSync(video(), 'video');
    }

    it('rejects missing or incomplete sender settings without falling back to another account', () => {
        const smtp = { EMAIL_HOST: 'smtp.gmail.com', EMAIL_USERNAME: 'example@gmail.com' };
        should.equal(mailSettings({}), null);
        should.equal(mailSettings(smtp), null);
        const file = path.join(recDir, 'mail.json');
        const env = { DECODE_MAIL_FILE: file, EMAIL_HOST: '127.0.0.1', EMAIL_FROM: 'test@example.org' };
        should.equal(mailSettings(env), null);
        const password = 'x'.repeat(16);
        for (const name of ['First', 'Second']) {
            const address = name.toLowerCase() + '@gmail.com';
            fs.writeFileSync(file, JSON.stringify({ name, address, password }));
            const settings = mailSettings(env);
            settings.from.should.deepEqual({ name, address });
            settings.auth.user.should.equal(address);
            settings.secure.should.equal(true);
            settings.port.should.equal(465);
        }
    });

    it('lets only the presenter start, stop and look', () => {
        for (const action of ['start', 'stop', 'getState']) {
            (() => sessions[action](room, developer, request)).should.throw(/Only the Interviewer/);
        }
        sent.should.be.empty();
    });

    it('invites the chosen Developer and nobody else', () => {
        sessions.start(room, interviewer, request).stage.should.equal('invited');
        sent.should.deepEqual([{ id: 'developer', event: 'decodeInvite', data: { code: 'A' } }]);
        sessions.getState(room, interviewer).developers.should.deepEqual([{ id: 'developer', name: 'Grace' }]);
    });

    it('refuses a wrong person, code or address, and a second session', () => {
        for (const wrong of [
            { developerId: 'nobody' },
            { developerId: 'interviewer' },
            { code: 'Z' },
            { email: 'x' }, { email: '' }, { email: ['a@example.org'] }, { email: 'a..b@example.org' },
        ]) {
            (() => sessions.start(room, interviewer, { ...request, ...wrong })).should.throw();
        }
        sessions.start(room, interviewer, request);
        (() => sessions.start(room, interviewer, request)).should.throw(/already running/);
    });

    it('gives upload permission only after an invitation, and once', () => {
        (() => sessions.grantUpload(room, developer)).should.throw(/no running session/);
        sessions.start(room, interviewer, request);
        (() => sessions.grantUpload(room, interviewer)).should.throw(/no running session/);
        sessions.grantUpload(room, developer).fileName.should.equal('video.webm');
        (() => sessions.grantUpload(room, developer)).should.throw(/already started/);
    });

    it('gives no upload permission after the Developer declined', () => {
        sessions.start(room, interviewer, request);
        sessions.reportStage(room, developer, { stage: 'declined' });
        lastStage().should.equal('declined');
        (() => sessions.grantUpload(room, developer)).should.throw(/no running session/);
    });

    it('lets the Interviewer end the reading, only while the code is shown', () => {
        sessions.start(room, interviewer, request);
        sessions.endReading(room, interviewer);
        sent.filter(({ event }) => event === 'decodeEndReading').should.be.empty();
        sessions.reportStage(room, developer, { stage: 'reading' });
        (() => sessions.endReading(room, developer)).should.throw(/Only the Interviewer/);
        sessions.endReading(room, interviewer);
        sent.at(-1).should.deepEqual({ id: 'developer', event: 'decodeEndReading', data: {} });
        lastStage().should.equal('checking');
    });

    it('ignores steps that the Developer may not set', () => {
        sessions.start(room, interviewer, request);
        for (const stage of ['reported', 'analysing', 'toString']) sessions.reportStage(room, developer, { stage });
        sent.filter(({ event }) => event === 'decodeStatus').should.be.empty();
    });

    it('saves the events, analyses, sends the report and deletes the video', async () => {
        record({ email: 'ada@example.com' });
        let existed = null;
        analyse = async (videoPath) => (existed = fs.existsSync(videoPath));
        sessions.finish(room, developer, { recording });
        lastStage().should.equal('analysing');
        const saved = JSON.parse(fs.readFileSync(path.join(recDir, 'video.json'), 'utf8'));
        saved.developer.should.equal('Grace');
        await sessions.queue;
        existed.should.equal(true);
        fs.existsSync(video()).should.equal(false);
        emails.should.deepEqual([{ address: 'ada@example.com', reportPath: path.join(recDir, 'video-report.pdf') }]);
        lastStage().should.equal('reported');
        sent.at(-1).data.should.deepEqual({
            developer: 'Grace',
            stage: 'reported',
            email: 'ada@example.com',
            emailed: true,
        });
    });

    for (const [step, stage] of [['print', 'pdf_failed'], ['email', 'smtp_failed']]) {
        it('distinguishes ' + stage + ' from a successful delivery', async () => {
            sessions.steps[step] = async () => { throw new Error('test failure'); };
            record();
            sessions.finish(room, developer, { recording });
            await sessions.queue;
            lastStage().should.equal(stage);
            sessions.getState(room, interviewer).session.emailed.should.equal(false);
            emails.should.be.empty();
        });
    }

    it('keeps the PDF local without a mail configuration', async () => {
        sessions.canEmail = false;
        record({ email: '' });
        sessions.finish(room, developer, { recording });
        await sessions.queue;
        lastStage().should.equal('mail_unconfigured');
        emails.should.be.empty();
    });

    it('keeps the video when the analysis fails, and goes on with the next one', async () => {
        record();
        analyse = async () => {
            throw new Error('no face');
        };
        sessions.finish(room, developer, { recording });
        await sessions.queue;
        lastStage().should.equal('analysis_failed');
        fs.existsSync(video()).should.equal(true);
    });

    it('refuses to finish without a video or with a broken event list', () => {
        sessions.start(room, interviewer, request);
        (() => sessions.finish(room, developer, { recording })).should.throw(/not on the server/);
        sessions.grantUpload(room, developer);
        fs.writeFileSync(video(), 'video');
        (() => sessions.finish(room, developer, { recording: { events: 'x' } })).should.throw(/not valid/);
    });

    it('deletes the video when the session is stopped or the Developer leaves, and takes no more parts', () => {
        record();
        sessions.isClosed('video.webm').should.equal(false);
        sessions.stop(room, interviewer);
        lastStage().should.equal('stopped');
        fs.existsSync(video()).should.equal(false);
        sessions.isClosed('video.webm').should.equal(true);

        record();
        sessions.leave(room, 'developer');
        lastStage().should.equal('interrupted');
        fs.existsSync(video()).should.equal(false);
    });

    it('stops the recording on both sides when the Interviewer is gone, and only while one runs', () => {
        sessions.interrupt(room);
        sent.should.be.empty();
        record();
        sessions.interrupt(room);
        sent.filter(({ event }) => event === 'decodeStop').should.deepEqual([
            { id: 'developer', event: 'decodeStop', data: { reason: 'interrupted' } },
        ]);
        lastStage().should.equal('interrupted');
        fs.existsSync(video()).should.equal(false);
        sessions.isClosed('video.webm').should.equal(true);
    });

    it('sends the next steps to an Interviewer who reloaded the page', () => {
        sessions.start(room, interviewer, request);
        room.getPeers().delete('interviewer');
        const reloaded = { id: 'interviewer-2', peer_name: 'Ada' };
        room.getPeers().set(reloaded.id, reloaded);
        sessions.isPresenter = (_room, peer) => peer.id === 'interviewer-2';
        sessions.getState(room, reloaded).session.stage.should.equal('invited');
        sessions.reportStage(room, developer, { stage: 'reading' });
        sent.at(-1).id.should.equal('interviewer-2');
    });
});
