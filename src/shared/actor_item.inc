#include "actor_damage.h"
#include "item.h"
#include "model_draw.h"

int abs(int value);
int rand(void);

enum {
    ITEM_THROW_RELEASE_FRAME = 4,
    /* This is a one-sided bound; all negative yaw differences still apply. */
    ITEM_AIM_MAX_POSITIVE_YAW = 1500,
    GRAPPLE_RELEASE_MAX_STEP = 400,
    GRAPPLE_RELEASE_UP_SPEED = -100,
    GRAPPLE_RELEASE_FALL_FRAME = -10,
    ITEM_CONFUSION_FRAME = 15,
    ITEM_DART_AIM_FRAME = 14,
    ITEM_DART_HOLD_FRAME = 15,
    ITEM_DART_FIRE_FRAME = 16,
    ITEM_ARROW_AIM_FRAME = 17,
    ITEM_ARROW_HOLD_FRAME = 18,
    ITEM_ARROW_FIRE_FRAME = 19,
    ITEM_TELEPORT_RECOVERY_FRAME = 110,
    ITEM_FIRE_BREATH_FRAME = 30
};

void ControlCurrentActorItem(void)
{
    VECTOR direction;
    ModelPart *part;
    int value, old_yaw;
#if !TRIAL_ACTOR_CONTROLS
    short turn;
#endif

    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_ITEM_BASE))
    {
    case ACTOR_ACTION_AIM_THROW - ACTOR_ACTION_ITEM_BASE:
        if (!(CurrentInput & PAD_USE_ITEM))
        {
            CurrentAction = ACTOR_ACTION_RELEASE_THROW;
            CurrentActionSpeed = 1;
        }
        else if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_ITEM_AIM);
        else if (CurrentActorMotion->loop > 0)
        {
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
            UpdateActorVelocity(-1);
            if (CurrentActor == CameraActor)
            {
                PreviousCameraMode = CameraMode;
                CameraMode = CAMERA_ITEM_AIM;
            }
        }
        break;
    case ACTOR_ACTION_RELEASE_THROW - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActorMotion->loop == 0 && CurrentActorMotion->count <= ITEM_THROW_RELEASE_FRAME)
        {
            if (CurrentActorMotion->count >= ITEM_THROW_RELEASE_FRAME)
            {
                old_yaw = CurrentActorRotation->vy;
                if (CurrentActor == CameraActor && CameraMode == CAMERA_ITEM_AIM)
                {
                    direction = ItemAim;
                    CameraMode = CAMERA_WAIT_RECOVERY;
                    CurrentActorRotation->vy +=
                        (value = GetDirection(direction.vx, direction.vz, CurrentActorRotation->vy)) <= ITEM_AIM_MAX_POSITIVE_YAW ? value : 0;
                }
                else if (CurrentActor == PlayerActor)
                {
                    GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
                    ItemAim = direction;
                }
                else
                {
                    direction = *GetVectorDifference(CurrentActorPosition, CurrentActor->target->position);
                    VectorNormal(&direction, &ItemAim);
                }
                switch (CurrentActor->active_item)
                {
                case ITEM_GRAPPLE:
                    if (CurrentActor != CameraActor)
                        return;
                    CameraMode = CAMERA_WAIT_RECOVERY;
                    LaunchActorGrapple(CurrentActor, &direction);
                    if (GetGrappleStatus() < 0)
                    {
                        CurrentActorRotation->vy = old_yaw;
                        CameraMode = PreviousCameraMode;
                        RecoverCurrentActor();
                        return;
                    }
                    break;
                case ITEM_SHURIKEN:
                    if (CurrentActor == CameraActor)
                        CameraMode = PreviousCameraMode;
                    ThrowActorShuriken(CurrentActor, &direction);
                    if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == 0x40 && rand() % 3 == 0 && GameDifficulty == GAME_DIFFICULTY_HARD)
                        CurrentActorMotion->count = 0;
                    break;
                }
                PlayActorVoice(CurrentActor, ACTOR_SOUND_PROJECTILE_RELEASE);
            }
        }
        else if (CurrentActor->active_item == ITEM_GRAPPLE)
        {
            if (CurrentActorMotion->loop > 0)
            {
                CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
                UpdateActorVelocity(-1);
            }
            switch (value = GetGrappleStatus())
            {
            case GRAPPLE_PENDING:
                return;
            case GRAPPLE_PULLING:
                direction = ItemAim;
                value = SquareRoot0(direction.vx * direction.vx + direction.vz * direction.vz);
                part = &CurrentActor->model->parts[0];
                CurrentActorRotation->vy = GetDirection(direction.vx, direction.vz, 0);
                part->rotation.vx = ratan2(value, -direction.vy);
                part->rotation.vy = 0;
                part->rotation.vz = 0;
                part->coord.coord.t[0] = 0;
                part->coord.coord.t[1] = 0;
                part->coord.coord.t[2] = 0;
                UpdateModelPart(part);
                CurrentAction = ACTOR_ACTION_GRAPPLE_PULL;
                CurrentActionSpeed = 1;
                CurrentActorMotion->mask = MOTION_MASK_NO_ROOT;
                PlayActorVoice(CurrentActor, ACTOR_SOUND_GRAPPLE_PULL);
                break;
            default:
                CurrentActorMotion->loop = 1;
                break;
            }
        }
        break;
    case ACTOR_ACTION_GRAPPLE_PULL - ACTOR_ACTION_ITEM_BASE:
        if (GetGrappleStatus() != GRAPPLE_PULLING ||
            (CurrentActor->flags & (ACTOR_BLOCKER_CONTACT | ACTOR_TERRAIN_BLOCKED |
                                   ACTOR_FLOOR_CONTACT | ACTOR_SOLID_CONTACT)))
        {
            ReleaseGrapple();
            direction = ItemAim;
            while (abs(direction.vx) > GRAPPLE_RELEASE_MAX_STEP ||
                   abs(direction.vy) > GRAPPLE_RELEASE_MAX_STEP ||
                   abs(direction.vz) > GRAPPLE_RELEASE_MAX_STEP)
            {
                direction.vx >>= 1;
                direction.vy >>= 1;
                direction.vz >>= 1;
            }
            CurrentActorPosition->vx -= direction.vx;
            CurrentActorPosition->vz -= direction.vz;
            *CurrentActorVelocity = ProjectionOrigin;
            if (abs(direction.vy) > abs(direction.vx) && abs(direction.vy) > abs(direction.vz))
                CurrentActorVelocity->vy = GRAPPLE_RELEASE_UP_SPEED;
            CurrentAction = ACTOR_ACTION_FALL;
            CurrentActionSpeed = 0;
            CurrentActorMotion->mask = MOTION_MASK_ALL;
            ChangeCurrentActorAction(CurrentAction, 0);
            CurrentActorMotion->count = GRAPPLE_RELEASE_FALL_FRAME;
            return;
        }
        GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
        ItemAim = direction;
        *CurrentActorPosition = *GetGrapplePosition();
        CurrentActorPosition->vy += (short)CurrentActor->height / 4;
        return;
    case ACTOR_ACTION_PLACE_ITEM - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActorMotion->count == CurrentActorMotion->motion->time / 2)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_ITEM_PLACE);
        if (CurrentActorMotion->loop > 0)
        {
            switch (CurrentActor->active_item)
            {
            case ITEM_MINE:
                PlaceActorMine(CurrentActor);
                break;
            case ITEM_COLORED_RICE:
                PlaceActorColoredRice(CurrentActor);
                break;
            }
        }
        break;
    case ACTOR_ACTION_USE_RESTORATIVE - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActor == PlayerActor && CurrentActorMotion->count == 1)
            ShowHeldActorItem(CurrentActor->active_item);
        if (CurrentActorMotion->count == CurrentActorMotion->motion->time * 2 / 3)
        {
            PlayActorSound(CurrentActorPosition, ACTOR_SOUND_RESTORATIVE);
            if (CurrentActor == PlayerActor)
                HideHeldActorItem();
            switch (CurrentActor->active_item)
            {
            case ITEM_HEALING_POTION:
                UseActorHealingPotion(CurrentActor);
                SpawnActorHealing(CurrentActor, HEALING_EFFECT_HEALTH);
                break;
            case ITEM_ANTIDOTE:
                UseActorAntidote(CurrentActor);
                SpawnActorHealing(CurrentActor, HEALING_EFFECT_ANTIDOTE);
                break;
            case ITEM_HEALING_RICE:
                UseActorHealingRice(CurrentActor);
                SpawnActorHealing(CurrentActor, HEALING_EFFECT_HEALTH);
                break;
            }
            if (CurrentActor != PlayerActor)
                ShowActorHealth(CurrentActor);
        }
        break;
    case ACTOR_ACTION_DROP_CALTROPS - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActorMotion->count == CurrentActorMotion->motion->time / 2 && CurrentActor->active_item == ITEM_CALTROPS)
            SpawnActorCaltrops(CurrentActor);
        break;
