/*
  DEC-116: consent screen (behaviour of DEC-90; SRS UI-1, F2 Give Consent).

  Nothing is recorded before consent:

    - Accept is enabled only after "I have read and agree" is ticked.
    - Accept: the camera is opened and a recorder starts (recording.js). In the real client this is
      MiroTalk's recorder with server sync (DEC-82); here the video stays on the computer.
    - Decline: the camera is never asked for and nothing is recorded. The analysis is cancelled
      (SRS Run Analysis Session, alternative flow: "nothing is recorded").

  The only call to getUserMedia is in startRecording(), and only acceptConsent() calls it.

  window.decodeConsent holds the state for the next steps and for checks:
    { answer: null | "accepted" | "declined", cameraRequested, recording, answeredAt }
*/
import { startRecorder } from "./recording.js";

const useFakeCamera = new URLSearchParams(location.search).get("fake") === "1";

const agreeBox = document.getElementById("agree");
const acceptButton = document.getElementById("accept");
const declineButton = document.getElementById("decline");
const resultBox = document.getElementById("result");

let onRecordingStarted = () => {};

window.decodeConsent = { answer: null, cameraRequested: false, recording: false, answeredAt: null };

/** A moving canvas stream, used instead of the webcam with ?fake=1. */
function fakeCameraStream() {
  const canvas = document.createElement("canvas");
  canvas.width = 640;
  canvas.height = 360;
  const context = canvas.getContext("2d");
  let frame = 0;
  setInterval(() => {
    frame += 1;
    context.fillStyle = "#334155";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = "#f8fafc";
    context.font = "28px sans-serif";
    context.fillText("fake camera · frame " + frame, 20, 60);
  }, 50);
  return canvas.captureStream(20);
}

/** Opens the camera and starts the recorder. Called only from acceptConsent(). */
async function startRecording() {
  window.decodeConsent.cameraRequested = true;
  const stream = useFakeCamera
    ? fakeCameraStream()
    : await navigator.mediaDevices.getUserMedia({
        audio: false,
        // The best picture the webcam has, up to 1080p: gaze needs detail around the eyes. 30 fps is enough.
        video: { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30 } },
      });
  const preview = document.getElementById("preview");
  preview.srcObject = stream;
  preview.play();
  startRecorder(stream);
  window.decodeConsent.recording = true;
  document.getElementById("self-placeholder").hidden = true;
  preview.hidden = false;
  document.getElementById("rec").hidden = false;
  document.getElementById("note").textContent = "Camera on  ·  Recording";
}

/** Updates the page after the recording has stopped. */
export function showRecordingStopped() {
  window.decodeConsent.recording = false;
  document.getElementById("rec").hidden = true;
  document.getElementById("note").textContent = "Camera off  ·  Recording stopped";
}

/** Shows one sentence under the checkbox. Style "ok" marks success, "no" is neutral. */
function showMessage(message, style) {
  resultBox.textContent = message;
  resultBox.className = "message " + style;
  resultBox.hidden = false;
}

/** Locks the panel after an answer: consent is asked once per session. */
function finishPanel(answer, message, style) {
  window.decodeConsent.answer = answer;
  window.decodeConsent.answeredAt = new Date().toISOString();
  agreeBox.disabled = true;
  document.getElementById("actions").hidden = true;
  showMessage(message, style);
  console.log("DEC-116 consent", JSON.stringify(window.decodeConsent));
}

/** Opens the camera, starts recording, then hands over to the next screen. */
async function acceptConsent() {
  // The browser's camera question can stay open for a while. Locked buttons prevent a second recording
  // and a Decline that would come after the camera was already requested.
  agreeBox.disabled = true;
  acceptButton.disabled = true;
  declineButton.disabled = true;
  showMessage("Please allow the camera in your browser.", "no");
  try {
    await startRecording();
    finishPanel("accepted", "Thank you. Recording has started.", "ok");
    onRecordingStarted();
  } catch (error) {
    // Camera refused or missing: consent was given, but nothing is recorded.
    // The Developer sees a plain sentence; the browser's error name goes to the console only.
    console.warn("DEC-116 camera error", error.name, error.message);
    window.decodeConsent.recording = false;
    finishPanel("accepted", cameraErrorMessage(error.name), "no");
  }
}

/** Plain-language message for a getUserMedia error, shown to the Developer. */
function cameraErrorMessage(errorName) {
  if (errorName === "NotAllowedError") {
    return "Camera access was not allowed, so nothing is recorded. To take part, allow the camera in your browser and reload the page.";
  }
  if (errorName === "NotFoundError") {
    return "No camera was found, so nothing is recorded. Connect a camera and reload the page.";
  }
  if (errorName === "NotReadableError") {
    return "The camera is in use by another app, so nothing is recorded. Close that app and reload the page.";
  }
  return "The camera could not be opened, so nothing is recorded. Reload the page to try again.";
}

/** Ends the analysis without ever asking for the camera. */
function declineConsent() {
  finishPanel("declined", "You declined. The analysis is cancelled and nothing is recorded. The interview goes on as normal.", "no");
}

/**
 * Connects the consent screen.
 *
 * @param {() => void} recordingStarted Called once, only after consent and with the recorder running.
 */
export function setUpConsent(recordingStarted) {
  onRecordingStarted = recordingStarted;
  agreeBox.addEventListener("change", () => { acceptButton.disabled = !agreeBox.checked; });
  acceptButton.addEventListener("click", acceptConsent);
  declineButton.addEventListener("click", declineConsent);
}
