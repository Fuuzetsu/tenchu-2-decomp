#include "actor_ai.h"
#include "terrain.h"

int rand(void);
int abs(int value);

short ThinkActorPursue(void)
{
    short input;
    int x, z, y, distance;
    SVECTOR step_x, step_z;

    if (ActorVisibility == ACTOR_SIGHT_RECOGNIZED)
    {
        ActorThinkingFlags = (ActorThinkingFlags & ~ACTOR_AWARENESS_MASK) | ACTOR_AWARENESS_COMBAT;
        return 0;
    }
    if (ActorAlertTimer == 1)
        CurrentActorThinking->phase = 3;
    x = CurrentActor->destination.vx - CurrentActorPosition->vx;
    z = CurrentActor->destination.vz - CurrentActorPosition->vz;
    y = CurrentActor->destination.vy - CurrentActorPosition->vy;
    distance = SquareRoot0(x * x + z * z);
    if (y < -5000 || (distance < 3500 && abs(y) > 2000))
        CurrentActorThinking->phase = CurrentActorThinking->phase == 4 ? 4 : 3;
    if (CurrentActorThinking->phase == 0)
    {
        input = GetActorMovementInput(x, z);
        if ((ActorThinkingFlags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)) && (input & PAD_HORIZONTAL))
            input |= PAD_UP;
        if (abs(x) < 500 && abs(z) < 500)
        {
            if (CurrentActorThinking->chase_offset.vy - CurrentActorPosition->vy < -3000)
                CurrentActorThinking->phase = 3;
            else
            {
                setVector(&step_x, CurrentActorThinking->chase_offset.vx - CurrentActorPosition->vx, 0, 0);
                setVector(&step_z, 0, 0, CurrentActorThinking->chase_offset.vz - CurrentActorPosition->vz);
                if (step_x.vx && !TraverseTerrainRay(&CurrentActor->destination, &step_x, 0))
                {
                    CurrentActor->destination.vx = CurrentActorPosition->vx + step_x.vx;
                    CurrentActor->destination.vy = CurrentActorPosition->vy;
                    CurrentActor->destination.vz = CurrentActorPosition->vz;
                    CurrentActorThinking->phase = 1;
                    return input;
                }
                if (step_z.vz && !TraverseTerrainRay(&CurrentActor->destination, &step_z, 0))
                {
                    CurrentActor->destination.vx = CurrentActorPosition->vx;
                    CurrentActor->destination.vy = CurrentActorPosition->vy;
                    CurrentActor->destination.vz = CurrentActorPosition->vz + step_z.vz;
                    CurrentActorThinking->phase = 1;
                    return input;
                }
                CurrentActor->destination = *CurrentActor->position;
                CurrentActorThinking->phase = 3;
            }
            CurrentActorThinking->idle_wait = 0;
        }
        goto count;
    }
    else if (CurrentActorThinking->phase == 1)
        goto detour;
    else if (CurrentActorThinking->phase == 2)
    {
    detour:
        input = GetActorMovementInput(x, z);
        if ((ActorThinkingFlags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)) && (input & PAD_HORIZONTAL))
            input |= PAD_UP;
        if (abs(x) < 500 && abs(z) < 500)
        {
            CurrentActorThinking->idle_wait = 0;
            CurrentActorThinking->phase = 3;
        }
    count:
        if (CurrentActorThinking->idle_wait++ > 150)
            CurrentActorThinking->phase = 3;
    }
    else if (CurrentActorThinking->phase == 3)
    {
        if (CurrentActorThinking->input_ticks++ > 90)
        {
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            CurrentActorThinking->idle_wait = 0;
            CurrentActorThinking->phase = 4;
        }
        input = 0;
        if (CurrentActorThinking->pause_ticks)
        {
            input = CurrentActor->pad.buttons;
            CurrentActorThinking->pause_ticks--;
        }
        else if (!CurrentActor->pad.buttons)
        {
            if (CurrentActorThinking->target_distance > 4000)
            {
                if (CurrentActor->motion.loop > 0)
                {
                    input = rand() & 1 ? PAD_RIGHT : PAD_LEFT;
                    CurrentActorThinking->pause_ticks = 512 / CurrentActor->turn + 1;
                }
            }
            else if (!(CurrentActor->flags & ACTOR_VISIBLE))
            {
                ActorFacingAngle = 0;
                CurrentActor->rotation->vy += CurrentActorThinking->target_angle;
                CurrentActorThinking->target_angle = 0;
            }
            else if (CurrentActor->motion.loop > 0)
            {
                if (abs(CurrentActorThinking->target_angle) > 200 && (rand() & 1))
                {
                    input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
                    CurrentActorThinking->pause_ticks =
                        abs(CurrentActorThinking->target_angle) / CurrentActor->turn + 1;
                }
                else
                {
                    input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
                    CurrentActorThinking->pause_ticks = 1024 / CurrentActor->turn + 1;
                }
                if (CurrentActorThinking->target_distance < 2000 && (rand() & 1))
                {
                    input = PAD_UP;
                    CurrentActorThinking->pause_ticks = 31;
                }
            }
        }
    }
    else
        input = ThinkActorWait();
    return input;
}
