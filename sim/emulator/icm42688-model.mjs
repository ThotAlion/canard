// Modèle du gyromètre vertical d'un ICM-42688-P (fiche DS-000347).
// La vitesse de rotation vient du simulateur, défauts du composant compris.

const ODR_MS = { 6: 1, 7: 5, 8: 10, 9: 20, 15: 2 };
const LSB_PER_DPS = [16.4, 32.8, 65.5, 131, 262, 524.3, 1048.6, 2097.2];

export class Icm42688Model {
  constructor(now) {
    this.now = now;
    this.addr = 0x68;
    this.pointerBytes = 1;
    this.dead = false;
    this.dps = 0;
    this.reset();
  }

  reset() {
    this.regs = new Uint8Array(128);
    this.regs[0x75] = 0x47;
    this.regs[0x4f] = 0x06;
    this.dueAt = Infinity;
  }

  get answering() {
    return !this.dead;
  }

  update() {
    if (this.now() < this.dueAt) return;
    const period = ODR_MS[this.regs[0x4f] & 0x0f] ?? 5;
    this.dueAt += period * Math.ceil((this.now() - this.dueAt + 1e-9) / period);
    const raw = Math.max(-32768, Math.min(32767, Math.round(this.dps * LSB_PER_DPS[this.regs[0x4f] >> 5])));
    this.regs[0x29] = (raw >> 8) & 0xff;
    this.regs[0x2a] = raw & 0xff;
    this.regs[0x2d] |= 0x08;
  }

  read(reg) {
    this.update();
    const v = this.regs[reg & 0x7f];
    if (reg === 0x2d) this.regs[0x2d] = 0; // effacé à la lecture
    return v;
  }

  writeBlock(reg, bytes) {
    if (reg === 0x11 && bytes[0] & 1) return this.reset();
    this.regs.set(bytes, reg);
    if (reg === 0x4e) this.dueAt = (bytes[0] & 0x0c) === 0x0c ? this.now() + 30 : Infinity;
  }
}
