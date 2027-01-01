// Modèle d'un VL53L4CD vu du bus I2C : registres, séquence de démarrage,
// calendrier des mesures. Les distances viennent du simulateur.

const DEFAULT_ADDR = 0x29;
const OSC_FREQUENCY = 0xbccc;
const BOOT_MS = 1.2;
const VHV_MS = 40;
// Statut du pilote ST -> code brut du registre 0x89.
const RAW_STATUS = { 0: 9, 1: 6, 2: 4, 4: 5, 7: 7 };

export class Vl53Model {
  /** @param {() => number} now horloge simulée, en ms */
  constructor(now) {
    this.pointerBytes = 2;
    this.now = now;
    this.powered = false;
    this.dead = false;
    this.target = { mm: 0, status: 2 };
    this.onMeasure = () => {}; // (mm, statut) à chaque nouvelle mesure
    this.measuredAt = 0;
    this.powerOff();
  }

  powerOff() {
    this.powered = false;
    this.addr = DEFAULT_ADDR;
    this.regs = new Uint8Array(0x200);
    this.running = false;
    this.ready = false;
    this.calibrated = false;
  }

  powerOn() {
    if (this.powered) return;
    this.powered = true;
    this.bootAt = this.now() + BOOT_MS;
    this.set16(0x010f, 0xebaa);
    this.set16(0x0006, OSC_FREQUENCY);
  }

  get answering() {
    return this.powered && !this.dead && this.now() >= this.bootAt;
  }

  set16(reg, v) {
    this.regs[reg] = v >> 8;
    this.regs[reg + 1] = v & 0xff;
  }
  get16(reg) {
    return (this.regs[reg] << 8) | this.regs[reg + 1];
  }

  budgetMs() {
    const a = this.get16(0x5e);
    // Inverse du codage « macro-périodes » (mode continu).
    const macro = Math.floor((2304 * Math.floor(0x40000000 / OSC_FREQUENCY)) / 64) * 16;
    const units = ((a & 0xff) + 1) * 2 ** (a >> 8);
    return (units * Math.floor(macro / 64)) / 4096 / 1000 + 2.5;
  }

  start() {
    this.running = true;
    this.ready = false;
    this.startedAt = this.now();
    this.dueAt = this.startedAt + (this.calibrated ? this.budgetMs() : VHV_MS);
    this.calibrated = true;
  }

  update() {
    if (this.running && !this.ready && this.now() >= this.dueAt) {
      this.ready = true;
      const { mm, status } = this.target;
      this.latchedAt = this.dueAt;
      this.onMeasure(mm, status);
      this.regs[0x89] = RAW_STATUS[status] ?? 0;
      this.set16(0x96, Math.max(0, Math.min(0xffff, Math.round(mm))));
    }
    const activeHigh = !(this.regs[0x30] & 0x10);
    this.regs[0x31] = (this.regs[0x31] & 0xfe) | (this.ready === activeHigh ? 1 : 0);
  }

  read(reg) {
    this.update();
    if (reg === 0xe5) return 3;
    return this.regs[reg & 0x1ff];
  }

  writeBlock(reg, bytes) {
    bytes.forEach((v, i) => this.write(reg + i, v));
  }

  write(reg, v) {
    this.regs[reg & 0x1ff] = v;
    if (reg === 0x01) this.addr = v & 0x7f;
    else if (reg === 0x86 && (v & 1) && this.ready) {
      this.ready = false;
      this.measuredAt = this.latchedAt; // mesure transmise au firmware
      // Mode continu : enchaînement immédiat.
      this.dueAt = this.now() + this.budgetMs();
    } else if (reg === 0x87) {
      if (v & 0x61) this.start();
      else {
        this.running = false;
        this.ready = false;
      }
    }
  }
}
