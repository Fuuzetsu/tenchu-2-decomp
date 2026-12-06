#include "mission_training.h"
#include "actor_ai.h"
#include "audio.h"
#include "camera.h"
#include "file.h"
#include "introduction.h"
#include "item.h"
#include "memory.h"
#include "model_draw.h"

int abs(int value);
int rand(void);

void UpdateMissionTraining(short updating)
{
    SVECTOR grid;
    VECTOR drop;
    MotionManager *motion = &PlayerActor->motion;
    ModelInstance *model;
    ModelFace *face;
    Actor *actor;
    void *image;
    VECTOR *marker_position;
    int i, j;

    if (!updating) {
        CurrentTrainingLesson = 0;
        model = CreateModelInstance(LoadFile(TrainingMarkerPath));
        TrainingMarker = model;
        face = model->header->faces;
        for (i = 0; i < TrainingMarker->header->face_count; i++, face++)
            face->texture_page |= 0x20;
        for (i = 0; i < TRAINING_PULSE_COUNT; i++)
            TrainingPulses[i].angle = rand();
        image = LoadFile(TrainingImagePath);
        TrainingSprites[TRAINING_CAPTIONS_COMMON] = CreateSprite(LoadTimImage(image));
        vfree(image);
        TrainingSprites[TRAINING_CAPTIONS_COMMON]->my =
            (TrainingSprites[TRAINING_CAPTIONS_COMMON]->h /= TRAINING_COMMON_CAPTION_ROWS) / 2;
        image = LoadFile(CurrentCharacter == ACTOR_KIND_RIKIMARU ?
            TrainingRikimaruImagePath : TrainingAyameImagePath);
        TrainingSprites[TRAINING_CAPTIONS_CHARACTER] = CreateSprite(LoadTimImage(image));
        vfree(image);
        TrainingSprites[TRAINING_CAPTIONS_CHARACTER]->my =
            (TrainingSprites[TRAINING_CAPTIONS_CHARACTER]->h /= TRAINING_CHARACTER_CAPTION_ROWS) / 2;
        TrainingSprites[TRAINING_CAPTIONS_COMMON]->y =
            TrainingSprites[TRAINING_CAPTIONS_CHARACTER]->y = -80;
        TrainingCaption = valloc(sizeof(GsSPRITE));
        LoadXaArchive(TrainingAudioPath, IntroductionTracks);
        return;
    }

    grid.vx = PlayerActor->position->vx / TRAINING_GRID_SCALE;
    grid.vy = PlayerActor->position->vy / TRAINING_GRID_SCALE;
    grid.vz = PlayerActor->position->vz / TRAINING_GRID_SCALE;
    if (!CurrentTrainingLesson) {
        for (i = 0; i < TRAINING_COURSE_COUNT; i++) {
            TrainingTarget = &TrainingLessons[TrainingCourseStarts[i]];
            if (grid.vy == TrainingTarget->y &&
                abs(grid.vx - TrainingTarget->x) < TrainingTarget->radius &&
                abs(grid.vz - TrainingTarget->z) < TrainingTarget->radius) {
                TrainingVoice = -1;
                CurrentTrainingLesson = TrainingTarget;
                TrainingCourse = i;
                if (TrainingCourse == TRAINING_SHURIKEN_COURSE) {
                    for (i = 3 - PlayerActor->inventory[ITEM_SHURIKEN]; i > 0; i--) {
                        drop.vx = rand() % 2000 - 41000;
                        drop.vy = -4000;
                        drop.vz = rand() % 2000 - 9000;
                        PlaceItemPickup(&drop, ITEM_SHURIKEN);
                    }
                } else if (TrainingCourse == TRAINING_COMBAT_COURSE) {
                    for (i = 0; i < ActorCount; i++) {
                        actor = Actors[i];
                        if (actor->kind == TRAINING_GUARD_KIND) {
                            actor->health = actor->max_health;
                            actor->position->vx = actor->home.vx;
                            actor->position->vy = actor->home.vy - 1000;
                            actor->position->vz = actor->home.vz;
                            actor->rotation->vx = 0;
                            actor->motion.mask = MOTION_MASK_ALL;
                            actor->target = PlayerActor;
                            SetActorAction(actor, ACTOR_ACTION_NORMAL_IDLE, 1);
                            SetActorWeapon(actor, WEAPON_SHEATHE);
                            actor->width = 400;
                            actor->height = 1700;
                            SetActorCollision(actor, 1);
                            actor->inventory[ITEM_RESURRECTION] = 0;
                        }
                    }
                }
                return;
            }
        }
        return;
    }

    if (grid.vx < TrainingCourseBounds[TrainingCourse].left ||
        grid.vx > TrainingCourseBounds[TrainingCourse].right ||
        TrainingCourseBounds[TrainingCourse].back > grid.vz ||
        grid.vz > TrainingCourseBounds[TrainingCourse].front) {
        CurrentTrainingLesson = 0;
        TrainingVoice = -1;
        return;
    }
    if (TrainingVoice != CurrentTrainingLesson->voice) {
        marker_position = (VECTOR *)TrainingMarker->root.coord.coord.t;
        PlaySoundEffect(2, 127);
        TrainingVoice = CurrentTrainingLesson->voice;
        PlayXaTrack(TrainingVoice + TRAINING_VOICE_TRACK_BASE);
        *TrainingCaption = *(CurrentTrainingLesson->image < TRAINING_COMMON_CAPTION_ROWS ?
            TrainingSprites[TRAINING_CAPTIONS_COMMON] : TrainingSprites[TRAINING_CAPTIONS_CHARACTER]);
        TrainingCaption->v += TrainingCaption->h *
            (unsigned char)(CurrentTrainingLesson->image % TRAINING_COMMON_CAPTION_ROWS);
        TrainingCaption->h *= CurrentTrainingLesson->lines;
        TrainingRepetitions = 0;
        TrainingTarget = CurrentTrainingLesson->command == TRAINING_REACH_NEXT_TARGET ?
            CurrentTrainingLesson + 1 : CurrentTrainingLesson;
        marker_position->vx = TrainingTarget->x * TRAINING_GRID_SCALE;
        marker_position->vy = TrainingTarget->y * TRAINING_GRID_SCALE - TRAINING_MARKER_HEIGHT;
        marker_position->vz = TrainingTarget->z * TRAINING_GRID_SCALE;
    }

    switch ((short)(CurrentTrainingLesson->command - TRAINING_REACH_TARGET)) {
    case TRAINING_REACH_TARGET - TRAINING_REACH_TARGET:
    case TRAINING_REACH_NEXT_TARGET - TRAINING_REACH_TARGET:
        TrainingTarget = CurrentTrainingLesson +
            (CurrentTrainingLesson->command - TRAINING_REACH_TARGET);
        if (grid.vy == TrainingTarget->y &&
            abs(grid.vx - TrainingTarget->x) < TrainingTarget->radius &&
            abs(grid.vz - TrainingTarget->z) < TrainingTarget->radius &&
            PlayerActor->terrain.height == (short)PlayerActor->height)
            CurrentTrainingLesson++;
        break;
    case TRAINING_PERFORM_ACTION - TRAINING_REACH_TARGET:
        if (motion->action != CurrentTrainingLesson->action)
            break;
        /* fall through */
    case TRAINING_PERFORM_ACTION_RANGE - TRAINING_REACH_TARGET:
        /* The first loop's two-thirds point accepts the next three actions too. */
        if (!motion->loop && motion->count == motion->motion->time * 2 / 3 &&
            motion->action >= CurrentTrainingLesson->action &&
            motion->action <= CurrentTrainingLesson->action + 3) {
            TrainingRepetitions++;
            if (TrainingRepetitions >= CurrentTrainingLesson->repetitions)
                CurrentTrainingLesson++;
        }
        break;
    case TRAINING_DEFEAT_GUARDS - TRAINING_REACH_TARGET:
        j = 0;
        for (i = 0; i < ActorCount; i++) {
            /* Adjacent kind/state bytes, not a health or death-animation test. */
            if (*(unsigned short *)&Actors[i]->kind ==
                (TRAINING_GUARD_KIND | (ACTOR_STATE_DEATH << 8)))
                j++;
        }
        if (j > 1) {
            ActorAlertTimer = 0;
            CurrentTrainingLesson++;
        }
        break;
    case TRAINING_THROW_SHURIKEN - TRAINING_REACH_TARGET:
        /* Replay the reminder between throws if the narration has ended. */
        if (motion->action == ACTOR_ACTION_RELEASE_THROW && PlayerActor->active_item == ITEM_SHURIKEN &&
            motion->count == motion->motion->time / 2) {
            TrainingRepetitions++;
            if (TrainingRepetitions >= CurrentTrainingLesson->repetitions)
                CurrentTrainingLesson++;
            else if (XaPlaybackState == XA_STOPPED)
                PlayXaTrack(TRAINING_SHURIKEN_REMINDER_TRACK);
        }
        break;
    case TRAINING_WALL_CAMERA - TRAINING_REACH_TARGET:
        i = CameraMode;
        switch (i) {
        case CAMERA_WALL_LEFT:
        case CAMERA_WALL_RIGHT:
            if (TrainingPreviousCamera == CAMERA_NORMAL)
                TrainingRepetitions++;
            break;
        case CAMERA_PEEK_LEFT:
            if (TrainingPreviousCamera == CAMERA_WALL_LEFT)
                TrainingRepetitions++;
            break;
        case CAMERA_PEEK_RIGHT:
            if (TrainingPreviousCamera == CAMERA_WALL_RIGHT)
                TrainingRepetitions++;
            break;
        }
        /* This latch is not reset when a new course or lesson begins. */
        TrainingPreviousCamera = i;
        if (TrainingRepetitions >= 2)
            CurrentTrainingLesson++;
        break;
    case TRAINING_LEAVE_UNDERWATER_ACTIONS - TRAINING_REACH_TARGET:
        if ((unsigned int)((unsigned short)motion->action - ACTOR_ACTION_UNDERWATER_IDLE) >= 8)
            CurrentTrainingLesson++;
        break;
    case TRAINING_SELECT_SHURIKEN - TRAINING_REACH_TARGET:
        /* Select the grapple before selecting shuriken. */
        if (TrainingRepetitions == -1 && PlayerActor->selected == ITEM_SHURIKEN)
            CurrentTrainingLesson++;
        else if (PlayerActor->selected == ITEM_GRAPPLE)
            TrainingRepetitions = -1;
        break;
    case TRAINING_LOOK_AND_LISTEN - TRAINING_REACH_TARGET:
        if (CameraMode == CAMERA_LOOK)
            TrainingRepetitions = 1;
        if (TrainingRepetitions && XaPlaybackState == XA_STOPPED)
            CurrentTrainingLesson++;
        break;
    }

    if (TrainingCaption->h)
        DrawSprite(TrainingCaption, 1);
    if (CurrentTrainingLesson->radius) {
        face = TrainingMarker->header->faces;
        for (i = 0; i < TRAINING_PULSE_COUNT; i++) {
            TrainingPulses[i].angle += TRAINING_PULSE_ANGLE_STEP;
            TrainingPulses[i].brightness =
                (rsin(TrainingPulses[i].angle) * 127 >> 12) + 128;
        }
        for (i = 0; i < TrainingMarker->header->face_count; i++, face++) {
            for (j = 0; j < 4; j++) {
                if (face->vertex_offset[j] != -1)
                    face->shade[j][0] = TrainingPulses[face->vertex_offset[j] >> 3].brightness;
            }
        }
        TrainingMarker->root.rotation.vy += TRAINING_MARKER_TURN_STEP;
        UpdateModelPart(&TrainingMarker->root);
        ModelDrawMode = MODEL_DRAW_TEXTURED;
        DrawModelInstance(TrainingMarker);
        ModelDrawMode = MODEL_DRAW_WIREFRAME;
        DrawModelInstance(TrainingMarker);
    }
}
