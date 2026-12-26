/*
  DECODE (DEC-70, DEC-116): the Developer's side of one session.

    invitation from the server -> consent -> calibration -> code -> last validation dots -> end

  All screens are on the meeting page on purpose: opening another page would end the call and the recording.
  After each step the server is told, and it tells the Interviewer.
*/
import { Calibration, CALIBRATION_HTML } from './calibration.js';
import { CODE_HTML, CodeView } from './code.js';
import {
    cameraErrorMessage,
    CONSENT_HTML,
    lockConsent,
    openCamera,
    setUpConsent,
    showConsentMessage,
} from './consent.js';
import { addView, element } from './dom.js';
import { leaveFullscreen } from './fullscreen.js';
import { SessionRecording } from './recording.js';

const END_HTML = `
<section class="scene" id="screen-end" hidden>
  <div class="glass panel card" role="status">
    <h1 id="end-title"></h1>
    <p id="end-text"></p>
    <div class="actions end"><button class="button primary" id="end-close" type="button" hidden>Back to the interview</button></div>
  </div>
</section>`;

const SCREENS = ['screen-consent', 'screen-calibration', 'screen-end'];

let current = null; // the running session; one at a time

class DeveloperSession {
    constructor(socket, code) {
        this.socket = socket;
        this.code = code;
        this.recording = null;
        this.calibration = null;
        this.codeView = null;
        this.handedOver = false; // the event list was sent; only the server knows whether it arrived
        this.ended = false;
        this.view = addView(CONSENT_HTML + CALIBRATION_HTML + CODE_HTML + END_HTML);
        this.view.classList.add('blocking');
        element('end-close').addEventListener('click', () => this.close());
        setUpConsent(
            () => this.accept(),
            () => this.decline()
        );
    }

    showScreen(shownId) {
        for (const id of SCREENS) element(id).hidden = id !== shownId;
    }

    tellServer(stage) {
        this.socket.emit('decodeStage', { stage });
    }

    /** Consent given: opens the camera, asks the server for the upload permission, starts the recording. */
    async accept() {
        lockConsent(true);
        showConsentMessage('Please allow the camera in your browser.');
        let stream = null;
        try {
            stream = await openCamera();
            const upload = await this.socket.request('decodeUpload');
            if (this.ended) throw new Error('the session was ended');
            this.recording = new SessionRecording(stream, upload, (reason) => this.fail(reason));
        } catch (error) {
            console.warn('DECODE recording did not start', error);
            for (const track of stream?.getTracks() || []) track.stop();
            if (this.ended) return;
            showConsentMessage(cameraErrorMessage(error?.name));
            lockConsent(false);
            return;
        }
        this.calibration = new Calibration(this.recording, () => this.read());
        this.codeView = new CodeView(this.code, this.recording);
        this.showScreen('screen-calibration');
        this.tellServer('calibrating');
    }

    decline() {
        this.tellServer('declined');
        this.end('Analysis cancelled', 'You declined. Nothing is recorded. The interview goes on as normal.');
    }

    async read() {
        if (await this.codeView.open()) this.tellServer('reading');
    }

    /** The Interviewer ended the reading: last dots, stop, wait for the upload, hand the event list to the server. */
    async finish() {
        this.codeView.finish();
        this.showScreen('screen-calibration');
        if (!(await this.calibration.showFinalCheck())) return;
        element('calibration-dots').hidden = true;
        leaveFullscreen();
        this.showScreen('screen-end');
        element('end-title').textContent = 'Sending the recording';
        element('end-text').textContent = 'Please keep this page open for a moment.';
        try {
            const description = await this.recording.stop();
            this.handedOver = true;
            await this.socket.request('decodeFinish', { recording: description });
        } catch (error) {
            console.error('DECODE finish failed', error);
            this.fail('The recording could not be sent.');
            return;
        }
        this.end('Thank you', 'The recording is complete and has stopped. Your camera is now used only for the call.');
    }

    /** Ends the session because something went wrong; the server deletes a recording that is not complete. */
    fail(reason) {
        if (this.ended) return;
        this.tellServer('failed');
        this.abort(`${reason} ${this.recordingText()} The interview goes on as normal.`);
    }

    /** What happens to the recording of a failed session. This page cannot see whether the server deleted it. */
    recordingText() {
        if (!this.handedOver) return 'The recording has stopped. The server deletes a recording that is not complete.';
        return (
            'The recording has stopped. We could not confirm that all of it arrived. ' +
            'If it did, it is analysed as you agreed. If not, the server deletes it.'
        );
    }

    /** Stops everything at any step and shows why. */
    abort(message) {
        if (this.ended) return;
        this.calibration?.stop();
        this.codeView?.close();
        element('calibration-dots').hidden = true;
        this.recording?.stop().catch(() => {}); // already reported
        this.end('Analysis stopped', message);
    }

    end(title, text) {
        this.ended = true;
        leaveFullscreen();
        element('end-title').textContent = title;
        element('end-text').textContent = text;
        element('end-close').hidden = false;
        this.showScreen('screen-end');
    }

    close() {
        this.view.remove();
        if (current === this) current = null;
    }
}

/** Listens for what the Interviewer does, which the server passes on. */
export function setUpDeveloper(socket) {
    socket.on('decodeInvite', ({ code }) => {
        current?.close();
        current = new DeveloperSession(socket, code);
    });
    socket.on('decodeEndReading', () => current?.finish()); // the server sends it only while the code is shown
    socket.on('decodeStop', () => {
        current?.abort(
            'The interviewer stopped the analysis. The recording has stopped and the server deletes it. The interview goes on as normal.'
        );
    });
    // The server ends the session of a lost connection, so the recording could not be finished.
    socket.on('disconnect', () => current?.abort(`The connection was lost. ${current.recordingText()}`));
}
