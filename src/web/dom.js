/*
  DECODE (DEC-70): the layer above the meeting.

  Everything is in a shadow root, so MiroTalk's styles do not change our screens and ours do not change the
  meeting.
*/
const host = document.createElement('div');
host.id = 'decodeLayer';
// 2147483647 is the highest z-index: MiroTalk's messages must not cover the dots or the code.
host.style.cssText = 'position: fixed; inset: 0; z-index: 2147483647; pointer-events: none;';
const root = host.attachShadow({ mode: 'open' });

const style = document.createElement('link');
style.rel = 'stylesheet';
style.href = new URL('decode.css', import.meta.url).href;
root.append(style);
document.body.append(host);

// MiroTalk has one-key shortcuts on the document. Typing an e-mail address here must not mute the microphone.
for (const type of ['keydown', 'keyup', 'keypress']) {
    host.addEventListener(type, (event) => event.stopPropagation());
}

/** An element of the layer by its id. */
export function element(id) {
    return root.getElementById(id);
}

/**
 * Adds a full-window view to the layer.
 *
 * @param {string} html Fixed markup of ours; never text from a user.
 * @returns {HTMLElement} The view. Call remove() on it to close it.
 */
export function addView(html) {
    const view = document.createElement('div');
    view.className = 'view';
    view.innerHTML = html;
    root.append(view);
    return view;
}

export function wait(milliseconds) {
    return new Promise((resolve) => setTimeout(resolve, milliseconds));
}
