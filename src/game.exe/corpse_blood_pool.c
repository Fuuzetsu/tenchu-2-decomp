#include "actor_damage.h"

void SpawnCorpseBloodPool(Actor *actor)
{
    VECTOR position = *GetModelWorldPoint(&actor->model->parts[1].coord, 0);

    position.vy -= 1024;
    SpawnBloodPool(&position);
}
