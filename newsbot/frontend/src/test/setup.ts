import '@testing-library/jest-dom';

// Polyfill crypto.getRandomValues for Node 16
if (typeof globalThis.crypto === 'undefined') {
  const crypto = require('crypto');
  globalThis.crypto = {
    ...crypto.webcrypto,
    getRandomValues: (buffer: any) => {
      return crypto.randomFillSync(buffer);
    },
  } as any;
}
