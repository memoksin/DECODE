'use strict';

const should = require('should');

const { mock } = require('node:test');
const { DecodeRooms } = require('../../../src/server/DecodeRooms');
const { iceServers } = require('../../../src/server/turn');

const SECOND = 1000;

describe('test-DecodeRooms', () => {
    let rooms, stopped, closed;

    beforeEach(() => {
        mock.timers.enable({ apis: ['setTimeout', 'Date'], now: 1_800_000_000_000 });
        stopped = [];
        closed = [];
        rooms = new DecodeRooms({
            stopRecording: (room) => stopped.push(room.id),
            closeRoom: (room) => closed.push(room.id),
        });
    });

    afterEach(() => mock.timers.reset());

    /** A meeting opened by an Interviewer who has joined it, and a Developer. */
    function meeting() {
        const { roomId, cookie } = rooms.open();
        const room = { id: roomId };
        rooms.join(room, 'host-1', cookie).should.equal(true);
        rooms.join(room, 'developer', '').should.equal(false);
        return { room, cookie };
    }

    it('only prefills the report address for the host of that room', () => {
        const { roomId, cookie } = rooms.open('host@example.org');
        rooms.join({ id: roomId }, 'host', cookie);
        rooms.reportEmail(roomId, 'host').should.equal('host@example.org');
        rooms.reportEmail(roomId, 'developer').should.equal('');
        rooms.reportEmail(rooms.open().roomId, 'host').should.equal('');
    });

    it('gives every meeting its own unguessable name and key', () => {
        const [first, second] = [rooms.open(), rooms.open()];
        first.roomId.should.match(/^decode-[0-9a-f]{16}$/);
        first.roomId.should.not.equal(second.roomId);
        first.cookie.should.not.equal(second.cookie);
        rooms.join({ id: first.roomId }, 'x', second.cookie).should.equal(false);
    });

    it('takes the first person without the key as a guest, even in an empty meeting', () => {
        const { roomId } = rooms.open();
        rooms.join({ id: roomId }, 'early', '').should.equal(false);
        rooms.isHost(roomId, 'early').should.equal(false);
    });

    it('refuses broken, empty and near keys', () => {
        const { roomId, cookie } = rooms.open();
        for (const wrong of [undefined, '', 'x', `decode_host_${roomId}=`, `${cookie}0`, cookie.slice(0, -1)]) {
            rooms.join({ id: roomId }, 'x', wrong).should.equal(false);
        }
        rooms.join({ id: roomId }, 'x', `a=b; ${cookie}; c=d`).should.equal(true);
    });

    it('closes at once when the Interviewer leaves on purpose', () => {
        const { room } = meeting();
        rooms.leave(room, 'host-1', { onPurpose: true });
        closed.should.deepEqual([room.id]);
        rooms.isOpen(room.id).should.equal(false);
    });

    it('stops the recording at once and waits 30 seconds when the connection is lost', () => {
        const { room } = meeting();
        rooms.leave(room, 'host-1', { onPurpose: false });
        stopped.should.deepEqual([room.id]);
        mock.timers.tick(30 * SECOND - 1);
        closed.should.be.empty();
        mock.timers.tick(1);
        closed.should.deepEqual([room.id]);
    });

    it('stays open when the same Interviewer comes back, with a new connection', () => {
        const { room, cookie } = meeting();
        rooms.leave(room, 'host-1', { onPurpose: false });
        mock.timers.tick(29 * SECOND);
        rooms.join(room, 'host-2', cookie).should.equal(true);
        mock.timers.tick(60 * SECOND);
        closed.should.be.empty();
        rooms.isHost(room.id, 'host-2').should.equal(true);
        rooms.isHost(room.id, 'host-1').should.equal(false);
    });

    it('does not count another person as the Interviewer who came back', () => {
        const { room } = meeting();
        rooms.leave(room, 'host-1', { onPurpose: false });
        rooms.join(room, 'somebody', '').should.equal(false);
        mock.timers.tick(30 * SECOND);
        closed.should.deepEqual([room.id]);
    });

    it('stops the recording when a new page joins before the server notices that the old one is gone', () => {
        const { room, cookie } = meeting();
        rooms.join(room, 'host-2', cookie).should.equal(true);
        stopped.should.deepEqual([room.id]);
        rooms.isHost(room.id, 'host-1').should.equal(false);
        rooms.leave(room, 'host-1', { onPurpose: false });
        mock.timers.tick(60 * SECOND);
        stopped.should.have.length(1);
        closed.should.be.empty();
        rooms.leave(room, 'host-2', { onPurpose: true });
        closed.should.deepEqual([room.id]);
    });

    it('does not stop the recording when the same connection joins twice', () => {
        const { room, cookie } = meeting();
        rooms.join(room, 'host-1', cookie).should.equal(true);
        stopped.should.be.empty();
        rooms.isHost(room.id, 'host-1').should.equal(true);
    });

    it('knows the key without counting its owner as present: the join may still be refused', () => {
        const { room, cookie } = meeting();
        rooms.leave(room, 'host-1', { onPurpose: false });
        rooms.hasKey(room.id, cookie).should.equal(true);
        rooms.hasKey(room.id, '').should.equal(false);
        rooms.hasKey('other', cookie).should.equal(false);
        mock.timers.tick(30 * SECOND);
        closed.should.deepEqual([room.id]);
    });

    it('does nothing when the Developer leaves, or in a meeting that was not opened here', () => {
        const { room } = meeting();
        rooms.leave(room, 'developer', { onPurpose: true });
        rooms.leave({ id: 'other' }, 'x', { onPurpose: true });
        rooms.leave(undefined, 'x', { onPurpose: true });
        mock.timers.tick(60 * SECOND);
        stopped.should.be.empty();
        closed.should.be.empty();
        rooms.isOpen('other').should.equal(false);
    });

    it('refuses a closed or invented meeting; other names only when the server is open to them', () => {
        const { room } = meeting();
        rooms.mayCreate(room.id).should.equal(true);
        rooms.leave(room, 'host-1', { onPurpose: true });
        rooms.mayCreate(room.id).should.equal(false);
        rooms.mayCreate('decode-0000000000000000').should.equal(false);
        rooms.mayCreate('other').should.equal(true);
        rooms.mayCreate('decode-hoca2').should.equal(true); // a name that somebody typed
        const strict = new DecodeRooms({ stopRecording() {}, closeRoom() {}, onlyOpened: true });
        strict.mayCreate('other').should.equal(false);
        strict.mayCreate(strict.open().roomId).should.equal(true);
    });

    it('forgets a meeting that nobody hosted for 12 hours', () => {
        const { roomId } = rooms.open();
        mock.timers.tick(12 * 60 * 60 * SECOND);
        rooms.mayCreate(roomId).should.equal(false);
    });

    it('opens meetings only for a browser on this computer', () => {
        const local = {
            socket: { remoteAddress: '::ffff:127.0.0.1' },
            headers: { host: 'localhost:3010', origin: 'http://localhost:3010' },
        };
        rooms.mayOpen(local).should.equal(true);
        const wrong = [
            { socket: { remoteAddress: '192.168.0.20' } },
            { headers: { ...local.headers, 'x-forwarded-for': '203.0.113.5' } }, // came through the tunnel
            { headers: { ...local.headers, 'tailscale-funnel-request': '?1' } },
            { headers: { ...local.headers, origin: 'https://evil.example' } }, // another site in the same browser
            { headers: { host: 'localhost:3010' } },
            { headers: { host: 'evil.example:3010', origin: 'http://evil.example:3010' } }, // DNS rebinding
        ];
        for (const change of wrong) rooms.mayOpen({ ...local, ...change }).should.equal(false);
    });
});

describe('test-DecodeTurn', () => {
    it('gives nothing without a relay', () => {
        should(iceServers({}, 0)).deepEqual([]);
        should(iceServers({ DECODE_TURN_URL: 'turns:x' }, 0)).deepEqual([]);
    });

    it('gives credentials that expire, in the form that coturn checks', () => {
        const settings = {
            DECODE_TURN_URL: 'turns:mac.example.ts.net:8443?transport=tcp',
            DECODE_TURN_SECRET: 'secret',
        };
        const [server] = iceServers(settings, 1_000_000);
        server.urls.should.equal(settings.DECODE_TURN_URL);
        server.username.should.equal(`${1000 + 6 * 60 * 60}:decode`);
        const expected = require('crypto').createHmac('sha1', 'secret').update(server.username).digest('base64');
        server.credential.should.equal(expected);
    });
});
