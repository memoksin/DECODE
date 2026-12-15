/** Check the real pilot schedule without starting a browser or camera. Run with node schedule-test.js --test. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const html = fs.readFileSync(__dirname + "/pilot.html", "utf8");
const script = html.split("<script>")[1].split("</script>")[0];
const context = { document: { getElementById: () => ({}), addEventListener() {} } };
vm.runInNewContext(script, context);

/** Require a balanced design, fresh positions and no calibration labels among the scored targets. */
function checkSchedule(seed) {
  const events = context.schedule("crossed", seed);
  const calibration = events.filter(event => event.set === "calib");
  const instructions = events.filter(event => event.set === "instr");
  const tests = events.filter(event => event.set === "eval");
  assert.equal(calibration.length, 9);
  assert.equal(instructions.length, 9);
  assert.equal(tests.length, 81);
  assert.equal(instructions[0].move, "still");
  assert.equal(new Set(instructions.map(event => event.move)).size, 9);
  const pairs = new Set(instructions.map(step => [step.requested_cm, step.direction].join()));
  for (const distance of [45, 60, 80]) {
    for (const direction of ["still", "turn-left", "turn-right"]) assert(pairs.has([distance, direction].join()));
  }
  const positions = new Set(calibration.map(event => [event.fx, event.fy].join()));
  const grid = new Set();
  for (const step of instructions) {
    const targets = tests.filter(event => event.round === step.round);
    assert.equal(targets.length, 9);
    const cells = new Set();
    for (const target of targets) {
      const key = [target.fx, target.fy].join();
      assert.equal(target.move, step.move);
      assert(!positions.has(key));
      for (const point of calibration) assert(Math.hypot(point.fx - target.fx, point.fy - target.fy) >= 0.05);
      grid.add(key);
      cells.add(Math.floor(target.fx * 3) + 3 * Math.floor(target.fy * 3));
    }
    assert.equal(cells.size, 9);
  }
  assert.equal(grid.size, 9);
  return JSON.stringify(events);
}

for (let seed = 0; seed < 100; seed++) checkSchedule(seed);
assert.equal(checkSchedule(115), checkSchedule(115));
assert.notEqual(checkSchedule(115), checkSchedule(116));
for (const [mode, count] of [["head", 80], ["anchors", 80], ["standard", 32]]) {
  const events = context.schedule(mode, 39);
  assert.equal(events.filter(event => event.set === "eval").length, count);
  assert.equal(events.filter(event => event.set === "anchor").length, mode === "anchors" ? 16 : 0);
}

/** Ensure both turn calibrations finish before any unseen test target. */
function checkYaw(seed) {
  const events = context.schedule("yaw", seed);
  const points = events.filter(event => event.set !== "instr");
  assert.equal(events.length, 46);
  assert.equal(points.length, 40);
  assert(points.slice(0, 9).every(event => event.set === "calib"));
  for (const move of ["turn-left", "turn-right"]) {
    const anchors = points.slice(9, 13).filter(event => event.move === move);
    assert.equal(anchors.length, 2);
    assert(anchors.every(event => event.set === "yaw-anchor" && event.fx === 0.5 && event.fy === 0.5));
  }
  const tests = points.slice(13);
  assert(tests.every(event => event.set === "eval"));
  const grid = new Set(tests.map(event => [event.fx, event.fy].join()));
  assert.equal(grid.size, 9);
  for (const move of ["still", "turn-left", "turn-right"]) {
    const group = tests.filter(event => event.move === move);
    assert.equal(group.length, 9);
    assert.equal(new Set(group.map(event => event.idx)).size, 9);
    for (const point of points.slice(0, 9)) assert(!grid.has([point.fx, point.fy].join()));
  }
  return JSON.stringify(events);
}
for (let seed = 0; seed < 100; seed++) checkYaw(seed);
assert.notEqual(checkYaw(115), checkYaw(116));

/** Ensure validation includes unique distance blocks and explicit A-B-A dwell times. */
function checkDepth(seed) {
  const events = context.schedule("depth", seed);
  assert.equal(events.filter(e => e.set === "instr").length, 4);
  const points = events.filter(e => e.set !== "instr");
  assert.equal(points.length, 72);
  assert(points.slice(0, 9).every(e => e.set === "calib"));
  const grid = new Set();
  for (const distance of [60, 45, 80]) {
    const group = points.filter(e => e.set === "eval" && e.requested_cm === distance);
    assert.equal(new Set(group.map(e => e.idx)).size, 9);
    for (const target of group) grid.add([target.fx, target.fy].join());
  }
  assert.equal(grid.size, 9);
  const probes = points.filter(e => e.set === "return");
  assert.equal(probes.length, 36);
  assert.equal(probes.filter(e => e.kind === "near").length, 18);
  for (let i = 0; i < probes.length; i += 3) {
    const [a, b, c] = probes.slice(i, i + 3);
    assert.deepEqual([a.duration_ms, b.duration_ms, c.duration_ms], [1300, 800, 1300]);
    assert.deepEqual([a.fx, a.fy], [c.fx, c.fy]);
    const cell = e => Math.floor(e.fx * 3) + 3 * Math.floor(e.fy * 3);
    assert.notEqual(cell(a), cell(b));
    for (const point of [a,b]) assert(point.fx > 0 && point.fx < 1 && point.fy > 0 && point.fy < 1);
  }
  return JSON.stringify(events);
}
for (let seed = 0; seed < 100; seed++) checkDepth(seed);
assert.notEqual(checkDepth(115), checkDepth(116));

