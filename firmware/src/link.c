#include "link.h"

#include <string.h>
#include "board.h"
#include "hardware/irq.h"
#include "hardware/uart.h"
#include "pico/stdlib.h"

#define SYNC0 0xA5
#define SYNC1 0x5A
#define HEADER 5
#define MAX_FRAME (HEADER + MAX_PAYLOAD + 2)

static link_handler_t on_frame;

static uint16_t crc16(const uint8_t *p, size_t n) {
    uint16_t crc = 0xFFFF;
    while (n--) {
        crc ^= (uint16_t)(*p++ << 8);
        for (int i = 0; i < 8; i++) crc = crc & 0x8000 ? (uint16_t)(crc << 1 ^ 0x1021) : (uint16_t)(crc << 1);
    }
    return crc;
}

// Analyse le début du tampon. Renvoie le nombre d'octets à retirer (0 = attendre).
// Une trame corrompue ne retire qu'un octet, pour retrouver une trame valide
// éventuellement contenue dans la suite.
static size_t parse(const uint8_t *b, size_t n) {
    if (b[0] != SYNC0) return 1;
    if (n < 2) return 0;
    if (b[1] != SYNC1) return 1;
    if (n < HEADER) return 0;
    uint8_t len = b[4];
    if (len > MAX_PAYLOAD) return 1;
    if (n < (size_t)HEADER + len + 2) return 0;
    uint16_t crc = (uint16_t)(b[HEADER + len] | b[HEADER + len + 1] << 8);
    if (crc != crc16(b + 2, 3 + len)) return 1;
    on_frame(b[2], b + HEADER, len);
    return HEADER + len + 2;
}

static void uart_rx_irq(void) {
    static uint8_t buf[MAX_FRAME];
    static size_t n;
    while (uart_is_readable(uart0)) {
        buf[n++] = (uint8_t)uart_getc(uart0);
        size_t used;
        while (n && (used = parse(buf, n))) {
            n -= used;
            memmove(buf, buf + used, n);
        }
    }
}

void link_init(link_handler_t handler) {
    on_frame = handler;
    uart_init(uart0, UART_BAUD);
    gpio_set_function(PIN_UART_TX, GPIO_FUNC_UART);
    gpio_set_function(PIN_UART_RX, GPIO_FUNC_UART);
    gpio_pull_up(PIN_UART_RX);
    irq_set_exclusive_handler(UART0_IRQ, uart_rx_irq);
    irq_set_enabled(UART0_IRQ, true);
    uart_set_irq_enables(uart0, true, false);
}

void link_send(uint8_t type, const void *payload, uint8_t len) {
    static uint8_t seq;
    uint8_t f[MAX_FRAME] = {SYNC0, SYNC1, type, seq++, len};
    if (len) memcpy(f + HEADER, payload, len);
    uint16_t crc = crc16(f + 2, 3 + len);
    f[HEADER + len] = crc & 0xFF;
    f[HEADER + len + 1] = crc >> 8;
    uart_write_blocking(uart0, f, HEADER + len + 2);
}
