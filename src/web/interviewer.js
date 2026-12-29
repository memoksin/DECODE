/*
  DECODE (DEC-70, DEC-85): the Interviewer's panel. The Interviewer is the person who runs the interview
  (MiroTalk's presenter). They choose the Developer and the code, start the session and follow its steps.

  There is no live result: the analysis takes long, so the report comes later (docs/dec-85-sonuc-raporu.md).
*/
import { addView, element } from './dom.js';

const STAGE_TEXT = {
    invited: 'Waiting for the Developer to accept.',
    calibrating: 'Recording. The Developer is calibrating.',
    reading: 'Recording. The Developer is reading the code.',
    checking: 'Recording. The Developer looks at the last dots.',
    declined: 'The Developer declined. Nothing is recorded.',
    stopped: 'Stopped. The recording is deleted.',
    interrupted: 'The session was interrupted. The recording is deleted.',
    analysing: 'Recording complete. The analysis is waiting or running.',
    not_analysed: 'Recording complete. The analysis is switched off.',
    analysis_failed: 'Analysis failed. No report was sent.',
    pdf_failed: 'PDF creation failed. No e-mail was sent.',
    smtp_failed: 'The mail server did not confirm acceptance. The PDF is saved on the server.',
    mail_unconfigured: 'E-mail is not configured. The PDF is saved on the server.',
    expired: 'The 90-minute limit was reached. The video is deleted and there is no report.',
};
const RUNNING_STAGES = ['invited', 'calibrating', 'reading', 'checking'];
// Steps after which the video is still on the server: the text also says when it goes.
const VIDEO_LEFT_TEXT = {
    analysing: 'The recording is deleted after the analysis.',
    not_analysed: 'The recording is deleted within 90 minutes.',
    analysis_failed: 'The recording is deleted within 90 minutes.',
};

const NO_EMAIL_TEXT = 'E-mail is not set up on this server. The report is saved on the server.';
const NO_ANALYSIS_TEXT = 'The analysis is switched off on this server. Only the video is recorded.';

const PANEL_HTML = `
<button class="launcher" id="launcher" type="button" hidden aria-expanded="false">
  <svg width="22" height="22" viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="M4 20Q20 -5 36 20Q20 45 4 20Z"/><circle cx="20" cy="20" r="6"/></svg>
  DECODE
</button>
<section class="glass panel side" id="interviewer-panel" aria-label="DECODE" hidden>
  <div class="eyebrow">INTERVIEWER</div>
  <h1>Code reading analysis</h1>
  <div class="actions end" id="link-row" hidden><button class="button" id="copy-link" type="button">Copy link for the Developer</button></div>
  <form id="start-form">
    <label>Developer<select id="developer" required></select></label>
    <label>Code
      <select id="code"><option value="A">Code A · LengthOfLast</option><option value="B">Code B · InsertSort</option></select>
    </label>
    <label id="email-row" hidden>Your e-mail, for the report<input type="email" id="email" autocomplete="email"></label>
    <p class="small" id="no-email" hidden></p>
    <label class="check" id="team-row" hidden><input type="checkbox" id="team-recording">Team recording (development only): keep the video</label>
    <label class="check" id="skip-row" hidden><input type="checkbox" id="skip-analysis">Analysis off (development only): saves battery, no report</label>
    <div class="actions end"><button class="button primary" id="start" type="submit">Start</button></div>
  </form>
  <div class="message" id="status" role="status" hidden></div>
  <div class="actions end" id="end-row" hidden><button class="button primary" id="end-analysis" type="button">End analysis</button></div>
  <div class="actions end" id="stop-row" hidden><button class="button" id="stop" type="button">Stop and delete</button></div>
  <p class="small">Extra insight only. Not a hiring decision.</p>
</section>`;

let meetingSocket = null;
let shareUrl = '';

function showStatus(text) {
    element('status').textContent = text;
    element('status').hidden = !text;
}

