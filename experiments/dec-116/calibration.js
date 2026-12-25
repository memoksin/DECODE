/*
  DEC-116: calibration screen (behaviour of DEC-69; SDD Activity 1).

    9 dots -> 4 validation dots -> error within the limit? -> continue
                                   error too high          -> try again, at most MAX_TRIES times
                                   still too high          -> continue, result marked as unreliable

  The same 4 validation dots are shown again after reading (showFinalCheck). The difference between the two
  rounds tells how far the gaze has drifted. The 9 + 4 + 4 dots are those of the DEC-70 recording page.

  No gaze model is connected: the error is SIMULATED, and the result screen says so.
*/
import { enterFullscreen } from "./fullscreen.js";
import { logEvent } from "./recording.js";

const TRAVEL_MS = 450; // same as the CSS transition of .target
const MAX_TRIES = 3; // placeholder: the team has not decided it yet
const LIMIT_DEG = 2.0; // placeholder: the team has not decided it yet

// Positions are fractions of the dots area.
const CALIBRATION_DOTS = [0.1, 0.5, 0.9].flatMap((y) => [0.1, 0.5, 0.9].map((x) => ({ x, y })));
// Not among the 9, so the error is measured on new places.
const VALIDATION_DOTS = [0.3, 0.7].flatMap((y) => [0.3, 0.7].map((x) => ({ x, y })));
const DOTS_BEFORE_READING = CALIBRATION_DOTS.length + VALIDATION_DOTS.length;
const FINAL_CHECK_LEAD_MS = 1500; // time to notice that the dots are back after the code

const options = new URLSearchParams(location.search);
const simulation = options.get("sim") || "pass";
const dotMs = options.get("fast") === "1" ? 60 : 2000; // 2 s per dot, as in the DEC-39 pilot

const element = (id) => document.getElementById(id);
const startCard = element("calibration-start");
const resultCard = element("calibration-result");
const dotsView = element("calibration-dots");
const dotsArea = element("dots-area");
const target = element("target");

let runNumber = 0; // a new run makes the older one stop at its next dot
let tryNumber = 0;

/** Error in degrees, made up until a gaze model is connected. */
function simulatedError() {
  const fails = simulation === "fail" || (simulation === "retry" && tryNumber === 1);
  return (fails ? 3.1 : 0.8) + 0.4 * Math.random();
}

