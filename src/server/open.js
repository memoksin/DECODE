'use strict';

/*
  DECODE (DEC-86): starts everything that an interview between two computers needs, with one command.

    node src/server/open.js            the Developer can be anywhere; the link works like a Zoom link
    node src/server/open.js --local    both computers in the same Wi-Fi, no tunnel
    node src/server/open.js --address=100.x.y.z    both computers in the same Tailscale network (works on Windows)
    ... --team                         also offers "Team recording" and "Analysis off" (development only, see Decode.js)

  Then open the printed address on this computer and press "Open session".

  Three programs run until Ctrl+C:
    MiroTalk             the meeting and the DECODE session
    Tailscale Funnel     a fixed public https address for this computer; the Developer installs nothing
    coturn               passes camera and sound through the same tunnel (turn.js)

  Needs once: `brew install tailscale coturn` and a Tailscale account. The first start prints an address for
  signing in, and may print another one for switching Funnel on (docs/dec-86-uzaktan-baglanti.md).
*/

const { execFileSync, spawn } = require('child_process');
const crypto = require('crypto');
const { once } = require('events');
const fs = require('fs');
const os = require('os');
const path = require('path');

const MIROTALK = path.join(__dirname, '../../app/mirotalk');
const WEB_PORT = 3010;
const TURN_PORT = 3478;
const PUBLIC_WEB_PORT = 443; // Funnel allows only 443, 8443 and 10000
const PUBLIC_TURN_PORT = 8443;
const SERVER_LOG = path.join(os.tmpdir(), 'decode-server.log'); // of the last start
const TAILSCALE_STATE = path.join(os.homedir(), '.decode-tailscale'); // the sign-in is kept here
const TAILSCALE_NAME = 'decode'; // first part of the public address

/** An error that the person at the keyboard can solve. Shown without a stack trace. */
class SetupError extends Error {}

/** True when a program can be started by its name. */
function isInstalled(name) {
    return (process.env.PATH || '').split(path.delimiter).some((folder) => fs.existsSync(path.join(folder, name)));
}

/** Address of this computer in the Wi-Fi. Media goes there, directly or from the relay. */
function localAddress(interfaces = os.networkInterfaces()) {
    const names = ['en0', 'en1', ...Object.keys(interfaces).filter((name) => /^(eth|wlan|Wi-Fi|Ethernet)/.test(name))];
    for (const name of names) {
        const found = interfaces[name]?.find(
            ({ family, internal, address }) => family === 'IPv4' && !internal && !address.startsWith('169.254.')
        );
        if (found) return found.address;
    }
    throw new SetupError('This computer is not in a network.');
}

/** The address given with --address=, or null. It must belong to this computer, or no media would arrive. */
function chosenAddress(args, interfaces = os.networkInterfaces()) {
    const option = args.find((arg) => arg.startsWith('--address='));
    if (!option) return null;
    const address = option.slice('--address='.length);
    const isOurs = Object.values(interfaces)
        .flat()
        .some((entry) => entry.family === 'IPv4' && !entry.internal && entry.address === address);
    if (!isOurs) throw new SetupError(`${address || 'The address'} is not an address of this computer.`);
    return address;
}

/**
 * Settings of coturn. It listens only on this computer, behind the tunnel, and may send only to this computer:
 * without the peer rules a stranger could use it to reach other devices in the Wi-Fi.
 */
function turnSettings({ address, secret, folder }) {
    return [
        'listening-ip=127.0.0.1',
        `listening-port=${TURN_PORT}`,
        `relay-ip=${address}`,
        'min-port=49160',
        'max-port=49200',
        'no-udp',
        'no-tls',
        'no-tcp-relay',
        'no-multicast-peers',
        `allowed-peer-ip=${address}`,
        'denied-peer-ip=0.0.0.0-255.255.255.255',
        'denied-peer-ip=::-ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff',
        'use-auth-secret',
        `static-auth-secret=${secret}`,
        'realm=decode',
        'fingerprint',
        'total-quota=40',
        `userdb=${path.join(folder, 'turndb')}`,
        `pidfile=${path.join(folder, 'turn.pid')}`,
        'log-file=stdout',
        '',
    ].join('\n');
}

