#include <assert.h>
#include "manual_reset.h"

static ManualReset state;
static uint32_t tick;
static unsigned run(unsigned duration, bool released, bool permit)
{
    unsigned high = 0;
    while (duration--) high += manual_reset_tick(&state, ++tick, released, permit);
    return high;
}
int main(void)
{
    assert(run(300, false, true) == 0); /* held at boot */
    assert(run(19, true, true) == 0 && run(40, false, true) == 0);
    assert(run(20, true, true) == 0 && run(19, false, true) == 0);
    assert(run(2, true, true) == 0 && run(500, false, true) == 50);
    assert(run(30, true, true) == 0 && run(20, false, false) == 0);
    assert(run(100, false, true) == 0); /* held through fault clearance */
    assert(run(20, true, true) == 0 && run(25, false, true) == 6);
    assert(run(1, false, false) == 0 && run(100, false, true) == 0);
    assert(run(20, true, true) == 0 && run(20, false, true) == 1);
    ++tick;
    assert(run(100, false, true) == 0); /* missed tick */
    tick = UINT32_MAX - 30;
    assert(run(25, true, true) == 0 && run(200, false, true) == 50);
    return 0;
}
