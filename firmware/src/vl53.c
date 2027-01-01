#include "vl53.h"

#include <string.h>
#include "board.h"
#include "pico/stdlib.h"

// Séquences et configuration par défaut reprises des pilotes « Ultra Lite
// Driver » de STMicroelectronics (licence BSD-3-Clause).

#define REG_I2C_ADDRESS 0x0001
#define REG_OSC_FREQUENCY 0x0006
#define REG_VHV_TIMEOUT 0x0008
#define REG_VHV_START 0x000B
#define REG_L4_TUNING 0x0024
#define REG_CONFIG 0x002D
#define REG_GPIO_HV_MUX 0x0030
#define REG_GPIO_STATUS 0x0031
#define REG_RANGE_A 0x005E
#define REG_RANGE_B 0x0061
#define REG_INTERMEASUREMENT 0x006C
#define REG_INT_CLEAR 0x0086
#define REG_MODE_START 0x0087
#define REG_RANGE_STATUS 0x0089
#define REG_DISTANCE 0x0096
#define REG_FW_STATUS 0x00E5
#define REG_MODEL_ID 0x010F

#define CONFIG_LEN (0x87 - 0x2D + 1)

// Registres 0x2D à 0x87 communs à la famille VL53L1/L4.
static const uint8_t DEFAULT_CONFIG[CONFIG_LEN] = {
    0x00, 0x01, 0x01, 0x01, 0x02, 0x00, 0x02, 0x08, 0x00, 0x08, 0x10, 0x01,  // 2D (2E, 2F : bus à 2,8 V)
    0x01, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0x0F, 0x00, 0x00, 0x00, 0x00,  // 39
    0x00, 0x20, 0x0b, 0x00, 0x00, 0x02, 0x0a, 0x21, 0x00, 0x00, 0x05, 0x00,  // 45
    0x00, 0x00, 0x00, 0xc8, 0x00, 0x00, 0x38, 0xff, 0x01, 0x00, 0x08, 0x00,  // 51
    0x00, 0x01, 0xcc, 0x0f, 0x01, 0xf1, 0x0d, 0x01, 0x68, 0x00, 0x80, 0x08,  // 5D
    0xb8, 0x00, 0x00, 0x00, 0x00, 0x0f, 0x89, 0x00, 0x00, 0x00, 0x00, 0x00,  // 69
    0x00, 0x00, 0x01, 0x0f, 0x0d, 0x0e, 0x0e, 0x00, 0x00, 0x02, 0xc7, 0xff,  // 75
    0x9B, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00,                                // 81
};

// Différences du VL53L4CD : { registre, valeur }.
static const uint8_t L4CD_PATCH[][2] = {
    {0x2D, 0x12}, {0x30, 0x11}, {0x4B, 0x14}, {0x60, 0x07}, {0x63, 0x05}, {0x64, 0x00},
    {0x65, 0xA0}, {0x69, 0x38}, {0x78, 0x07}, {0x79, 0x05}, {0x7A, 0x06}, {0x7B, 0x06},
};

static bool wr(vl53_t *d, uint16_t reg, const uint8_t *data, size_t len) {
    uint8_t buf[2 + CONFIG_LEN];
    buf[0] = reg >> 8;
    buf[1] = reg & 0xFF;
    memcpy(buf + 2, data, len);
    return i2c_write_timeout_us(d->i2c, d->addr, buf, len + 2, false, 200 + 50 * len) == (int)(len + 2);
}

static bool rd(vl53_t *d, uint16_t reg, uint8_t *data, size_t len) {
    uint8_t buf[2] = {reg >> 8, reg & 0xFF};
    if (i2c_write_timeout_us(d->i2c, d->addr, buf, 2, true, 300) != 2) return false;
    return i2c_read_timeout_us(d->i2c, d->addr, data, len, false, 200 + 50 * len) == (int)len;
}

static bool wr8(vl53_t *d, uint16_t reg, uint8_t v) { return wr(d, reg, &v, 1); }

static bool wr16(vl53_t *d, uint16_t reg, uint16_t v) {
    uint8_t b[2] = {v >> 8, v & 0xFF};
    return wr(d, reg, b, 2);
}

static bool wr32(vl53_t *d, uint16_t reg, uint32_t v) {
    uint8_t b[4] = {v >> 24, v >> 16, v >> 8, v};
    return wr(d, reg, b, 4);
}

static bool rd16(vl53_t *d, uint16_t reg, uint16_t *v) {
    uint8_t b[2];
    if (!rd(d, reg, b, 2)) return false;
    *v = (uint16_t)(b[0] << 8 | b[1]);
    return true;
}

