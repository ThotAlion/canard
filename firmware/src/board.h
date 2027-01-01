// Brochage et constantes de la carte capteurs CANARD (RP2040).
#pragma once
#include <stdint.h>

#define FW_MAJOR 0
#define FW_MINOR 3
#define FW_PATCH 0

#define N_RING 8   // TMF8820 horizontaux, capteur i à i*45°, 3 faisceaux chacun
#define N_CLIFF 6  // VL53L4CD vers le sol, capteur i à i*60°
#define N_TOF (N_RING + N_CLIFF)
// Centrale inertielle ICM-42688-P sur le bus I2C 0, adresse 0x68.

#define PIN_UART_TX 0
#define PIN_UART_RX 1
#define UART_BAUD 460800

#define PIN_I2C0_SDA 4
#define PIN_I2C0_SCL 5
#define PIN_I2C1_SDA 6
#define PIN_I2C1_SCL 7
#define I2C_BAUD 400000

// EN ou XSHUT des capteurs 0..13 sur GP8..GP21, commandés en drain ouvert.
#define PIN_XSHUT(i) (8 + (i))

// Actif haut, résistance de rappel à la masse : moteurs coupés par défaut.
#define PIN_MOTOR_EN 22
#define PIN_LED 25

// Tensions des batteries, par ponts diviseurs 40 kΩ / 10 kΩ (0,1 %).
#define PIN_VBAT_MOTOR 26  // ADC0, LiPo 2S
#define PIN_VBAT_IT 27     // ADC1, LiPo 3S
#define VBAT_DIVIDER 5
#define ADC_REF_MV 3300

#define FRAME_PERIOD_MS 20
#define HEARTBEAT_TIMEOUT_MS 250
#define STALE_MS 200
#define RETRY_MS 1000
#define WATCHDOG_MS 800

#define TMF_PERIOD_MS 33
#define CLIFF_BUDGET_MS 15

// Sol plat attendu à 97 mm (hauteur 60 mm, inclinaison 52°). Au-delà de ce
// seuil, la dénivellation dépasse 17 mm : c'est un trou.
#define CLIFF_THRESHOLD_MM 125
// Apparition immédiate, disparition après N mesures correctes consécutives.
#define CLIFF_CLEAR_COUNT 3

// Attente pendant laquelle le gyromètre et les capteurs de sol restent surveillés.
void board_wait_ms(uint32_t ms);
