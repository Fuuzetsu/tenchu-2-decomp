#include "mission_scenario.h"
#include "item.h"

int rand(void);

void SpawnMissionArrow(short updating)
{
    VECTOR position, direction;

    if (updating && GameTick % 300 == 0 && rand() % (GameDifficulty + 1) == 0) {
        position = *PlayerActor->position;
        position.pad = rand() & 4095;
        direction.vx = rsin(position.pad) * 4;
        position.vx -= direction.vx;
        direction.vz = rcos(position.pad) * 4;
        position.vz -= direction.vz;
        position.vy = PlayerActor->state == ACTOR_STATE_WATER ? 0 : PlayerActor->position->vy;
        position.vy -= (rand() % 3 + 2) * 1000;
        position.pad = rand() % 2000 + 6000;
        direction.vx = direction.vx * position.pad >> 14;
        direction.vz = direction.vz * position.pad >> 14;
        direction.vy = PlayerActor->position->vy - position.vy;
        direction.pad = -1;
        SpawnArrow(&position, &direction);
    }
}
