// Pilote minimal du VL53L4CD.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "hardware/i2c.h"

typedef struct {
    i2c_inst_t *i2c;
    uint8_t addr;
} vl53_t;

#define VL53_DEFAULT_ADDR 0x29

// Le capteur doit être le seul à répondre à 0x29 : il est renommé `addr`,
// configuré, puis lancé en mesure continue.
bool vl53_init(vl53_t *dev, i2c_inst_t *i2c, uint8_t addr);

// false = erreur I2C. Si *ready, *mm et *status contiennent une nouvelle mesure.
bool vl53_poll(vl53_t *dev, bool *ready, uint16_t *mm, uint8_t *status);
