import { open } from 'node:fs/promises';

// Inspect GGUF tensor metadata and sample unquantized parameters without loading the model.
export async function inspectWeights(path) {
  const file = await open(path, 'r');
  try {
    const header = Buffer.alloc(32 * 1024 * 1024);
    const { bytesRead } = await file.read(header, 0, header.length, 0);
    let offset = 0;
    const need = n => {
      if (offset + n > bytesRead) throw new Error('GGUF header exceeds the inspection limit or is truncated.');
    };
    const read = (method, n) => { need(n); const value = header[method](offset); offset += n; return value; };
    const u32 = () => read('readUInt32LE', 4);
    const u64 = () => {
      const value = read('readBigUInt64LE', 8);
      if (value > BigInt(Number.MAX_SAFE_INTEGER)) throw new Error('GGUF value is too large to inspect.');
      return Number(value);
    };
    const string = () => { const length = u64(); need(length); const value = header.toString('utf8', offset, offset + length); offset += length; return value; };
    need(4);
    if (header.toString('ascii', 0, 4) !== 'GGUF') throw new Error('Model is not a GGUF file.');
    offset = 4;
    const version = u32();
    if (version !== 2 && version !== 3) throw new Error(`Unsupported GGUF version: ${version}.`);
    const tensorCount = u64();
    const metadataCount = u64();
    if (tensorCount > 100000 || metadataCount > 100000) throw new Error('GGUF header contains too many entries.');
    let alignment = 32;
    const skipValue = (type, depth = 0) => {
      if (depth > 4) throw new Error('Unexpected nested GGUF metadata.');
      const sizes = { 0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8 };
      if (type === 8) { string(); return; }
      if (type === 9) {
        const itemType = u32();
        const count = u64();
        if (count > 10000000) throw new Error('GGUF metadata array is too large.');
        for (let i = 0; i < count; i++) skipValue(itemType, depth + 1);
        return;
      }
      if (!(type in sizes)) throw new Error(`Unsupported GGUF metadata type ${type}.`);
      need(sizes[type]); offset += sizes[type];
    };
    for (let i = 0; i < metadataCount; i++) {
      const key = string();
      const type = u32();
      if (key === 'general.alignment' && type === 4) alignment = u32();
      else skipValue(type);
    }
    if (alignment < 1 || alignment > 4096) throw new Error('Invalid GGUF alignment.');
    let sample;
    for (let i = 0; i < tensorCount; i++) {
      const name = string();
      const dimensions = u32();
      if (dimensions > 4) throw new Error('Unsupported tensor dimensions.');
      const shape = Array.from({ length: dimensions }, u64);
      const type = u32();
      const dataOffset = u64();
      if (!sample && type === 0 && shape.length && shape.every(n => n > 0)) {
        sample = { name, shape, dataOffset, count: Math.min(12, shape.reduce((a, b) => a * b, 1)) };
      }
    }
    if (!sample) return { tensorCount, sample: null, message: 'No unquantized float32 tensor was found; quantized weights are not decoded.' };
    const dataStart = Math.ceil(offset / alignment) * alignment;
    const values = Buffer.alloc(sample.count * 4);
    const result = await file.read(values, 0, values.length, dataStart + sample.dataOffset);
    if (result.bytesRead !== values.length) throw new Error('Tensor data is truncated.');
    return {
      tensorCount,
      sample: { name: sample.name, shape: sample.shape, encoding: 'float32', values: Array.from({ length: sample.count }, (_, i) => values.readFloatLE(i * 4)) }
    };
  } finally {
    await file.close();
  }
}
