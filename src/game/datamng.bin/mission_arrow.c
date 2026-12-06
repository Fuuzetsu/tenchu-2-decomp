#include "mission_scenario.h"
#include "item.h"

int rand(void);

enum {
    MISSION_ARROW_INTERVAL_TICKS = 300,
    MISSION_ARROW_ANGLE_MASK = 4095,
    /* Fixed-point sine/cosine times four place the origin on a 16384-unit ring. */
    MISSION_ARROW_RADIAL_MULTIPLIER = 4,
    MISSION_ARROW_RADIAL_SHIFT = 14,
    MISSION_ARROW_AIM_DISTANCE_MIN = 6000,
    MISSION_ARROW_AIM_DISTANCE_RANGE = 2000
};

void SpawnMissionArrow(short updating)
{
    VECTOR position, direction;

    /* Keep the signed difficulty divisor and the order of all random draws. */
    if (updating && GameTick % MISSION_ARROW_INTERVAL_TICKS == 0 &&
        rand() % (GameDifficulty + 1) == 0) {
        position = *PlayerActor->position;
        /* The fourth position word first holds the angle, then the horizontal
         * aim length. SpawnArrow still receives that final fourth word. */
        position.pad = rand() & MISSION_ARROW_ANGLE_MASK;
        direction.vx = rsin(position.pad) * MISSION_ARROW_RADIAL_MULTIPLIER;
        position.vx -= direction.vx;
        direction.vz = rcos(position.pad) * MISSION_ARROW_RADIAL_MULTIPLIER;
        position.vz -= direction.vz;
        position.vy = PlayerActor->state == ACTOR_STATE_WATER ? 0 : PlayerActor->position->vy;
        position.vy -= (rand() % 3 + 2) * 1000;
        position.pad = rand() % MISSION_ARROW_AIM_DISTANCE_RANGE + MISSION_ARROW_AIM_DISTANCE_MIN;
        direction.vx = direction.vx * position.pad >> MISSION_ARROW_RADIAL_SHIFT;
        direction.vz = direction.vz * position.pad >> MISSION_ARROW_RADIAL_SHIFT;
        direction.vy = PlayerActor->position->vy - position.vy;
        /* A negative range selects SpawnArrow's fixed upward compensation. */
        direction.pad = -1;
        SpawnArrow(&position, &direction);
    }
}
