// Carte capteurs CANARD : 8 ToF de couronne, 6 ToF de sol, gyromètre, coupure moteurs.
#include <string.h>

#include "board.h"
#include "gyro.h"
#include "hardware/adc.h"
#include "hardware/watchdog.h"
#include "link.h"
#include "pico/stdlib.h"
#include "tmf8820.h"
#include "vl53.h"

typedef struct {
    union {
        tmf8820_t ring;
        vl53_t cliff;
    } dev;
    bool ok;
    uint16_t mm[TMF_BEAMS];  // un seul faisceau pour un capteur de sol
    uint8_t status[TMF_BEAMS];
    uint32_t next_us;  // prochaine lecture utile
    uint32_t last_ms;   // dernière mesure reçue
    uint32_t retry_ms;  // prochaine tentative si en défaut
    uint8_t clear_count;
} tof_t;

typedef struct __attribute__((packed)) {
    uint16_t mm;
    uint8_t status;
} reading_t;

typedef struct __attribute__((packed)) {
    uint32_t t_ms;
    uint16_t faults;
    uint8_t flags;
    uint8_t cliffs;
    int32_t heading_mdeg;
    int16_t rate_ddps;
    reading_t ring[N_RING][TMF_BEAMS];
    reading_t cliff[N_CLIFF];
    uint16_t vbat_mv[2];  // moteurs, informatique
} sensors_msg_t;
_Static_assert(sizeof(sensors_msg_t) == 108, "voir ICD_UART.md");

static tof_t tof[N_TOF];
static bool gyro_ok;
static uint32_t gyro_retry_ms;
static uint8_t cliff_mask = (1 << N_CLIFF) - 1;  // trou par défaut jusqu'à preuve du contraire

// Partagé avec les interruptions.
static volatile uint32_t heartbeat_ms;
static volatile bool heartbeat_seen, motor_request, init_done, info_request;

static uint32_t now_ms(void) { return to_ms_since_boot(get_absolute_time()); }

static bool heartbeat_ok(void) {
    return heartbeat_seen && now_ms() - heartbeat_ms < HEARTBEAT_TIMEOUT_MS;
}

static void on_frame(uint8_t type, const uint8_t *payload, uint8_t len) {
    if (type == MSG_HEARTBEAT && len == 1) {
        motor_request = payload[0] & 1;
        heartbeat_ms = now_ms();
        heartbeat_seen = true;
    } else if (type == MSG_GET_INFO) {
        info_request = true;
    }
}

// En interruption : la coupure ne dépend pas de la boucle principale.
static bool motor_gate(repeating_timer_t *t) {
    (void)t;
    gpio_put(PIN_MOTOR_EN, init_done && motor_request && heartbeat_ok());
    return true;
}

static void send_info(void) {
    const uint8_t info[] = {FW_MAJOR, FW_MINOR, FW_PATCH, N_RING, N_CLIFF};
    link_send(MSG_INFO, info, sizeof info);
}

static void xshut(int i, bool run) {
    gpio_set_dir(PIN_XSHUT(i), run ? GPIO_IN : GPIO_OUT);  // sortie toujours à 0
}

// Bus 0 : couronne 0-3 et sol 0-2. Bus 1 : couronne 4-7 et sol 3-5.
static i2c_inst_t *bus_of(int i) {
    int k = i < N_RING ? i / (N_RING / 2) : (i - N_RING) / (N_CLIFF / 2);
    return k ? i2c1 : i2c0;
}

static void tof_start(int i) {
    tof_t *t = &tof[i];
    xshut(i, false);
    board_wait_ms(1);
    xshut(i, true);
    board_wait_ms(2);
    t->ok = i < N_RING ? tmf8820_init(&t->dev.ring, bus_of(i), 0x30 + i) : vl53_init(&t->dev.cliff, bus_of(i), 0x30 + i);
    if (!t->ok) xshut(i, false);  // libère l'adresse d'usine
    memset(t->status, 255, sizeof t->status);
    t->last_ms = now_ms();
    t->next_us = time_us_32();
    t->retry_ms = now_ms() + RETRY_MS;
}

// Renvoie true si un nouveau trou vient d'apparaître.
static bool update_cliff(int i) {
    tof_t *t = &tof[i];
    uint8_t bit = 1 << (i - N_RING);
    if (!t->ok || t->status[0] != 0 || t->mm[0] > CLIFF_THRESHOLD_MM) {
        bool is_new = !(cliff_mask & bit);
        cliff_mask |= bit;
        t->clear_count = 0;
        return is_new;
    }
    if ((cliff_mask & bit) && ++t->clear_count >= CLIFF_CLEAR_COUNT) cliff_mask &= ~bit;
    return false;
}

static bool tof_poll(int i) {
    tof_t *t = &tof[i];
    uint32_t now = now_ms();
    if (!t->ok) return false;
    // Inutile d'interroger le capteur avant la fin de sa mesure, ni plus d'une fois par milliseconde ensuite.
    uint32_t us = time_us_32();
    if ((int32_t)(us - t->next_us) < 0) return false;
    t->next_us = us + 1000;

    bool ready = false;
    bool answered = i < N_RING ? tmf8820_poll(&t->dev.ring, &ready, t->mm, t->status)
                               : vl53_poll(&t->dev.cliff, &ready, t->mm, t->status);
    if (!answered || (!ready && now - t->last_ms > STALE_MS)) {
        t->ok = false;
        memset(t->status, 255, sizeof t->status);
        t->retry_ms = now + RETRY_MS;
        xshut(i, false);
        return i >= N_RING && update_cliff(i);
    }
    if (!ready) return false;
    t->last_ms = now;
    t->next_us = us + (i < N_RING ? TMF_PERIOD_MS - 2 : CLIFF_BUDGET_MS - 1) * 1000;
    return i >= N_RING && update_cliff(i);
}