/**
 * Starts a Tailscale of its own for DECODE, waits until it is signed in and opens the tunnel. It needs no administrator rights,
 * changes no network settings, and leaves another Tailscale on this computer alone.
 *
 * @returns {Promise<{daemon: object, ask: string[], name: string}>} The process, the options that every
 *   tailscale command needs, and the public name of this computer.
 */
async function startTailscale(folder) {
    fs.mkdirSync(TAILSCALE_STATE, { recursive: true, mode: 0o700 });
    const socket = path.join(folder, 'tailscale.sock');
    const daemonArgs = [
        '--tun=userspace-networking',
        '--port=0',
        `--statedir=${TAILSCALE_STATE}`,
        `--socket=${socket}`,
    ];
    const log = fs.openSync(path.join(folder, 'tailscale.log'), 'w');
    const daemon = spawn('tailscaled', daemonArgs, { stdio: ['ignore', log, log] });
    const ask = [`--socket=${socket}`];
    try {
        for (let attempt = 0; !fs.existsSync(socket); attempt++) {
            if (attempt === 50) throw new SetupError('Tailscale did not start.');
            await new Promise((resolve) => setTimeout(resolve, 200));
        }
        // The first time it prints an address for signing in, and waits.
        const signIn = spawn('tailscale', [...ask, 'up', `--hostname=${TAILSCALE_NAME}`], { stdio: 'inherit' });
        const [exitCode] = await once(signIn, 'exit');
        if (exitCode !== 0) throw new SetupError('Tailscale is not signed in.');
        openTunnel(ask);
        const status = JSON.parse(execFileSync('tailscale', [...ask, 'status', '--json'], { encoding: 'utf8' }));
        return { daemon, ask, name: status.Self.DNSName.replace(/\.$/, '') };
    } catch (error) {
        daemon.kill();
        throw error;
    }
}

/** Makes both ports public. One after the other: Tailscale refuses two changes at the same time. */
function openTunnel(ask) {
    const funnel = (...args) => execFileSync('tailscale', [...ask, 'funnel', ...args], { stdio: 'inherit' });
    funnel('reset');
    funnel('--bg', `--https=${PUBLIC_WEB_PORT}`, `http://127.0.0.1:${WEB_PORT}`);
    funnel('--bg', `--tls-terminated-tcp=${PUBLIC_TURN_PORT}`, `tcp://127.0.0.1:${TURN_PORT}`);
}

/** Environment of MiroTalk. Meetings that were not opened with the button are refused. */
function serverSettings({ address, team, publicUrl, turnSecret, turnUrl }) {
    const settings = {
        NODE_ENV: team ? 'development' : 'production',
        JWT_SECRET: crypto.randomBytes(32).toString('hex'),
        SERVER_LISTEN_PORT: String(WEB_PORT),
        SERVER_HOST_URL: publicUrl,
        SFU_ANNOUNCED_IP: address,
        RECORDING_ENABLED: 'true',
        DECODE_ANALYSIS: 'true',
        DECODE_MAIL_FILE: path.join(os.homedir(), '.config', 'decode', 'mail.json'),
        DECODE_ONLY_OPENED: 'true',
        DECODE_PUBLIC_URL: publicUrl,
    };
    if (!turnUrl) return settings;
    return { ...settings, TRUST_PROXY: 'true', DECODE_TURN_URL: turnUrl, DECODE_TURN_SECRET: turnSecret };
}