function wait(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

/** Shows the start card, the result card or the dots, and hides the other two. */
function showPart(part) {
  for (const each of [startCard, resultCard, dotsView]) each.hidden = each !== part;
}

function placeAt(dotElement, dot) {
  dotElement.style.left = dot.x * 100 + "%";
  dotElement.style.top = dot.y * 100 + "%";
}

/** Draws the 9 empty places and returns their elements. */
function drawPlaces() {
  for (const old of dotsArea.querySelectorAll(".place")) old.remove();
  return CALIBRATION_DOTS.map((dot) => {
    const place = document.createElement("div");
    place.className = "place";
    placeAt(place, dot);
    dotsArea.prepend(place);
    return place;
  });
}

/** Centre of a dot in CSS px of the page, for the recording. */
function dotPosition(dot) {
  const box = dotsArea.getBoundingClientRect();
  return { x_px: Math.round(box.left + dot.x * box.width), y_px: Math.round(box.top + dot.y * box.height) };
}

/**
 * Moves the target to a dot and keeps it there. The target shrinks to pull the eyes to its centre.
 *
 * @param {{x: number, y: number}} dot Place as fractions of the dots area.
 * @param {{set: string, index: number}} label Names the dot in the recording.
 * @param {number} thisRun Run that the dot belongs to; an older run logs nothing.
 */
async function showDot(dot, label, thisRun) {
  target.classList.remove("shrink");
  placeAt(target, dot);
  await wait(TRAVEL_MS);
  if (thisRun !== runNumber) return;
  logEvent("dot_start", { ...label, try: tryNumber, ...dotPosition(dot) });
  target.style.setProperty("--dot-ms", dotMs + "ms");
  target.classList.add("shrink");
  await wait(dotMs);
  if (thisRun === runNumber) logEvent("dot_end", label);
}

function showProgress(step, hint, finishedShare) {
  element("dots-step").textContent = step;
  element("dots-hint").textContent = hint;
  element("dots-progress").style.width = finishedShare * 100 + "%";
}

/**
 * Shows the 4 validation dots.
 *
 * @param {"before_reading" | "after_reading"} round
 * @param {(finishedDots: number) => number} share Part of the progress bar that is full.
 * @param {number} thisRun
 */
async function showValidationDots(round, share, thisRun) {
  target.classList.add("validation");
  for (const [index, dot] of VALIDATION_DOTS.entries()) {
    const step = `Accuracy check ${index + 1} of ${VALIDATION_DOTS.length}`;
    showProgress(step, "Look at the purple dot until it moves.", share(index));
    await showDot(dot, { set: "validation", round, index }, thisRun);
    if (thisRun !== runNumber) return;
  }
}

/** One try: 9 dots, 4 validation dots, then the result. Stops silently if a newer run has started. */
async function runCalibration() {
  runNumber += 1;
  tryNumber += 1;
  const thisRun = runNumber;
  await enterFullscreen();
  if (thisRun !== runNumber) return;
  logEvent("calibration_start", { try: tryNumber });
  const places = drawPlaces();
  target.classList.remove("validation");
  showPart(dotsView);

  for (const [index, dot] of CALIBRATION_DOTS.entries()) {
    showProgress(`Point ${index + 1} of ${CALIBRATION_DOTS.length}`, "Look at the blue dot until it moves.", index / DOTS_BEFORE_READING);
    await showDot(dot, { set: "calibration", index }, thisRun);
    if (thisRun !== runNumber) return;
    places[index].classList.add("done");
  }

  const share = (finishedDots) => (CALIBRATION_DOTS.length + finishedDots) / DOTS_BEFORE_READING;
  await showValidationDots("before_reading", share, thisRun);
  if (thisRun !== runNumber) return;
  showResult(simulatedError());
}

/** Shows the validation dots once more after reading. There is no result and no second try. */
export async function showFinalCheck() {
  runNumber += 1;
  for (const place of dotsArea.querySelectorAll(".place")) place.remove();
  element("calibration-restart").hidden = true;
  target.classList.remove("shrink");
  target.classList.add("validation");
  placeAt(target, VALIDATION_DOTS[0]);
  showProgress("One last check", "Look at the purple dot until it moves.", 0);
  showPart(dotsView);
  await wait(FINAL_CHECK_LEAD_MS);
  await showValidationDots("after_reading", (finishedDots) => finishedDots / VALIDATION_DOTS.length, runNumber);
  dotsView.hidden = true;
}

/** Title, text and buttons for the three outcomes: accurate, try again, not accurate. */
function showResult(errorDeg) {
  const accurate = errorDeg <= LIMIT_DEG;
  const canRetry = !accurate && tryNumber < MAX_TRIES;
  let title = "Calibration done";
  let text = "You can start reading the code now.";
  if (canRetry) {
    title = "Let's try again";
    text = "The error is too high. Keep your head still and look at the centre of each dot.";
  } else if (!accurate) {
    title = "Calibration not accurate";
    text = "The interviewer is told that the eye-tracking result may be unreliable. The interview continues as normal.";
  }
  element("result-title").textContent = title;
  element("result-text").textContent = text;
  element("result-error").textContent = errorDeg.toFixed(1) + "°";
  element("result-limit").textContent = "≤ " + LIMIT_DEG.toFixed(1) + "°";
  element("result-try").textContent = `${tryNumber} of ${MAX_TRIES}`;
  element("calibration-again").textContent = canRetry ? "Try again" : "Calibrate again";
  element("calibration-again").classList.toggle("primary", canRetry);
  element("calibration-again").hidden = !accurate && !canRetry;
  element("calibration-continue").hidden = canRetry;

  window.decodeCalibration = { errorDeg, limitDeg: LIMIT_DEG, accurate, tries: tryNumber, simulated: true };
  logEvent("calibration_result", window.decodeCalibration);
  showPart(resultCard);
}

/** Starts again from try 1. */
function startOver() {
  tryNumber = 0;
  runCalibration();
}

/**
 * Connects the calibration screen.
 *
 * @param {() => void} finished Called when the Developer continues to the code.
 */
export function setUpCalibration(finished) {
  element("calibration-begin").addEventListener("click", startOver);
  element("calibration-restart").addEventListener("click", () => {
    logEvent("calibration_restart");
    startOver();
  });
  element("calibration-again").addEventListener("click", () => {
    if (window.decodeCalibration.accurate) startOver();
    else runCalibration();
  });
  element("calibration-continue").addEventListener("click", finished);
}
