/*
  DECODE (DEC-86): "Open session" page. The server names the meeting and gives this browser the Interviewer's
  key in a cookie, so the key is never in a link.
*/
const element = (id) => document.getElementById(id);

function showMessage(text) {
    element('message').textContent = text;
    element('message').hidden = false;
}

async function loadSettings() {
    try {
        const response = await fetch('/decode/report-settings');
        if (!response.ok) throw new Error('Report settings are unavailable.');
        const { canAnalyse, canEmail } = await response.json();
        element('report-label').hidden = !canEmail;
        element('report-email').hidden = !canEmail;
        element('report-email').disabled = !canEmail;
        element('delivery').textContent = canEmail ? 'Check the address before starting the reading.' :
            canAnalyse ? 'E-mail is not configured. Reports stay on the server.' : 'Automatic analysis is off.';
        element('open').disabled = false;
    } catch (error) {
        showMessage(error.message);
    }
}

async function openSession(event) {
    event.preventDefault();
    element('open').disabled = true;
    try {
        const response = await fetch('/decode/open', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: element('report-email').value.trim() }),
        });
        const answer = await response.json();
        if (!response.ok) throw new Error(answer.error);
        element('link').value = answer.shareUrl;
        element('join').href = answer.hostUrl;
        element('open-form').hidden = true;
        element('opened').hidden = false;
        element('message').hidden = true;
    } catch (error) {
        showMessage(`The session could not be opened. ${error.message}`);
        element('open').disabled = false;
    }
}

async function copyLink() {
    element('link').select();
    try {
        await navigator.clipboard.writeText(element('link').value);
        showMessage('Copied. Send it to the Developer.');
    } catch {
        showMessage('Press Ctrl+C or Cmd+C to copy the selected link.');
    }
}

element('open-form').addEventListener('submit', openSession);
loadSettings();
element('copy').addEventListener('click', copyLink);
