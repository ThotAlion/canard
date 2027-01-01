// Pilote minimal du TMF8820 (ams OSRAM), d'après la fiche DS000693 et la note AN001015.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "hardware/i2c.h"

#define TMF_BEAMS 3  // zones 4, 5 et 6 : la rangée du milieu, de gauche à droite
#define TMF_DEFAULT_ADDR 0x41

typedef struct {
    i2c_inst_t *i2c;
    uint8_t addr;
    // Correction de l'horloge du capteur (± 3 %) par le quartz du RP2040.
    uint64_t ref_us;
    uint32_t ref_tick;
    uint32_t ratio_q16;
} tmf8820_t;

// Le capteur doit être le seul à répondre à 0x41 : il reçoit son micrologiciel,
// est renommé `addr`, puis lancé en mesure continue. Environ 0,1 s.
bool tmf8820_init(tmf8820_t *dev, i2c_inst_t *i2c, uint8_t addr);

// false = erreur I2C. Si *ready, mm[] et status[] contiennent une nouvelle mesure
// (statut 0 = valide, 2 = pas de cible).
bool tmf8820_poll(tmf8820_t *dev, bool *ready, uint16_t mm[TMF_BEAMS], uint8_t status[TMF_BEAMS]);
