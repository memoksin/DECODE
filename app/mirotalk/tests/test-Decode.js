'use strict';

require('should');

const fs = require('fs');
const os = require('os');
const path = require('path');
const sinon = require('sinon');
const { DecodeSessions } = require('../../../src/server/Decode');

describe('test-Decode', () => {
    const interviewer = { id: 'interviewer', peer_name: 'Ada' };
    const developer = { id: 'developer', peer_name: 'Grace' };
    const request = { developerId: 'developer', code: 'A' };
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
                print: async (htmlPath) => htmlPath,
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
            { email: 'x' },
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
        emails.should.deepEqual([{ address: 'ada@example.com', reportPath: path.join(recDir, 'video-report.html') }]);
        lastStage().should.equal('reported');
        sent.at(-1).data.should.deepEqual({
            developer: 'Grace',
            stage: 'reported',
            email: 'ada@example.com',
            emailed: true,
            videoKept: false,
            earlier: false,
        });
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

    describe('when the video cannot be deleted', () => {
        let clock, locked;

        beforeEach(() => {
            clock = sinon.useFakeTimers({ toFake: ['setTimeout'] });
            locked = true;
            const deleteVideo = sessions.deleteVideo.bind(sessions);
            sessions.deleteVideo = (videoPath) => !locked && deleteVideo(videoPath);
        });

        afterEach(() => clock.restore());

        const lastStatus = () => sent.filter(({ event }) => event === 'decodeStatus').at(-1).data;

        it('tells the Interviewer after an analysis, tries again, and tells them when it worked', async () => {
            record();
            sessions.finish(room, developer, { recording });
            await sessions.queue;
            lastStatus().should.containEql({ stage: 'reported', videoKept: true });
            locked = false;
            clock.tick(10000);
            fs.existsSync(video()).should.equal(false);
            lastStatus().should.containEql({ stage: 'reported', videoKept: false });
        });

        it('does not say that a stopped or interrupted recording is deleted', () => {
            record();
            sessions.stop(room, interviewer);
            lastStatus().should.containEql({ stage: 'stopped', videoKept: true });
            clock.tick(10000);
            lastStatus().videoKept.should.equal(true);

            record();
            sessions.leave(room, 'developer');
            lastStatus().should.containEql({ stage: 'interrupted', videoKept: true });
        });
    });

    it('refuses a late "failed" from the Developer once the server has the whole recording', async () => {
        record();
        sessions.finish(room, developer, { recording });
        (() => sessions.reportStage(room, developer, { stage: 'failed' })).should.throw(/no running session/);
        await sessions.queue;
        lastStage().should.equal('reported');
    });

    it('marks the result of an earlier session while the next one is running', async () => {
        record();
        let finishAnalysis;
        analyse = () => new Promise((resolve) => (finishAnalysis = resolve));
        sessions.finish(room, developer, { recording });
        await new Promise(setImmediate);
        sessions.start(room, interviewer, request);
        sessions.reportStage(room, developer, { stage: 'reading' });
        sent.at(-1).data.should.containEql({ stage: 'reading', earlier: false });
        finishAnalysis();
        await sessions.queue;
        sent.at(-1).data.should.containEql({ stage: 'reported', earlier: true });
    });

    it('keeps the reading open when the Interviewer leaves, until a presenter ends it', () => {
        record();
        sessions.reportStage(room, developer, { stage: 'reading' });
        room.getPeers().delete('interviewer');
        sessions.leave(room, 'interviewer');
        sessions.sessions.get(room.id).stage.should.equal('reading');
        fs.existsSync(video()).should.equal(true);

        // MiroTalk makes the Developer the presenter meanwhile; the next steps must still go to the Interviewer
        sessions.isPresenter = () => true;
        sessions.getState(room, developer);
        const returned = { id: 'interviewer-2', peer_name: 'Ada' };
        room.getPeers().set(returned.id, returned);
        sessions.getState(room, returned).session.stage.should.equal('reading');
        sessions.endReading(room, returned);
        const status = sent.filter(({ event }) => event === 'decodeStatus').at(-1);
        status.id.should.equal('interviewer-2');
        status.data.stage.should.equal('checking');
    });
});
