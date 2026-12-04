#include "story_resource.h"
#include "model_draw.h"
#include "effect.h"
#include "terrain.h"
#include "screen_effect.h"

void UpdateStoryActors(int frame, int draw)
{
    short actor, value;
    int count = StoryScript->actor_count - 1;
    VECTOR feet[2];

    ModelDrawMode = MODEL_DRAW_FADED;
    for (actor = 0; actor < count; actor++)
    {
        if (StoryActorMotions[actor].is_sprite)
        {
            if (StoryFrame >= StoryScript->duration || StoryPaused)
                HoldStorySpriteMotion(&StoryActorMotions[actor], frame);
            else
                UpdateStorySpriteMotion(&StoryActorMotions[actor], frame);
        }
        else
        {
            if (StoryFrame >= StoryScript->duration || StoryPaused)
                HoldStoryActorMotion(&StoryActorMotions[actor], frame);
            else
                UpdateStoryActorMotion(&StoryActorMotions[actor], frame);
        }
        if (draw)
        {
            if (StoryActorMotions[actor].visual.model)
            {
                if (StoryActorMotions[actor].is_sprite)
                {
                    if (StoryActorMotions[actor].model_id == STORY_MODEL_FIRE_SPRITE)
                    {
                        *StoryActorMotions[actor].visual.sprite = FlameSprites[4];
                        StoryActorMotions[actor].visual.sprite->scalex = 32;
                        StoryActorMotions[actor].visual.sprite->scaley = 32;
                        DrawStorySprite((VECTOR *)StoryActorMotions[actor].position,
                                        StoryActorMotions[actor].visual.sprite);
                    }
                    else if (StoryActorMotions[actor].model_id == STORY_MODEL_HOTARU_SPRITE)
                    {
                        switch ((unsigned short)GameTick & 3)
                        {
                        case 0:
                            StoryActorMotions[actor].visual.sprite->r = 128;
                            StoryActorMotions[actor].visual.sprite->g = 128;
                            StoryActorMotions[actor].visual.sprite->b = 128;
                            break;
                        case 1:
                        case 3:
                            StoryActorMotions[actor].visual.sprite->r = 112;
                            StoryActorMotions[actor].visual.sprite->g = 112;
                            StoryActorMotions[actor].visual.sprite->b = 112;
                            break;
                        case 2:
                            StoryActorMotions[actor].visual.sprite->r = 96;
                            StoryActorMotions[actor].visual.sprite->g = 96;
                            StoryActorMotions[actor].visual.sprite->b = 96;
                            break;
                        }
                        DrawStorySprite((VECTOR *)StoryActorMotions[actor].position,
                                        StoryActorMotions[actor].visual.sprite);
                    }
                    else if (StoryActorMotions[actor].model_id == STORY_MODEL_ISARIBI_SPRITE)
                    {
                        switch (value = (unsigned short)GameTick & 3)
                        {
                        case 0:
                            value = ClampInt(0, 255, StoryActorMotions[actor].visual.sprite->r + 16);
                            break;
                        case 1:
                        case 3:
                            value = ClampInt(0, 255, StoryActorMotions[actor].visual.sprite->r);
                            break;
                        case 2:
                            value = ClampInt(0, 255, StoryActorMotions[actor].visual.sprite->r - 16);
                            break;
                        }
                        StoryActorMotions[actor].visual.sprite->r = value;
                        StoryActorMotions[actor].visual.sprite->g = value;
                        StoryActorMotions[actor].visual.sprite->b = value;
                        DrawStorySprite((VECTOR *)StoryActorMotions[actor].position,
                                        StoryActorMotions[actor].visual.sprite);
                    }
                    else
                    {
                        DrawWorldLine((VECTOR *)StoryActorMotions[actor].position,
                                      (VECTOR *)StoryActorMotions[actor].position, 0x5f5f7f);
                    }
                }
                else
                    DrawModelInstance(StoryActorMotions[actor].visual.model);
            }
            if (StoryActorMotions[actor].shadow_size)
            {
                if (StoryActorMotions[actor].model_id == STORY_MODEL_HORSE ||
                    StoryActorMotions[actor].model_id == STORY_MODEL_HORSE2 ||
                    StoryActorMotions[actor].model_id == STORY_MODEL_NINNBATO ||
                    StoryActorMotions[actor].model_id == STORY_MODEL_NINKEN)
                {
                    feet[0] = *GetModelWorldPoint(&StoryActorMotions[actor].visual.model->parts[8].coord, 0);
                    feet[1] = *GetModelWorldPoint(&StoryActorMotions[actor].visual.model->parts[11].coord, 0);
                }
                else
                {
                    feet[0] = *GetModelWorldPoint(&StoryActorMotions[actor].visual.model->parts[8].coord, 0);
                    feet[1] = *GetModelWorldPoint(&StoryActorMotions[actor].visual.model->parts[14].coord, 0);
                }
                feet[0].pad = GetTerrainHeight(feet[0].vx, feet[0].vy - 500, feet[0].vz, TERRAIN_HEIGHT_SURFACE);
                feet[1].pad = GetTerrainHeight(feet[1].vx, feet[1].vy - 500, feet[1].vz, TERRAIN_HEIGHT_SURFACE);
                if (feet[0].pad != TERRAIN_MISSING && feet[1].pad != TERRAIN_MISSING)
                    DrawFootShadow(feet, StoryActorMotions[actor].shadow_size);
            }
            for (value = 0; value < STORY_ATTACHMENT_COUNT; value++)
                if (StoryActorMotions[actor].attachments[value])
                    DrawModelInstance(StoryActorMotions[actor].attachments[value]);
        }
    }
}
