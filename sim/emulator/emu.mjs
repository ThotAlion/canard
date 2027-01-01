// Exécute le binaire réel de la carte capteurs (.uf2) sur un RP2040 émulé.
//
//   node emu.mjs <firmware.uf2> <port TCP de l'UART>
//
// stdin  : {"t": s, "ring": [[mm, statut] x24], "gyro": °/s, "gyro_dead": bool, "cliff": [[mm, statut] x6],
//           "vbat": [mV, mV], "dead": [i...], "uart_cut": bool, "hang": bool}
//          fait avancer le RP2040 jusqu'à l'instant t de la physique.
// stdout : {"t": s, "motor_en": bool, "load": fraction de temps CPU hôte,
//           "frames": trames SENSORS émises, "age": [ms x14] âge maximal des mesures à l'émission,
//           "events": [[t, nom, valeur]...]}
import { readFileSync } from 'node:fs';
import net from 'node:net';
import readline from 'node:readline';
import { ConsoleLogger, GPIOPinState, LogLevel, Simulator } from 'rp2040js';
import { bootromB1 } from './bootrom.mjs';
import { attachBus } from './i2c-bus.mjs';
import { Icm42688Model } from './icm42688-model.mjs';
import { Tmf8820Model } from './tmf8820-model.mjs';
import { Vl53Model } from './vl53-model.mjs';

const N_RING = 8;
const BEAMS = 3; // faisceaux par télémètre de couronne
const N_TOF = 14;
const PIN_XSHUT0 = 8;
const PIN_MOTOR_EN = 22;
const CLIFF_THRESHOLD_MM = 125;
const HANG_PC = 0x2003f000; // boucle vide exécutée par le défaut « hang »
const CYCLE_NS = 8; // 125 MHz

const [uf2Path, uartPort] = process.argv.slice(2);
const uf2 = readFileSync(uf2Path);

let mcu, clock, core;
let bootOffsetNs = 0; // temps physique du dernier démarrage
let rebootPending = false;
let toPi = [];
let events = [];
let frames = 0;
let age = new Array(N_TOF).fill(0);
let uartCut = false;
const seen = new Array(N_TOF).fill(false); // trou présent dans la dernière mesure
const fromPi = [];
let vbat = [0, 0]; // pas d'ADC

const nowMs = () => clock.nanos / 1e6;
// Horloges internes fausses de - 2 à + 2 % : la fiche du TMF8820 admet ± 3 %.
const sensors = Array.from({ length: N_TOF }, (_, i) => i < N_RING
  ? new Tmf8820Model(() => nowMs(), 0.02 * Math.cos(2.4 * i)) : new Vl53Model(() => nowMs()));
const gyro = new Icm42688Model(() => nowMs());

sensors.forEach((s, i) => {
  if (i < N_RING) return;
  // Instant exact où un trou est mesuré, avant tout traitement par le firmware.
  s.onMeasure = (mm, status) => {
    const hole = status !== 0 || mm > CLIFF_THRESHOLD_MM;
    if (hole && !seen[i]) events.push([(bootOffsetNs / 1e6 + nowMs()) / 1000, 'hole_measured', i - N_RING]);
    seen[i] = hole;
  };
});

// Repère les trames SENSORS dans les octets émis, pour dater les mesures.
let tail = [];
function onUartByte(b) {
  toPi.push(b);
  tail = [...tail.slice(-2), b];
  if (tail[0] === 0xa5 && tail[1] === 0x5a && b === 0x01) {
    frames++;
    sensors.forEach((s, i) => (age[i] = Math.max(age[i], nowMs() - s.measuredAt)));
  }
}

