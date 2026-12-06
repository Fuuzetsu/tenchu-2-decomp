#include "actor_damage.h"
#include "geometry.h"

int abs(int value);

void StartCurrentActorAttack(void)
{
    Actor *target;
    short style;
    int health, speed_mode;
    short direction, motion_action, index;

    if (CurrentActor == PlayerActor && !(CurrentActor->flags & ACTOR_STEALTH_TERRAIN_MASK) &&
        (target = FindActor(CurrentActor, (short)CurrentActor->height)) &&
        IsActorStealthVulnerable(target) &&
#if TRIAL_ACTOR_CONTROLS
        (target->kind & 0xe0) != 0xe0 &&
#endif
        (target->kind & ACTOR_KIND_GROUP_MASK) != ACTOR_KIND_GROUP_ANIMAL &&
        !(target->flags & ACTOR_STEALTH_CONTACT_MASK) && target->motion.action != ACTOR_ACTION_SLEEP &&
        target->motion.action != ACTOR_ACTION_HURT_SLEEP && !CurrentActor->terrain.blocked)
    {
        /* Rejected stealth setups continue with the ordinary attack path. */
        do {
            if (!(CurrentActor->flags & ACTOR_WEAPON_DRAWN) && CurrentActor->kind < ACTOR_KIND_TATSUMARU)
                EquipCurrentActorWeapon(WEAPON_DRAW);
            direction = GetDirection(CurrentActorPosition->vx - target->position->vx,
                CurrentActorPosition->vz - target->position->vz, target->rotation->vy);
            if ((CurrentActor->state == ACTOR_STATE_JUMP || CurrentAction == ACTOR_ACTION_FALL) &&
                CurrentActorPosition->vy < target->position->vy)
                style = STEALTH_FALLING;
            else
            {
                if (CurrentActorPosition->vy != target->position->vy ||
                    (CurrentActor->flags & ACTOR_AIRBORNE))
                    break;
                if (target->motion.action == ACTOR_ACTION_DRAW_WEAPON)
                    style = STEALTH_DRAWING;
                else if (CurrentActor->state == ACTOR_STATE_CROUCH)
                    style = STEALTH_CROUCHING;
                else if (abs((int)direction) < 512)
                    style = STEALTH_FRONT;
                else if (abs((int)direction) > 1536)
                    style = STEALTH_BACK;
                else if (direction > 0)
                    style = STEALTH_RIGHT;
                else
                    style = STEALTH_LEFT;
            }
#if !TRIAL_ACTOR_CONTROLS
            if (CurrentActor->kind == ACTOR_KIND_TATSUMARU)
            {
                if (CurrentMap == GAME_MAP_LABOR_SHORTAGE)
                {
                    if (style == STEALTH_FALLING)
                        break;
                    style = STEALTH_DRAWING;
                }
                else
                {
                    if ((style == STEALTH_FALLING || style == STEALTH_FRONT || style == STEALTH_BACK) &&
                        target->kind >= 0x56 && target->kind < 0x5b)
                        break;
                    if (style == STEALTH_DRAWING)
                        style = STEALTH_BACK;
                }
            }
#endif
            if ((style == STEALTH_DRAWING || style == STEALTH_FALLING) &&
                MissionStats->detections && (CurrentActor->flags & ACTOR_AWARENESS_ALERT_BIT))
                MissionStats->detections -= 1;
            CurrentStealthEvent = StealthEventTables[CurrentCharacter][style];
            if (!CurrentStealthEvent->effect &&
                (target->flags & ACTOR_AWARENESS_MASK) == ACTOR_AWARENESS_COMBAT)
                CurrentStealthEvent += 1;
            CurrentActor->target = target;
            target->rotation->vy = CurrentActorRotation->vy;
            target->position->vx = CurrentActorPosition->vx;
            target->position->vz = CurrentActorPosition->vz;
            health = target->health;
            CurrentActionSpeed = 1;
            target->health = 0;
            StealthAttackOrigin = *CurrentActorPosition;
            StoryDamage += (health + 100) * 10;
            CurrentAction = StealthActions[style][0];
            SetActorWeapon(target, WEAPON_REMOVE_CONTACTS);
            SetActorCollision(target, 0);
            motion_action = StealthActions[style][1];
            for (index = 0; CurrentActorMotion->registry[index].action != motion_action; index++)
                ;
            target->motion.motion = CurrentActorMotion->registry[index].motion;
            UpdateMotion(&target->motion, -1);
            target->state = ACTOR_STATE_DEATH;
            target->motion.action = motion_action;
            GetMoveSpeed(&target->velocity, target->motion.motion->forward_speed,
                target->motion.motion->side_speed, target->rotation->vy);
            RecordActorDefeat(target, CurrentActor);
            return;
        } while (0);
    }

    if (!(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
    {
        if (CurrentActor->flags & ACTOR_AIRBORNE)
            return;
        CurrentAction = ACTOR_ACTION_DRAW_WEAPON;
        CurrentActionSpeed = 1;
        if (CurrentActor->state == ACTOR_STATE_CROUCH && ChangeCurrentActorAction(ACTOR_ACTION_DRAW_WEAPON, 1) >= 0)
            CurrentActorMotion->count = -10;
        return;
    }
    if ((CurrentActor->flags & ACTOR_AIRBORNE) && CurrentActor->terrain.blocked)
        return;
    speed_mode = 1;
    motion_action = CurrentActorMotion->action;
    if (CurrentActor->state == ACTOR_STATE_JUMP || CurrentAction == ACTOR_ACTION_FALL)
    {
        CurrentAction = ACTOR_ACTION_ATTACK_AIR;
        speed_mode = 0;
    }
    else if (CurrentActor->state == ACTOR_STATE_CROUCH)
        CurrentAction = ACTOR_ACTION_ATTACK_CROUCH;
    else if (CurrentAction == ACTOR_ACTION_READY_DODGE_FORWARD)
        CurrentAction = ACTOR_ACTION_ATTACK_FORWARD;
    else if (CurrentAction == ACTOR_ACTION_READY_DODGE_BACKWARD)
        CurrentAction = ACTOR_ACTION_ATTACK_TURN_BACK;
    else if (CurrentInput & PAD_UP)
        CurrentAction = CurrentInput & PAD_DOWN ?
            ACTOR_ACTION_ATTACK_SPECIAL : ACTOR_ACTION_ATTACK_START;
    else if (CurrentInput & PAD_RIGHT)
        CurrentAction = ACTOR_ACTION_ATTACK_RIGHT;
    else if (CurrentInput & PAD_LEFT)
        CurrentAction = ACTOR_ACTION_ATTACK_LEFT;
    else
        CurrentAction = ACTOR_ACTION_ATTACK_START;
    if (ChangeCurrentActorAction(CurrentAction, speed_mode) < 0)
        CurrentAction = motion_action;
    else
        CommitActorRootPosition();
    CurrentActionSpeed = 0;
}
