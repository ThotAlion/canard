#include "tmf8820.h"

#include <string.h>
#include "board.h"
#include "pico/stdlib.h"
#include "tmf8820_image.h"  // téléchargé par build.py : micrologiciel ams OSRAM

#define REG_APPID 0x00
#define REG_CMD_STAT 0x08
#define REG_CONTENT_ID 0x20
#define REG_PERIOD 0x24
#define REG_SPAD_MAP 0x34
#define REG_SYS_TICK 0x34
#define REG_ZONE_1 0x38  // confiance, distance (u16), par zone
#define REG_I2C_ADDRESS 0x3B
#define REG_ENABLE 0xE0
#define REG_INT_STATUS 0xE1
#define REG_INT_ENABLE 0xE2

#define APP_MEASURE 0x03
#define APP_BOOTLOADER 0x80
#define BL_REMAP_RESET 0x11
#define BL_DOWNLOAD_INIT 0x14
#define BL_WRITE_RAM 0x41
#define BL_SET_ADDRESS 0x43
#define CMD_MEASURE 0x10
#define CMD_WRITE_CONFIG 0x15
#define CMD_LOAD_COMMON 0x16
#define CMD_SET_ADDRESS 0x21
#define ID_RESULT 0x10
#define INT_RESULT 0x02

#define CHUNK 128
#define FIRST_ZONE 4
#define MIN_CONFIDENCE 10  // sur 255 ; à ajuster sur le vrai capteur
#define TICKS_PER_US 5

static bool wr(tmf8820_t *d, uint8_t reg, const uint8_t *data, size_t len) {
    uint8_t buf[1 + CHUNK + 3];
    buf[0] = reg;
    memcpy(buf + 1, data, len);
    return i2c_write_timeout_us(d->i2c, d->addr, buf, len + 1, false, 200 + 50 * len) == (int)(len + 1);
}

static bool wr8(tmf8820_t *d, uint8_t reg, uint8_t v) { return wr(d, reg, &v, 1); }

static bool rd(tmf8820_t *d, uint8_t reg, uint8_t *data, size_t len) {
    if (i2c_write_timeout_us(d->i2c, d->addr, &reg, 1, true, 300) != 1) return false;
    return i2c_read_timeout_us(d->i2c, d->addr, data, len, false, 200 + 50 * len) == (int)len;
}

static bool wait_reg(tmf8820_t *d, uint8_t reg, uint8_t mask, uint8_t want, int ms) {
    for (; ms > 0; ms--) {
        uint8_t v;
        if (rd(d, reg, &v, 1) && (v & mask) == want) return true;
        board_wait_ms(1);
    }
    return false;
}

// Commande du chargeur : octets, somme de contrôle, puis attente de « prêt ».
static bool bootloader(tmf8820_t *d, uint8_t cmd, const uint8_t *data, uint8_t len, bool wait) {
    uint8_t buf[2 + CHUNK + 1] = {cmd, len};
    if (len) memcpy(buf + 2, data, len);
    uint8_t sum = 0;
    for (int i = 0; i < len + 2; i++) sum += buf[i];
    buf[2 + len] = (uint8_t)~sum;
    if (!wr(d, REG_CMD_STAT, buf, len + 3u)) return false;
    if (!wait) return true;
    for (int i = 0; i < 20; i++) {
        uint8_t s[3];
        if (rd(d, REG_CMD_STAT, s, 3) && s[1] == 0 && (uint8_t)(s[0] + s[2]) == 0xFF) return s[0] == 0;
        board_wait_ms(1);
    }
    return false;
}

static bool download(tmf8820_t *d) {
    const uint8_t seed = 0x29, start[2] = {0, 0};
    if (!bootloader(d, BL_DOWNLOAD_INIT, &seed, 1, true) || !bootloader(d, BL_SET_ADDRESS, start, 2, true)) return false;
    for (size_t i = 0; i < sizeof tmf8820_image; i += CHUNK) {
        size_t n = MIN(CHUNK, sizeof tmf8820_image - i);
        if (!bootloader(d, BL_WRITE_RAM, tmf8820_image + i, (uint8_t)n, true)) return false;
    }
    // Bits 5:4 = 2 : au redémarrage, lancer l'application chargée en RAM.
    return wr8(d, REG_ENABLE, 0x21) && bootloader(d, BL_REMAP_RESET, NULL, 0, false);
}

