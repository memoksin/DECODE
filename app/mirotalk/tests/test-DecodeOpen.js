'use strict';

require('should');

const { chosenAddress, localAddress, serverSettings, turnSettings } = require('../../../src/server/open');

describe('test-DecodeOpen', () => {
    it('finds the Wi-Fi address and skips the others', () => {
        const ipv4 = (address, internal = false) => ({ family: 'IPv4', address, internal });
        localAddress({
            lo0: [ipv4('127.0.0.1', true)],
            utun4: [ipv4('100.64.0.1')],
            en0: [{ family: 'IPv6', address: 'fe80::1', internal: false }, ipv4('192.168.0.109')],
        }).should.equal('192.168.0.109');
        (() => localAddress({ en0: [ipv4('169.254.3.4')], utun4: [ipv4('100.64.0.1')] })).should.throw(
            /not in a network/
        );
    });

    it('takes a chosen address only when it belongs to this computer', () => {
        const interfaces = { Tailscale: [{ family: 'IPv4', address: '100.64.0.1', internal: false }] };
        chosenAddress(['--address=100.64.0.1'], interfaces).should.equal('100.64.0.1');
        (chosenAddress(['--local'], interfaces) === null).should.equal(true);
        for (const wrong of ['--address=100.64.0.2', '--address=']) {
            (() => chosenAddress([wrong], interfaces)).should.throw(/not an address of this computer/);
        }
    });

    it('lets the relay listen and send only to this computer', () => {
        const lines = turnSettings({ address: '192.168.0.109', secret: 's', folder: '/tmp/x' }).split('\n');
        lines.should.containEql('listening-ip=127.0.0.1');
        lines.should.containEql('use-auth-secret');
        lines.should.containEql('no-tcp-relay');
        lines.should.containEql('denied-peer-ip=0.0.0.0-255.255.255.255');
        lines.filter((line) => line.startsWith('allowed-peer-ip')).should.deepEqual(['allowed-peer-ip=192.168.0.109']);
    });

    it('is production unless the team recording is wanted, and always refuses other meetings', () => {
        const base = { address: '192.168.0.109', publicUrl: 'https://mac.example.ts.net' };
        const settings = serverSettings({ ...base, team: false });
        settings.NODE_ENV.should.equal('production');
        settings.DECODE_ANALYSIS.should.equal('true');
        settings.RECORDING_ENABLED.should.equal('true');
        settings.DECODE_ONLY_OPENED.should.equal('true');
        settings.should.not.have.property('DECODE_TURN_SECRET');
        serverSettings({ ...base, team: true }).NODE_ENV.should.equal('development');
        serverSettings({ ...base, turnUrl: 'turns:x', turnSecret: 's' }).DECODE_TURN_SECRET.should.equal('s');
    });
});
