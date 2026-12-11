/**
 * A minimal ZIP reader for .docx packages, built on node:zlib. It reads the central directory, refuses unsafe entry
 * names (zip-slip), encrypted and ZIP64 archives and too many entries, and inflates only the entries asked for,
 * capping their real uncompressed output (never trusting the declared sizes) and checking each CRC. Nothing is
 * written to disk.
 */
import { crc32, inflateRawSync } from "node:zlib";

/** [pack default] Limits for untrusted packages. */
export const ZIP_MAX_ENTRIES = 2000;
export const ZIP_MAX_UNZIPPED_BYTES = 100 * 1024 * 1024;

export class ZipError extends Error {
  readonly kind: "invalid" | "too_large" | "unsupported" | "failed";
  constructor(kind: ZipError["kind"], message: string) {
    super(message);
    this.kind = kind;
  }
}

interface Entry {
  name: string;
  flags: number;
  method: number;
  crc: number;
  compressed: number;
  size: number;
  local: number;
}

const bad = (why: string): ZipError => new ZipError("invalid", `not a readable .docx (${why})`);

/** A name that could escape a folder if the package were ever unpacked: absolute, a drive, backslashes, "..". */
export function unsafeName(name: string): boolean {
  return name.startsWith("/") || /^[A-Za-z]:/.test(name) || name.includes("\\") || name.includes("\u0000") || name.split("/").includes("..");
}

export class ZipReader {
  private readonly bytes: Buffer;
  private readonly entries = new Map<string, Entry>();
  private budget: number;

  constructor(data: Uint8Array, maxUnzipped = ZIP_MAX_UNZIPPED_BYTES) {
    this.bytes = Buffer.from(data.buffer, data.byteOffset, data.byteLength);
    this.budget = maxUnzipped;
    const b = this.bytes;
    let eocd = -1;
    for (let i = b.length - 22; i >= Math.max(0, b.length - 22 - 65535); i -= 1) {
      if (b.readUInt32LE(i) === 0x06054b50) {
        eocd = i;
        break;
      }
    }
    if (eocd < 0) throw bad("no end of central directory");
    const count = b.readUInt16LE(eocd + 10);
    const cdSize = b.readUInt32LE(eocd + 12);
    const cdOffset = b.readUInt32LE(eocd + 16);
    if (count === 0xffff || cdOffset === 0xffffffff || cdSize === 0xffffffff) throw new ZipError("unsupported", "ZIP64 packages are not supported");
    if (count > ZIP_MAX_ENTRIES) throw new ZipError("too_large", `the package has ${count} entries, over the limit of ${ZIP_MAX_ENTRIES}`);
    if (cdOffset + cdSize > eocd) throw bad("central directory out of range");
    let at = cdOffset;
    for (let i = 0; i < count; i += 1) {
      if (at + 46 > eocd || b.readUInt32LE(at) !== 0x02014b50) throw bad("broken central directory");
      const flags = b.readUInt16LE(at + 8);
      const nameLen = b.readUInt16LE(at + 28);
      const extraLen = b.readUInt16LE(at + 30);
      const commentLen = b.readUInt16LE(at + 32);
      if (at + 46 + nameLen > eocd) throw bad("broken central directory");
      const name = b.subarray(at + 46, at + 46 + nameLen).toString(flags & 0x800 ? "utf8" : "latin1");
      if (unsafeName(name)) throw new ZipError("invalid", `the package has an unsafe entry name "${name.slice(0, 80)}"`);
      if (flags & 0x1) throw new ZipError("unsupported", "the package is encrypted; open it in Word with the owner's permission and save an unprotected copy");
      const entry: Entry = { name, flags, method: b.readUInt16LE(at + 10), crc: b.readUInt32LE(at + 16), compressed: b.readUInt32LE(at + 20), size: b.readUInt32LE(at + 24), local: b.readUInt32LE(at + 42) };
      // Two entries with one name: readers disagree on which one counts, so content could be smuggled past a check.
      if (this.entries.has(name)) throw new ZipError("invalid", `the package is ambiguous: "${name.slice(0, 80)}" appears twice; refused`);
      this.entries.set(name, entry);
      at += 46 + nameLen + extraLen + commentLen;
    }
  }

  names(): string[] {
    return [...this.entries.keys()];
  }

  has(name: string): boolean {
    return this.entries.has(name);
  }

  /** The entry's bytes; counts against the package's uncompressed budget. */
  read(name: string): Buffer {
    const entry = this.entries.get(name);
    if (entry === undefined) throw bad(`no ${name}`);
    const b = this.bytes;
    if (entry.local + 30 > b.length || b.readUInt32LE(entry.local) !== 0x04034b50) throw bad(`broken entry ${name}`);
    const start = entry.local + 30 + b.readUInt16LE(entry.local + 26) + b.readUInt16LE(entry.local + 28);
    if (start + entry.compressed > b.length) throw bad(`entry ${name} runs past the end of the file`);
    const raw = b.subarray(start, start + entry.compressed);
    if (entry.size > this.budget) throw this.tooLarge();
    let out: Buffer;
    if (entry.method === 0) out = raw;
    else if (entry.method === 8) {
      try {
        out = inflateRawSync(raw, { maxOutputLength: Math.max(1, this.budget) });
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code === "ERR_BUFFER_TOO_LARGE" || error instanceof RangeError) throw this.tooLarge();
        throw bad(`entry ${name} does not inflate`);
      }
    } else throw new ZipError("unsupported", `entry ${name} uses compression method ${entry.method}`);
    this.budget -= out.length;
    if (this.budget < 0) throw this.tooLarge();
    if (out.length !== entry.size || (crc32(out) >>> 0) !== entry.crc) throw bad(`entry ${name} fails its size or CRC check`);
    return out;
  }

  private tooLarge(): ZipError {
    return new ZipError("too_large", "the package's uncompressed parts are over the limit (a possible zip bomb); raise --max-unzipped-bytes only for a file you trust");
  }
}