static bool command(tmf8820_t *d, uint8_t cmd, uint8_t want) {
    return wr8(d, REG_CMD_STAT, cmd) && wait_reg(d, REG_CMD_STAT, 0xFF, want, 15);
}

bool tmf8820_init(tmf8820_t *d, i2c_inst_t *i2c, uint8_t addr) {
    *d = (tmf8820_t){.i2c = i2c, .addr = TMF_DEFAULT_ADDR, .ratio_q16 = 1 << 16};
    board_wait_ms(2);
    if (!wr8(d, REG_ENABLE, 0x01) || !wait_reg(d, REG_ENABLE, 0x41, 0x41, 10) ||
        !wait_reg(d, REG_APPID, 0xFF, APP_BOOTLOADER, 2) || !download(d))
        return false;
    board_wait_ms(3);
    if (!wait_reg(d, REG_ENABLE, 0x41, 0x41, 10) || !wait_reg(d, REG_APPID, 0xFF, APP_MEASURE, 10)) return false;

    uint8_t id;
    if (!command(d, CMD_LOAD_COMMON, 0) || !rd(d, REG_CONTENT_ID, &id, 1) || id != CMD_LOAD_COMMON) return false;
    const uint8_t period[2] = {TMF_PERIOD_MS, 0};
    // Champ 33° x 32° : celui dont la portée de 5 m est garantie. Itérations par défaut (550 k, 32 ms).
    if (!wr(d, REG_PERIOD, period, 2) || !wr8(d, REG_SPAD_MAP, 1) || !wr8(d, REG_I2C_ADDRESS, addr << 1) ||
        !command(d, CMD_WRITE_CONFIG, 0))
        return false;
    if (!wr8(d, REG_CMD_STAT, CMD_SET_ADDRESS)) return false;
    d->addr = addr;
    return wait_reg(d, REG_CMD_STAT, 0xFF, 0, 15) && wr8(d, REG_INT_ENABLE, INT_RESULT) &&
           wr8(d, REG_INT_STATUS, 0xFF) && command(d, CMD_MEASURE, 1);
}

// Rapport entre le temps vrai et celui du capteur, sur 1 à 20 s.
static void update_clock(tmf8820_t *d, uint32_t tick) {
    if (!(tick & 1)) return;  // compteur non valide
    uint64_t now = time_us_64();
    uint64_t real = (now - d->ref_us) * TICKS_PER_US;
    uint32_t seen = tick - d->ref_tick;
    if (d->ref_us && real > 5000000u && seen) {
        uint32_t ratio = (uint32_t)((real << 16) / seen);
        if (ratio > 62000 && ratio < 69000) d->ratio_q16 = ratio;  // ± 5 % : au-delà, valeur aberrante
    }
    if (!d->ref_us || real > 100000000u) {
        d->ref_us = now;
        d->ref_tick = tick;
    }
}

bool tmf8820_poll(tmf8820_t *d, bool *ready, uint16_t mm[TMF_BEAMS], uint8_t status[TMF_BEAMS]) {
    uint8_t flags;
    if (!rd(d, REG_INT_STATUS, &flags, 1)) return false;
    *ready = flags & INT_RESULT;
    if (!*ready) return true;
    if (!wr8(d, REG_INT_STATUS, INT_RESULT)) return false;
    // Une seule lecture en bloc depuis 0x20 : le résultat est alors cohérent.
    const int zone = REG_ZONE_1 - REG_CONTENT_ID + 3 * (FIRST_ZONE - 1);
    uint8_t r[REG_ZONE_1 - REG_CONTENT_ID + 3 * (FIRST_ZONE - 1 + TMF_BEAMS)];
    if (!rd(d, REG_CONTENT_ID, r, sizeof r)) return false;
    if (r[0] != ID_RESULT) {
        *ready = false;
        return true;
    }
    const uint8_t *t = r + REG_SYS_TICK - REG_CONTENT_ID;
    update_clock(d, (uint32_t)t[0] | (uint32_t)t[1] << 8 | (uint32_t)t[2] << 16 | (uint32_t)t[3] << 24);
    for (int i = 0; i < TMF_BEAMS; i++) {
        const uint8_t *z = r + zone + 3 * i;
        uint32_t raw = z[1] | z[2] << 8;
        bool valid = raw && z[0] >= MIN_CONFIDENCE;
        mm[i] = valid ? (uint16_t)(raw * d->ratio_q16 >> 16) : 0;
        status[i] = valid ? 0 : 2;
    }
    return true;
}
