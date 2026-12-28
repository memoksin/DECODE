'use strict';

/*
  DECODE (DEC-86): the media relay for a Developer in another network.

  The tunnel carries only web traffic, but camera and sound travel as WebRTC. A browser that cannot reach this
  computer directly sends them through a TURN relay (coturn, started by src/server/open.js), and the relay is
  reached through the same tunnel. In the same Wi-Fi the browser still takes the direct way.
*/

const crypto = require('crypto');

const VALID_SECONDS = 6 * 60 * 60; // longer than any interview

/**
 * The relay and a password for it, in the form that a browser needs. Empty when there is no relay.
 *
 * coturn checks the password itself (use-auth-secret): the name holds the expiry time, the password signs it.
 */
function iceServers({ DECODE_TURN_URL: urls, DECODE_TURN_SECRET: secret } = process.env, now = Date.now()) {
    if (!urls || !secret) return [];
    const username = `${Math.floor(now / 1000) + VALID_SECONDS}:decode`;
    const credential = crypto.createHmac('sha1', secret).update(username).digest('base64');
    return [{ urls, username, credential }];
}

module.exports = { iceServers };
