'use strict';

require('should');

const fs = require('fs');
const os = require('os');
const path = require('path');
const { mock } = require('node:test');
const { DecodeSessions } = require('../../../src/server/Decode');

const MINUTE = 60 * 1000;

describe('test-DecodeRetention', () => {
    const interviewer = { id: 'interviewer', peer_name: 'Ada' };
    const developer = { id: 'developer', peer_name: 'Grace' };
    const recording = { events: [{ t_ms: 0, type: 'code_start' }] };
    const log = { info() {}, warn() {}, error() {} };

    let room, recDir, sent, analyse, emails;

    beforeEach(() => {
        mock.timers.enable({ apis: ['setTimeout', 'setInterval', 'Date'], now: 1_800_000_000_000 });
        recDir = fs.mkdtempSync(path.join(os.tmpdir(), 'decode-retention-'));
        sent = [];
        emails = [];
        analyse = async () => {};
        const peers = new Map([interviewer, developer].map((peer) => [peer.id, peer]));
        room = {
            id: 'room1',
            getPeers: () => peers,
            getPeer: (id) => peers.get(id),
            getPeersCount: () => peers.size,
            sendTo: (id, event, data) => sent.push({ id, event, data }),
        };
    });

    afterEach(() => {
        mock.timers.reset();
        fs.rmSync(recDir, { recursive: true, force: true });
    });

    function server(options = {}) {
        const sessions = new DecodeSessions({
            recDir,
            canRecord: true,
            issueUpload: () => ({ fileName: 'video.webm', token: 'token' }),
            isPresenter: (_room, peer) => peer.id === 'interviewer',
            log,
            steps: {
                analyse: (videoPath, options) => analyse(videoPath, options),
                print: async (htmlPath) => htmlPath,
                email: async (address) => emails.push(address),
            },
            ...options,
        });
        sessions.canEmail = true;
        return sessions;
    }

    const video = () => path.join(recDir, 'video.webm');
    const lastStage = () => sent.filter(({ event }) => event === 'decodeStatus').at(-1).data.stage;
    const settle = async () => {
        for (let turn = 0; turn < 10; turn++) await new Promise((resolve) => setImmediate(resolve));
    };

    function record(sessions, options = {}) {
        sessions.start(room, interviewer, { developerId: 'developer', code: 'A', email: 'ada@example.com', ...options });
        sessions.grantUpload(room, developer);
        fs.writeFileSync(video(), 'video');
    }

    function finish(sessions, options) {
        record(sessions, options);
        sessions.finish(room, developer, { recording });
    }

    const failingAnalysis = async () => {
        throw new Error('no face');
    };

    // ---------- 90 minutes ----------

    /** An analysis that ends only when the test calls the returned functions. */
    function pendingAnalysis() {
        const pending = {};
        analyse = (_videoPath, { signal }) =>
            new Promise((resolve, reject) => {
                Object.assign(pending, { resolve, reject, signal });
                signal.addEventListener('abort', () => reject(new Error('aborted')));
            });
        return pending;
    }

    function restartServer(minutesLater) {
        mock.timers.reset();
        const now = 1_800_000_000_000 + minutesLater * MINUTE;
        mock.timers.enable({ apis: ['setTimeout', 'setInterval', 'Date'], now });
        server().restoreVideos();
    }

    it('deletes the video of a failed analysis 90 minutes after the analysis ended, not earlier', async () => {
        const pending = pendingAnalysis();
        const sessions = server();
        finish(sessions);
        await settle();
        mock.timers.tick(200 * MINUTE); // longer than the limit: the running analysis keeps its video
        fs.existsSync(video()).should.equal(true);
        pending.signal.aborted.should.equal(false);
        pending.reject(new Error('no face'));
        await sessions.queue;
        lastStage().should.equal('analysis_failed');
        mock.timers.tick(90 * MINUTE - 1);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(1);
        fs.existsSync(video()).should.equal(false);
        lastStage().should.equal('expired');
    });

    it('counts from the end of the recording when the analysis is switched off', async () => {
        const sessions = server();
        sessions.canAnalyse = false;
        record(sessions);
        mock.timers.tick(60 * MINUTE);
        sessions.finish(room, developer, { recording });
        lastStage().should.equal('not_analysed');
        mock.timers.tick(89 * MINUTE);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(MINUTE);
        fs.existsSync(video()).should.equal(false);
        lastStage().should.equal('expired');
    });

    it('reports an analysis that takes longer than 90 minutes', async () => {
        const pending = pendingAnalysis();
        const sessions = server();
        finish(sessions);
        await settle();
        mock.timers.tick(240 * MINUTE);
        pending.resolve();
        await sessions.queue;
        lastStage().should.equal('reported');
        emails.should.deepEqual(['ada@example.com']);
        fs.existsSync(video()).should.equal(false);
    });

    it('keeps the video while its analysis waits in the queue', async () => {
        let releaseQueue;
        const sessions = server();
        sessions.queue = new Promise((resolve) => (releaseQueue = resolve));
        finish(sessions);
        mock.timers.tick(300 * MINUTE);
        fs.existsSync(video()).should.equal(true);
        releaseQueue();
        await sessions.queue;
        lastStage().should.equal('reported');
        fs.existsSync(video()).should.equal(false);
    });

    it('stops an analysis that hangs for 12 hours, so its video cannot stay forever', async () => {
        const pending = pendingAnalysis();
        const sessions = server();
        finish(sessions);
        await settle();
        mock.timers.tick(12 * 60 * MINUTE - 1);
        pending.signal.aborted.should.equal(false);
        mock.timers.tick(1);
        pending.signal.aborted.should.equal(true);
        await sessions.queue;
        lastStage().should.equal('analysis_failed');
        emails.should.be.empty();
        mock.timers.tick(90 * MINUTE);
        fs.existsSync(video()).should.equal(false);
    });

    it('counts the 12 hours from the start of the analysis, not from the recording', async () => {
        const pending = pendingAnalysis();
        let releaseQueue;
        const sessions = server();
        sessions.queue = new Promise((resolve) => (releaseQueue = resolve));
        finish(sessions);
        mock.timers.tick(13 * 60 * MINUTE);
        releaseQueue();
        await settle();
        pending.signal.aborted.should.equal(false);
        mock.timers.tick(12 * 60 * MINUTE - 1);
        pending.signal.aborted.should.equal(false);
        mock.timers.tick(1);
        pending.signal.aborted.should.equal(true);
        await sessions.queue;
    });

    it('still deletes at once after a successful analysis and then stays quiet', async () => {
        const sessions = server();
        finish(sessions);
        await sessions.queue;
        fs.existsSync(video()).should.equal(false);
        mock.timers.tick(91 * MINUTE);
        lastStage().should.equal('reported');
    });

    // ---------- server restart ----------

    it('keeps the limit after a restart', async () => {
        analyse = failingAnalysis;
        finish(server());
        await settle();
        mock.timers.reset();
        mock.timers.enable({ apis: ['setTimeout', 'setInterval', 'Date'], now: 1_800_000_000_000 + 30 * MINUTE });
        server().restoreVideos();
        mock.timers.tick(59 * MINUTE);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(MINUTE);
        fs.existsSync(video()).should.equal(false);
    });

    it('deletes at the restart what expired while the server was off', async () => {
        analyse = failingAnalysis;
        finish(server());
        await settle();
        mock.timers.reset();
        mock.timers.enable({ apis: ['setTimeout', 'setInterval', 'Date'], now: 1_800_000_000_000 + 200 * MINUTE });
        server().restoreVideos();
        fs.existsSync(video()).should.equal(false);
    });

    it('gives a video whose analysis the restart cut off 90 minutes, and a second restart adds nothing', async () => {
        pendingAnalysis();
        finish(server());
        await settle();
        restartServer(200);
        fs.existsSync(video()).should.equal(true);
        restartServer(260);
        mock.timers.tick(30 * MINUTE - 1);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(1);
        fs.existsSync(video()).should.equal(false);
    });

    it('deletes after one restart alone, 90 minutes later', async () => {
        pendingAnalysis();
        finish(server());
        await settle();
        restartServer(200);
        mock.timers.tick(90 * MINUTE - 1);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(1);
        fs.existsSync(video()).should.equal(false);
    });

    it('treats a video that waited in the queue at the restart in the same way', () => {
        const sessions = server();
        sessions.queue = new Promise(() => {});
        finish(sessions);
        restartServer(200);
        mock.timers.tick(90 * MINUTE - 1);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(1);
        fs.existsSync(video()).should.equal(false);
    });

    it('does not extend the limit when the server restarts after the 12-hour abort', async () => {
        pendingAnalysis();
        const sessions = server();
        finish(sessions);
        await settle();
        mock.timers.tick(12 * 60 * MINUTE);
        await sessions.queue;
        restartServer(12 * 60 + 30);
        mock.timers.tick(60 * MINUTE - 1);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(1);
        fs.existsSync(video()).should.equal(false);
    });

    it('keeps the meaning of markers that the version before wrote', () => {
        const now = 1_800_000_000_000;
        const markers = { team: null, normal: now + 10 * MINUTE };
        for (const [name, deleteAt] of Object.entries(markers)) {
            fs.writeFileSync(path.join(recDir, `${name}.webm`), 'video');
            const marker = JSON.stringify({ finished: true, delete_at: deleteAt });
            fs.writeFileSync(path.join(recDir, `${name}.webm.retention.json`), marker);
        }
        server().restoreVideos();
        mock.timers.tick(10 * MINUTE);
        fs.existsSync(path.join(recDir, 'normal.webm')).should.equal(false);
        mock.timers.tick(200 * MINUTE);
        fs.existsSync(path.join(recDir, 'team.webm')).should.equal(true);
    });

    it('counts from the failure, not from the recording, after a restart', async () => {
        const pending = pendingAnalysis();
        const sessions = server();
        finish(sessions);
        await settle();
        mock.timers.tick(200 * MINUTE);
        pending.reject(new Error('no face'));
        await sessions.queue;
        restartServer(230);
        mock.timers.tick(60 * MINUTE - 1);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(1);
        fs.existsSync(video()).should.equal(false);
    });

    it('keeps the limit of a session without analysis after a restart', () => {
        const sessions = server({ allowTeamRecording: true });
        finish(sessions, { skipAnalysis: true });
        lastStage().should.equal('not_analysed');
        const marker = JSON.parse(fs.readFileSync(`${video()}.retention.json`, 'utf8'));
        marker.delete_at.should.equal(1_800_000_000_000 + 90 * MINUTE);
        restartServer(30);
        mock.timers.tick(60 * MINUTE - 1);
        fs.existsSync(video()).should.equal(true);
        mock.timers.tick(1);
        fs.existsSync(video()).should.equal(false);
    });

    it('deletes at the restart a recording that never finished, a team recording too', () => {
        for (const options of [{}, { teamRecording: true }]) {
            record(server({ allowTeamRecording: true }), options);
            server().restoreVideos();
            fs.existsSync(video()).should.equal(false);
        }
    });

    it('never touches older videos that this rule did not create, or files outside the folder', () => {
        const outside = path.join(path.dirname(recDir), `${path.basename(recDir)}-outside.webm`);
        fs.writeFileSync(outside, 'video');
        try {
            fs.writeFileSync(path.join(recDir, 'old.webm'), 'video');
            fs.writeFileSync(path.join(recDir, 'old.json'), JSON.stringify({ events: [] }));
            fs.writeFileSync(path.join(recDir, 'broken.webm'), 'video');
            fs.writeFileSync(path.join(recDir, 'broken.webm.retention.json'), '{"delete_at":');
            fs.writeFileSync(
                path.join(recDir, 'x.webm.retention.json'),
                JSON.stringify({ video: `../${path.basename(outside)}`, delete_at: 1 })
            );
            server().restoreVideos();
            mock.timers.tick(200 * MINUTE);
            for (const kept of ['old.webm', 'old.json', 'broken.webm'])
                fs.existsSync(path.join(recDir, kept)).should.equal(true);
            fs.existsSync(outside).should.equal(true);
        } finally {
            fs.rmSync(outside, { force: true });
        }
    });

    it('takes the video from the name of the marker, never from its content', () => {
        const other = path.join(recDir, 'other.webm');
        fs.writeFileSync(other, 'video');
        record(server());
        const marker = `${video()}.retention.json`;
        const content = JSON.parse(fs.readFileSync(marker, 'utf8'));
        for (const key of Object.keys(content)) if (typeof content[key] === 'string') content[key] = 'other.webm';
        fs.writeFileSync(marker, JSON.stringify({ ...content, video: 'other.webm', file: 'other.webm' }));
        server().restoreVideos();
        fs.existsSync(other).should.equal(true);
    });

    it('tries again every minute when the video cannot be deleted, and keeps the marker until then', async () => {
        analyse = failingAnalysis;
        const sessions = server();
        finish(sessions);
        await settle();
        const deleteVideo = sessions.deleteVideo.bind(sessions);
        sessions.deleteVideo = () => false; // Windows: another program has the file open
        mock.timers.tick(90 * MINUTE);
        fs.existsSync(`${video()}.retention.json`).should.equal(true);
        sessions.deleteVideo = deleteVideo;
        mock.timers.tick(MINUTE);
        fs.existsSync(video()).should.equal(false);
        fs.existsSync(`${video()}.retention.json`).should.equal(false);
    });

    it('tries again after a minute when the video of a successful analysis cannot be deleted', async () => {
        const sessions = server();
        const deleteVideo = sessions.deleteVideo.bind(sessions);
        sessions.deleteVideo = () => false;
        finish(sessions);
        await sessions.queue;
        lastStage().should.equal('reported');
        fs.existsSync(video()).should.equal(true);
        sessions.deleteVideo = deleteVideo;
        mock.timers.tick(MINUTE);
        fs.readdirSync(recDir)
            .filter((name) => /\.webm$|\.retention\.json$/.test(name))
            .should.be.empty();
        lastStage().should.equal('reported');
    });

    it('sends nothing when the analysis ignores the 12-hour abort and finishes later', async () => {
        let complete;
        analyse = () => new Promise((resolve) => (complete = resolve));
        const sessions = server();
        finish(sessions);
        await settle();
        mock.timers.tick(12 * 60 * MINUTE);
        await sessions.queue; // the next analysis may start although this one never answered
        lastStage().should.equal('analysis_failed');
        mock.timers.tick(90 * MINUTE);
        fs.existsSync(video()).should.equal(false);
        lastStage().should.equal('expired');
        complete();
        await settle();
        lastStage().should.equal('expired');
        emails.should.be.empty();
    });

    it('writes no team mark for a normal recording', async () => {
        const sessions = server({ allowTeamRecording: true });
        finish(sessions);
        await sessions.queue;
        const saved = JSON.parse(fs.readFileSync(path.join(recDir, 'video.json'), 'utf8'));
        (saved.team_recording === undefined).should.equal(true);
    });

    // ---------- team recording ----------

    it('refuses a team recording unless the server allows it, whatever the browser sends', () => {
        const sessions = server();
        (() =>
            sessions.start(room, interviewer, {
                developerId: 'developer',
                code: 'A',
                teamRecording: true,
            })).should.throw(/development/);
        sent.should.be.empty();
        (sessions.getState(room, interviewer).canRecordTeam === true).should.equal(false);
        server({ allowTeamRecording: true }).getState(room, interviewer).canRecordTeam.should.equal(true);
    });

    it('accepts only a real true, and only from the Interviewer', () => {
        const sessions = server({ allowTeamRecording: true });
        const request = { developerId: 'developer', code: 'A', email: 'ada@example.com', teamRecording: true };
        (() => sessions.start(room, developer, request)).should.throw(/Only the Interviewer/);
        sessions.start(room, interviewer, { ...request, teamRecording: 'false' });
        sent.at(-1).data.should.deepEqual({ code: 'A' });
    });

    it('tells the Developer before consent, and keeps the video after the analysis and the limit', async () => {
        const sessions = server({ allowTeamRecording: true });
        finish(sessions, { teamRecording: true });
        sent[0].should.deepEqual({
            id: 'developer',
            event: 'decodeInvite',
            data: { code: 'A', teamRecording: true },
        });
        await sessions.queue;
        lastStage().should.equal('reported');
        sent.at(-1).data.teamRecording.should.equal(true);
        mock.timers.tick(200 * MINUTE);
        fs.existsSync(video()).should.equal(true);
        JSON.parse(fs.readFileSync(path.join(recDir, 'video.json'), 'utf8')).team_recording.should.equal(true);
        server().restoreVideos();
        mock.timers.tick(200 * MINUTE);
        fs.existsSync(video()).should.equal(true);
    });

    it('keeps a team recording whose analysis failed or was cut off by a restart', async () => {
        for (const end of ['failure', 'restart']) {
            const pending = pendingAnalysis();
            const sessions = server({ allowTeamRecording: true });
            finish(sessions, { teamRecording: true });
            await settle();
            if (end === 'failure') {
                pending.reject(new Error('no face'));
                await sessions.queue;
            }
            server().restoreVideos();
            mock.timers.tick(200 * MINUTE);
            fs.existsSync(video()).should.equal(true);
        }
    });

    it('deletes a team recording that was stopped, declined or interrupted', () => {
        const endings = [
            (sessions) => sessions.stop(room, interviewer),
            (sessions) => sessions.reportStage(room, developer, { stage: 'declined' }),
            (sessions) => sessions.leave(room, 'developer'),
        ];
        for (const end of endings) {
            const sessions = server({ allowTeamRecording: true });
            record(sessions, { teamRecording: true });
            end(sessions);
            fs.existsSync(video()).should.equal(false);
        }
    });
});
