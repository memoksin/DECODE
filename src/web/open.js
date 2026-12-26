/*
  DECODE (DEC-86): "Open session" page. The server names the meeting and gives this browser the Interviewer's
  key in a cookie, so the key is never in a link.
*/
const element = (id) => document.getElementById(id);

function showMessage(text) {
    element('message').textContent = text;
    element('message').hidden = false;
}

async function openSession() {
    element('open').disabled = true;
    try {
        const response = await fetch('/decode/open', { method: 'POST' });
        const answer = await response.json();
        if (!response.ok) throw new Error(answer.error);
        element('link').value = answer.shareUrl;
        element('join').href = answer.hostUrl;
        element('open').hidden = true;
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

element('open').addEventListener('click', openSession);
element('copy').addEventListener('click', copyLink);