function stageText(session) {
    if (session.stage === 'reported') {
        return session.emailed ? `The mail server accepted the report for ${session.email}.` : STAGE_TEXT.smtp_failed;
    }
    const text = STAGE_TEXT[session.stage];
    const videoText = VIDEO_LEFT_TEXT[session.stage];
    if (!videoText) return text;
    if (session.teamRecording) return `${text} Team recording: the video is kept.`;
    return `${text} ${videoText}`;
}

/** Shows one step of the session, or the start form when none is running. */
function showSession(session) {
    const running = RUNNING_STAGES.includes(session?.stage);
    element('start-form').hidden = running;
    const reading = session?.stage === 'reading';
    element('end-row').hidden = !reading;
    element('stop-row').hidden = !running || reading; // only one button while reading (docs/dec-96-diyagram-uyumu.md)
    if (!session) return;
    showStatus(`${session.developer}: ${stageText(session)}`);
}

function showDevelopers(developers) {
    const options = developers.map(({ id, name }) => new Option(name, id));
    if (!options.length) options.push(new Option('Nobody else is in the meeting', ''));
    const select = element('developer');
    const chosen = select.value;
    select.replaceChildren(...options);
    if (developers.some(({ id }) => id === chosen)) select.value = chosen;
    element('start').disabled = !developers.length;
}

/** Asks the server who can be chosen, what is running and whether it can send e-mail. */
async function refresh() {
    try {
        const state = await meetingSocket.request('decodeState');
        showDevelopers(state.developers);
        element('email-row').hidden = !state.canEmail;
        element('email').required = state.canEmail;
        element('email').disabled = !state.canEmail;
        if (state.canEmail && !element('email').value) element('email').value = state.reportEmail || '';
        element('no-email').hidden = state.canEmail;
        element('no-email').textContent = state.canAnalyse ? NO_EMAIL_TEXT : NO_ANALYSIS_TEXT;
        element('team-row').hidden = !state.canRecordTeam;
        element('skip-row').hidden = !state.canRecordTeam || !state.canAnalyse;
        shareUrl = state.shareUrl;
        element('link-row').hidden = !shareUrl;
        showSession(state.session);
    } catch (error) {
        showStatus(String(error?.message || error));
    }
}

async function start(event) {
    event.preventDefault();
    element('start').disabled = true;
    try {
        const request = {
            developerId: element('developer').value,
            code: element('code').value,
            email: element('email').value.trim(),
            teamRecording: element('team-recording').checked,
            skipAnalysis: element('skip-analysis').checked, // stays chosen: a forgotten click would drain the battery
        };
        showSession(await meetingSocket.request('decodeStart', request));
        element('team-recording').checked = false; // the next session must be chosen again
    } catch (error) {
        showStatus(String(error?.message || error));
    }
    element('start').disabled = false;
}

/** MiroTalk's own share button would copy the address of this computer, which nobody else can open. */
async function copyLink() {
    try {
        await navigator.clipboard.writeText(shareUrl);
        showStatus('The link is copied. Send it to the Developer.');
    } catch {
        showStatus(shareUrl);
    }
}

function togglePanel() {
    const panel = element('interviewer-panel');
    panel.hidden = !panel.hidden;
    element('launcher').setAttribute('aria-expanded', String(!panel.hidden));
    if (!panel.hidden) refresh();
}

/** The button is only for the presenter. The server checks the role again at every request. */
export function showInterviewerButton(visible) {
    const launcher = element('launcher');
    if (!launcher || launcher.hidden === !visible) return;
    launcher.hidden = !visible;
    if (!visible) element('interviewer-panel').hidden = true;
}

/** Adds the button and the panel, both hidden, and listens for the steps of the session. */
export function setUpInterviewer(socket) {
    meetingSocket = socket;
    addView(PANEL_HTML);
    element('launcher').addEventListener('click', togglePanel);
    element('start-form').addEventListener('submit', start);
    element('copy-link').addEventListener('click', copyLink);
    element('stop').addEventListener('click', () => socket.emit('decodeStop'));
    element('end-analysis').addEventListener('click', () => socket.emit('decodeEndReading'));
    socket.on('decodeStatus', showSession);
}
