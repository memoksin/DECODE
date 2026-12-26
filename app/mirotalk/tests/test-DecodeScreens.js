'use strict';

// DECODE (DEC-86): what the Developer and the Interviewer read when a session does not end as planned.
// The screens of src/web run in jsdom. Camera, recorder, upload and socket are replaced: no device, no network.

require('should');

const path = require('path');
const { pathToFileURL } = require('url');
const { JSDOM } = require('jsdom');
const sinon = require('sinon');

const WEB = path.join(__dirname, '../../../src/web');
const FINAL_CHECK_MS = 15000; // longer than the last 4 dots

describe('test-DecodeScreens', () => {
    const handlers = {}; // what the screens do with each message of the server
    const answers = {}; // what the server answers to each request
    const originalGlobals = {};
    let clock, element, emitted, showImage;

    const socket = {
        on: (event, handler) => (handlers[event] = handler),
        emit: (event, data) => emitted.push({ event, data }),
        request: (event) => answers[event](),
    };

    /** A camera and a recorder that start and stop but record nothing. */
    function fakeCamera(window) {
        const track = { label: 'fake', getSettings: () => ({}), addEventListener() {}, stop() {} };
        const stream = { getTracks: () => [track], getVideoTracks: () => [track] };
        class FakeRecorder extends window.EventTarget {
            static isTypeSupported = () => true;
            state = 'recording';
            start() {}
            stop() {
                this.state = 'inactive';
                this.dispatchEvent(new window.Event('stop'));
            }
        }
        return { mediaDevices: { getUserMedia: async () => stream }, FakeRecorder };
    }

    before(async () => {
        const { window } = new JSDOM('<!doctype html><body></body>', { url: 'https://localhost/' });
        const { mediaDevices, FakeRecorder } = fakeCamera(window);
        window.document.documentElement.requestFullscreen = async () => {};
        window.HTMLImageElement.prototype.decode = () => showImage;
        const globals = {
            window,
            document: window.document,
            navigator: { mediaDevices, userAgent: 'test' },
            AbortController: window.AbortController,
            MediaRecorder: FakeRecorder,
            Option: window.Option,
        };
        for (const [name, value] of Object.entries(globals)) {
            originalGlobals[name] = Object.getOwnPropertyDescriptor(globalThis, name);
            Object.defineProperty(globalThis, name, { value, configurable: true, writable: true });
        }
        const load = (file) => import(pathToFileURL(path.join(WEB, file)).href);
        ({ element } = await load('dom.js'));
        (await load('session.js')).setUpDeveloper(socket);
        (await load('interviewer.js')).setUpInterviewer(socket);
    });

    after(() => {
        for (const [name, descriptor] of Object.entries(originalGlobals)) {
            if (descriptor) Object.defineProperty(globalThis, name, descriptor);
            else delete globalThis[name];
        }
    });

    beforeEach(() => {
        clock = sinon.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
        emitted = [];
        showImage = Promise.resolve();
        answers.decodeUpload = async () => ({ fileName: 'video.webm', token: 'token' });
        answers.decodeFinish = async () => ({ saved: true });
    });

    afterEach(() => clock.restore());

    const reportedStages = () => emitted.filter(({ event }) => event === 'decodeStage').map(({ data }) => data.stage);
    const endText = () => element('end-text').textContent;

    /** Accepts the consent; the session is then at the calibration. */
    async function accept() {
        handlers.decodeInvite({ code: 'A' });
        element('accept').disabled = false;
        element('accept').click();
        await clock.tickAsync(100);
        reportedStages().should.deepEqual(['calibrating']);
    }

    /** Goes on to the code and lets the Interviewer end the reading, up to the answer of the server. */
    async function readToTheEnd() {
        await accept();
        element('calibration-continue').click();
        await clock.tickAsync(3000);
        element('code-view').hidden.should.equal(false);
        handlers.decodeEndReading();
        await clock.tickAsync(FINAL_CHECK_MS);
    }

    it('thanks the Developer when the server has the whole recording', async () => {
        await readToTheEnd();
        element('end-title').textContent.should.equal('Thank you');
    });

    it('does not say "deleted" when the answer of the server is lost', async () => {
        answers.decodeFinish = async () => {
            throw new Error('timed out');
        };
        await readToTheEnd();
        element('end-title').textContent.should.equal('Analysis stopped');
        endText().should.match(/could not confirm/);
        endText().should.not.match(/is deleted/);
        reportedStages().at(-1).should.equal('failed'); // the server deletes the video if it was not finished
    });

    it('does not say "deleted" when the connection is lost while the answer is on its way', async () => {
        answers.decodeFinish = () => new Promise(() => {});
        await readToTheEnd();
        handlers.disconnect();
        endText().should.match(/could not confirm/);
        endText().should.not.match(/is deleted/);
    });

    it('promises no finished deletion when the connection is lost earlier', async () => {
        await accept();
        handlers.disconnect();
        endText().should.match(/connection was lost/);
        endText().should.not.match(/is deleted/);
    });

    it('does not show the code after the Interviewer stopped the session', async () => {
        let imageReady;
        showImage = new Promise((resolve) => (imageReady = resolve));
        await accept();
        element('calibration-continue').click();
        await clock.tickAsync(3000);
        handlers.decodeStop();
        imageReady();
        await clock.tickAsync(100);
        element('code-view').hidden.should.equal(true);
        element('screen-end').hidden.should.equal(false);
        reportedStages().should.deepEqual(['calibrating']);
    });

    describe('Interviewer panel', () => {
        const status = (values) => {
            const session = { developer: 'Grace', email: '', emailed: false, videoKept: false, earlier: false };
            handlers.decodeStatus({ ...session, ...values });
            return element('status').textContent;
        };

        it('says when a recording could not be deleted', () => {
            for (const stage of ['stopped', 'interrupted', 'reported']) {
                status({ stage, videoKept: true }).should.match(/could not be deleted/);
                status({ stage }).should.not.match(/could not be deleted/);
            }
            status({ stage: 'stopped' }).should.match(/is deleted/);
            status({ stage: 'stopped', videoKept: true }).should.not.match(/is deleted/);
        });

        it('keeps "End analysis" when the report of an earlier session arrives during reading', () => {
            status({ stage: 'reading' });
            status({ stage: 'reported', earlier: true }).should.match(/report is ready/);
            element('end-row').hidden.should.equal(false);
            element('start-form').hidden.should.equal(true);
        });
    });
});
