// Centrale inertielle ICM-42688-P (TDK) : seul le gyromètre vertical est utilisé.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "hardware/i2c.h"

// Configure et lance les mesures à 200 Hz, ± 500 °/s.
bool gyro_init(i2c_inst_t *i2c);

// À appeler souvent : intègre chaque nouvelle mesure. false = centrale en défaut.
bool gyro_update(void);

int32_t gyro_angle_mdeg(void);  // angle cumulé depuis le démarrage, positif vers la gauche
int16_t gyro_rate_ddps(void);   // vitesse, en dixièmes de °/s
