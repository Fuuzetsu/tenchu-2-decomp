#include "story_playback.h"
#include "camera.h"
#include "effect.h"

void UpdateStoryCommands(int frame)
{
    VECTOR direction;
    SVECTOR velocity;
    SurfaceEffect *pool;
    int owner;
    unsigned int channels, channel, expression;

    if (StoryFrame < StoryScript->duration && !StoryPaused) {
        while (StoryEffectCursor->frame == frame) {
            switch ((short)(StoryEffectCursor->kind - 1)) {
            case STORY_SPARKS - 1:
                direction.vx = CameraReferenceView.vpx - CameraReferenceView.vrx;
                direction.vy = CameraReferenceView.vpy - CameraReferenceView.vry;
                direction.vz = CameraReferenceView.vpz - CameraReferenceView.vrz;
                SpawnNarrowImpactParticles(&StoryEffectCursor->position, &direction);
                break;
            case STORY_BLOOD - 1:
                SpawnHitBlood(&StoryEffectCursor->position, StoryEffectCursor->heading);
                break;
            case STORY_BLOOD_POOL - 1:
                StoryEffectCursor->position.vy -= 1000;
                pool = SpawnBloodPool(&StoryEffectCursor->position);
                if (pool) {
                    pool->lifetime = 3000;
                    if (StoryEffectCursor->position.pad == 2)
                        pool->age[0] = 60;
                }
                break;
            case STORY_BLOOD_BURST - 1:
                GetMoveVector(&direction, 1, 0, StoryEffectCursor->heading);
                direction.vx >>= 2;
                direction.vz >>= 2;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                break;
            case STORY_FADE_IN - 1:
                StoryFade.kind = STORY_FADE_IN;
                StoryFade.duration = 16;
                StoryFade.elapsed = 0;
                break;
            case STORY_FADE_OUT - 1:
                StoryFade.kind = STORY_FADE_OUT;
                StoryFade.duration = 16;
                StoryFade.elapsed = 0;
                break;
            case STORY_WHITE_IN - 1:
                StoryFade.kind = STORY_WHITE_IN;
                StoryFade.duration = 16;
                StoryFade.elapsed = 0;
                break;
            case STORY_WHITE_OUT - 1:
                StoryFade.kind = STORY_WHITE_OUT;
                StoryFade.duration = 16;
                StoryFade.elapsed = 0;
                break;
            case STORY_WARP - 1:
                StoryWarp.kind = STORY_WARP;
                StoryWarp.duration = StoryEffectCursor->position.pad;
                break;
            case STORY_CLEAR_FADE_WARP - 1:
                StoryFade.kind = STORY_SCREEN_CLEAR;
                StoryWarp.elapsed = 0;
                StoryWarp.kind = STORY_SCREEN_NONE;
                break;
            case STORY_DUST - 1:
                GetMoveSpeed(&velocity, -128, 0, StoryEffectCursor->heading);
                SpawnMovementTrail(&StoryEffectCursor->position, &velocity, MOVEMENT_TRAIL_DUST);
                break;
            case STORY_WATER_SPRAY - 1:
            case STORY_WATER_SPRAY_ALT - 1:
                SpawnWaterSpray(&StoryEffectCursor->position, 1024);
                break;
            case STORY_SHOW_PORTRAIT - 1:
                StoryPortraitSprites[StoryEffectCursor->position.pad - 1].x =
                    StoryEffectCursor->position.vx;
                StoryPortraitSprites[StoryEffectCursor->position.pad - 1].y =
                    StoryEffectCursor->position.vy;
                StoryPortraitStates[StoryEffectCursor->position.pad - 1] = STORY_PORTRAIT_FADE_IN;
                break;
            case STORY_HIDE_PORTRAIT - 1:
                StoryPortraitStates[StoryEffectCursor->position.pad - 1] = STORY_PORTRAIT_FADE_OUT;
                break;
            case STORY_LEAVES - 1:
                GetMoveVector(&direction, 1, 0, StoryEffectCursor->heading);
                direction.vy = 1024;
                SpawnLeaves(&StoryEffectCursor->position, &direction, 2, 0);
                break;
            case STORY_DISPERSING_SMOKE - 1:
                direction.vx = 0;
                direction.vy = -32;
                direction.vz = 0;
                SpawnDispersingSmoke(&StoryEffectCursor->position, &direction, DISPERSING_SMOKE_GRAY);
                break;
            case STORY_EXPLOSION - 1:
                SpawnExplosion(&StoryEffectCursor->position, EXPLOSION_SMALL);
                break;
            case STORY_SMOKE - 1:
                GetMoveVector(&direction, 1, 0, StoryEffectCursor->heading);
                direction.vy = -32;
                direction.vx >>= 5;
                direction.vz >>= 5;
                SpawnSmoke(&StoryEffectCursor->position, SMOKE_PUFF);
                break;
            case STORY_PICTURE - 1:
                StoryPicture = StoryEffectCursor->position.pad;
                StoryPictureDuration = StoryEffectCursor->duration * 5;
                StoryPictureRemaining = StoryEffectCursor->duration * 5;
                InitEffectSprite(&StoryPictureSprite, LoadTimImage(StoryPictures[StoryPicture - 1]), 5);
                StoryPictureSprite.scalex = 5120;
                break;
            case STORY_FLASH - 1:
                StoryFade.kind = STORY_WHITE_IN;
                StoryFade.duration = 4;
                StoryFade.elapsed = 0;
                break;
            case STORY_CAMERA_ROLL - 1:
                CameraReferenceView.rz = StoryEffectCursor->heading;
                break;
            case STORY_SPLASH - 1:
                SpawnWaterRipple(&StoryEffectCursor->position, 30);
                SpawnWaterSplash(&StoryEffectCursor->position, 1024);
                break;
            case STORY_RADIAL_BLOOD - 1:
                direction.vx = 256;
                direction.vy = 0;
                direction.vz = 0;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                direction.vx = -256;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                direction.vx = 0;
                direction.vz = 256;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                /* The fourth emission keeps the original zero direction. */
                direction.vz = 0;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x80, 6);
                break;
            case STORY_GREEN_BLOOD - 1:
                GetMoveVector(&direction, 1, 0, StoryEffectCursor->heading);
                direction.vx >>= 2;
                direction.vz >>= 2;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x6000, 6);
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x6000, 6);
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x6000, 6);
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x6000, 6);
                break;
            case STORY_FIXED_TINT - 1:
                StoryTint.kind = STORY_FIXED_TINT;
                break;
            case STORY_CLEAR_TINT - 1:
                StoryTint.kind = STORY_SCREEN_CLEAR;
                break;
            case STORY_SLOW_BLOOD - 1:
                SpawnBlood(&StoryEffectCursor->position, StoryEffectCursor->heading, 36, 6);
                break;
            case STORY_TINT - 1:
                StoryTint.kind = STORY_TINT;
                StoryTintColor = (StoryEffectCursor->heading << 16) |
                    (StoryEffectCursor->parameter0 << 8) | StoryEffectCursor->parameter2;
                break;
            case STORY_SUBTRACT_TINT - 1:
                StoryTint.kind = STORY_SUBTRACT_TINT;
                StoryTintColor = (StoryEffectCursor->heading << 16) |
                    (StoryEffectCursor->parameter0 << 8) | StoryEffectCursor->parameter2;
                break;
            case STORY_WARP_ALT - 1:
                StoryWarp.kind = STORY_WARP_ALT;
                StoryWarp.duration = StoryEffectCursor->position.pad;
                break;
            case STORY_PALE_BLOOD - 1:
                direction.vx = 256;
                direction.vy = 0;
                direction.vz = 0;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x707080, 6);
                direction.vx = -256;
                SpawnDirectionalBlood(&StoryEffectCursor->position, &direction, 0x707080, 6);
                break;
            case STORY_HIDE_MAP - 1:
                StoryMapVisible = 0;
                ((CVECTOR *)&BackgroundRed)->r = 0;
                ((CVECTOR *)&BackgroundRed)->g = 0;
                ((CVECTOR *)&BackgroundRed)->b = 0;
                break;
            case STORY_SHOW_MAP - 1:
                StoryMapVisible = 1;
                break;
            case STORY_CAPTION - 1:
                if (StoryEffectCursor->duration == 1)
                    StoryCaptionRemaining = -1;
                else
                    StoryCaptionRemaining = StoryEffectCursor->duration;
                PrepareStoryCaption();
                break;
            case STORY_HIDE_CAPTION - 1:
                StoryCaptionRemaining = 0;
                break;
            }
            StoryEffectCursor++;
        }
        /* Expressions can run one frame ahead; effects above require an exact frame. */
        while (StoryExpressionCursor->frame <= frame + 1) {
            if (StoryExpressionCursor->model >= 0 &&
                StoryFaceOwners[StoryExpressionCursor->model] >= 0) {
                channels = StoryExpressionCursor->channels;
                channel = 0;
                owner = StoryFaceOwners[StoryExpressionCursor->model];
                do {
                    expression = channels & 255;
                    if (expression == STORY_EXPRESSION_START_ANIMATION) {
                        StoryFaceStates[owner].animation |= STORY_FACE_ANIMATION_ACTIVE << (channel * 8);
                    } else if (expression == STORY_EXPRESSION_STOP_ANIMATION) {
                        StoryFaceStates[owner].animation &= ~(255 << (channel * 8));
                        ApplyStoryFaceTexture(StoryFaceArchives[owner]->entries[
                            ((StoryFaceStates[owner].channels >> (channel * 8)) & 255) + channel * 16],
                            StoryExpressionCursor->model);
                    } else if (expression == STORY_EXPRESSION_FLAMES) {
                        /* Each channel can issue this command independently. */
                        SpawnStoryActorFlames(&StoryActorMotions[owner], 1);
                    } else if (expression != STORY_EXPRESSION_UNCHANGED) {
                        ApplyStoryFaceTexture(StoryFaceArchives[owner]->entries[channel * 16 + expression],
                            StoryExpressionCursor->model);
                        StoryFaceStates[owner].channels =
                            (StoryFaceStates[owner].channels & ~(255 << (channel * 8))) |
                            (expression << (channel * 8));
                    }
                    channels >>= 8;
                } while (++channel < 2);
            }
            StoryExpressionCursor++;
        }
    }
}
