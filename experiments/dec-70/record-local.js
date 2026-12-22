// Run from the repository root with playwright-core and installed Chrome.
// No room, server, microphone, permission grant or camera device is involved.
const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');

async function check() {
    await fs.mkdir('local/check', {recursive:true});
    const browser = await chromium.launch({channel: 'chrome', headless: true});
    try {
        const page = await browser.newPage({offline: true});
        await page.route('**/*', route => route.abort());
        await page.setContent('<select id="recordingTypeSelect"><option>camera</option></select><canvas width="640" height="360"></canvas>');
        await page.addScriptTag({path: 'app/mirotalk/public/js/FixWebmDuration.js'});
        await page.addScriptTag({path: 'app/mirotalk/public/js/RoomClient.js'});
        const result = await page.evaluate(async () => {
            const canvas = document.querySelector('canvas');
            const ctx = canvas.getContext('2d');
            let count = 0;
            const timer = setInterval(() => {
                ctx.fillStyle = '#143046';
                ctx.fillRect(0,0,640,360);
                ctx.fillStyle = '#54e3ba';
                ctx.fillRect(30 + count++ * 5,140,12,80);
                ctx.font = '22px sans-serif';
                ctx.fillText('DECODE   /   Synthetic stream   /   ' + count,30,60);
            }, 1000 / 30);
            const noop = () => {};
            window.recCodecs = '';
            window.bytesToSize = String;
            window.getDataTimeString = () => 'synthetic';
            window.MixedAudioRecorder = class {
                getMixedAudioStream() { return new MediaStream(); }
                stopMixedAudioStream() {}
            };
            let saved;
            // Keep the actual recording and blob handlers, substitute the meeting UI and download.
            const client = window.rc = Object.assign(Object.create(RoomClient.prototype), {
                localVideoStream:canvas.captureStream(30), mediaRecorder:null, recScreenAudioTracks:[],
                recording:{recServerSide:false,recSyncServerRecording:false},
                getId:()=>({}), event:noop, recordingAction:noop, sound:noop,
                toggleVideoAudioTabs:noop, disableRecordingOptions:noop, cleanLastRecordingInfo:noop,
                saveLastRecordingInfo:noop, showRecordingInfo:noop,
                handleRecordingError:message=>{throw new Error(message)},
                saveRecordingInLocalDevice:async (blob,name)=>{saved={blob,name}}
            });
            client.startRecording();
            await new Promise(resolve=>setTimeout(resolve,3200));
            await client.stopRecording();
            clearInterval(timer);
            client.localVideoStream.getTracks().forEach(track=>track.stop());
            const bytes = Array.from(new Uint8Array(await saved.blob.arrayBuffer()));
            return {bytes,name:saved.name,chunks:recordedBlobs.length,pending:client.hasPendingRecordingSave()};
        });
        assert.equal(result.name,'Rec_synthetic.webm');
        assert.equal(result.pending,false);
        assert.ok(result.chunks >= 2 && result.bytes.length > 100);
        await fs.writeFile('local/check/synthetic.webm', Buffer.from(result.bytes));
        console.log(browser.version(), result.name, result.chunks, result.bytes.length);
    } finally { await browser.close(); }
}
check().catch(error=>{console.error(error);process.exitCode=1;});
