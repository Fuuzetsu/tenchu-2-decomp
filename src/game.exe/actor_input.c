#include "actor_ai.h"
#include "save_state.h"

int rand(void);
int abs(int value);

#define LOCAL_ALERT_ACTOR(actor) \
    ((unsigned int)((actor)->kind - 0x6a) < 5 || ((actor)->kind & ACTOR_KIND_GROUP_MASK) == 0x10)

short UpdateCurrentActorInput(void)
{
    short input = 0;
    unsigned int flags;
    int previous_distance = ActorNearestDistance;
    int player_distance;

    /* Early returns publish pad/radar results but retain the live actor flags.
     * The ordinary AI path publishes its flag snapshot only at the end. */
    CurrentActorThinking = &CurrentActor->thinking;
    ActorThinkingFlags = CurrentActor->flags;
    flags = ActorThinkingFlags & ~(ACTOR_AWARENESS_MASK | ACTOR_ALERT_MARKER);
    if (CurrentActor == PlayerActor)
    {
        ActorPreviousRadarValue = ActorRadarValue;
        ActorRadarValue = ACTOR_RADAR_HIDDEN;
        ActorNearestDistance = ACTOR_RADAR_DISTANCE_NONE;
        ActorUnknownE848 = 0;
        ActorUnknownE84C = 0x7fffffff;
        ActorCombatPhase = 0;
    }
    else if (LOCAL_ALERT_ACTOR(CurrentActor) && CurrentMap != GAME_MAP_TRAINING_VILLAGE)
    {
        if (!CurrentActor->health)
        {
            UpdatePadHistory(&CurrentActor->pad, 0);
            return 0;
        }
        if (!((GameTick + CurrentActor->thinking.id - 1) & 31))
        {
            Actor *target = FindActor(CurrentActor, -10000);

            if (target && target != CurrentActor->target && target != PlayerActor &&
                !LOCAL_ALERT_ACTOR(target))
            {
                CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                    CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
                {
                    ActorThinking *thinking = CurrentActorThinking;
                    thinking->idle_wait = 0;
                    thinking->chase_offset.vx = 0;
                    thinking->chase_offset.vy = 0;
                    thinking->chase_offset.vz = 0;
                }
                CurrentActor->target = target;
            }
            else if (!target && CurrentActor->target)
            {
                if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
                    ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
                ActorThinkingFlags = flags;
                CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                    CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
                {
                    ActorThinking *thinking = CurrentActorThinking;
                    thinking->idle_wait = 0;
                    thinking->chase_offset.vx = 0;
                    thinking->chase_offset.vy = 0;
                    thinking->chase_offset.vz = 0;
                }
                CurrentActor->target = 0;
            }
        }
    }
    else if (PlayerActor->health <= 0 && CurrentActor->state != ACTOR_STATE_DEATH)
    {
        input = ThinkActorVictory();
        ActorRadarValue = GetActorRadarValue(ACTOR_RADAR_RANGE, ActorNearestDistance);
        UpdatePadHistory(&CurrentActor->pad, input);
        return input;
    }

    if (CurrentActor->state != ACTOR_STATE_DEATH && CurrentActor->health < 0)
    {
        input = 0;
        if (ActorThinkingFlags & ACTOR_AI_ENABLED)
            input = CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE]();
        UpdatePadHistory(&CurrentActor->pad, input);
        return input;
    }
    if ((unsigned int)(CurrentActor->state - ACTOR_STATE_HURT) < 2 || !CurrentActor->health)
    {
        CurrentActorThinking->forced_input = 0;
        if (CurrentActor != PlayerActor)
        {
            if (CurrentActor->health <= 0)
                NoticeCurrentActorCorpse();
            else
            {
                if (ActorNearestDistance > 0)
                {
                    if ((!(CurrentActor->flags & ACTOR_SLEEPING) || CurrentActor->motion.loop >= 0) &&
                        CurrentActor->motion.action != ACTOR_ACTION_HURT_WAKE)
                        ActorNearestDistance = ACTOR_RADAR_DISTANCE_ALERTED;
                    else
                    {
                        int distance = GetActorPlayerDistance(CurrentActor);
                        if (distance < ActorNearestDistance)
                            ActorNearestDistance = distance;
                    }
                    ActorRadarValue = GetActorRadarValue(ACTOR_RADAR_RANGE, ActorNearestDistance);
                }
                if (CurrentActor->flags & ACTOR_CONFUSED)
                {
                    CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                        CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
                    {
                        ActorThinking *thinking = CurrentActorThinking;
                        thinking->idle_wait = 0;
                        thinking->behavior = ACTOR_BEHAVIOR_CONFUSED_HURT;
                    }
                }
            }
        }
        else
            input = 0;
        if (CurrentActor->state == ACTOR_STATE_HURT && !(CurrentActor->flags & ACTOR_CONFUSED))
        {
            if (CurrentActor != PlayerActor)
            {
                if (CurrentActor->motion.action == ACTOR_ACTION_HURT_GET_UP ||
                    CurrentActor->motion.action == ACTOR_ACTION_HURT_FRONT ||
                    CurrentActor->motion.action == ACTOR_ACTION_HURT_BACK ||
                    CurrentActor->motion.action == ACTOR_ACTION_HURT_RIGHT ||
                    CurrentActor->motion.action == ACTOR_ACTION_HURT_LEFT)
                {
                    input = PAD_DOWN;
                    ActorVisibility = CheckActorSight(CurrentActor);
                    if (CurrentActorThinking->target_angle > ACTOR_INPUT_HURT_TURN_ANGLE)
                        input = (PAD_DOWN | PAD_RIGHT);
                    else if (CurrentActorThinking->target_angle < -ACTOR_INPUT_HURT_TURN_ANGLE)
                        input = (PAD_DOWN | PAD_LEFT);
                    if (ActorAlertTimer > 1 && ActorNoticePosition.pad)
                    {
                        ActorNoticePosition = *CurrentActor->position;
                        ActorNoticePosition.pad = 1;
                    }
                }
                else
                    input = 0;
            }
        }
        else
            input = 0;
        UpdatePadHistory(&CurrentActor->pad, input);
        return input;
    }
    if (!(ActorThinkingFlags & ACTOR_AI_ENABLED))
    {
        if (CurrentActor == PlayerActor && ActorAlertTimer)
        {
            if (--ActorAlertTimer < 0)
            {
                ActorAlertTimer = 0;
                ActorNoticePosition.pad = 0;
            }
        }
        input = 0;
        if (!CurrentActor->thinking.functions[ACTOR_AWARENESS_SUSPICIOUS])
        {
            SampleActorSurroundings(ACTOR_INPUT_DIRECT_PROBE_REACH);
            input = CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE]();
            if (CurrentActor == PlayerActor)
                ActorPlayerInput = input;
        }
        ActorRadarValue = GetActorRadarValue(ACTOR_RADAR_RANGE, ActorNearestDistance);
        UpdatePadHistory(&CurrentActor->pad, input);
        return input;
    }
    if (CurrentActor->flags & ACTOR_CONFUSED)
    {
        if (CurrentActor != PlayerActor && CurrentActor->health > 0 && ActorNearestDistance > 0)
        {
            ActorNearestDistance = ACTOR_RADAR_DISTANCE_ALERTED;
            ActorRadarValue = GetActorRadarValue(ACTOR_RADAR_RANGE, ActorNearestDistance);
            if (!LOCAL_ALERT_ACTOR(CurrentActor))
                SetActorAlert(ACTOR_ALERT_THREE_QUARTER_DURATION);
        }
        input = ThinkActorConfusion();
        UpdatePadHistory(&CurrentActor->pad, input);
        return input;
    }
    if ((CurrentActor->flags & ACTOR_POISONED) && CurrentActor->inventory[ITEM_ANTIDOTE] &&
        CurrentActor->health < (CurrentActor->max_health >> 1))
    {
        input = GetActorItemInput(ITEM_ANTIDOTE);
        UpdatePadHistory(&CurrentActor->pad, input);
        return input;
    }

    ActorVisibility = CheckActorSight(CurrentActor);
    if (CurrentActor->target == PlayerActor)
        player_distance = CurrentActorThinking->target_distance;
    else
    {
        int x = PlayerActor->position->vx - CurrentActorPosition->vx;
        int y = PlayerActor->position->vy - CurrentActorPosition->vy;
        int z = PlayerActor->position->vz - CurrentActorPosition->vz;

        if (abs(x) >= 32767 || abs(z) >= 32767)
            player_distance = ACTOR_RADAR_DISTANCE_NONE;
        else
            player_distance = SquareRoot0(x * x + y * y + z * z);
    }
    if (!LOCAL_ALERT_ACTOR(CurrentActor))
    {
        if (ConcealmentMode >= CONCEALMENT_RESURRECTING || (ConcealmentMode >= CONCEALMENT_INVISIBLE && (CurrentActor->kind & 0xe0) != 0xe0))
            ActorVisibility = ACTOR_SIGHT_LOST;
        else if (ActorAlertTimer)
        {
            if (ActorAlertTimer == 1)
                ActorVisibility = ACTOR_SIGHT_UNSEEN;
            else if (!(ActorThinkingFlags & ACTOR_AWARENESS_MASK))
                ActorVisibility = ACTOR_SIGHT_NOTICED;
            else if (ActorVisibility == ACTOR_SIGHT_NOTICED)
                ActorVisibility = ACTOR_SIGHT_RECOGNIZED;
        }
    }
    SampleActorSurroundings(ACTOR_INPUT_AI_PROBE_REACH);
    if (ActorVisibility)
        CurrentActorThinking->visibility = ActorVisibility;
    if (CurrentMap == GAME_MAP_TRAINING_VILLAGE &&
        (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_CIVILIAN)
        ActorThinkingFlags &= ~ACTOR_AWARENESS_MASK;

    switch ((int)(ActorThinkingFlags & ACTOR_AWARENESS_MASK))
    {
    case ACTOR_AWARENESS_IDLE:
        if (player_distance < ActorNearestDistance)
            ActorNearestDistance = player_distance;
        input = CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE]();
        if (CurrentMap == GAME_MAP_TRAINING_VILLAGE &&
            (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_CIVILIAN)
            break;
        if (ActorVisibility == ACTOR_SIGHT_RECOGNIZED || ((ActorThinkingFlags & ACTOR_PLAYER_CONTACT) &&
                                    !LOCAL_ALERT_ACTOR(CurrentActor)))
        {
            if (CurrentActor->motion.action != ACTOR_ACTION_SLEEP && ChangeCurrentActorAction(ACTOR_ACTION_COMBAT_ALERT, 1) == -1)
                PlayActorVoice(CurrentActor, ACTOR_VOICE_ALERT);
            ActorThinkingFlags = flags | ACTOR_AWARENESS_COMBAT;
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            {
                ActorThinking *thinking = CurrentActorThinking;
                thinking->idle_wait = 0;
                thinking->chase_offset.vx = 0;
                thinking->chase_offset.vy = 0;
                thinking->chase_offset.vz = 0;
            }
            if (CurrentActor->health > 0)
            {
                if (!LOCAL_ALERT_ACTOR(CurrentActor))
                    SetActorAlert(ACTOR_ALERT_FULL_DURATION);
                if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0x10 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0xf0 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0xe0 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != ACTOR_KIND_GROUP_ANIMAL &&
                    CurrentActor->target == PlayerActor && !ConcealmentMode &&
                    CurrentSequence != SEQUENCE_TATSUMARU_TODA_FIGHT)
                {
                    PlayerSpotter = CurrentActor;
                    SaveState->mission_statistics.detections++;
                }
            }
        }
        else if (ActorVisibility == ACTOR_SIGHT_NOTICED)
        {
            if (ActorAlertTimer && !(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            {
                ChangeCurrentActorAction(ACTOR_ACTION_DRAW_WEAPON, 1);
                {
                    ActorThinking *thinking = CurrentActorThinking;
                    thinking->chase_offset.vx = 0;
                    thinking->chase_offset.vy = 0;
                    thinking->chase_offset.vz = 0;
                }
            }
            else
                ChangeCurrentActorAction(ACTOR_ACTION_SUSPICIOUS_NOTICE, 1);
            ActorThinkingFlags = flags | ACTOR_AWARENESS_SUSPICIOUS;
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            CurrentActorThinking->idle_wait = 0;
            if (rand() & 1)
                PlayActorVoice(CurrentActor, ACTOR_VOICE_SUSPICIOUS);
        }
        else if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
            ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
        break;
    case ACTOR_AWARENESS_SUSPICIOUS:
        if (ActorAlertTimer || (ActorThinkingFlags & ACTOR_ALERT_MARKER))
        {
            if (ActorNearestDistance > 0 && !LOCAL_ALERT_ACTOR(CurrentActor))
                ActorNearestDistance = ACTOR_RADAR_DISTANCE_ALERTED;
            if (ActorThinkingFlags & ACTOR_ALERT_MARKER)
                input = ThinkActorCorpse();
            else
                input = ThinkActorWatch();
        }
        else
        {
            if (ActorNearestDistance > 0 && !LOCAL_ALERT_ACTOR(CurrentActor) &&
                player_distance < ActorSightRanges[ACTOR_SIGHT_STANDING].notice)
                ActorNearestDistance = -player_distance;
            input = CurrentActorThinking->functions[ACTOR_AWARENESS_SUSPICIOUS]();
        }
        if (ActorVisibility == ACTOR_SIGHT_RECOGNIZED ||
            ((ActorThinkingFlags & ACTOR_ATTACK_CONTACT) && ActorVisibility > 0))
        {
            ActorThinkingFlags = flags | ACTOR_AWARENESS_COMBAT;
            if (!(ActorThinkingFlags & ACTOR_WEAPON_DRAWN))
                ChangeCurrentActorAction(ACTOR_ACTION_DRAW_WEAPON, 1);
            {
                ActorThinking *thinking = CurrentActorThinking;
                thinking->input_ticks = thinking->pause_ticks = thinking->behavior = thinking->phase = 0;
                thinking->chase_offset.vx = 0;
                thinking->chase_offset.vy = 0;
                thinking->chase_offset.vz = 0;
                CurrentActorThinking->idle_wait = 0;
            }
            if (CurrentActor->health > 0)
            {
                if (rand() & 1)
                    PlayActorVoice(CurrentActor, ACTOR_VOICE_ALERT);
                if (!LOCAL_ALERT_ACTOR(CurrentActor))
                    SetActorAlert(ACTOR_ALERT_FULL_DURATION);
                if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0x10 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0xf0 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0xe0 &&
                    (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != ACTOR_KIND_GROUP_ANIMAL &&
                    CurrentActor->target == PlayerActor && !ConcealmentMode &&
                    CurrentSequence != SEQUENCE_TATSUMARU_TODA_FIGHT)
                {
                    PlayerSpotter = CurrentActor;
                    SaveState->mission_statistics.detections++;
                }
            }
        }
        else if (ActorAlertTimer < 2 &&
                 (ActorVisibility == ACTOR_SIGHT_LOST || ActorVisibility == ACTOR_SIGHT_UNSEEN))
        {
            if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
                ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
            ActorThinkingFlags = flags;
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            CurrentActorThinking->idle_wait = 0;
        }
        break;
    case ACTOR_AWARENESS_COMBAT:
        if (!LOCAL_ALERT_ACTOR(CurrentActor))
        {
            if (CurrentActor->target == PlayerActor)
                ActorNearestDistance = 0;
            else if (ActorNearestDistance > 0)
                ActorNearestDistance = ACTOR_RADAR_DISTANCE_ALERTED;
        }
        if (!(CurrentActor->flags & ACTOR_WEAPON_DRAWN) && CurrentActor->motion.action != ACTOR_ACTION_COMBAT_ALERT)
            ChangeCurrentActorAction(ACTOR_ACTION_DRAW_WEAPON, 1);
        if (CurrentActorThinking->behavior == ACTOR_BEHAVIOR_CONFUSED_HURT)
        {
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            CurrentActorThinking->idle_wait = 0;
        }
        input = CurrentActorThinking->functions[ACTOR_AWARENESS_COMBAT]();
        SetActorAlert(ACTOR_ALERT_FULL_DURATION);
        if (input & PAD_ATTACK)
        {
            ActorThinkingFlags |= ACTOR_ALERT_MARKER;
            if (PlayerActor->motion.action == ACTOR_ACTION_HURT_DOWNED ||
                (CurrentActor->target && CurrentActor->target != PlayerActor &&
                 CurrentActor->target->state == ACTOR_STATE_DEATH))
                input &= PAD_DIRECTIONS;
        }
        if (ActorVisibility == ACTOR_SIGHT_LOST)
        {
            ActorThinkingFlags = flags | ACTOR_AWARENESS_SEARCH | ACTOR_ALERT_MARKER;
            CurrentActorThinking->chase_offset = *CurrentActor->target->position;
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            CurrentActorThinking->idle_wait = 0;
            if ((rand() & 1) && !ConcealmentMode)
                PlayActorVoice(CurrentActor, ACTOR_VOICE_SEARCH);
        }
        if (CurrentActorThinking->forced_input)
            goto forced;
        if ((input & PAD_DOWN) && !(CurrentActor->flags & ACTOR_IN_WATER) &&
            CurrentActorThinking->floor_heights[ACTOR_BEHIND] != TERRAIN_MISSING &&
            ((CurrentActorThinking->floor_materials[ACTOR_BEHIND] & TERRAIN_CLASS_MASK) ||
             CurrentActorThinking->floor_heights[ACTOR_BEHIND] > 4000))
            CurrentActorThinking->forced_input = ((PAD_UP << 16) | ACTOR_INPUT_FORCED_STEP_TICKS);
        if ((input & PAD_UP) && !(CurrentActor->flags & ACTOR_IN_WATER) &&
            CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING &&
            ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_CLASS_MASK) ||
             CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 4000))
            input = GetActorMovementInput(0, 0) & PAD_HORIZONTAL;
        if (CurrentActor->target &&
            (CurrentActor->target->motion.action == ACTOR_ACTION_RELEASE_THROW || CurrentActor->target->motion.action == ACTOR_ACTION_THROW_BOMB) &&
            GameDifficulty != GAME_DIFFICULTY_EASY && !(rand() % (GameDifficulty + 1)))
        {
            short direction = rand() % 3;
            if (!direction && CurrentActorThinking->floor_heights[ACTOR_RIGHT] != TERRAIN_MISSING &&
                CurrentActorThinking->floor_heights[ACTOR_RIGHT] < 2000)
                input = GetActorCommandInput(ACTOR_ACTION_READY_DODGE_RIGHT);
            else if (direction == 1 && CurrentActorThinking->floor_heights[ACTOR_LEFT] != TERRAIN_MISSING &&
                     CurrentActorThinking->floor_heights[ACTOR_LEFT] < 2000)
                input = GetActorCommandInput(ACTOR_ACTION_READY_DODGE_LEFT);
            else
                input = PAD_JUMP;
        }
        break;
    case ACTOR_AWARENESS_SEARCH:
        if (ActorNearestDistance > 0 && !LOCAL_ALERT_ACTOR(CurrentActor))
            ActorNearestDistance = ACTOR_RADAR_DISTANCE_ALERTED;
        input = CurrentActorThinking->functions[ACTOR_AWARENESS_SEARCH]();
        if (ActorVisibility == ACTOR_SIGHT_RECOGNIZED || (ActorThinkingFlags & ACTOR_PLAYER_CONTACT))
            ActorThinkingFlags = flags | ACTOR_AWARENESS_COMBAT;
        if ((ActorThinkingFlags & ACTOR_AWARENESS_MASK) == ACTOR_AWARENESS_COMBAT)
        {
            if (!LOCAL_ALERT_ACTOR(CurrentActor))
                SetActorAlert(ACTOR_ALERT_FULL_DURATION);
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            {
                ActorThinking *thinking = CurrentActorThinking;
                thinking->idle_wait = 0;
                thinking->chase_offset.vx = 0;
                thinking->chase_offset.vy = 0;
                thinking->chase_offset.vz = 0;
            }
            if ((rand() & 1) && !ConcealmentMode)
                PlayActorVoice(CurrentActor, ACTOR_VOICE_ALERT);
        }
        break;
    }
    if (CurrentActorThinking->forced_input)
    {
        short ticks;
    forced:
        /* The short countdown may underflow. Repacking its signed value is
         * intentional; do not replace this with a masked halfword decrement. */
        input = (int)CurrentActorThinking->forced_input >> 16;
        ticks = CurrentActorThinking->forced_input - 1;
        if (ticks)
            CurrentActorThinking->forced_input = (input << 16) | ticks;
        else if (input & PAD_HORIZONTAL)
            CurrentActorThinking->forced_input = ((rand() % 3 + 1) * ACTOR_INPUT_FORCED_STEP_TICKS) | (PAD_UP << 16);
        else
            CurrentActorThinking->forced_input = 0;
    }
    if (CurrentActor->state == ACTOR_STATE_LEDGE)
    {
        input = PAD_UP;
        if (CurrentActor->terrain.floor != TERRAIN_MISSING && CurrentActor->target &&
            CurrentActorPosition->vy > CurrentActor->target->position->vy)
            input = PAD_DOWN;
    }
    else if ((input & PAD_UP) && ActorFacingAngle < 512 &&
             CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING &&
             ((CurrentActorThinking->floor_heights[ACTOR_AHEAD] < -800 && CurrentActorThinking->floor_heights[ACTOR_AHEAD] > -2000) ||
              (CurrentActor->target && !(CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_CLASS_MASK) &&
               CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 2000 && CurrentActorThinking->floor_heights[ACTOR_AHEAD] < 5000 &&
               CurrentActorThinking->floor_heights[ACTOR_AHEAD] < CurrentActor->target->position->vy)))
    {
        if (!CurrentActorThinking->forced_input)
            CurrentActorThinking->forced_input = ((PAD_UP << 16) | ACTOR_INPUT_FORCED_JUMP_TICKS);
        input |= ((CurrentActor->pad.buttons ^ PAD_JUMP) & PAD_JUMP) | PAD_UP;
        if (CurrentActor->flags & ACTOR_AIRBORNE)
            input &= (0xffff & ~(PAD_JUMP));
    }
    else if ((CurrentActor->flags & ACTOR_TERRAIN_BLOCKED) &&
             CurrentActor->terrain.floor == TERRAIN_MISSING &&
             !CurrentActorThinking->forced_input)
    {
        {
            ActorThinking *thinking = CurrentActorThinking;
            thinking->forced_input = rand() & 1 ? ((PAD_RIGHT << 16) | ACTOR_INPUT_FORCED_STEP_TICKS) : ((PAD_LEFT << 16) | ACTOR_INPUT_FORCED_STEP_TICKS);
        }
    }
    if (CurrentActor->flags & ACTOR_IN_WATER)
        input &= (0xffff & ~(PAD_JUMP));
    else
    {
        if ((input & PAD_UP) && abs(CurrentActorThinking->floor_heights[ACTOR_AHEAD]) > 5000 &&
            CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING)
            input &= (0xffff & ~(PAD_JUMP | PAD_UP));
        if ((input & PAD_DOWN) && abs(CurrentActorThinking->floor_heights[ACTOR_BEHIND]) > 5000 &&
            CurrentActorThinking->floor_heights[ACTOR_BEHIND] != TERRAIN_MISSING)
            input &= (0xffff & ~(PAD_JUMP | PAD_DOWN));
        if ((input & PAD_UP) && ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & (TERRAIN_BLOCKER | TERRAIN_WATER)) ||
                              ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_EFFECT) && !ActorAlertTimer)))
            input &= (0xffff & ~(PAD_JUMP | PAD_UP));
        if ((input & PAD_DOWN) && ((CurrentActorThinking->floor_materials[ACTOR_BEHIND] & (TERRAIN_BLOCKER | TERRAIN_WATER)) ||
                              ((CurrentActorThinking->floor_materials[ACTOR_BEHIND] & TERRAIN_EFFECT) && !ActorAlertTimer)))
            input &= (0xffff & ~(PAD_JUMP | PAD_DOWN));
    }
    if (PlayerActor->health <= 0)
        input &= (0xffff & ~PAD_ATTACK);
    if (CurrentActor->health <= 0 && CurrentActor->state == ACTOR_STATE_DEATH)
        ActorNearestDistance = previous_distance;
    ActorRadarValue = GetActorRadarValue(ACTOR_RADAR_RANGE, ActorNearestDistance);
    CurrentActor->flags = ActorThinkingFlags;
    UpdatePadHistory(&CurrentActor->pad, input);
    return input;
}