function boot(atNs) {
  bootOffsetNs = atNs;
  const sim = new Simulator();
  mcu = sim.rp2040;
  clock = sim.clock;
  core = mcu.core;
  mcu.logger = new ConsoleLogger(LogLevel.Error, false);
  mcu.loadBootrom(bootromB1);
  for (let o = 0; o + 512 <= uf2.length; o += 512) {
    const addr = uf2.readUInt32LE(o + 12);
    const size = uf2.readUInt32LE(o + 16);
    mcu.flash.set(uf2.subarray(o + 32, o + 32 + size), addr - 0x10000000);
  }
  mcu.uart[0].onByte = onUartByte;
  mcu.adc.channelValues = [...vbat, 0, 0, 0];
  const watchdog = mcu.peripherals[0x40058];
  watchdog.onWatchdogTrigger = () => {
    rebootPending = true;
    watchdog.alarm.enable = false; // sinon rp2040js la réarme sans délai, en boucle
  };

  const onBus = (bus) =>
    sensors.filter((_, i) => (i < N_RING ? Math.floor(i / 4) : Math.floor((i - N_RING) / 3)) === bus);
  gyro.reset();
  attachBus(mcu.i2c[0], [...onBus(0), gyro]);
  attachBus(mcu.i2c[1], onBus(1));
  sensors.forEach((s, i) => {
    s.powerOff();
    // XSHUT en drain ouvert avec rappel à l'état haut sur le module.
    mcu.gpio[PIN_XSHUT0 + i].addListener((state) =>
      state === GPIOPinState.Low ? s.powerOff() : s.powerOn());
  });
  core.PC = 0x10000000;
}

function runUntil(tNs) {
  while (clock.nanos + bootOffsetNs < tNs) {
    while (fromPi.length && !mcu.uart[0].rxFIFO.full) mcu.uart[0].feedByte(fromPi.shift());
    const target = tNs - bootOffsetNs;
    for (let i = 0; i < 2000 && clock.nanos < target; i++) {
      if (core.PC === HANG_PC) {
        // Rien ne change avant la prochaine interruption : avancer d'un coup, puis laisser le cœur la traiter.
        const wait = clock.nanosToNextAlarm;
        clock.tick(Math.max(CYCLE_NS, wait > 0 ? Math.min(wait, target - clock.nanos) : target - clock.nanos));
        if (!rebootPending) core.executeInstruction();
      } else if (core.waiting) {
        const wait = clock.nanosToNextAlarm;
        clock.tick(wait > 0 ? Math.min(wait, target - clock.nanos) : target - clock.nanos);
      } else clock.tick(core.executeInstruction() * CYCLE_NS);
    }
    if (rebootPending) {
      rebootPending = false;
      console.error('chien de garde : redémarrage du RP2040');
      events.push([(clock.nanos + bootOffsetNs) / 1e9, 'board_reset', 1]);
      boot(clock.nanos + bootOffsetNs);
    }
  }
}

let client = null;
net.createServer((sock) => {
  client?.destroy();
  client = sock;
  sock.setNoDelay(true);
  sock.on('data', (d) => uartCut || fromPi.push(...d));
  sock.on('error', () => {});
  sock.on('close', () => { if (client === sock) client = null; });
}).listen(Number(uartPort), '127.0.0.1');

boot(0);
let busyMs = 0;
let load = 0;
let windowStart = 0;
readline.createInterface({ input: process.stdin }).on('line', (line) => {
  const msg = JSON.parse(line);
  msg.ring?.forEach((reading, i) => (sensors[Math.floor(i / BEAMS)].target[i % BEAMS] = reading));
  if (msg.gyro !== undefined) gyro.dps = msg.gyro;
  gyro.dead = !!msg.gyro_dead;
  msg.cliff?.forEach(([mm, status], i) => (sensors[N_RING + i].target = { mm, status }));
  if (msg.dead) sensors.forEach((s, i) => (s.dead = msg.dead.includes(i)));

  if (msg.vbat) {
    vbat = msg.vbat.map((mv) => Math.min(4095, Math.round((mv / 5 / 3300) * 4095)));
    mcu.adc.channelValues = [...vbat, 0, 0, 0];
  }
  uartCut = !!msg.uart_cut;
  if (msg.hang) {
    // Blocage du programme : « b . » en RAM, les interruptions restant actives.
    mcu.sram[0x3f000] = 0xfe;
    mcu.sram[0x3f001] = 0xe7;
    core.PC = HANG_PC;
  }

  const start = performance.now();
  runUntil(msg.t * 1e9);
  busyMs += performance.now() - start;
  if (msg.t - windowStart >= 1) {
    load = busyMs / 1000 / (msg.t - windowStart);
    busyMs = 0;
    windowStart = msg.t;
  }
  if (toPi.length) {
    if (!uartCut) client?.write(Uint8Array.from(toPi));
    toPi = [];
  }
  const motor_en = mcu.gpio[PIN_MOTOR_EN].value === GPIOPinState.High;
  process.stdout.write(JSON.stringify({ t: msg.t, motor_en, load, frames, age, events }) + '\n');
  events = [];
  if (msg.reset_age) age = age.map(() => 0);
}).on('close', () => process.exit(0));
