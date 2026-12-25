/*
  DEC-116: packs files into one ZIP in the browser, without a library.
  Same method as recordingZip() in experiments/dec-39/pilot.html (DEC-115).

  One ZIP instead of separate files: Chrome can block the second download of a page, and then half of the
  recording is missing. The files are stored without compression, because WebM is already compressed.
  Layout of the ZIP headers: https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT
*/

const VERSION = 20; // ZIP 2.0
const MAX_BYTES = 2 ** 32; // the plain ZIP format cannot hold more

/** CRC-32 lookup table, one entry per byte value. */
const CRC_TABLE = Uint32Array.from({ length: 256 }, (_, index) => {
  let value = index;
  for (let bit = 0; bit < 8; bit++) value = (value >>> 1) ^ (value & 1 ? 0xedb88320 : 0);
  return value;
});

/** CRC-32 checksum of a blob, read piece by piece so a long video does not fill the memory. */
async function crc32(blob) {
  let crc = 0xffffffff;
  const reader = blob.stream().getReader();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return (crc ^ 0xffffffff) >>> 0;
    for (const byte of value) crc = CRC_TABLE[(crc ^ byte) & 255] ^ (crc >>> 8);
  }
}

/** The 26 bytes that the header before a file and its entry in the directory have in common. */
function commonFields(nameLength, size, crc) {
  const fields = new DataView(new ArrayBuffer(26));
  fields.setUint16(0, VERSION, true);
  fields.setUint16(8, (1 << 5) | 1, true); // date 1980-01-01: the real time is in the JSON
  fields.setUint32(10, crc, true);
  fields.setUint32(14, size, true);
  fields.setUint32(18, size, true);
  fields.setUint16(22, nameLength, true);
  return fields;
}

function uint32(value) {
  const view = new DataView(new ArrayBuffer(4));
  view.setUint32(0, value, true);
  return view;
}

/**
 * Packs blobs into one ZIP.
 *
 * @param {{name: string, blob: Blob}[]} files File names must be ASCII.
 * @returns {Promise<Blob>}
 */
export async function makeZip(files) {
  const contents = [];
  const directory = [];
  let offset = 0;
  let directorySize = 0;
  for (const { name, blob } of files) {
    const nameBytes = new TextEncoder().encode(name);
    const fields = commonFields(nameBytes.length, blob.size, await crc32(blob));
    contents.push(uint32(0x04034b50), fields, nameBytes, blob);

    const madeBy = new DataView(new ArrayBuffer(2));
    madeBy.setUint16(0, VERSION, true);
    const unused = new Uint8Array(10); // comment, disk number, file attributes
    directory.push(uint32(0x02014b50), madeBy, fields, unused, uint32(offset), nameBytes);

    offset += 30 + nameBytes.length + blob.size;
    directorySize += 46 + nameBytes.length;
  }
  if (offset + directorySize + 22 >= MAX_BYTES) throw new Error("The recording is too large for a ZIP file.");

  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, files.length, true);
  end.setUint16(10, files.length, true);
  end.setUint32(12, directorySize, true);
  end.setUint32(16, offset, true);
  return new Blob([...contents, ...directory, end], { type: "application/zip" });
}
