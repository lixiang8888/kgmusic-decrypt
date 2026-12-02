import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';

const require = createRequire(import.meta.url);
let mod = require('@xhacker/kgmwasm/KgmWasmBundle.js');
const factory = typeof mod === 'function' ? mod : (mod.default || mod.KgmCryptoModule);
if (typeof factory !== 'function') {
  console.error('无法加载 wasm 工厂函数, 导出类型:', typeof mod, Object.keys(mod || {}));
  process.exit(1);
}

const inPath = process.argv[2];
const outPath = process.argv[3];
const ext = process.argv[4] || 'kgm';

const BUF = 2 * 1024 * 1024;
const raw = fs.readFileSync(inPath);
const crypto = await factory();

const ptr = crypto._malloc(BUF);
const firstSize = Math.min(BUF, raw.length);
crypto.writeArrayToMemory(new Uint8Array(raw.buffer, raw.byteOffset, firstSize), ptr);

const headerSize = crypto.preDec(ptr, firstSize, ext);
console.log(`  preDec -> headerSize = ${headerSize} (0x${headerSize.toString(16)}), 文件 ${raw.length} 字节`);

if (!Number.isFinite(headerSize) || headerSize <= 0 || headerSize >= raw.length) {
  console.error('  headerSize 异常，解密中止');
  process.exit(2);
}

const body = raw.subarray(headerSize);
const parts = [];
for (let offset = 0; offset < body.length; offset += BUF) {
  const n = Math.min(BUF, body.length - offset);
  const chunk = new Uint8Array(n);
  chunk.set(body.subarray(offset, offset + n));
  crypto.writeArrayToMemory(chunk, ptr);
  crypto.decBlob(ptr, n, offset);
  parts.push(Buffer.from(crypto.HEAPU8.slice(ptr, ptr + n)));
}
crypto._free(ptr);

const out = Buffer.concat(parts);
fs.writeFileSync(outPath, out);
console.log(`  输出 ${out.length} 字节 -> ${outPath}`);
console.log(`  前 16 字节: ${out.subarray(0, 16).toString('hex').replace(/(..)/g, '$1 ')}`);
console.log(`  前 4 字节可打印: ${JSON.stringify(out.subarray(0, 4).toString('latin1'))}`);
