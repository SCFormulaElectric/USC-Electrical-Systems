#ifndef MOTHERBOARD_DEBUG_LEDS_H
#define MOTHERBOARD_DEBUG_LEDS_H

#include <stdbool.h>
#include <stdint.h>

/* U201 GPIOE. Preload PE0 and PE2 low, then configure just those two
 * pins as low-speed, active-high push-pull outputs. */
enum {
    DBG_CAN = 1u << 0, DBG_HEART = 1u << 2,
    DBG_ALL = DBG_CAN | DBG_HEART,
    DBG_PULSE_MS = 75, DBG_HALF_MS = 500
};

typedef struct {
    uint32_t last_ms;
    uint16_t phase_ms;
    uint8_t can_ms;
} DebugLeds;

/* Zero-initialize once. Pass true if either bus received a valid frame
 * since the previous main-loop call. Retrigger on sustained traffic. */
static inline uint32_t debug_leds_tick(DebugLeds *s, uint32_t now_ms, bool can_rx)
{
    uint32_t elapsed = now_ms - s->last_ms;
    s->last_ms = now_ms;
    const uint32_t period = 2u * DBG_HALF_MS;
    s->phase_ms = (uint16_t)((s->phase_ms + elapsed % period) % period);
    if (can_rx)
        s->can_ms = DBG_PULSE_MS;
    else
        s->can_ms = elapsed < s->can_ms ? (uint8_t)(s->can_ms - elapsed) : 0;

    return (s->phase_ms < DBG_HALF_MS ? DBG_HEART : 0u)
         | (s->can_ms ? DBG_CAN : 0u);
}

/* Write to GPIOE->BSRR. Mask both halves to leave every other pin alone. */
static inline uint32_t debug_leds_bsrr(uint32_t mask)
{
    return (mask & DBG_ALL) | ((~mask & DBG_ALL) << 16);
}

#endif
