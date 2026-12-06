#ifndef TENCHU2_TRIAL_PATROL_H
#define TENCHU2_TRIAL_PATROL_H

/* Moving commands use direction; stationary commands use facing and wait.
 * Wait counts animation loops in mission play, not elapsed seconds. */
enum {
    TRIAL_PATROL_DIRECTION_MASK = 3,
    TRIAL_PATROL_FACING_MASK = 12,
    TRIAL_PATROL_FACING_SHIFT = 2,
    TRIAL_PATROL_WAIT_MASK = 0x70,
    TRIAL_PATROL_WAIT_SHIFT = 4,
    TRIAL_PATROL_WAIT_MAX = 7,
    TRIAL_PATROL_STATIONARY_MASK = 0x80,
    TRIAL_PATROL_STATIONARY_SHIFT = 7
};

typedef union TrialPatrolCommand {
    signed char packed;
    struct {
        unsigned char direction : 2;
        unsigned char facing : 2;
        unsigned char wait : 3;
        unsigned char stationary : 1;
    } bits;
} TrialPatrolCommand;

/* Bit 7 tags a stationary/facing command; the payload is a signed byte. */
enum { TRIAL_PATROL_STATIONARY = -128 };

static inline int PackTrialPatrolCommand(unsigned char direction,
                                       unsigned char facing,
                                       unsigned char wait)
{
    TrialPatrolCommand command;
    command.bits.direction = direction;
    command.bits.facing = facing;
    command.bits.wait = wait;
    command.bits.stationary = 0;
    return command.packed;
}

#endif