/** Require repeated positions, distinct evaluation targets and intact return triples. */
function checkDrift(seed) {
  const events = context.schedule("drift", seed);
  assert.equal(events.length, 110);
  const position = event => [event.fx, event.fy].join();
  const blocks = [];
  for (const round of [1, 2]) {
    const group = events.filter(event => event.round === round);
    assert.equal(group[0].set, "instr");
    assert(group.every(event => event.requested_cm === 60 && event.move === "still"));
    const calibration = group.slice(1, 10);
    const tests = group.slice(10, 19);
    assert(calibration.every(event => event.set === "calib"));
    assert(tests.every(event => event.set === "eval"));
    assert.equal(new Set([...calibration, ...tests].map(position)).size, 18);
    const probes = [];
    for (let i = 19; i < 55; i += 3) {
      const triple = group.slice(i, i + 3);
      assert(triple.every((event, index) => event.set === "return" && event.idx === index));
      assert.equal(position(triple[0]), position(triple[2]));
      probes.push(triple.map(position).join("/"));
    }
    blocks.push([calibration.map(position), tests.map(position).sort(), probes.sort()]);
  }
  blocks[1][0].reverse();
  assert.deepEqual(blocks[0], blocks[1]);
}
for (let seed = 0; seed < 100; seed++) checkDrift(seed);

/** Require two uninterrupted calibrations followed by long tests bracketing the returns. */
function checkPaired(seed) {
  const events = context.schedule("paired", seed);
  assert.equal(events.length, 73);
  assert.equal(events[0].set, "instr");
  const points = events.slice(1);
  const position = event => [event.fx, event.fy].join();
  assert(points.every(event => event.move === "still" && event.requested_cm === 60));
  assert(points.slice(0, 18).every((e, i) => e.set === "calib" && e.round === (i < 9 ? 1 : 2)));
  assert.deepEqual(points.slice(0, 9).map(position), points.slice(9, 18).map(position).reverse());
  assert.equal(new Set(points.slice(0, 27).map(position)).size, 18);
  assert(points.slice(18, 27).every(e => e.set === "eval" && e.round === 2));
  assert(points.slice(27, 63).every((e, i) => e.set === "return" && e.idx === i % 3));
  assert(points.slice(63).every(e => e.set === "eval" && e.round === 3));
  assert.deepEqual(points.slice(18, 27).map(position).sort(), points.slice(63).map(position).sort());
}
for (let seed = 0; seed < 100; seed++) checkPaired(seed);

/** Reject partial runs and check stored ZIP records against Node's independent CRC. */
async function checkExport() {
  Object.assign(context, { Blob, TextEncoder, innerWidth: 1280, innerHeight: 720 });
  const events = context.schedule("panel", 1937892573);
  assert.equal(events.length, 27);
  const meta = { mode: "panel", events, who: "İrem" };
  const video = new Blob(["123456789"]);
  assert.throws(() => context.validateRecording(meta, new Blob(), 27));
  assert.throws(() => context.validateRecording({ ...meta, aborted: "esc" }, video, 27));
  assert.throws(() => context.validateRecording({ ...meta, events: events.slice(0, 5) }, video, 5));
  context.validateRecording(meta, video, 27);
  const zip = await context.recordingZip("pilot-test", video, meta);
  const bytes = Buffer.from(await zip.arrayBuffer());
  let offset = 0;
  let directory = bytes.readUInt32LE(bytes.length - 6);
  for (const ext of ["webm", "json"]) {
    assert.equal(bytes.readUInt32LE(offset), 0x04034b50);
    assert.equal(bytes.readUInt32LE(directory), 0x02014b50);
    assert.equal(bytes.readUInt32LE(directory + 42), offset);
    const start = offset + 30 + bytes.readUInt16LE(offset + 26);
    assert.equal(bytes.toString("utf8", offset + 30, start), "pilot-test." + ext);
    const end = start + bytes.readUInt32LE(offset + 18);
    const data = bytes.subarray(start, end);
    const crc = require("node:zlib").crc32(data);
    assert.equal(bytes.readUInt32LE(offset + 14), crc);
    assert.equal(bytes.readUInt32LE(directory + 16), crc);
    if (ext === "webm") assert.equal(data.toString(), "123456789");
    else assert.equal(JSON.stringify(JSON.parse(data)), JSON.stringify(meta));
    directory += 46 + start - offset - 30;
    offset = end;
  }
  assert.equal(directory, bytes.length - 22);
}
checkExport().catch(error => { console.error(error); process.exitCode = 1; });
