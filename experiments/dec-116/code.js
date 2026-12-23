/*
  DEC-116: code screen (behaviour of DEC-83; SRS UI-3).

  The code is the original snippet image from Peitek et al. (2022), so the 3x3 grid on it matches the lab
  data cell for cell. Only the frame around the image has the new look: the image is unchanged, on plain
  white, with its aspect ratio kept and as large as the window allows (DEC-101: at least 60% of the screen).

  Cells A-I are equal thirds of the image, row by row (A B C / D E F / G H I), as in dec-83/aoi_grid.py.

  The panel and cell bounds in CSS px, and the start and end of reading, go into the recording
  (recording.js). window.decodeCodeView holds the latest bounds, for checks.
*/
import { enterFullscreen } from "./fullscreen.js";
import { logEvent } from "./recording.js";

// Snippets chosen in DEC-87 (docs/dec-87-kod-secimi.md); sizes are the dataset's own pixels.
const SNIPPETS = {
  A: { name: "LengthOfLast", file: "code/LengthOfLast.png", width: 747, height: 435 },
  B: { name: "InsertSort", file: "code/InsertSort.png", width: 615, height: 385 },
};
const GRID_SIZE = 3;
const CELL_NAMES = "ABCDEFGHI";
const MARGIN_PX = 16; // white space around the code
const MIN_PANEL_SHARE = 60; // percent; below this the gaze error crosses half a cell (DEC-101)

const options = new URLSearchParams(location.search);
const snippet = SNIPPETS[(options.get("code") || "A").toUpperCase()] || SNIPPETS.A;
const showGrid = options.get("grid") === "1"; // for the team only; the Developer never sees it

const view = document.getElementById("code-view");
const paper = document.getElementById("code-paper");
const panel = document.getElementById("code-panel");

/** Biggest centred rectangle in the white area with the image's aspect ratio; viewport CSS px. */
function fitPanel() {
  const box = paper.getBoundingClientRect();
  const scale = Math.min(
    (box.width - 2 * MARGIN_PX) / snippet.width,
    (box.height - 2 * MARGIN_PX) / snippet.height,
  );
  const width = snippet.width * scale;
  const height = snippet.height * scale;
  return {
    left: box.left + (box.width - width) / 2,
    top: box.top + (box.height - height) / 2,
    width,
    height,
    scale,
  };
}

/** The 9 cells as equal thirds of the panel, row by row; viewport CSS px. */
function cellBounds(rect) {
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

/** Draws the cell borders and names over the code. */
function drawGrid(cells, rect) {
  for (const old of panel.querySelectorAll(".cell")) old.remove();
  for (const cell of cells) {
    const box = document.createElement("div");
    box.className = "cell";
    box.textContent = cell.name;
    box.style.left = cell.x1 - rect.left + "px";
    box.style.top = cell.y1 - rect.top + "px";
    box.style.width = cell.x2 - cell.x1 + "px";
    box.style.height = cell.y2 - cell.y1 + "px";
    panel.append(box);
  }
}

/** Places the code panel and publishes its bounds. Runs again when the window size changes. */
function layOut() {
  if (view.hidden) return; // a hidden element has no size
  const rect = fitPanel();
  const paperBox = paper.getBoundingClientRect();
  panel.style.left = rect.left - paperBox.left + "px";
  panel.style.top = rect.top - paperBox.top + "px";
  panel.style.width = rect.width + "px";
  panel.style.height = rect.height + "px";

  const cells = cellBounds(rect);
  const panelShare = {
    width: Math.round((100 * rect.width) / window.innerWidth),
    height: Math.round((100 * rect.height) / window.innerHeight),
  };
  window.decodeCodeView = {
    snippet: snippet.name,
    scale: Number(rect.scale.toFixed(3)),
    devicePixelRatio: window.devicePixelRatio,
    viewport: { width: window.innerWidth, height: window.innerHeight },
    panel: {
      left: Math.round(rect.left),
      top: Math.round(rect.top),
      width: Math.round(rect.width),
      height: Math.round(rect.height),
    },
    panelShare,
    belowMinimum: Math.min(panelShare.width, panelShare.height) < MIN_PANEL_SHARE,
    cells,
  };
  logEvent("code_layout", window.decodeCodeView);
  if (showGrid) drawGrid(cells, rect);
}

/** Shows the code. Full screen comes first, so the code does not move after it appears. */
export async function startReading() {
  await enterFullscreen();
  view.hidden = false;
  layOut();
  logEvent("code_start");
}

/**
 * Connects the code screen.
 *
 * @param {() => void} finished Called once, when the Developer has finished reading.
 */
export function setUpCode(finished) {
  document.getElementById("code-image").src = snippet.file; // loaded early, so the code appears at once
  window.addEventListener("resize", layOut);
  document.getElementById("code-finish").addEventListener("click", () => {
    logEvent("code_end");
    view.hidden = true;
    finished();
  });
}
