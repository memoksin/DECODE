/** Synthetic gaze through the production analysis, Chrome and Nodemailer to a loopback-only SMTP sink. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { once } = require('node:events');
const { execFileSync } = require('node:child_process');
const { startMailServer } = require('./test-smtp');
const { DecodeSessions } = require('../../src/server/Decode');

const root = path.resolve(__dirname, '../..');
const python = path.join(root, 'src/analysis/.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');

function fixture(code, ...args) {
    return execFileSync(python, ['-B', '-c', 'from test_analyze_session import synthetic_recording; ' + code, ...args], {
        cwd: root, encoding: 'utf8',
        env: { ...process.env, PYTHONPATH: ['tests', 'src/analysis'].join(path.delimiter) },
    });
}

async function main() {
    const mails = [];
    const recipients = [];
    const sink = startMailServer(mails, 0, recipients);
    await once(sink, 'listening');
    const recDir = fs.mkdtempSync(path.join(os.tmpdir(), 'decode-report-'));
    try {
        Object.assign(process.env, {
            DECODE_MAIL_FILE: '', DECODE_ANALYSIS: 'true', EMAIL_HOST: '127.0.0.1',
            EMAIL_PORT: String(sink.address().port), EMAIL_USERNAME: '', EMAIL_FROM: 'demo@example.invalid',
        });
        const host = { id: 'host' };
        const peer = { id: 'dev', peer_name: 'Synthetic' };
        const room = { id: 'synthetic', getPeer: () => peer, sendTo() {} };
        const sessions = new DecodeSessions({
            recDir, canRecord: true, isPresenter: (_, person) => person === host, log: console,
            issueUpload: () => ({ fileName: peer.peer_name + '.webm' }),
            steps: {
                analyse: async (video) => fixture(
                    'import analyze_session as a; a.gaze_nc.gaze_of = lambda *args: (synthetic_recording()[0], {}); a.main()',
                    video
                ),
            },
        });
        assert(sessions.canEmail);
        const recording = JSON.parse(fixture('import json; print(json.dumps(synthetic_recording()[1]))'));
        const addresses = ['one@example.invalid', 'two@example.invalid'];
        for (const [index, email] of addresses.entries()) {
            peer.peer_name = 'Synthetic' + index;
            sessions.start(room, host, { developerId: peer.id, code: 'A', email });
            const { fileName } = sessions.grantUpload(room, peer);
            fs.writeFileSync(path.join(recDir, fileName), '');
            sessions.finish(room, peer, { recording });
            assert.throws(() => sessions.finish(room, peer, { recording }), /no running session/);
        }
        await sessions.queue;
        assert.equal(mails.length, 2);
        assert.deepEqual(recipients, addresses.map(address => 'RCPT TO:<' + address + '>'));
        for (const [index, mail] of mails.entries()) {
            assert(mail.includes('To: ' + addresses[index]));
            const attachment = mail.match(/Content-Disposition: attachment; filename="?report.pdf"?\r\n\r\n([\s\S]+?)\r\n--/i);
            assert(attachment);
            const pdf = fs.readFileSync(path.join(recDir, 'Synthetic' + index + '-report.pdf'));
            assert(pdf.equals(Buffer.from(attachment[1], 'base64')));
            assert(!mail.includes('text/html'));
            if (process.argv.includes('--check-text')) {
                const text = execFileSync('pdftotext', ['-', '-'], { input: pdf, encoding: 'utf8' });
                assert(text.includes('Synthetic' + index));
                assert(!text.includes('Synthetic' + (1 - index)));
            }
        }
        assert.equal(sessions.sessions.get(room.id).stage, 'reported');

        // "Analysis off" is refused outside development. There it leaves the video, its 90-minute limit and no report.
        const skipped = { developerId: peer.id, code: 'A', email: addresses[0], skipAnalysis: true };
        assert.throws(() => sessions.start(room, host, skipped), /development server/);
        sessions.allowTeamRecording = true;
        peer.peer_name = 'Skipped';
        sessions.start(room, host, skipped);
        const video = path.join(recDir, sessions.grantUpload(room, peer).fileName);
        fs.writeFileSync(video, '');
        sessions.finish(room, peer, { recording });
        await sessions.queue;
        assert.equal(sessions.sessions.get(room.id).stage, 'not_analysed');
        assert(fs.existsSync(video) && !fs.existsSync(path.join(recDir, 'Skipped-report.html')));
        assert(JSON.parse(fs.readFileSync(video + '.retention.json', 'utf8')).delete_at > Date.now());
        assert.equal(mails.length, 2);
        console.log('PASS: two sessions, two duplicate finishes rejected, one matching PDF per recipient, analysis off');
    } finally {
        sink.close();
        fs.rmSync(recDir, { recursive: true, force: true });
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
