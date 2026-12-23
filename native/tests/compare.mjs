// Prints the original TypeScript codecs' packets for the input on stdin, for test_protocol.py
import { BufferCodec } from '../../src/models/BufferCodec.ts';
import { LightingCodec } from '../../src/models/LightingCodec.ts';
let text = ''; for await (const c of process.stdin) text += c;
const i = JSON.parse(text);
const hex = (list) => list.map((b) => Buffer.from(b).toString('hex'));
const keys = i.keys.map(([bIndex, fw]) => ({ bIndex, keyInfo: { fw } }));
console.log(JSON.stringify({
  keymap: hex(BufferCodec.encode(new Map(i.mappings), { keys })),
  lighting: hex([LightingCodec.encodeStandardLighting(i.lighting)]),
  colors: hex(LightingCodec.encodeCustomRGB(i.colors)),
}));
