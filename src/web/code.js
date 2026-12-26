/*
  DECODE (DEC-83, DEC-116): code screen (SRS UI-3).

  The code is the original snippet image from Peitek et al. (2022), so the 3x3 grid on it matches the lab data
  cell for cell. The image is unchanged, on plain white, with its aspect ratio kept and as large as the window
  allows (DEC-101: at least 60% of the screen).

  Cells A-I are equal thirds of the image, row by row (A B C / D E F / G H I). The Developer never sees them.
  The Interviewer ends the reading (team decision, docs/dec-96-diyagram-uyumu.md), so there is no button here.
  The panel and cell bounds in CSS px, and the start and end of reading, go into the recording.
*/
import { element } from './dom.js';
import { enterFullscreen } from './fullscreen.js';

// Snippets chosen in DEC-87 (docs/dec-87-kod-secimi.md); sizes are the dataset's own pixels.
// src/server/Decode.js checks the same letters, src/analysis/analyze_session.py uses the same names.
const SNIPPETS = {
    A: { name: 'LengthOfLast', file: 'code/LengthOfLast.png', width: 747, height: 435 },
    B: { name: 'InsertSort', file: 'code/InsertSort.png', width: 615, height: 385 },
};
const GRID_SIZE = 3;
const CELL_NAMES = 'ABCDEFGHI';
const MARGIN_PX = 16; // white space around the code

export const CODE_HTML = `
<div class="code-view" id="code-view" hidden>
  <div class="code-bar">
    <strong>Read the code below</strong>
    <span class="rec">REC</span>
  </div>
  <div class="code-paper" id="code-paper">
    <div class="code-panel" id="code-panel"><img id="code-image" alt="Java code to read"></div>
  </div>
</div>`;

export class CodeView {
    /**
     * @param {"A" | "B"} code Chosen by the Interviewer.
     * @param {import('./recording.js').SessionRecording} recording
     */
    constructor(code, recording) {
        this.snippet = SNIPPETS[code];
        this.recording = recording;
        this.closed = false;
        this.onResize = () => this.layOut();
        // loaded early, so the code appears at once
        element('code-image').src = new URL(this.snippet.file, import.meta.url).href;
    }

    close() {
        this.closed = true;
        window.removeEventListener('resize', this.onResize);
        element('code-view').hidden = true;
    }

    /** The Interviewer ended the reading. */
    finish() {
        this.recording.logEvent('code_end');
        this.close();
    }

    /**
     * Shows the code. Full screen comes first, so the code does not move after it appears.
     *
     * @returns {Promise<boolean>} False when the session was ended meanwhile.
     */
    async open() {
        await enterFullscreen();
        await element('code-image').decode();
        if (this.closed) return false;
        element('code-view').hidden = false;
        window.addEventListener('resize', this.onResize);
        this.layOut();
        this.recording.logEvent('code_start');
        return true;
    }

    /** Biggest centred rectangle in the white area with the image's aspect ratio; viewport CSS px. */
    fitPanel(box) {
        const scale = Math.min(
            (box.width - 2 * MARGIN_PX) / this.snippet.width,
            (box.height - 2 * MARGIN_PX) / this.snippet.height
        );
        const width = this.snippet.width * scale;
        const height = this.snippet.height * scale;
        const left = box.left + (box.width - width) / 2;
        const top = box.top + (box.height - height) / 2;
        return { left, top, width, height };
    }

    /** The 9 cells as equal thirds of the panel, row by row; viewport CSS px. */
    cellBounds(rect) {
        return Array.from(CELL_NAMES, (name, index) => {
            const row = Math.floor(index / GRID_SIZE);
            const column = index % GRID_SIZE;
            return {
                name,
                x1: Math.round(rect.left + (rect.width * column) / GRID_SIZE),
                y1: Math.round(rect.top + (rect.height * row) / GRID_SIZE),
                x2: Math.round(rect.left + (rect.width * (column + 1)) / GRID_SIZE),
                y2: Math.round(rect.top + (rect.height * (row + 1)) / GRID_SIZE),
            };
        });
    }

    /** Places the code panel and records its bounds. Runs again when the window size changes. */
    layOut() {
        const box = element('code-paper').getBoundingClientRect();
        const rect = this.fitPanel(box);
        Object.assign(element('code-panel').style, {
            left: rect.left - box.left + 'px',
            top: rect.top - box.top + 'px',
            width: rect.width + 'px',
            height: rect.height + 'px',
        });
        this.recording.logEvent('code_layout', {
            snippet: this.snippet.name,
            viewport: { width: window.innerWidth, height: window.innerHeight },
            panel: {
                left: Math.round(rect.left),
                top: Math.round(rect.top),
                width: Math.round(rect.width),
                height: Math.round(rect.height),
            },
            cells: this.cellBounds(rect),
        });
    }
}
