/* DEC-116: order of the Developer's screens. Each screen's own logic is in its own file. */
import { setUpCalibration, showFinalCheck } from "./calibration.js";
import { setUpCode, startReading } from "./code.js";
import { setUpConsent, showRecordingStopped } from "./consent.js";
import { leaveFullscreen } from "./fullscreen.js";
import { download, packRecording, stopRecorder } from "./recording.js";

const SCREENS = ["consent", "calibration", "end"];

/** Shows one screen and hides the others. The code covers the window by itself (code.js). */
function showScreen(name) {
  for (const screen of SCREENS) {
    document.getElementById("screen-" + screen).hidden = screen !== name;
  }
}

/** Shows the last validation dots, stops the recording, shows the last screen and offers the files. */
async function endSession() {
  const button = document.getElementById("download");
  const message = document.getElementById("download-message");
  await showFinalCheck();
  leaveFullscreen();
  showScreen("end");
  const durationMs = await stopRecorder();
  showRecordingStopped();
  try {
    const { name, zip } = await packRecording(durationMs);
    button.addEventListener("click", () => {
      download(name, zip);
      message.textContent = "If the download did not start, press the button again. Keep this page open until the file is there.";
    });
    button.textContent = `Download recording (${(zip.size / 1e6).toFixed(1)} MB)`;
    button.disabled = false;
  } catch (error) {
    console.error("DEC-116 packing failed", error);
    message.textContent = "The recording could not be prepared.";
  }
}

setUpConsent(() => showScreen("calibration"));
setUpCalibration(startReading);
setUpCode(endSession);
