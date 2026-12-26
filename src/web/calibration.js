/*
  DECODE (DEC-69, DEC-116): calibration screen (SDD Activity 1).

  9 dots, then 4 validation dots. The same 4 are shown again after reading: the difference between the two
  rounds tells how far the gaze has drifted. The 9 + 4 + 4 dots are those of the DEC-70 recording page.

  The gaze model is too slow to run during the interview, so there is no error value here. The analysis measures
  it from the validation dots and marks the result as unreliable when it is too high.
*/
import { element, wait } from './dom.js';
import { enterFullscreen } from './fullscreen.js';

const TRAVEL_MS = 450; // same as the CSS transition of .target
const DOT_MS = 2000; // as in the DEC-39 pilot
const FINAL_CHECK_LEAD_MS = 1500; // time to notice that the dots are back after the code

// Positions are fractions of the window.
const CALIBRATION_DOTS = [0.1, 0.5, 0.9].flatMap((y) => [0.1, 0.5, 0.9].map((x) => ({ x, y })));
// Not among the 9, so the error is measured on new places.
const VALIDATION_DOTS = [0.3, 0.7].flatMap((y) => [0.3, 0.7].map((x) => ({ x, y })));
const DOTS_BEFORE_READING = CALIBRATION_DOTS.length + VALIDATION_DOTS.length;

export const CALIBRATION_HTML = `
<section class="scene" id="screen-calibration" hidden>
  <div class="glass panel card" id="calibration-start">
    <div class="eyebrow">CALIBRATION</div>
    <h1>Eye calibration</h1>
    <p>Before the code is shown, we fit the eye tracker to you. It takes about 30 seconds.</p>
    <ol>
      <li>Sit about 60 cm from the screen</li>
      <li>Keep your head still</li>
      <li>Follow the dot with your eyes</li>
    </ol>
    <div class="actions end"><button class="button primary" id="calibration-begin" type="button">Start calibration</button></div>
  </div>
  <div class="glass panel card" id="calibration-done" role="status" hidden>
    <div class="eyebrow">CALIBRATION</div>
    <h1>Calibration done</h1>
    <p>Keep your head where it is now. Next, read the code until you understand what it does. The interviewer ends the reading.</p>
    <p>If you moved or looked away from the dots, calibrate again.</p>
    <div class="actions end">
      <button class="button" id="calibration-again" type="button">Calibrate again</button>
      <button class="button primary" id="calibration-continue" type="button">Continue</button>
    </div>
  </div>
</section>
<div class="dots-view" id="calibration-dots" hidden>
  <div class="dots-bar">
    <strong id="dots-step"></strong>
    <div class="progress"><i id="dots-progress"></i></div>
    <span class="rec">REC</span>
    <button class="button small" id="calibration-restart" type="button">Restart</button>
  </div>
  <div class="dots-area" id="dots-area"><div class="target" id="target"></div></div>
  <p id="dots-hint"></p>
</div>`;

function placeAt(dotElement, dot) {
    dotElement.style.left = dot.x * 100 + '%';
    dotElement.style.top = dot.y * 100 + '%';
}

export class Calibration {
    /**
     * @param {import('./recording.js').SessionRecording} recording Gets the time and place of every dot.
     * @param {() => void} finished Called when the Developer continues to the code.
     */
    constructor(recording, finished) {
        this.recording = recording;
        this.run = 0; // a new run makes the older one stop at its next dot
        this.tryNumber = 0;
        this.target = element('target');
        element('calibration-begin').addEventListener('click', () => this.calibrate());
        element('calibration-again').addEventListener('click', () => this.calibrate());
        element('calibration-restart').addEventListener('click', () => {
            this.recording.logEvent('calibration_restart');
            this.calibrate();
        });
        element('calibration-continue').addEventListener('click', finished);
    }

    /** Ends a running round of dots without a result. */
    stop() {
        this.run += 1;
    }

    /** Shows the start card, the last card or the dots, and hides the other two. */
    showPart(shownId) {
        for (const id of ['calibration-start', 'calibration-done', 'calibration-dots'])
            element(id).hidden = id !== shownId;
    }

    showProgress(step, hint, finishedShare) {
        element('dots-step').textContent = step;
        element('dots-hint').textContent = hint;
        element('dots-progress').style.width = finishedShare * 100 + '%';
    }

