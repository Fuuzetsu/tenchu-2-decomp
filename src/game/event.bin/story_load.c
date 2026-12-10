#include "story_playback.h"
#include "actor.h"
#include "memory.h"
#include "save_state.h"
#include "sequence.h"

void *memcpy(void *destination, const void *source, unsigned int size);
void *memset(void *destination, int value, unsigned int size);
int sprintf(char *destination, const char *format, ...);

void LoadStoryScript(int resource)
{
    int actor, joint;
    StoryAnimationBlock *block;
    StoryScriptHeader *script;
    StoryMotion *motion, *camera;
    StoryAttachment *attachment;
    WeaponDefinition *weapon;
    short *portrait;
    SVECTOR *dimensions;
    short texture_mode, previous_model;
    unsigned int model;
    unsigned int caption_offset, portrait_offset, region_offset;
    unsigned int expression_offset, effect_offset;
    char path[64];
    RECT rectangle;
    unsigned char palette[32];

    memcpy(palette, StoryCaptionPalette, sizeof(palette));
    sprintf(path, StoryArchiveFormat, StoryRootDirectory, CurrentResource);
    LoadStoryTextureArchive(path);
    sprintf(path, StoryPackFormat, StoryRootDirectory, CurrentResource);
    LoadFilePack(path);
    sprintf(path, StoryScriptFormat, StoryEventDirectory, CurrentResource);
    script = StoryScript = LoadFile(path);
    StoryFrame = 0;
    if (script->map >= 0)
        CurrentMap = script->map;
    caption_offset = script->display.captions.caption_offset;
    portrait_offset = script->portrait_offset;
    region_offset = script->region_offset;
    expression_offset = script->expression_offset;
    effect_offset = script->effect_offset;
    StoryAudioTracks[0] = script->audio;
    StoryExitFrame = 0;
    StoryNextSequenceKind = 0;
    StoryPaused = 0;
    StoryPicture = 0;
    StoryCaptionCursor = (unsigned char *)script + caption_offset;
    StoryPortraitList = (short *)((char *)script + portrait_offset);
    StoryMapRegions = (MapBounds *)((char *)script + region_offset);
    StoryExpressionCursor = (struct StoryExpression *)
        ((char *)script + expression_offset);
    StoryEffectCursor = (struct StoryEffectCommand *)
        ((char *)script + effect_offset);
    memset(&StoryFade, 0, sizeof(StoryFade));
    memset(&StoryTint, 0, sizeof(StoryTint));
    memset(&StoryWarp, 0, sizeof(StoryWarp));
    memset(StoryPortraitStates, 0, sizeof(StoryPortraitStates));
    StoryFade.kind = STORY_FADE_IN;
    StoryFade.duration = 8;
    StoryActorMotions = valloc((StoryScript->actor_count - 1) * sizeof(StoryMotion));
    for (actor = 0; actor < StoryScript->actor_count - 1; actor++)
        StoryActorMotions[actor].visual.model = 0;
    for (actor = 0; actor < STORY_FACE_ACTOR_COUNT; actor++)
    {
        StoryFaceArchives[actor] = 0;
        StoryFaceStates[actor].channels = 0;
        StoryFaceStates[actor].animation = 0;
    }
    for (actor = 0; actor < STORY_MODEL_COUNT; actor++)
    {
        StoryVisuals[actor] = 0;
        StoryFaceOwners[actor] = -1;
    }

    StoryCameraAnimation = (StoryAnimationBlock *)
        ((char *)StoryScript + StoryScript->animation_offset[0]);
    camera = &StoryCameraMotion;
    camera->visual.model = 0;
    camera->position[0] = StoryCameraAnimation->origin[0];
    camera->position[1] = StoryCameraAnimation->origin[1];
    camera->position[2] = StoryCameraAnimation->origin[2];
    camera->previous.vx = camera->previous.vy = camera->previous.vz = 0;
    camera->animation = &StoryCameraAnimation->animation;
    camera->animation->position = (StoryMotionKey *)
        ((unsigned int)camera->animation->position + (unsigned int)StoryCameraAnimation);
    camera->animation->rotation[0] = (StoryMotionKey *)
        ((unsigned int)camera->animation->rotation[0] + (unsigned int)StoryCameraAnimation);
    camera->control[0].key = camera->animation->position;
    camera->control[1].key = camera->animation->rotation[0];
    camera->control[0].start_tangent.pad = camera->animation->flags & STORY_FRAME_MASK;
    camera->control[1].start_tangent.pad = camera->animation->flags & STORY_FRAME_MASK;
    UpdateStoryPositionSpline(camera->control, 0);
    UpdateStoryRotationSpline(camera->control + 1, 0);
    UpdateStoryCamera(0);
    StoryCharacterTextureSlot = STORY_CHARACTER_TEXTURE_SLOTS - 1;
    StoryPortraitSlot = 0;
    StorySpriteSlot = STORY_SPRITE_SLOTS - 1;

    for (actor = 0; actor < StoryScript->actor_count - 1; actor++)
    {
        block = (StoryAnimationBlock *)
            ((char *)StoryScript + StoryScript->animation_offset[actor + 1]);
        StoryActorAnimations[actor] = block;
        model = (unsigned short)block->animation.model;
        texture_mode = STORY_CHARACTER_TEXTURE_FIXED;
        previous_model = -1;
        if (block->animation.model < STORY_CHARACTER_MODEL_COUNT)
        {
            if (SaveState->equipment_flags & SAVED_EQUIPMENT_ARMOR)
            {
                switch (SaveState->selected_character)
                {
                case ACTOR_KIND_RIKIMARU:
                    if (block->animation.model == STORY_MODEL_RIKI2 ||
                        block->animation.model == STORY_MODEL_RIKIMARU ||
                        block->animation.model == STORY_MODEL_RIKI3)
                    {
                        texture_mode = STORY_CHARACTER_TEXTURE_LOAD_FIXED;
                        if (block->animation.model == STORY_MODEL_RIKI3)
                            texture_mode = STORY_CHARACTER_TEXTURE_LOAD_REMAP;
                        previous_model = block->animation.model;
                        block->animation.model = StoryCostumeModels[block->animation.model];
                    }
                    break;
                case ACTOR_KIND_AYAME:
                    if (block->animation.model == STORY_MODEL_AYAME)
                    {
                        previous_model = model;
                        texture_mode = STORY_CHARACTER_TEXTURE_LOAD_FIXED;
                        block->animation.model = StoryCostumeModels[STORY_MODEL_AYAME];
                    }
                    break;
                default:
                    /* Tatsumaru's route is also the fallback for other values. */
                    if (model == STORY_MODEL_TATU2 || model == STORY_MODEL_TATU2_M ||
                        (short)model == STORY_MODEL_TATUMARU)
                    {
                        previous_model = model;
                        texture_mode = STORY_CHARACTER_TEXTURE_LOAD_FIXED;
                        block->animation.model = StoryCostumeModels[(short)model];
                    }
                    break;
                }
            }
            if (!StoryVisuals[block->animation.model])
            {
                if (block->animation.model < STORY_MODEL_RIKI3)
                    StoryVisuals[block->animation.model] = CreateModelInstance(
                        LoadStoryCharacter(texture_mode, StoryCharacterNames[block->animation.model]));
                else if (block->animation.model < STORY_COSTUME_MODEL_COUNT)
                {
                    if (texture_mode == STORY_CHARACTER_TEXTURE_FIXED)
                        texture_mode = STORY_CHARACTER_TEXTURE_REMAP;
                    StoryTextureModels[StoryCharacterTextureSlot] = block->animation.model;
                    StoryVisuals[block->animation.model] = CreateModelInstance(
                        LoadStoryCharacter(texture_mode, StoryCharacterNames[block->animation.model]));
                }
                else
                {
                    StoryTextureModels[StoryCharacterTextureSlot] = block->animation.model;
                    StoryVisuals[block->animation.model] = CreateModelInstance(
                        LoadStoryCharacter(STORY_CHARACTER_TEXTURE_REMAP,
                                           StoryCharacterNames[block->animation.model]));
                }
                sprintf(path, StoryFaceArchiveFormat, StoryEventDirectory,
                        StoryCharacterNames[block->animation.model]);
                if (FileExists(path))
                {
                    StoryFaceOwners[block->animation.model] = actor;
                    if (previous_model >= 0)
                        StoryFaceOwners[previous_model] = actor;
                    StoryFaceArchives[actor] = RelocatePointerBundle(LoadFile(path));
                }
            }
            StoryActorMotions[actor].visual.model = StoryVisuals[block->animation.model];
            StoryFaceStates[actor].animation = STORY_FACE_ANIMATION_ACTIVE;
            dimensions = GetModelDimensions(StoryActorMotions[actor].visual.model);
            StoryActorMotions[actor].shadow_size = dimensions->vx + dimensions->vz;
            if (block->animation.model == STORY_MODEL_ONB_KIKU)
                StoryActorMotions[actor].shadow_size = 0;
            StoryActorMotions[actor].is_sprite = 0;
        }
        else if (block->animation.model < STORY_SCENE_OBJECT_MODEL_START)
        {
            if (!StoryVisuals[block->animation.model])
            {
                sprintf(path, StoryModelFormat, StoryObjectDirectory,
                        StoryObjectNames[block->animation.model - STORY_CHARACTER_MODEL_COUNT]);
                StoryVisuals[block->animation.model] = CreateModelInstance(LoadFile(path));
            }
            StoryActorMotions[actor].visual.model = StoryVisuals[block->animation.model];
            StoryActorMotions[actor].shadow_size = 0;
            StoryActorMotions[actor].is_sprite = 0;
        }
        else if (block->animation.model < STORY_SPRITE_MODEL_START)
        {
            if (!StoryVisuals[block->animation.model])
                StoryVisuals[block->animation.model] = CreateModelInstance(
                    LoadStoryObject(StoryObjectNames[
                        block->animation.model - STORY_CHARACTER_MODEL_COUNT],
                        STORY_OBJECT_LOAD_TEXTURE));
            StoryActorMotions[actor].visual.model = StoryVisuals[block->animation.model];
            StoryActorMotions[actor].shadow_size = 0;
            StoryActorMotions[actor].is_sprite = 0;
        }
        else if (block->animation.model < STORY_CLOTHING_MODEL_START)
        {
            if (!StoryVisuals[block->animation.model])
            {
                if (block->animation.model == STORY_MODEL_FIRE_SPRITE)
                    StoryVisuals[block->animation.model] = LoadStorySprite(0, 4096);
                else if (block->animation.model == STORY_MODEL_HOTARU_SPRITE)
                    StoryVisuals[block->animation.model] = LoadStorySprite(StoryObjectNames[
                        STORY_MODEL_HOTARU_SPRITE - STORY_CHARACTER_MODEL_COUNT], 8);
                else if (block->animation.model == STORY_MODEL_ISARIBI_SPRITE)
                    StoryVisuals[block->animation.model] = LoadStorySprite(StoryObjectNames[
                        STORY_MODEL_ISARIBI_SPRITE - STORY_CHARACTER_MODEL_COUNT], 192);
                else
                    StoryVisuals[block->animation.model] = 0;
            }
            StoryActorMotions[actor].visual.sprite = StoryVisuals[block->animation.model];
            StoryActorMotions[actor].shadow_size = 0;
            StoryActorMotions[actor].is_sprite = 1;
        }
        else
        {
            StoryActorMotions[actor].visual.model = CreateModelInstance(
                LoadStoryClothing(StoryObjectNames[
                    block->animation.model - STORY_CHARACTER_MODEL_COUNT]));
            StoryActorMotions[actor].shadow_size = 0;
            StoryActorMotions[actor].is_sprite = 0;
        }
        StoryActorMotions[actor].model_id = block->animation.model;
        StoryActorMotions[actor].unknown1dc = 0;
        StoryActorMotions[actor].position[0] = StoryActorAnimations[actor]->origin[0];
        StoryActorMotions[actor].position[1] = StoryActorAnimations[actor]->origin[1];
        StoryActorMotions[actor].position[2] = StoryActorAnimations[actor]->origin[2];
        StoryActorMotions[actor].previous.vx = StoryActorMotions[actor].previous.vy =
            StoryActorMotions[actor].previous.vz = 0;
        StoryActorMotions[actor].animation = &StoryActorAnimations[actor]->animation;
        StoryActorMotions[actor].animation->position = (StoryMotionKey *)
            ((unsigned int)StoryActorMotions[actor].animation->position + (unsigned int)block);
        StoryActorMotions[actor].control[0].key = StoryActorMotions[actor].animation->position;
        StoryActorMotions[actor].control[0].start_tangent.pad =
            StoryActorMotions[actor].animation->flags & STORY_FRAME_MASK;
        UpdateStoryPositionSpline(StoryActorMotions[actor].control, 1);
        if (!StoryActorMotions[actor].is_sprite)
        {
            if (StoryActorMotions[actor].animation->part_count >
                StoryActorMotions[actor].visual.model->header->part_count)
                StoryActorMotions[actor].animation->part_count =
                    StoryActorMotions[actor].visual.model->header->part_count;
        }
        for (joint = 0; joint < StoryActorMotions[actor].animation->part_count; joint++)
        {
            StoryActorMotions[actor].animation->rotation[joint] = (StoryMotionKey *)
                ((unsigned int)StoryActorMotions[actor].animation->rotation[joint] +
                 (unsigned int)block);
            StoryActorMotions[actor].control[joint + 1].key =
                StoryActorMotions[actor].animation->rotation[joint];
            StoryActorMotions[actor].control[joint + 1].start_tangent.pad =
                StoryActorMotions[actor].animation->flags & STORY_FRAME_MASK;
            UpdateStoryRotationSpline(StoryActorMotions[actor].control + 1 + joint, 1);
        }
        for (joint = STORY_ATTACHMENT_COUNT - 1; joint >= 0; joint--)
            StoryActorMotions[actor].attachments[joint] = 0;
    }
    /* Model 290 (FIRE) loads as clothing but skips the costume texture remap. */
    for (actor = 0; actor < StoryScript->actor_count - 1; actor++)
        if (StoryActorMotions[actor].model_id > STORY_CLOTHING_MODEL_START)
            SetStoryClothingTexture(StoryActorMotions[actor].visual.model,
                                   StoryActorMotions[actor].animation->texture_model);

    attachment = (StoryAttachment *)((char *)StoryScript + StoryScript->attachment_offset);
    for (; attachment->actor >= 0 && attachment->weapon >= 0; attachment++)
    {
        motion = &StoryActorMotions[attachment->actor - 1];
        weapon = &WeaponDefinitions[attachment->weapon];
        if (weapon->model_name)
        {
            sprintf(path, StoryModelFormat, StoryObjectDirectory, weapon->model_name);
            motion->attachments[weapon->slot] = CreateModelInstance(LoadFile(path));
            InitModelPart(&motion->visual.model->parts[weapon->part].coord,
                          &motion->attachments[weapon->slot]->root);
        }
    }
    for (portrait = StoryPortraitList; *portrait >= 0; portrait++)
        LoadStoryPortrait(StoryCharacterNames[*portrait]);
    for (actor = 0; actor < STORY_PICTURE_COUNT; actor++)
    {
        if (StoryScript->display.pictures[actor] < 0)
            break;
        sprintf(path, StoryPictureFormat, StoryEventDirectory, StoryScript->display.pictures[actor]);
        StoryPictures[actor] = LoadFile(path);
    }
    rectangle.x = 256;
    rectangle.y = 480;
    rectangle.w = 16;
    rectangle.h = 1;
    LoadImage(&rectangle, (unsigned long *)palette);
    DrawSync(0);
}
