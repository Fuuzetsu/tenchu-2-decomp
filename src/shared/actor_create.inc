#if TRIAL_ACTOR_CONTROLS
#include "trial_actor.h"
#else
#include "actor.h"
#endif
#include "file.h"
#include "memory.h"
#include "model_draw.h"

void *memset(void *target, int value, unsigned int bytes);
int sprintf(char *destination, const char *format, ...);
#if TRIAL_ACTOR_CONTROLS
int strcmp(const char *first, const char *second);
#endif

Actor *CreateActor(short kind, VECTOR *position)
{
    Actor *actor;
    ActorDefinition *definition;
    WeaponDefinition *weapon;
    SVECTOR *size;
    short *cast;
    short index, collision;
    /* Retail copies all four words before handling the -1 reset request. */
    VECTOR origin = *position;
    char path[64];

    if (kind == -1)
    {
        ActorCount = 0;
        ActorTextureSlot = ACTOR_TEXTURE_SLOT_COUNT - 1;
        TrackedActor = 0;
        for (index = 0; WeaponDefinitions[index].kind != -1;)
            WeaponDefinitions[index++].model = 0;
        return 0;
    }
    for (definition = ActorDefinitions; definition->kind != kind; definition++)
        ;
    actor = valloc(sizeof(Actor));
    memset(actor, 0, sizeof(Actor));
#if !TRIAL_ACTOR_CONTROLS
    if (kind == ACTOR_KIND_OLD_MAN)
        definition->health = ACTOR_HEALTH_IGNORE_HITS;
#endif
    origin.vy -= 10;
    actor->kind = definition->kind;
    actor->turn = definition->turn;
    actor->sight_range = ((unsigned short)ModelDepthLimit - definition->sight_penalty * 125) * 16;
    actor->skill = definition->skill;
    actor->health = actor->max_health = definition->health;
    actor->breath = ACTOR_BREATH_MAX;
    actor->previous = origin;
    actor->home = actor->previous;
    actor->destination = actor->home;
    actor->home.pad = position->pad;
#if TRIAL_ACTOR_CONTROLS
    if (definition->model == 0)
    {
        definition->model = LoadTrialActorModel(definition->kind, definition->model_name);
        for (index = 0; ActorDefinitions[index].kind != -1; index++)
            if (strcmp(definition->model_name, ActorDefinitions[index].model_name) == 0)
                ActorDefinitions[index].model = definition->model;
    }
#endif
    actor->model = CreateModelInstance(definition->model);
    actor->position = (VECTOR *)actor->model->root.coord.coord.t;
    actor->rotation = &actor->model->root.rotation;
    *actor->position = origin;
    actor->rotation->vy = position->pad;
    size = GetModelDimensions(actor->model);
    switch (actor->kind)
    {
    case ACTOR_KIND_WOLF:
    case ACTOR_KIND_DOG:
        actor->width = 200;
        actor->height = 1000;
        break;
    case ACTOR_KIND_BEAR:
    case ACTOR_KIND_SHARK:
    case ACTOR_KIND_TIGER:
        actor->width = actor->height = actor->kind == ACTOR_KIND_BEAR
            ? (size->vx + size->vz) * 2 : size->vy;
        collision = SetModelPartCollision(&actor->model->parts[1], 1);
        ActorCollisions[collision].owner = actor;
        ActorCollisions[collision].offset.flags = COLLISION_BODY;
        setVector(&ActorCollisions[collision].size,
                  (short)actor->width / 2, (short)actor->height / 2,
                  (short)actor->width / 2);
        if (actor->kind == ACTOR_KIND_BEAR)
        {
            setVector(&ActorCollisions[collision].offset, 0, -500, 0);
        }
        else
        {
            setVector(&ActorCollisions[collision].offset, 0, 0, -1000);
        }
        break;
#if TRIAL_ACTOR_CONTROLS
    case ACTOR_KIND_KIKU:
    case ACTOR_KIND_SHIUNSAI:
        size->vy = actor->kind == ACTOR_KIND_KIKU ? 1000 : 1800;
        /* fall through */
#endif
    case ACTOR_KIND_RIKIMARU:
    case ACTOR_KIND_AYAME:
    case ACTOR_KIND_TATSUMARU:
    case ACTOR_KIND_SUZAKU:
    case 0xf8:
    case 0xf9:
        ActiveActorLimit = ACTOR_ACTIVE_DEFAULT;
#if TRIAL_ACTOR_CONTROLS
        size->vx = size->vz = 100;
#else
        size->vx = size->vz = 125;
#endif
        /* fall through */
    default:
        actor->width = (size->vx + size->vz) * 2;
        actor->height = size->vy + 200;
        if ((short)actor->width >= 450)
            actor->width = 450;
        break;
    }
    for (weapon = WeaponDefinitions; weapon->kind != definition->weapon; weapon++)
        ;
    actor->weapon = weapon;
    do
    {
        if (weapon->model_name)
        {
            sprintf(path, ModelFileFormat, WeaponDirectory, weapon->model_name);
            if (weapon->model == 0)
                weapon->model = LoadFile(path);
            actor->weapons[weapon->slot] = CreateModelInstance(weapon->model);
            InitModelPart(&actor->model->parts[weapon->part].coord,
                          &actor->weapons[weapon->slot]->root);
        }
        weapon++;
    } while (weapon->kind == definition->weapon);
    cast = MapActorKinds[CurrentMap][CurrentCharacter];
    for (index = 0; cast[index] != -1; index++)
        if (cast[index] == kind)
            break;
    actor->voice_bank = cast[index] != -1 ?
        index + ACTOR_VOICE_BANK_CAST_BASE : ACTOR_VOICE_BANK_DEFAULT;
#if TRIAL_ACTOR_CONTROLS
    /* Cast entry eleven reuses bank eight in TRIAL. */
    if (actor->voice_bank == 16)
        actor->voice_bank = 8;
#endif
    SetupActorThinking(&actor->thinking, ACTOR_THINK_PAD1);
    SetupMotionManager(&actor->motion, definition->motions, actor->model);
    UpdateMotion(&actor->motion, ACTOR_ACTION_NORMAL_IDLE);
    SetActorCollision(actor, 1);
    if ((actor->kind & ACTOR_KIND_GROUP_MASK) == 0 && actor->kind < 3)
        FindNearbyCollision(actor->model->parts[1].rotation.pad, actor->position);
    if (actor->kind == ACTOR_KIND_TATSUMARU ||
        (actor->kind == ACTOR_KIND_RIKIMARU &&
         CurrentSequence > SEQUENCE_RIKIMARU_FINAL_DAWN_EVENT))
    {
        UpdateMotion(&actor->motion, ACTOR_ACTION_READY_IDLE);
        actor->state = ACTOR_STATE_READY;
        actor->flags |= ACTOR_AWARENESS_COMBAT;
        SetActorWeapon(actor, WEAPON_DRAW);
    }
    Actors[ActorCount++] = actor;
    return actor;
}
