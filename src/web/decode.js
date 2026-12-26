/*
  DECODE (DEC-70): entry point, loaded by Room.html.

  The Interviewer (MiroTalk's presenter) gets a button that opens the control panel; the Developer gets the
  screens of a session when the Interviewer starts one. Both sit on top of the meeting, so the call goes on.

    dom.js               the layer above the meeting
    interviewer.js       panel: choose the Developer and the code, start, follow the steps
    session.js           Developer: order of the screens
    consent.js, calibration.js, code.js, recording.js, fullscreen.js    one part of the session each

  The server side is src/server/Decode.js. MiroTalk's own files only load these files and pass events on.
*/
import { setUpInterviewer, showInterviewerButton } from './interviewer.js';
import { setUpDeveloper } from './session.js';

const POLL_MS = 500;

let connected = false;

/** MiroTalk's client object, or null before the user has joined. `rc` is a global of MiroTalk's Room.js. */
function meetingClient() {
    return typeof rc === 'undefined' ? null : rc;
}

/** Connects once the meeting is open, then follows who the presenter is: MiroTalk can change it at any time. */
function update() {
    const socket = meetingClient()?.socket;
    if (!socket) return;
    if (!connected) {
        connected = true;
        setUpInterviewer(socket);
        setUpDeveloper(socket);
    }
    showInterviewerButton(isPresenter);
}

setInterval(update, POLL_MS);
