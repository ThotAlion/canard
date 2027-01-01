const R_TX_EMPTY = 1 << 4;

/** Relie des composants à un périphérique I2C de rp2040js.
 *  Chacun a `answering`, `addr`, `pointerBytes` (taille de l'adresse de registre),
 *  `read(reg)` et `writeBlock(reg, octets)`, appelé à la fin de la transaction. */
export function attachBus(i2c, devices) {
  let dev = null;
  let pointer = 0;
  let addressBytes = 0;
  let written = [];
  const flush = () => {
    if (dev && written.length) dev.writeBlock(pointer, written);
    written = [];
  };
  i2c.onStart = () => {
    flush();
    i2c.completeStart();
  };
  i2c.onConnect = (address, mode) => {
    const hits = devices.filter((s) => s.answering && s.addr === address);
    if (hits.length > 1) console.error(`I2C : conflit d'adresse 0x${address.toString(16)}`);
    dev = hits[0] ?? null;
    if (mode === 0) addressBytes = pointer = 0;
    i2c.completeConnect(dev !== null);
    // Sur le vrai composant, un NACK vide la FIFO et lève TX_EMPTY ; rp2040js
    // l'oublie et le pilote du SDK attendrait jusqu'à son délai maximal.
    if (!dev) i2c.setInterrupts(R_TX_EMPTY);
  };
  i2c.onWriteByte = (value) => {
    if (addressBytes < dev.pointerBytes) {
      pointer = (pointer << 8) | value;
      addressBytes++;
    } else written.push(value);
    i2c.completeWrite(true);
  };
  i2c.onReadByte = () => i2c.completeRead(dev.read(pointer++));
  i2c.onStop = () => {
    flush();
    i2c.completeStop();
  };
}
