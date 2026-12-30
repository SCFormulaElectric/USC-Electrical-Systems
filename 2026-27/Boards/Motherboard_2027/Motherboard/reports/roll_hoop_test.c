#include "roll_hoop.h"
#include <assert.h>

int main(void)
{
    RollHoop s = {0};
    const uint32_t start = UINT32_MAX - 1500u;
    assert(roll_hoop_tick(&s, start - 1, false, true, true) == 0);
    for (uint32_t t = 0; t < 3000; ++t)
        assert(roll_hoop_tick(&s, start + t, true, t == 0, false) == RH_ALL);
    for (uint32_t t = 0; t < 2000; ++t) {
        uint32_t want = (t % 250 < 125) ? RH_RED : 0;
        assert(roll_hoop_tick(&s, start + 3000 + t, true, true, false) == want);
    }
    assert(roll_hoop_tick(&s, start + 5000, true, false, true) == RH_GREEN);
    assert(roll_hoop_tick(&s, start + 5001, true, false, false) == RH_RED);
    assert(roll_hoop_tick(&s, start + 5002, false, false, false) == 0);
    assert(roll_hoop_tick(&s, start + 5003, true, true, true) == RH_ALL);
    assert(roll_hoop_tick(&s, start + 5004, false, false, true) == 0);
    /* Boot while GLV is already on. No startup event, no RML override. */
    s = (RollHoop){0};
    assert(roll_hoop_tick(&s, 0, true, false, true) == RH_GREEN);
    assert(roll_hoop_tick(&s, 1, true, true, true) == RH_GREEN);
    for (uint32_t m = 0; m <= 0xffff; ++m) {
        uint32_t b = roll_hoop_bsrr(m);
        assert((b & 0xffffu) == (m & RH_ALL));
        assert((b >> 16) == (RH_ALL & ~m));
    }
    return 0;
}
