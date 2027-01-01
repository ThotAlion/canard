#include "gyro.h"

#include "pico/stdlib.h"

#define ADDR 0x68
#define REG_DEVICE_CONFIG 0x11
#define REG_GYRO_Z 0x29
#define REG_INT_STATUS 0x2D
#define REG_PWR_MGMT0 0x4E
#define REG_GYRO_CONFIG0 0x4F
#define REG_WHO_AM_I 0x75
#define DATA_READY 0x08
#define STALE_US 50000

static i2c_inst_t *bus;
static uint64_t last_us;
static uint32_t next_us;
static int16_t last_raw;
static int64_t sum;  // pas du capteur x µs, 65,5 pas par °/s

static bool wr(uint8_t reg, uint8_t v) {
    uint8_t b[2] = {reg, v};
    return i2c_write_timeout_us(bus, ADDR, b, 2, false, 300) == 2;
}

static bool rd(uint8_t reg, uint8_t *data, size_t len) {
    return i2c_write_timeout_us(bus, ADDR, &reg, 1, true, 200) == 1 &&
           i2c_read_timeout_us(bus, ADDR, data, len, false, 200 + 50 * len) == (int)len;
}

bool gyro_init(i2c_inst_t *i2c) {
    bus = i2c;
    uint8_t id;
    if (!wr(REG_DEVICE_CONFIG, 1)) return false;
    sleep_ms(1);
    if (!rd(REG_WHO_AM_I, &id, 1) || id != 0x47) return false;
    // ± 500 °/s, 200 Hz ; gyromètre en mode faible bruit, accéléromètre éteint.
    if (!wr(REG_GYRO_CONFIG0, 2 << 5 | 7) || !wr(REG_PWR_MGMT0, 0x0C)) return false;
    last_us = time_us_64() + 45000;  // mise en route du gyromètre
    next_us = (uint32_t)last_us;
    last_raw = 0;
    return true;
}

bool gyro_update(void) {
    uint64_t now = time_us_64();
    if ((int32_t)((uint32_t)now - next_us) < 0) return true;
    next_us = (uint32_t)now + 500;
    uint8_t v[REG_INT_STATUS - REG_GYRO_Z + 1];
    if (!rd(REG_GYRO_Z, v, sizeof v)) return false;
    if (!(v[sizeof v - 1] & DATA_READY)) return now - last_us < STALE_US;
    int16_t raw = (int16_t)(v[0] << 8 | v[1]);
    // Temps du quartz du RP2040 : celui de la centrale n'est précis qu'à 1,5 %.
    sum += (int64_t)(last_raw + raw) * (int64_t)(now - last_us) / 2;
    last_us = now;
    next_us = (uint32_t)now + 4500;  // mesure suivante dans 5 ms
    last_raw = raw;
    return true;
}

int32_t gyro_angle_mdeg(void) { return (int32_t)(sum / 65500); }
int16_t gyro_rate_ddps(void) { return (int16_t)(last_raw * 20 / 131); }
