// Liaison UART avec le Raspberry Pi (voir docs/ICD_UART.md).
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum {
    MSG_SENSORS = 0x01,
    MSG_INFO = 0x02,
    MSG_HEARTBEAT = 0x81,
    MSG_GET_INFO = 0x82,
};
#define MAX_PAYLOAD 128

// Appelé depuis l'interruption UART pour chaque trame valide.
typedef void (*link_handler_t)(uint8_t type, const uint8_t *payload, uint8_t len);

void link_init(link_handler_t handler);
void link_send(uint8_t type, const void *payload, uint8_t len);
