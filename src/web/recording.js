/*
  DECODE (DEC-116, DEC-82): the recording of one session: the webcam video, and a list of what was on the
  screen and when.

  The video goes to the server while it is recorded, through MiroTalk's own upload (/recSync). The list is sent
  at the end. The analysis runs after the session, so it must know where the Developer was asked to look at each
  moment of the video. Every event has t_ms: milliseconds since recorder.start() was called, which is the start
  of the video. The recorder's own "start" event is not used: Chrome sends it 0.1 to 3.7 s late (measured in
  docs/dec-116-liquid-glass-ekranlar.md).

  Events:
    recorder_start_event                 the recorder's own "start" event, only to measure its delay
    window_size                          size of the page, at the start and after every change
    fullscreen { active }                entered or left full screen
    page_hidden / page_visible           the Developer switched tab or window
    camera_lost / recorder_error         the camera was unplugged or taken by another app, or the video failed
    calibration_start { try }            also after Restart
    dot_start / dot_end                  one calibration or validation dot, with its place in CSS px;
                                         validation dots have a round: before_reading or after_reading
    calibration_restart
    code_layout                          snippet, code panel and the 9 cells in CSS px
    code_start / code_end                the code was visible between these two
*/
const VIDEO_TYPES = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'];
const BITS_PER_SECOND = 8_000_000; // same as the DEC-39 pilot
const CHUNK_MS = 4000; // DEC-82
const UPLOAD_BYTES = 1_000_000; // MiroTalk's own upload size; a proxy may refuse larger requests

export class SessionRecording {
    /**
     * @param {MediaStream} stream Webcam only, no sound.
     * @param {{fileName: string, token: string}} upload Permission from the server for exactly one file.
     * @param {(reason: string) => void} onFailed The video cannot be completed: upload or camera lost.
     */
    constructor(stream, upload, onFailed) {
        this.stream = stream;
        this.upload = upload;
        this.onFailed = onFailed;
        this.events = [];
        this.uploads = Promise.resolve();
        this.uploadError = null;
        this.listeners = new AbortController();

        const track = stream.getVideoTracks()[0];
        const { width, height, frameRate } = track.getSettings();
        this.camera = { label: track.label, width, height, frame_rate: frameRate };
        this.recorder = new MediaRecorder(stream, {
            mimeType: VIDEO_TYPES.find((type) => MediaRecorder.isTypeSupported(type)),
            videoBitsPerSecond: BITS_PER_SECOND,
        });
        this.recorder.addEventListener('dataavailable', (event) => this.queueUpload(event.data));
        this.recorder.addEventListener('start', () => this.logEvent('recorder_start_event'));
        this.recorder.addEventListener('error', () => this.logEvent('recorder_error'));
        track.addEventListener('ended', () => {
            this.logEvent('camera_lost');
            this.onFailed('The camera was disconnected.');
        });

        this.zeroTime = performance.now();
        this.recorder.start(CHUNK_MS);
        this.startedAt = new Date().toISOString();
        this.logWindowSize();
        this.watchPage();
    }

    /** Adds one event to the list. */
    logEvent(type, details = {}) {
        this.events.push({ t_ms: Math.round((performance.now() - this.zeroTime) * 10) / 10, type, ...details });
    }

    logWindowSize() {
        this.logEvent('window_size', {
            width: window.innerWidth,
            height: window.innerHeight,
            device_pixel_ratio: window.devicePixelRatio,
        });
    }

    watchPage() {
        const { signal } = this.listeners;
        window.addEventListener('resize', () => this.logWindowSize(), { signal });
        document.addEventListener(
            'fullscreenchange',
            () => this.logEvent('fullscreen', { active: document.fullscreenElement !== null }),
            { signal }
        );
        document.addEventListener(
            'visibilitychange',
            () => this.logEvent(document.hidden ? 'page_hidden' : 'page_visible'),
            { signal }
        );
        // The browser asks before a running session is lost.
        window.addEventListener('beforeunload', (event) => event.preventDefault(), { signal });
    }

    /** Parts are sent one after another: the server appends them to the file in the order they arrive. */
    queueUpload(blob) {
        this.uploads = this.uploads.then(async () => {
            if (this.uploadError) return;
            try {
                await this.sendParts(blob);
            } catch (error) {
                // No second try: a part that arrived without an answer would be in the file twice.
                console.error('DECODE upload failed', error);
                this.uploadError = error;
                this.onFailed('The connection to the server was lost.');
            }
        });
    }

    async sendParts(blob) {
        for (let start = 0; start < blob.size; start += UPLOAD_BYTES) {
            const response = await fetch('/recSync?fileName=' + encodeURIComponent(this.upload.fileName), {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/octet-stream',
                    Authorization: `Bearer ${this.upload.token}`,
                },
                body: blob.slice(start, start + UPLOAD_BYTES),
            });
            if (!response.ok) throw new Error(`HTTP ${response.status} ${await response.text()}`);
        }
    }

    /**
     * Stops the video and this session's use of the camera. The camera of the call is a separate stream.
     *
     * @returns {Promise<object>} Description of the recording, once the whole video is on the server.
     */
    async stop() {
        const durationMs = Math.round(performance.now() - this.zeroTime);
        this.listeners.abort();
        if (this.recorder.state !== 'inactive') {
            const stopped = new Promise((resolve) => this.recorder.addEventListener('stop', resolve, { once: true }));
            this.recorder.stop();
            await stopped;
        }
        for (const track of this.stream.getTracks()) track.stop();
        await this.uploads;
        if (this.uploadError) throw this.uploadError;
        return {
            issue: 'DEC-70',
            version: 2,
            started_at: this.startedAt,
            clock: 't_ms = ms since recorder.start() was called (start of the video, approx.)',
            duration_ms: durationMs,
            camera: this.camera,
            video_type: this.recorder.mimeType,
            // window.screen: MiroTalk's Room.js has a variable of its own named screen
            screen: { width: window.screen.width, height: window.screen.height },
            browser: navigator.userAgent,
            events: this.events,
        };
    }
}