#if !TRIAL_ACTOR_CONTROLS
    case ACTOR_ACTION_THROW_BOMB - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActorMotion->count == CurrentActorMotion->motion->time / 2)
        {
            PlayActorVoice(CurrentActor, ACTOR_VOICE_EXERTION);
            switch (CurrentActor->active_item)
            {
            case ITEM_GRENADE:
            case ITEM_SLEEPING_BOMB:
                if (CurrentActor == CameraActor && CameraMode == CAMERA_LOOK)
                {
                    direction = ItemAim;
                    turn = GetDirection(direction.vx, direction.vz, CurrentActorRotation->vy);
                    CameraAimYaw = 0;
                    CurrentActorRotation->vy += turn;
                }
                else
                    GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
                if (CurrentActor->active_item == ITEM_GRENADE)
                    ThrowActorGrenade(CurrentActor, &direction);
                else
                    ThrowActorSleepingBomb(CurrentActor, &direction);
                break;
            case ITEM_SMOKE_BOMB:
                ThrowActorSmokeBomb(CurrentActor);
                break;
            }
        }
        break;
    case ACTOR_ACTION_THROW_RICE - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActorMotion->count == CurrentActorMotion->motion->time / 2 && CurrentActor->active_item == ITEM_POISONED_RICE)
        {
            ThrowActorPoisonedRice(CurrentActor);
            if (StoryState == 0 && CurrentMap == GAME_MAP_BAMBOO_FOREST &&
                CurrentActorPosition->vx / 1000 == 31 && CurrentActorPosition->vz / 1000 == -54)
            {
                StoryState = 1;
                CurrentActor->max_health = 150;
                CurrentActor->health = 150;
                CurrentActor->flags &= ~ACTOR_POISONED;
                SpawnActorHealing(CurrentActor, HEALING_EFFECT_HEALTH);
                PlayActorSound(0, 1);
            }
        }
        break;
    case ACTOR_ACTION_USE_INVISIBILITY - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActorMotion->count == 1)
        {
            PlayActorVoice(CurrentActor, ACTOR_SOUND_INVISIBILITY);
            if (CurrentActor->active_item == ITEM_INVISIBILITY)
                UseActorInvisibility(CurrentActor);
        }
        break;
    case ACTOR_ACTION_BLOW_ITEM - ACTOR_ACTION_ITEM_BASE:
        switch (CurrentActor->active_item)
        {
        case ITEM_CONFUSION_POWDER:
            if (CurrentActorMotion->count == ITEM_CONFUSION_FRAME)
            {
                UseActorConfusionPowder(CurrentActor);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_BLOW_ITEM);
            }
            break;
        case ITEM_POISON_DART:
            if (CurrentActor == PlayerActor)
            {
                if (CurrentActorMotion->count == 1)
                    ShowHeldActorItem(ITEM_PIPE_MODEL);
                else if (CurrentActorMotion->loop > 0)
                    HideHeldActorItem();
            }
            if (CurrentActorMotion->count == ITEM_DART_AIM_FRAME && (CurrentInput & PAD_USE_ITEM))
            {
                if (!CurrentActorMotion->loop)
                {
                    CurrentActorMotion->count++;
                    CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
                }
                UpdateActorVelocity(-1);
                if (CurrentActor == CameraActor)
                {
                    PreviousCameraMode = CameraMode;
                    CameraMode = CAMERA_ITEM_AIM;
                }
            }
            else if (CurrentActorMotion->loop && CurrentActorMotion->count == ITEM_DART_HOLD_FRAME)
            {
                if (!(CurrentInput & PAD_USE_ITEM))
                    CurrentActorMotion->loop = 0;
            }
            else if (CurrentActorMotion->count == ITEM_DART_FIRE_FRAME)
            {
                if (CurrentActor == CameraActor && CameraMode == CAMERA_ITEM_AIM)
                {
                    direction = ItemAim;
                    CurrentActorRotation->vy +=
                        (value = GetDirection(direction.vx, direction.vz, CurrentActorRotation->vy)) <= ITEM_AIM_MAX_POSITIVE_YAW ? value : 0;
                    CameraMode = PreviousCameraMode;
                }
                else if (CurrentActor == PlayerActor)
                    GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
                else
                    VectorNormal(GetVectorDifference(CurrentActorPosition, CurrentActor->target->position), &direction);
                FireActorPoisonDart(CurrentActor, &direction);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_BLOW_ITEM);
            }
            break;
        }
        break;
    case ACTOR_ACTION_FIRE_ARROW - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActor->active_item == ITEM_FIRE_ARROW)
        {
            if (CurrentActorMotion->count == ITEM_ARROW_AIM_FRAME && (CurrentInput & PAD_USE_ITEM))
            {
                if (!CurrentActorMotion->loop)
                {
                    CurrentActorMotion->count++;
                    CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
                }
                UpdateActorVelocity(-1);
                if (CurrentActor == CameraActor)
                {
                    PreviousCameraMode = CameraMode;
                    CameraMode = CAMERA_ITEM_AIM;
                }
            }
            else if (CurrentActorMotion->loop && CurrentActorMotion->count == ITEM_ARROW_HOLD_FRAME)
            {
                if (!(CurrentInput & PAD_USE_ITEM))
                    CurrentActorMotion->loop = 0;
            }
            else if (CurrentActorMotion->count == ITEM_ARROW_FIRE_FRAME)
            {
                if (CurrentActor == CameraActor && CameraMode == CAMERA_ITEM_AIM)
                {
                    direction = ItemAim;
                    CurrentActorRotation->vy +=
                        (value = GetDirection(direction.vx, direction.vz, CurrentActorRotation->vy)) <= ITEM_AIM_MAX_POSITIVE_YAW ? value : 0;
                    CameraMode = PreviousCameraMode;
                }
                else
                {
                    GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
                    direction.pad = 0;
                }
                FireActorFireArrow(CurrentActor, &direction);
            }
        }
        break;
    case ACTOR_ACTION_TELEPORT - ACTOR_ACTION_ITEM_BASE:
    case ACTOR_ACTION_FIRE_BREATH - ACTOR_ACTION_ITEM_BASE:
        switch (CurrentActor->active_item)
        {
        case ITEM_TELEPORT:
            if (CurrentActorMotion->count == 1)
            {
                UseActorTeleport(CurrentActor);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_TELEPORT);
            }
            else if (CurrentActorMotion->count >= ITEM_TELEPORT_RECOVERY_FRAME)
                RecoverCurrentActor();
            break;
        case ITEM_FIRE_BREATH:
            if (CurrentActorMotion->count == ITEM_FIRE_BREATH_FRAME)
                UseActorFireBreath(CurrentActor);
            break;
        }
        break;
