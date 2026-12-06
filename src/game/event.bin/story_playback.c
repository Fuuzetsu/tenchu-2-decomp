#include "story_playback.h"
#include "screen_effect.h"
#include "actor.h"
#include "effect.h"
#include "memory.h"
#include "pad.h"
#include "menu.h"
#include "scratchpad.h"
#include "sequence.h"

/* Clear the bottom 32 rows of the central 256 pixels in both draw buffers. */
enum {
    LETTERBOX_CLEAR_X = 32,
    LETTERBOX_CLEAR_Y0 = 208,
    LETTERBOX_CLEAR_Y1 = 448,
    LETTERBOX_CLEAR_WIDTH = 256,
    LETTERBOX_CLEAR_HEIGHT = 32,
    LETTERBOX_CLEAR_BYTES = LETTERBOX_CLEAR_WIDTH * LETTERBOX_CLEAR_HEIGHT * sizeof(unsigned short),
    LETTERBOX_CLEAR_WORDS = LETTERBOX_CLEAR_BYTES / sizeof(unsigned long)
};

/* Each call allocates again; the original path does not free this buffer here. */
#define ClearLetterboxRows(rectangle, pixels, i) { \
    (pixels) = valloc(LETTERBOX_CLEAR_BYTES); \
    for ((i) = LETTERBOX_CLEAR_WORDS - 1; (i) >= 0; (i)--) \
        (pixels)[i] = 0; \
    (rectangle).x = LETTERBOX_CLEAR_X; \
    (rectangle).y = LETTERBOX_CLEAR_Y0; \
    (rectangle).w = LETTERBOX_CLEAR_WIDTH; \
    (rectangle).h = LETTERBOX_CLEAR_HEIGHT; \
    LoadImage(&(rectangle), (pixels)); \
    DrawSync(0); \
    (rectangle).x = LETTERBOX_CLEAR_X; \
    (rectangle).y = LETTERBOX_CLEAR_Y1; \
    (rectangle).w = LETTERBOX_CLEAR_WIDTH; \
    (rectangle).h = LETTERBOX_CLEAR_HEIGHT; \
    LoadImage(&(rectangle), (pixels)); \
    DrawSync(0); \
}

