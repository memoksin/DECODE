'use strict';

/*
  DECODE (DEC-86): meetings that an Interviewer opens with one button and shares with a link.

  The browser that opens a meeting gets a secret key in a cookie. The key, not the name or the order of joining,
  makes someone the Interviewer. MiroTalk alone would make the first person the presenter, and would pass the
  role to the Developer when the Interviewer leaves.

  The meeting ends with its Interviewer: at once when they leave on purpose. After a lost connection or a page
  reload the recording stops at once, and the meeting waits 30 seconds for the same key to come back.

  Rooms with other names keep MiroTalk's own rules.
*/

const crypto = require('crypto');

const ROOM_NAME = /^decode-[0-9a-f]{16}$/; // not every decode-...: people name their own rooms like that
const RETURN_MS = 30 * 1000;
const UNUSED_MS = 12 * 60 * 60 * 1000;
const LOCAL_ADDRESSES = ['127.0.0.1', '::1', '::ffff:127.0.0.1'];
const LOCAL_HOST = /^(localhost|127\.0\.0\.1)(:\d+)?$/;
const PROXY_HEADERS = ['x-forwarded-for', 'x-forwarded-host', 'forwarded', 'tailscale-funnel-request'];

const cookieName = (roomId) => `decode_host_${roomId}`;

/** Compares two texts without showing by its duration how much of them is equal. */
function isSameSecret(first, second) {
    const digest = (text) => crypto.createHash('sha256').update(text).digest();
    return crypto.timingSafeEqual(digest(first), digest(second));
}

class DecodeRooms {
    /**
     * @param {object} options
     * @param {(room) => void} options.stopRecording The Interviewer is gone: nothing more may be recorded.
     * @param {(room) => void} options.closeRoom Sends everybody out.
     * @param {boolean} [options.onlyOpened] Refuse all meetings that were not opened here (public server).
     */
    constructor({ stopRecording, closeRoom, onlyOpened = false }) {
        Object.assign(this, { stopRecording, closeRoom, onlyOpened });
        this.meetings = new Map(); // room id -> { key, hostId: the Interviewer's connection or null, timer }
    }

    /** True for a request from a browser on this computer, sent by our own page and not through the tunnel. */
    mayOpen({ socket, headers }) {
        return (
            LOCAL_ADDRESSES.includes(socket.remoteAddress) &&
            !PROXY_HEADERS.some((name) => headers[name]) &&
            LOCAL_HOST.test(headers.host) &&
            [`http://${headers.host}`, `https://${headers.host}`].includes(headers.origin)
        );
    }

    reportEmail(roomId, peerId) {
        return this.isHost(roomId, peerId) ? this.meetings.get(roomId).email : '';
    }

    /** The host cookie stays in the Interviewer's browser. */
    open(email = '') {
        const roomId = `decode-${crypto.randomBytes(8).toString('hex')}`;
        const meeting = { email, key: crypto.randomBytes(32).toString('hex'), hostId: null, timer: null };
        meeting.timer = setTimeout(() => this.meetings.delete(roomId), UNUSED_MS);
        meeting.timer.unref();
        this.meetings.set(roomId, meeting);
        return { roomId, cookie: `${cookieName(roomId)}=${meeting.key}` };
    }

    /** The names of open() are reserved, so a closed meeting still follows these rules. */
    isDecodeRoom(roomId) {
        return ROOM_NAME.test(roomId);
    }

    isOpen(roomId) {
        return this.meetings.has(roomId);
    }

    /** A closed meeting must not start again from its old link. */
    mayCreate(roomId) {
        if (this.isOpen(roomId)) return true;
        return !this.onlyOpened && !this.isDecodeRoom(roomId);
    }

    isHost(roomId, peerId) {
        const hostId = this.meetings.get(roomId)?.hostId;
        return Boolean(hostId) && hostId === peerId;
    }

    /**
     * Notes who joined. Returns true for the Interviewer, whose return also stops the countdown. The newest
     * connection counts: after a lost network the server may still list the old one.
     */
    join(room, peerId, cookieHeader) {
        if (!this.hasKey(room.id, cookieHeader)) return false;
        const meeting = this.meetings.get(room.id);
        clearTimeout(meeting.timer);
        if (meeting.hostId && meeting.hostId !== peerId) this.stopRecording(room);
        meeting.hostId = peerId;
        return true;
    }

    /** True for the browser that opened this meeting. */
    hasKey(roomId, cookieHeader) {
        const meeting = this.meetings.get(roomId);
        if (!meeting) return false;
        const prefix = `${cookieName(roomId)}=`;
        const cookie = String(cookieHeader || '')
            .split('; ')
            .find((candidate) => candidate.startsWith(prefix));
        return cookie !== undefined && isSameSecret(cookie.slice(prefix.length), meeting.key);
    }

    /** Someone left. Only the Interviewer's newest connection matters: a reloaded page may join first. */
    leave(room, peerId, { onPurpose }) {
        const meeting = this.meetings.get(room?.id);
        if (!this.isHost(room?.id, peerId)) return;
        meeting.hostId = null;
        this.stopRecording(room);
        if (onPurpose) {
            this.close(room);
            return;
        }
        meeting.timer = setTimeout(() => this.close(room), RETURN_MS);
        meeting.timer.unref();
    }

    close(room) {
        this.meetings.delete(room.id);
        this.closeRoom(room);
    }
}

module.exports = { DecodeRooms };