#endif
    case ACTOR_ACTION_PICKUP_ITEM - ACTOR_ACTION_ITEM_BASE:
    case ACTOR_ACTION_SEARCH_BODY - ACTOR_ACTION_ITEM_BASE:
        if (CurrentActorMotion->count == 1)
            UpdateActorVelocity(-1);
        break;
    }
    switch (CurrentAction)
    {
    case ACTOR_ACTION_AIM_THROW:
    case ACTOR_ACTION_BLOW_ITEM:
    case ACTOR_ACTION_FIRE_ARROW:
        if (CurrentActorMotion->loop == MOTION_LOOP_STOPPED && (CurrentInput & PAD_ATTACK))
        {
            /* Cancellation refunds the byte directly, then restores the camera
             * and finishes the motion through the ordinary recovery below. */
            CurrentActor->inventory[CurrentActor->active_item]++;
            PlayActorSound(CurrentActorPosition, ACTOR_SOUND_ITEM_UNAVAILABLE);
            HideHeldActorItem();
            if (CurrentActor == CameraActor && CameraMode == CAMERA_ITEM_AIM)
                CameraMode = PreviousCameraMode;
            CurrentActorMotion->loop = 1;
        }
        break;
    }
    if (CurrentActorMotion->loop > 0)
        RecoverCurrentActor();
}
