const net = require('net');

/** Accepts mails and keeps them as text. Just enough SMTP for nodemailer. */
function startMailServer(mails, port, recipients = []) {
    return net
        .createServer((socket) => {
            let mail = null;
            socket.write('220 test\r\n');
            socket.on('error', () => {});
            socket.on('data', (data) => {
                const text = data.toString();
                if (mail === null && /^RCPT TO:/i.test(text)) recipients.push(text.trim());
                if (mail !== null) {
                    mail += text;
                    if (!mail.endsWith('\r\n.\r\n')) return;
                    mails.push(mail);
                    mail = null;
                    socket.write('250 ok\r\n');
                } else if (/^DATA/i.test(text)) {
                    mail = '';
                    socket.write('354 go\r\n');
                } else if (/^QUIT/i.test(text)) {
                    socket.end('221 bye\r\n');
                } else {
                    socket.write('250 ok\r\n');
                }
            });
        })
        .listen(port, '127.0.0.1');
}

module.exports = { startMailServer };
