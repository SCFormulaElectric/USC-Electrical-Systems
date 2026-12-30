#include "debug_leds.h"
#include <assert.h>

int main(void)
{
    DebugLeds s = {0};
    assert(debug_leds_tick(&s, 0, false) == DBG_HEART);
    assert(debug_leds_tick(&s, 499, true) == (DBG_HEART | DBG_CAN));
    assert(debug_leds_tick(&s, 500, false) == DBG_CAN);
    assert(debug_leds_tick(&s, 573, true) == DBG_CAN);
    assert(debug_leds_tick(&s, 647, false) == DBG_CAN);
    assert(debug_leds_tick(&s, 648, false) == 0);
    assert(debug_leds_tick(&s, 999, false) == 0);
    assert(debug_leds_tick(&s, 1000, false) == DBG_HEART);

    s = (DebugLeds){.last_ms = UINT32_MAX - 20u, .phase_ms = 490};
    assert(debug_leds_tick(&s, UINT32_MAX - 20u, true) == (DBG_HEART | DBG_CAN));
    assert(debug_leds_tick(&s, 53, false) == DBG_CAN);
    assert(debug_leds_tick(&s, 54, false) == 0);

    assert(DBG_CAN == 1u && DBG_HEART == 4u);
    for (uint32_t mask = 0; mask <= UINT16_MAX; ++mask) {
        uint32_t word = debug_leds_bsrr(mask | 0xffff0000u);
        assert((word & 0xffffu) == (mask & 5u));
        assert((word >> 16) == (~mask & 5u));
    }
    return 0;
}
