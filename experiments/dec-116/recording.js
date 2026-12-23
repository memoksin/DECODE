/*
  DEC-116: the recording of one session: the webcam video, and a list of what was on the screen and when.

  The analysis runs after the session, so it must know where the Developer was asked to look at each moment
  of the video. Every event has t_ms: milliseconds since recorder.start() was called, which is the start of
  the video. The recorder's own "start" event is not used: Chrome sends it 0.1 to 3.7 s late (measured
  in docs/dec-116-liquid-glass-ekranlar.md).

  Events:
    recorder_start_event                 the recorder's own "start" event, only to measure its delay
    window_size                          size of the page, at the start and after every change
    fullscreen { active }                entered or left full screen
    page_hidden / page_visible           the Developer switched tab or window
    camera_lost / recorder_error         the camera was unplugged or taken by another app, or the video failed
    calibration_start { try }            also after Restart
    dot_start / dot_end                  one calibration or validation dot, with its place in CSS px;
                                         validation dots have a round: before_reading or after_reading
    calibration_restart, calibration_result
    code_layout                          snippet, code panel and the 9 cells in CSS px
    code_start / code_end                the code was visible between these two

  Nothing leaves the computer: the files are only offered as a download.
*/
import { makeZip } from "./zip.js";

const VIDEO_TYPES = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
const BITS_PER_SECOND = 8_000_000; // same as the DEC-39 pilot
const CHUNK_MS = 4000; // as the DEC-82 upload uses

let recorder = null;
let chunks = [];
let events = [];
let zeroTime = null; // performance.now() when the video started
let startedAt = null;
let camera = null;
let downloaded = false;

/** Adds one event to the list. Does nothing before the recording starts. */
export function logEvent(type, details = {}) {
  if (zeroTime === null) return;
  events.push({ t_ms: Math.round((performance.now() - zeroTime) * 10) / 10, type, ...details });
}

function logWindowSize() {
  logEvent("window_size", {
    width: window.innerWidth,
    height: window.innerHeight,
    device_pixel_ratio: window.devicePixelRatio,
  });
}

/** Starts recording a camera stream. */
export function startRecorder(stream) {
  const track = stream.getVideoTracks()[0];
  const { width, height, frameRate } = track.getSettings();
  camera = { label: track.label, width, height, frame_rate: frameRate };
  track.addEventListener("ended", () => logEvent("camera_lost"));

  recorder = new MediaRecorder(stream, {
    mimeType: VIDEO_TYPES.find((type) => MediaRecorder.isTypeSupported(type)),
    videoBitsPerSecond: BITS_PER_SECOND,
  });
  recorder.addEventListener("dataavailable", (event) => chunks.push(event.data));
  recorder.addEventListener("start", () => logEvent("recorder_start_event")); // shows how late it is
  recorder.addEventListener("error", () => logEvent("recorder_error"));
  zeroTime = performance.now();
  recorder.start(CHUNK_MS);
  startedAt = new Date().toISOString();
  logWindowSize();
}

/** Stops the video and turns the camera off. Resolves when the last piece of video has arrived. */
export async function stopRecorder() {
  const durationMs = performance.now() - zeroTime;
  const stopped = new Promise((resolve) => recorder.addEventListener("stop", resolve, { once: true }));
  if (recorder.state !== "inactive") {
    recorder.stop();
    await stopped;
  }
  for (const track of recorder.stream.getTracks()) track.stop();
  return Math.round(durationMs);
}

/** One ZIP with the video and its events. Both files have the same name. */
export async function packRecording(durationMs) {
  const name = "decode-session-" + startedAt.slice(0, 19).replaceAll(":", "-");
  const description = {
    issue: "DEC-116",
    version: 1,
    started_at: startedAt,
    clock: "t_ms = ms since recorder.start() was called (start of the video, approx.)",
    duration_ms: durationMs,
    camera,
    video_type: recorder.mimeType,
    screen: { width: screen.width, height: screen.height },
    browser: navigator.userAgent,
    calibration_error_simulated: true,
    events,
  };
  const video = new Blob(chunks, { type: "video/webm" });
  const json = new Blob([JSON.stringify(description, null, 2)], { type: "application/json" });
  const zip = await makeZip([
    { name: name + ".webm", blob: video },
    { name: name + ".json", blob: json },
  ]);
  return { name: name + ".zip", zip };
}

/** Hands a file to the browser's download. */
export function download(name, blob) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  downloaded = true;
}

window.addEventListener("resize", logWindowSize);
document.addEventListener("fullscreenchange", () => {
  logEvent("fullscreen", { active: document.fullscreenElement !== null });
});
document.addEventListener("visibilitychange", () => logEvent(document.hidden ? "page_hidden" : "page_visible"));
window.addEventListener("beforeunload", (event) => {
  if (zeroTime !== null && !downloaded) event.preventDefault(); // the browser asks before the video is lost
});
