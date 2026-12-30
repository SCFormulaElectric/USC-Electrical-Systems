/* U201 on sheet 4 drives Roll Hoop Light Control on sheet 6. Reference logic only, no peripheral initialization.
 * Zero-initialize once. Call every millisecond. glv_on must reflect GLVMS,
 * even with USB connected. start_check is a shared, validated startup event
 * for ALL required indicators, never a generic MCU reset or USB attach.
 * Use an independent watchdog to release PE11 if execution stalls. */
#ifndef MOTHERBOARD_ROLL_HOOP_H
#define MOTHERBOARD_ROLL_HOOP_H
#include <stdbool.h>
#include <stdint.h>

enum {
    RH_RED = 1u << 9, RH_GREEN = 1u << 10, RH_CHECK = 1u << 11,
    RH_ALL = RH_RED | RH_GREEN | RH_CHECK,
    RH_CHECK_MS = 3000, RH_HALF_PERIOD_MS = 125
};
typedef struct {
    uint32_t check_start, flash_start;
    bool started, checking, flashing;
} RollHoop;

/* faults_clear means valid, fresh BMS and IMD states, both healthy.
 * Unknown or stale data follows the red fault pattern. */
static inline uint32_t roll_hoop_tick(RollHoop *s, uint32_t now_ms, bool glv_on,
                                      bool start_check, bool faults_clear)
{
    if (!glv_on) {
        *s = (RollHoop){0};
        return 0;
    }
    if (!s->started) {
        s->started = true;
        s->checking = start_check;
        s->check_start = now_ms;
    }
    if (s->checking) {
        if (now_ms - s->check_start < RH_CHECK_MS)
            return RH_ALL;
        s->checking = false;
    }
    if (faults_clear) {
        s->flashing = false;
        return RH_GREEN;
    }
    if (!s->flashing) {
        s->flash_start = now_ms;
        s->flashing = true;
    }
    return (now_ms - s->flash_start) % (2u * RH_HALF_PERIOD_MS)
               < RH_HALF_PERIOD_MS ? RH_RED : 0u;
}

/* Write the result to GPIOE->BSRR in one operation. Leaves PE7 untouched. */
static inline uint32_t roll_hoop_bsrr(uint32_t mask)
{
    return (mask & RH_ALL) | ((RH_ALL & ~mask) << 16);
}
#endif