static bool wait_boot(vl53_t *d) {
    for (int i = 0; i < 10; i++) {
        uint8_t state = 0;
        if (rd(d, REG_FW_STATUS, &state, 1) && (state & 1)) return true;
        board_wait_ms(1);
    }
    return false;
}

static bool data_ready(vl53_t *d, bool *ready) {
    uint8_t v;
    if (!rd(d, REG_GPIO_STATUS, &v, 1)) return false;
    *ready = (v & 1) == 0;  // actif bas
    return true;
}

// Codage « macro-périodes » d'un délai du VL53L4CD.
static uint16_t encode_timeout(uint32_t budget_us_q12, uint32_t macro_period) {
    uint32_t unit = macro_period >> 6;
    uint32_t ls = (budget_us_q12 + (unit >> 1)) / unit - 1;
    uint16_t ms = 0;
    while (ls & 0xFFFFFF00u) {
        ls >>= 1;
        ms++;
    }
    return (uint16_t)(ms << 8 | ls);
}

static bool set_timing_l4cd(vl53_t *d, uint32_t budget_ms) {
    uint16_t osc;
    if (!rd16(d, REG_OSC_FREQUENCY, &osc) || osc == 0) return false;
    uint32_t macro = (2304u * (0x40000000u / osc)) >> 6;
    uint32_t budget = (budget_ms * 1000u - 2500u) << 12;  // mode continu
    return wr32(d, REG_INTERMEASUREMENT, 0) &&
           wr16(d, REG_RANGE_A, encode_timeout(budget, macro * 16)) &&
           wr16(d, REG_RANGE_B, encode_timeout(budget, macro * 12));
}

bool vl53_init(vl53_t *d, i2c_inst_t *i2c, uint8_t addr) {
    *d = (vl53_t){.i2c = i2c, .addr = VL53_DEFAULT_ADDR};
    if (!wait_boot(d)) return false;
    uint16_t id;
    if (!rd16(d, REG_MODEL_ID, &id) || id != 0xEBAA) return false;
    if (!wr8(d, REG_I2C_ADDRESS, addr)) return false;
    d->addr = addr;

    uint8_t cfg[CONFIG_LEN];
    memcpy(cfg, DEFAULT_CONFIG, sizeof cfg);
    for (size_t i = 0; i < count_of(L4CD_PATCH); i++)
        cfg[L4CD_PATCH[i][0] - REG_CONFIG] = L4CD_PATCH[i][1];
    if (!wr(d, REG_CONFIG, cfg, sizeof cfg)) return false;

    // Première mesure : calibration de la haute tension (VHV).
    if (!wr8(d, REG_MODE_START, 0x40)) return false;
    bool ready = false;
    for (int i = 0; i < 150 && !ready; i++) {
        board_wait_ms(1);
        if (!data_ready(d, &ready)) return false;
    }
    if (!ready || !wr8(d, REG_INT_CLEAR, 1) || !wr8(d, REG_MODE_START, 0) ||
        !wr8(d, REG_VHV_TIMEOUT, 0x09) || !wr8(d, REG_VHV_START, 0))
        return false;

    return wr16(d, REG_L4_TUNING, 0x500) && set_timing_l4cd(d, CLIFF_BUDGET_MS) &&
           wr8(d, REG_MODE_START, 0x21) && wr8(d, REG_INT_CLEAR, 1);
}

bool vl53_poll(vl53_t *d, bool *ready, uint16_t *mm, uint8_t *status) {
    // Code brut du capteur -> code du pilote ST (0 = valide).
    static const uint8_t STATUS_MAP[24] = {255, 255, 255, 5, 2, 4, 1, 7, 3, 0, 255, 255,
                                           9, 13, 255, 255, 255, 255, 10, 6, 255, 255, 11, 12};
    if (!data_ready(d, ready)) return false;
    if (!*ready) return true;
    uint8_t r[REG_DISTANCE + 2 - REG_RANGE_STATUS];
    if (!rd(d, REG_RANGE_STATUS, r, sizeof r)) return false;
    uint8_t raw = r[0] & 0x1F;
    *status = raw < sizeof STATUS_MAP ? STATUS_MAP[raw] : 255;
    *mm = (uint16_t)(r[REG_DISTANCE - REG_RANGE_STATUS] << 8 | r[REG_DISTANCE - REG_RANGE_STATUS + 1]);
    return wr8(d, REG_INT_CLEAR, 1);
}
