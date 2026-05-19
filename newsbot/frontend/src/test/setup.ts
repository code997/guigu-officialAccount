import nodeCrypto from 'node:crypto';
import '@testing-library/jest-dom';

if (!globalThis.crypto?.getRandomValues) {
  globalThis.crypto = {
    getRandomValues: (buffer: ArrayBufferView) =>
      nodeCrypto.randomFillSync(buffer as NodeJS.ArrayBufferView),
  } as Crypto;
}