/** Starts the programs. When one of them ends, all end: a half-working meeting is harder to understand. */
function run(programs, cleanUp, running = []) {
    const children = [...running];
    let stopping = false;
    const stopAll = (exitCode) => {
        if (stopping) return;
        stopping = true;
        for (const child of children) child.kill();
        cleanUp();
        process.exitCode = exitCode;
    };
    for (const { name, command, args, options } of programs) {
        const child = spawn(command, args, { stdio: ['ignore', 'inherit', 'inherit'], ...options });
        child.on('error', (error) => {
            console.error(`${name} did not start: ${error.message}`);
            stopAll(1);
        });
        child.on('exit', (code) => {
            if (!stopping) console.error(`${name} ended (${code}). Everything is stopped. Server log: ${SERVER_LOG}`);
            stopAll(1);
        });
        children.push(child);
    }
    for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => stopAll(0));
}

/** Waits until the meeting server answers, then prints where to go. A server that ended has said so itself. */
async function showAddress() {
    const address = `http://localhost:${WEB_PORT}/decode/open.html`;
    while (process.exitCode === undefined) {
        const response = await fetch(address).catch(() => null); // not started yet
        if (response?.ok) {
            console.log(`\n  DECODE is running. Keep this window open; Ctrl+C stops it.`);
            console.log(`  Open on this computer:  ${address}`);
            console.log(`  Server log:             ${SERVER_LOG}\n`);
            return;
        }
        await new Promise((resolve) => setTimeout(resolve, 300));
    }
}

async function main(args) {
    // Another server would answer in place of ours. After Ctrl+C the old one may need 30 seconds to end.
    const isBusy = await fetch(`http://localhost:${WEB_PORT}/`).then(
        () => true,
        () => false
    );
    if (isBusy) throw new SetupError(`Port ${WEB_PORT} is in use: DECODE is already running or still closing.`);
    const team = args.includes('--team');
    const chosen = chosenAddress(args);
    const address = chosen || localAddress();
    const server = { name: 'MiroTalk', command: process.execPath, args: ['app/src/Server.js'] };
    // MiroTalk writes hundreds of lines, which would push the address off the screen.
    fs.rmSync(SERVER_LOG, { force: true });
    const log = fs.openSync(SERVER_LOG, 'w', 0o600);
    const startServer = (settings) => ({
        ...server,
        options: { cwd: MIROTALK, env: { ...process.env, ...settings }, stdio: ['ignore', log, log] },
    });

    if (chosen || args.includes('--local')) {
        const publicUrl = `https://${address}:${WEB_PORT}`;
        run([startServer(serverSettings({ address, team, publicUrl }))], () => {});
        await showAddress();
        return;
    }

    const missing = ['tailscale', 'tailscaled', 'turnserver'].filter((name) => !isInstalled(name));
    if (missing.length) throw new SetupError('Install the tools first: brew install tailscale coturn');
    const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'decode-')); // only this user can read it
    const { daemon, ask, name } = await startTailscale(folder);

    const turnSecret = crypto.randomBytes(32).toString('hex');
    const settingsFile = path.join(folder, 'turnserver.conf');
    fs.writeFileSync(settingsFile, turnSettings({ address, secret: turnSecret, folder }), { mode: 0o600 });

    const publicUrl = `https://${name}`;
    const turnUrl = `turns:${name}:${PUBLIC_TURN_PORT}?transport=tcp`;
    run(
        [
            startServer(serverSettings({ address, team, publicUrl, turnSecret, turnUrl })),
            { name: 'coturn', command: 'turnserver', args: ['-c', settingsFile], options: { stdio: 'ignore' } },
        ],
        () => fs.rmSync(folder, { recursive: true, force: true }),
        [daemon]
    );
    await showAddress();
}

if (require.main === module) {
    main(process.argv.slice(2)).catch((error) => {
        console.error(error instanceof SetupError ? error.message : error);
        process.exitCode = 1;
    });
}

module.exports = { chosenAddress, localAddress, serverSettings, turnSettings };
