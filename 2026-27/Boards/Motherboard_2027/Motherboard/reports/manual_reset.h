/* Reference for U201 on Motherboard 2027. No GPIO writes or fault detection.
 * Call once per 1 ms tick. A missed tick or any unknown/stale/tripped input
 * invalidates the sequence. Require independent, latched fault reporting.
 * Validate timing on hardware before integrating. The relay hardware bounds pickup
 * independently of PE7. A falling PE7 edge does not clear an accepted request. */
#ifndef MOTHERBOARD_MANUAL_RESET_H
#define MOTHERBOARD_MANUAL_RESET_H
#include <stdint.h>
#include <stdbool.h>

enum { BUTTON_DEBOUNCE_MS = 20, RESET_PULSE_MS = 50 };
typedef struct {
    enum { MR_WAIT_RELEASE, MR_WAIT_PRESS, MR_PULSING } phase;
    uint32_t last_ms;
    uint16_t count;
} ManualReset;

/* Zero-initialize state at boot. true means drive PE7 HIGH for this tick.
 * pe8_high = released, false = pressed. permit must be false for any trip
 * since the preceding call, even if the live signal is already healthy again. */
static inline bool manual_reset_tick(ManualReset *s, uint32_t ms,
                                     bool pe8_high, bool permit)
{
    uint32_t elapsed = ms - s->last_ms;
    s->last_ms = ms;
    if (!permit || elapsed != 1u) {
        s->phase = MR_WAIT_RELEASE;
        s->count = 0;
        return false;
    }
    switch (s->phase) {
    case MR_WAIT_RELEASE:
        s->count = pe8_high ? s->count + 1 : 0;
        if (s->count >= BUTTON_DEBOUNCE_MS) {
            s->phase = MR_WAIT_PRESS;
            s->count = 0;
        }
        return false;
    case MR_WAIT_PRESS:
        s->count = pe8_high ? 0 : s->count + 1;
        if (s->count < BUTTON_DEBOUNCE_MS) return false;
        s->phase = MR_PULSING;
        s->count = 1;
        return true;
    case MR_PULSING:
        if (s->count < RESET_PULSE_MS) {
            ++s->count;
            return true;
        }
        break;
    default:
        break;
    }
    s->phase = MR_WAIT_RELEASE;
    s->count = 0;
    return false;
}
#endif
