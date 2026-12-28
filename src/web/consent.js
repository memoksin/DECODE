/*
  DECODE (DEC-90, DEC-116): consent screen (SRS UI-1, F2 Give Consent).

  Nothing is recorded before consent:
    - Accept is enabled only after "I have read and agree" is ticked.
    - Decline: no recording is started and the server gives no upload permission. The call goes on.
*/
import { element } from './dom.js';

// The best picture the webcam has, up to 1080p: gaze needs detail around the eyes. 30 fps is enough.
const VIDEO = { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30 } };

const DELETED_TEXT = 'The video is deleted after analysis, and at the latest 90 minutes after the recording ends.';
// Temporary, for the team's own test videos; remove before release (src/server/Decode.js).
const TEAM_TEXT =
    '<strong>This is a team test recording. Your video is kept without an end date, until you ask for it to be ' +
    'deleted.</strong>';

/** The consent screen. A team recording says that the video is kept instead of deleted. */
export function consentHtml(teamRecording) {
    return `
<section class="scene" id="screen-consent">
  <div class="glass panel card wide">
    <div class="eyebrow">CONSENT</div>
    <h1>Eye Tracking Consent</h1>
    <p>The interviewer wants to analyse where you look while you read code on this page.</p>
    <ul>
      <li>Your webcam is used only to estimate gaze.</li>
      <li>Your video is recorded and uploaded in small parts during the session.</li>
      <li>${teamRecording ? TEAM_TEXT : DELETED_TEXT}</li>
      <li>Your gaze points, reading path and result are kept.</li>
      <li>The result is extra insight, not a hiring decision.</li>
    </ul>
    <label class="check"><input type="checkbox" id="agree">I have read and agree</label>
    <div class="message" id="consent-message" role="status" hidden></div>
    <div class="actions">
      <button class="button" id="decline" type="button">Decline</button>
      <button class="button primary" id="accept" type="button" disabled>Accept</button>
    </div>
  </div>
</section>`;
}

/** Opens the webcam that is chosen in the call. A separate stream: effects and mute of the call do not touch it. */
export function openCamera() {
    const chosenCamera = document.getElementById('videoSelect')?.value;
    const video = chosenCamera ? { ...VIDEO, deviceId: { ideal: chosenCamera } } : VIDEO;
    return navigator.mediaDevices.getUserMedia({ audio: false, video });
}

/** Plain-language message for a getUserMedia error, shown to the Developer. */
export function cameraErrorMessage(errorName) {
    if (errorName === 'NotAllowedError') {
        return 'Camera access was not allowed, so nothing is recorded. Allow the camera in your browser and try again.';
    }
    if (errorName === 'NotFoundError')
        return 'No camera was found, so nothing is recorded. Connect a camera and try again.';
    if (errorName === 'NotReadableError') {
        return 'The camera is in use by another app, so nothing is recorded. Close that app and try again.';
    }
    return 'The recording could not start, so nothing is recorded. Please try again.';
}

export function showConsentMessage(message) {
    element('consent-message').textContent = message;
    element('consent-message').hidden = false;
}

/** Locks the panel while the browser asks for the camera: two clicks must not start two recordings. */
export function lockConsent(locked) {
    for (const id of ['agree', 'accept', 'decline']) element(id).disabled = locked;
}

/**
 * Connects the consent screen.
 *
 * @param {() => void} accepted
 * @param {() => void} declined
 */
export function setUpConsent(accepted, declined) {
    const agree = element('agree');
    agree.addEventListener('change', () => (element('accept').disabled = !agree.checked));
    element('accept').addEventListener('click', accepted);
    element('decline').addEventListener('click', declined);
}