    /** Draws the 9 empty places and returns their elements. */
    drawPlaces() {
        this.removePlaces();
        return CALIBRATION_DOTS.map((dot) => {
            const place = document.createElement('div');
            place.className = 'place';
            placeAt(place, dot);
            element('dots-area').prepend(place);
            return place;
        });
    }

    removePlaces() {
        for (const place of element('dots-area').querySelectorAll('.place')) place.remove();
    }

    /**
     * Moves the target to a dot and keeps it there. The target shrinks to pull the eyes to its centre.
     *
     * @param {{x: number, y: number}} dot Place as fractions of the window.
     * @param {{set: string, index: number}} label Names the dot in the recording.
     * @param {number} thisRun Run that the dot belongs to; an older run logs nothing.
     */
    async showDot(dot, label, thisRun) {
        this.target.classList.remove('shrink');
        placeAt(this.target, dot);
        await wait(TRAVEL_MS);
        if (thisRun !== this.run) return;
        const box = element('dots-area').getBoundingClientRect();
        this.recording.logEvent('dot_start', {
            ...label,
            try: this.tryNumber,
            x_px: Math.round(box.left + dot.x * box.width),
            y_px: Math.round(box.top + dot.y * box.height),
        });
        this.target.style.setProperty('--dot-ms', DOT_MS + 'ms');
        this.target.classList.add('shrink');
        await wait(DOT_MS);
        if (thisRun === this.run) this.recording.logEvent('dot_end', label);
    }

    /**
     * Shows the 4 validation dots.
     *
     * @param {"before_reading" | "after_reading"} round
     * @param {(finishedDots: number) => number} share Part of the progress bar that is full.
     * @param {number} thisRun
     */
    async showValidationDots(round, share, thisRun) {
        this.target.classList.add('validation');
        for (const [index, dot] of VALIDATION_DOTS.entries()) {
            const step = `Accuracy check ${index + 1} of ${VALIDATION_DOTS.length}`;
            this.showProgress(step, 'Look at the purple dot until it moves.', share(index));
            await this.showDot(dot, { set: 'validation', round, index }, thisRun);
            if (thisRun !== this.run) return;
        }
    }

    /** One try: 9 dots, 4 validation dots. Stops silently if a newer run has started. */
    async calibrate() {
        this.run += 1;
        this.tryNumber += 1;
        const thisRun = this.run;
        await enterFullscreen();
        if (thisRun !== this.run) return;
        this.recording.logEvent('calibration_start', { try: this.tryNumber });
        const places = this.drawPlaces();
        this.target.classList.remove('validation');
        this.showPart('calibration-dots');

        for (const [index, dot] of CALIBRATION_DOTS.entries()) {
            const step = `Point ${index + 1} of ${CALIBRATION_DOTS.length}`;
            this.showProgress(step, 'Look at the blue dot until it moves.', index / DOTS_BEFORE_READING);
            await this.showDot(dot, { set: 'calibration', index }, thisRun);
            if (thisRun !== this.run) return;
            places[index].classList.add('done');
        }

        const share = (finishedDots) => (CALIBRATION_DOTS.length + finishedDots) / DOTS_BEFORE_READING;
        await this.showValidationDots('before_reading', share, thisRun);
        if (thisRun === this.run) this.showPart('calibration-done');
    }

    /**
     * Shows the validation dots once more after reading.
     *
     * @returns {Promise<boolean>} False when the session was ended meanwhile.
     */
    async showFinalCheck() {
        this.run += 1;
        const thisRun = this.run;
        this.removePlaces();
        element('calibration-restart').hidden = true;
        this.target.classList.remove('shrink');
        this.target.classList.add('validation');
        placeAt(this.target, VALIDATION_DOTS[0]);
        this.showProgress('One last check', 'Look at the purple dot until it moves.', 0);
        this.showPart('calibration-dots');
        await wait(FINAL_CHECK_LEAD_MS);
        if (thisRun === this.run) {
            const share = (finishedDots) => finishedDots / VALIDATION_DOTS.length;
            await this.showValidationDots('after_reading', share, thisRun);
        }
        return thisRun === this.run;
    }
}