int RunEventModule(void)
{
    POLY_F4 bar;
    RECT rectangle;
    unsigned long *pixels;
    int i;
    /* Retail retains this pause branch without a nonzero assignment to the local. */
    int paused = 0, result = SEQUENCE_RESULT_FINISHED;
    int buttons = 0, previous;
    int next;

    InitStoryScene();
    setRGB0(&bar, 0, 0, 0);
    GsSetProjection(240);
    VSync(-1);
    for (;;) {
        StoryFaceUploadCount = 0;
        previous = buttons;
        buttons = ReadPadPorts();
        if (buttons != -1) {
            if (paused) {
                do {
                    VSync(0);
                    buttons = ReadPadPorts();
                    if (buttons & MENU_BUTTON_START) {
                        paused = 0;
                        SetXaVolume(-1);
                        CdControl(CdlReadS, 0, 0);
                    }
                } while (paused);
            } else if ((buttons & (MENU_BUTTON_SELECT | MENU_BUTTON_START)) ==
                       (MENU_BUTTON_SELECT | MENU_BUTTON_START)) {
                if (StoryResetHold++ > 60) {
                    result = SEQUENCE_RESULT_ABORT;
                    ClearGameVram();
                    break;
                }
            } else if ((~previous & buttons & MENU_BUTTON_CANCEL) && StoryFrame > 0) {
                StoryWarp.kind = STORY_SCREEN_NONE;
                StoryTint.kind = STORY_SCREEN_CLEAR;
                StoryPaused = 1;
                result = SEQUENCE_RESULT_CONTINUE;
            } else if ((~previous & buttons & MENU_BUTTON_CONFIRM) && StoryFrame > 0) {
                StoryWarp.kind = STORY_SCREEN_NONE;
                StoryTint.kind = STORY_SCREEN_CLEAR;
                StoryPaused = 1;
            } else {
                StoryResetHold = 0;
            }
        }
        if (StoryFrame >= 0) {
            if (StoryFrame == 0) {
                if ((short)PlayXaTrack(CurrentResource))
                    while (XaPlaybackState != XA_PLAYING)
                        VSync(0);
                VSync(-1);
            }
            if (StoryPicture > 0) {
                if ((short)StoryPictureRemaining < 8) {
                    DrawPatternedScreenBlend(StoryPictureRemaining << 5, SCREEN_BLEND_UNIFORM, 2, 3);
                    StoryPictureSprite.r = StoryPictureSprite.g =
                        StoryPictureSprite.b = (unsigned char)StoryPictureRemaining * 16;
                } else if ((short)StoryPictureRemaining > (short)StoryPictureDuration - 8) {
                    DrawPatternedScreenBlend((StoryPictureDuration -
                                             StoryPictureRemaining) << 5, SCREEN_BLEND_UNIFORM, 2, 3);
                    StoryPictureSprite.r = StoryPictureSprite.g = StoryPictureSprite.b =
                        ((unsigned char)StoryPictureDuration -
                         (unsigned char)StoryPictureRemaining) * 16;
                } else {
                    DrawPatternedScreenBlend(255, SCREEN_BLEND_UNIFORM, 2, 3);
                    StoryPictureSprite.r = StoryPictureSprite.g = StoryPictureSprite.b = 128;
                }
                DrawSprite(&StoryPictureSprite, 2);
                if ((short)StoryPictureRemaining-- <= 0)
                    StoryPicture = 0;
            }
            SetScratchpadStack((void *)0x1f8003fc);
            UpdateStoryCamera(StoryFrame);
            UpdateStoryCommands(StoryFrame);
            DrawStoryPresentation(StoryFrame);
            UpdateStoryFaces(StoryFrame);
            ResetScratchpadStack();
            UpdateStoryActors(StoryFrame, 1);
            DrawEffects();
            if (StoryMapVisible)
                DrawMap();
            ComputeActorCollisions();
        }
        if (StoryFrame >= StoryScript->duration || StoryPaused) {
            StoryCaptionRemaining = 0;
            if (StoryExitFrame == 0) {
                SetXaVolume(0);
                CdControl(CdlPause, 0, 0);
                next = (short)SequenceRecords[CurrentSequence].next;
                if (next)
                    StoryNextSequenceKind = SequenceRecords[next].kind & SEQUENCE_KIND_MASK;
                else
                    StoryNextSequenceKind = 0;
                if (result) {
                    while (StoryNextSequenceKind == SEQUENCE_EVENT) {
                        next = (short)SequenceRecords[next].next;
                        if (next)
                            StoryNextSequenceKind = SequenceRecords[next].kind & SEQUENCE_KIND_MASK;
                        else
                            StoryNextSequenceKind = 0;
                    }
                }
                switch (StoryNextSequenceKind) {
                case SEQUENCE_INTRODUCTION:
                case SEQUENCE_MOVIE:
                    if (StoryFade.kind) {
                        StoryFade.kind = STORY_FADE_OUT;
                        StoryFade.duration = 16;
                        StoryFade.elapsed = 0;
                    } else {
                        StoryExitFrame = 16;
                        ClearLetterboxRows(rectangle, pixels, i);
                    }
                    break;
                case SEQUENCE_MISSION_PHASE:
                    if ((short)SequenceRecords[next].resource != 1 &&
                        (unsigned int)((SequenceRecords[next].kind & SEQUENCE_OBJECTIVE_MASK) - MISSION_OBJECTIVE_WEAKEN) < 2) {
                        StoryExitFrame = 16;
                        ClearLetterboxRows(rectangle, pixels, i);
                    }
                    break;
                case SEQUENCE_RESULTS:
                    if (StoryFade.kind) {
                        StoryFade.kind = STORY_FADE_OUT;
                        StoryFade.duration = StoryResultsFadeDurations[CurrentMap];
                        StoryFade.elapsed = 0;
                    } else {
                        StoryExitFrame = 16;
                        ClearLetterboxRows(rectangle, pixels, i);
                    }
                    break;
                default:
                    ClearLetterboxRows(rectangle, pixels, i);
                    break;
                }
            }
            if (StoryNextSequenceKind == SEQUENCE_MISSION_PHASE) {
                setXY4(&bar, -160, -120 - (unsigned short)StoryExitFrame * 2,
                       160, -120 - (unsigned short)StoryExitFrame * 2,
                       -160, -88 - (unsigned short)StoryExitFrame * 2,
                       160, -88 - (unsigned short)StoryExitFrame * 2);
                DrawFlatQuad(&bar, 0, 0);
                setXY4(&bar, -160, 88 + (unsigned short)StoryExitFrame * 2,
                       160, 88 + (unsigned short)StoryExitFrame * 2,
                       -160, 120 + (unsigned short)StoryExitFrame * 2,
                       160, 120 + (unsigned short)StoryExitFrame * 2);
                DrawFlatQuad(&bar, 0, 0);
            } else {
                setXY4(&bar, -160, -120, 160, -120, -160, -88, 160, -88);
                DrawFlatQuad(&bar, 0, 0);
                setXY4(&bar, -160, 88, 160, 88, -160, 120, 160, 120);
                DrawFlatQuad(&bar, 0, 0);
            }
            if (StoryExitFrame >= 16) {
                SwitchDrawingBuffer(2);
                break;
            }
            StoryExitFrame++;
        } else {
            setXY4(&bar, -160, -120, 160, -120, -160, -88, 160, -88);
            DrawFlatQuad(&bar, 0, 0);
            setXY4(&bar, -160, 88, 160, 88, -160, 120, 160, 120);
            DrawFlatQuad(&bar, 0, 0);
            VSync(-1);
            while (StoryFrame < XaPlaybackOffset / 5 && StoryFrame < StoryScript->duration) {
                StoryFrame++;
                SetScratchpadStack((void *)0x1f8003fc);
                UpdateStoryCamera(StoryFrame);
                UpdateStoryCommands(StoryFrame);
                StepStoryPresentation(StoryFrame);
                ResetScratchpadStack();
                UpdateStoryActors(StoryFrame, 0);
            }
            StoryFrame++;
        }
        SwitchDrawingBuffer(2);
    }
    ((CVECTOR *)&BackgroundRed)->r = ((CVECTOR *)&BackgroundRed)->g =
        ((CVECTOR *)&BackgroundRed)->b = 0;
    FreeStoryScene();
    return result;
}
