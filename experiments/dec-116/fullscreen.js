/* DEC-116: full screen during calibration and reading, so the dots and the code are large and stay in place. */

const SETTLE_MS = 600; // the page size changes a moment after the browser reports full screen
const ANSWER_MS = 1500; // some browsers never answer the request; the session must not wait forever

function wait(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

/** Enters full screen. Must be called from a click. If the browser refuses, the session goes on without it. */
export async function enterFullscreen() {
  if (document.fullscreenElement) return;
  try {
    await Promise.race([document.documentElement.requestFullscreen(), wait(ANSWER_MS)]);
    if (document.fullscreenElement) await wait(SETTLE_MS);
  } catch (error) {
    console.warn("DEC-116 full screen refused", error.message);
  }
}

/** Leaves full screen, unless the Developer already left it with Esc. */
export async function leaveFullscreen() {
  if (document.fullscreenElement) await document.exitFullscreen();
}