// Moyenne de 16 lectures : le bruit de l'ADC du RP2040 est de quelques pas.
static uint16_t read_vbat(uint input) {
    adc_select_input(input);
    uint32_t sum = 0;
    for (int i = 0; i < 16; i++) sum += adc_read();
    return (uint16_t)(sum * ADC_REF_MV / 4095 * VBAT_DIVIDER / 16);
}

static void send_sensors(void) {
    sensors_msg_t m = {.t_ms = now_ms(), .cliffs = cliff_mask};
    m.flags = (gpio_get_out_level(PIN_MOTOR_EN) ? 1 : 0) | (heartbeat_ok() ? 2 : 0) | (init_done ? 4 : 0) |
              (gyro_ok ? 8 : 0);
    m.heading_mdeg = gyro_angle_mdeg();
    m.rate_ddps = gyro_rate_ddps();
    for (int i = 0; i < N_TOF; i++) {
        if (!tof[i].ok) m.faults |= 1 << i;
        for (int k = 0; k < (i < N_RING ? TMF_BEAMS : 1); k++) {
            reading_t r = tof[i].ok ? (reading_t){tof[i].mm[k], tof[i].status[k]} : (reading_t){0, 255};
            if (i < N_RING) m.ring[i][k] = r;
            else m.cliff[i - N_RING] = r;
        }
    }
    for (uint i = 0; i < 2; i++) m.vbat_mv[i] = read_vbat(i);
    link_send(MSG_SENSORS, &m, sizeof m);
}

// Gyromètre et capteurs de sol : ce qui ne doit jamais attendre.
static void watch(void) {
    if (gyro_ok) {
        gyro_ok = gyro_update();
        gyro_retry_ms = now_ms() + RETRY_MS;
    } else if ((int32_t)(now_ms() - gyro_retry_ms) >= 0) {
        gyro_ok = gyro_init(i2c0);
        gyro_retry_ms = now_ms() + RETRY_MS;
    }
    for (int i = N_RING; i < N_TOF; i++)
        if (tof_poll(i)) send_sensors();  // nouveau trou : sans attendre
}

void board_wait_ms(uint32_t ms) {
    absolute_time_t end = make_timeout_time_ms(ms);
    do {
        watch();
        if (!time_reached(end)) sleep_us(200);
    } while (!time_reached(end));
}

int main(void) {
    gpio_init(PIN_MOTOR_EN);
    gpio_put(PIN_MOTOR_EN, 0);
    gpio_set_dir(PIN_MOTOR_EN, GPIO_OUT);
    gpio_init(PIN_LED);
    gpio_set_dir(PIN_LED, GPIO_OUT);
    for (int i = 0; i < N_TOF; i++) {
        gpio_init(PIN_XSHUT(i));
        gpio_put(PIN_XSHUT(i), 0);
        xshut(i, false);
    }

    i2c_init(i2c0, I2C_BAUD);
    i2c_init(i2c1, I2C_BAUD);
    const uint8_t i2c_pins[] = {PIN_I2C0_SDA, PIN_I2C0_SCL, PIN_I2C1_SDA, PIN_I2C1_SCL};
    for (size_t i = 0; i < count_of(i2c_pins); i++) {
        gpio_set_function(i2c_pins[i], GPIO_FUNC_I2C);
        gpio_pull_up(i2c_pins[i]);
    }

    adc_init();
    adc_gpio_init(PIN_VBAT_MOTOR);
    adc_gpio_init(PIN_VBAT_IT);

    link_init(on_frame);
    static repeating_timer_t gate_timer;
    add_repeating_timer_ms(-10, motor_gate, NULL, &gate_timer);
    watchdog_enable(WATCHDOG_MS, true);

    for (int i = 0; i < N_TOF; i++) {
        watchdog_update();
        tof_start(i);
    }
    init_done = true;
    send_info();

    absolute_time_t next_frame = get_absolute_time();
    while (true) {
        watchdog_update();
        watch();
        for (int i = 0; i < N_TOF; i++) {
            if (!tof[i].ok && (int32_t)(now_ms() - tof[i].retry_ms) >= 0) tof_start(i);
            if (i < N_RING) {
                tof_poll(i);
                watch();
            }
        }
        if (info_request) {
            info_request = false;
            send_info();
        }
        if (time_reached(next_frame)) {
            next_frame = delayed_by_ms(next_frame, FRAME_PERIOD_MS);
            if (time_reached(next_frame)) next_frame = make_timeout_time_ms(FRAME_PERIOD_MS);
            send_sensors();
            // Fixe : normal. Clignotant : au moins un capteur en défaut.
            bool fault = !gyro_ok;
            for (int i = 0; i < N_TOF; i++) fault |= !tof[i].ok;
            gpio_put(PIN_LED, !fault || (now_ms() / 125) % 2);
        }
        sleep_ms(1);
    }
}
