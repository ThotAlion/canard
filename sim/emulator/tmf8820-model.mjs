// Modèle d'un TMF8820 vu du bus I2C : chargeur, application de mesure, calendrier des
// résultats. Fait d'après la fiche DS000693 et la note AN001015 d'ams OSRAM.
// Une séquence incorrecte est refusée comme par le composant : le pilote réel est ainsi vérifié.

const DEFAULT_ADDR = 0x41;
const BOOT_MS = 1.5;
const RESTART_MS = 2;
const FIRST_RESULT_MS = 30; // étalonnage électrique avant la première mesure
const IMAGE_BYTES = 2476; // taille du micrologiciel attendu
const TICK_HZ = 5e6;
const [CMD, CONTENT, DATA, SPAD_MAP, ADDRESS, ENABLE, INT_STATUS, INT_ENABLE] =
  [0x08, 0x20, 0x24, 0x34, 0x3b, 0xe0, 0xe1, 0xe2];

export class Tmf8820Model {
  /** @param {() => number} now horloge simulée, en ms @param {number} skew erreur relative de l'horloge interne */
  constructor(now, skew) {
    this.now = now;
    this.skew = skew;
    this.dead = false;
    this.pointerBytes = 1;
    this.target = [[0, 2], [0, 2], [0, 2]]; // [mm, statut] des zones 4, 5 et 6
    this.measuredAt = 0;
    this.powerOff();
  }

  powerOff() {
    this.powered = false;
    this.addr = DEFAULT_ADDR;
    this.regs = new Uint8Array(256);
    this.app = null;
    this.running = false;
  }

  powerOn() {
    if (this.powered) return;
    this.powered = true;
    this.bootAt = this.now() + BOOT_MS;
    this.poweredAt = this.now();
    this.readyAt = Infinity; // attend l'écriture de ENABLE
    this.app = 'bootloader';
    this.loaded = 0;
    this.ram = null;
    this.config = { period: 33, map: 1, addr: DEFAULT_ADDR, iterations: 537 };
  }

  get answering() {
    return this.powered && !this.dead && this.now() >= this.bootAt;
  }
  get ready() {
    return this.now() >= this.readyAt;
  }

  rangingMs() {
    // 6,1 ms pour 50 k itérations, 32,2 ms pour 550 k (figure 28).
    return 3.5 + this.config.iterations * 1.024 * 0.0522;
  }

  update() {
    while (this.running && this.now() >= this.dueAt) {
      this.latched = this.dueAt;
      this.publish();
      this.dueAt += Math.max(this.config.period, this.rangingMs()) / (1 + this.skew);
    }
  }

  publish() {
    const r = this.regs;
    r.fill(0, CONTENT, ENABLE);
    r[CONTENT] = 0x10;
    r[0x21] = this.tid = ((this.tid ?? 0) + 1) & 0xff;
    r[0x22] = 0x80;
    const ticks = (Math.round(((this.now() - this.poweredAt) / 1000) * TICK_HZ * (1 + this.skew)) | 1) >>> 0;
    for (let i = 0; i < 4; i++) r[0x34 + i] = (ticks >>> (8 * i)) & 0xff;
    this.target.forEach(([mm, status], i) => {
      if (status !== 0) return;
      const raw = Math.min(0xffff, Math.round(mm * (1 + this.skew))); // la distance suit l'horloge interne
      const at = 0x38 + 3 * (3 + i);
      r[at] = 200;
      r[at + 1] = raw & 0xff;
      r[at + 2] = raw >> 8;
    });
    r[INT_STATUS] |= 0x02 & r[INT_ENABLE];
  }

  read(reg) {
    this.update();
    reg &= 0xff;
    if (reg === ENABLE) return this.ready ? this.regs[ENABLE] | 0x40 : this.regs[ENABLE] & ~0x40;
    if (reg < ENABLE && !this.ready) return 0;
    if (reg === 0) return this.app === 'measure' ? 0x03 : 0x80;
    if (reg === INT_STATUS && this.regs[INT_STATUS] & 0x02) this.measuredAt = this.latched;
    return this.regs[reg];
  }

  /** Une transaction complète : l'écriture n'agit qu'à la fin. */
  writeBlock(reg, bytes) {
    this.update();
    if (reg === ENABLE) {
      this.regs[ENABLE] = bytes[0] & 0x31;
      if (bytes[0] & 1 && this.readyAt === Infinity) this.readyAt = this.now() + 1;
      return;
    }
    if (reg === INT_STATUS) return void (this.regs[INT_STATUS] &= ~bytes[0]);
    if (reg > INT_STATUS) return void this.regs.set(bytes, reg);
    if (!this.ready) return;
    if (reg === CMD) return this.app === 'measure' ? this.command(bytes[0]) : this.bootloader(bytes);
    this.regs.set(bytes, reg);
  }

  status(code) {
    this.regs.set(this.app === 'measure' ? [code] : [code, 0, ~code & 0xff], CMD);
  }

  bootloader(b) {
    const [cmd, size] = b, data = b.slice(2, 2 + size);
    const sum = ~b.slice(0, 2 + size).reduce((a, v) => a + v, 0) & 0xff;
    if (b.length !== size + 3 || b[2 + size] !== sum) return this.status(0x02);
    if (cmd === 0x14) this.ram = null, this.loaded = 0, this.status(0);
    else if (cmd === 0x43) this.ram = data[0] | (data[1] << 8), this.status(0);
    else if (cmd === 0x41 && this.ram === this.loaded) {
      this.ram += size;
      this.loaded += size;
      this.status(0);
    } else if (cmd === 0x11 && (this.regs[ENABLE] & 0x30) === 0x20 && this.loaded === IMAGE_BYTES) {
      this.readyAt = this.now() + RESTART_MS;
      this.app = 'measure';
      this.regs.fill(0, 0, ENABLE);
    } else {
      console.error(`TMF8820 : commande de chargeur refusée 0x${cmd.toString(16)}`);
      this.status(0x04);
    }
  }

  command(cmd) {
    const c = this.config, r = this.regs;
    if (cmd === 0x16) {
      r.fill(0, CONTENT, ENABLE);
      r.set([0x16, 0, 0xbc, 0, c.period & 0xff, c.period >> 8, c.iterations & 0xff, c.iterations >> 8], CONTENT);
      r[SPAD_MAP] = c.map;
      r[ADDRESS] = c.addr << 1;
      this.status(0);
    } else if (cmd === 0x15 && r[CONTENT] === 0x16) {
      this.config = { period: r[DATA] | (r[DATA + 1] << 8), iterations: r[DATA + 2] | (r[DATA + 3] << 8), map: r[SPAD_MAP], addr: r[ADDRESS] >> 1 };
      this.status(0);
    } else if (cmd === 0x21) {
      this.addr = c.addr;
      this.status(0);
    } else if (cmd === 0x10 && c.map === 1) {
      this.running = true;
      this.dueAt = this.now() + FIRST_RESULT_MS + this.rangingMs();
      this.status(1);
    } else if (cmd === 0xff) {
      this.running = false;
      this.status(0);
    } else this.status(0x02);
  }
}
