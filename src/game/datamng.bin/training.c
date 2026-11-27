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
        for (i = 0; i < 5; i++)
            TrainingPulses[i].angle = rand();
        image = LoadFile(TrainingImagePath);
        TrainingSprites[0] = CreateSprite(LoadTimImage(image));
        vfree(image);
        TrainingSprites[0]->my = (TrainingSprites[0]->h /= 18) / 2;
        image = LoadFile(CurrentCharacter == 0 ?
            TrainingRikimaruImagePath : TrainingAyameImagePath);
        TrainingSprites[1] = CreateSprite(LoadTimImage(image));
        vfree(image);
        TrainingSprites[1]->my = (TrainingSprites[1]->h /= 7) / 2;
        TrainingSprites[0]->y = TrainingSprites[1]->y = -80;
        TrainingCaption = valloc(sizeof(GsSPRITE));
        LoadXaArchive(TrainingAudioPath, IntroductionTracks);
        return;
    }

    grid.vx = PlayerActor->position->vx / 1000;
    grid.vy = PlayerActor->position->vy / 1000;
    grid.vz = PlayerActor->position->vz / 1000;
    if (!CurrentTrainingLesson) {
        for (i = 0; i < 4; i++) {
            TrainingTarget = &TrainingLessons[TrainingCourseStarts[i]];
            if (grid.vy == TrainingTarget->y &&
                abs(grid.vx - TrainingTarget->x) < TrainingTarget->radius &&
                abs(grid.vz - TrainingTarget->z) < TrainingTarget->radius) {
                TrainingVoice = -1;
                CurrentTrainingLesson = TrainingTarget;
                TrainingCourse = i;
                if (TrainingCourse == 2) {
                    for (i = 3 - PlayerActor->inventory[4]; i > 0; i--) {
                        drop.vx = rand() % 2000 - 41000;
                        drop.vy = -4000;
                        drop.vz = rand() % 2000 - 9000;
                        PlaceItemPickup(&drop, 4);
                    }
                } else if (TrainingCourse == 3) {
                    for (i = 0; i < ActorCount; i++) {
                        actor = Actors[i];
                        if (actor->kind == 0x5f) {
                            actor->health = actor->max_health;
                            actor->position->vx = actor->home.vx;
                            actor->position->vy = actor->home.vy - 1000;
                            actor->position->vz = actor->home.vz;
                            actor->rotation->vx = 0;
                            actor->motion.mask = -1;
                            actor->target = PlayerActor;
                            SetActorAction(actor, ACTOR_ACTION_NORMAL_IDLE, 1);
                            SetActorWeapon(actor, WEAPON_SHEATHE);
                            actor->width = 400;
                            actor->height = 1700;
                            SetActorCollision(actor, 1);
                            actor->inventory[20] = 0;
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
        PlayXaTrack(TrainingVoice + 7);
        *TrainingCaption = *(CurrentTrainingLesson->image < 18 ?
            TrainingSprites[0] : TrainingSprites[1]);
        TrainingCaption->v += TrainingCaption->h *
            (unsigned char)(CurrentTrainingLesson->image % 18);
        TrainingCaption->h *= CurrentTrainingLesson->lines;
        TrainingRepetitions = 0;
        TrainingTarget = CurrentTrainingLesson->command == 2 ?
            CurrentTrainingLesson + 1 : CurrentTrainingLesson;
        marker_position->vx = TrainingTarget->x * 1000;
        marker_position->vy = TrainingTarget->y * 1000 - 2500;
        marker_position->vz = TrainingTarget->z * 1000;
    }

    switch ((short)(CurrentTrainingLesson->command - 1)) {
    case 0: /* Reach this lesson's target. */
    case 1: /* Reach the next lesson's target. */
        TrainingTarget = CurrentTrainingLesson + (CurrentTrainingLesson->command - 1);
        if (grid.vy == TrainingTarget->y &&
            abs(grid.vx - TrainingTarget->x) < TrainingTarget->radius &&
            abs(grid.vz - TrainingTarget->z) < TrainingTarget->radius &&
            PlayerActor->terrain.height == (short)PlayerActor->height)
            CurrentTrainingLesson++;
        break;
    case 2: /* Perform this action at two thirds of its first loop. */
        if (motion->action != CurrentTrainingLesson->action)
            break;
        /* fall through */
    case 3: /* Also accept the next three actions. */
        if (!motion->loop && motion->count == motion->motion->time * 2 / 3 &&
            motion->action >= CurrentTrainingLesson->action &&
            motion->action <= CurrentTrainingLesson->action + 3) {
            TrainingRepetitions++;
            if (TrainingRepetitions >= CurrentTrainingLesson->repetitions)
                CurrentTrainingLesson++;
        }
        break;
    case 4: /* Defeat both practice guards. */
        j = 0;
        for (i = 0; i < ActorCount; i++) {
            if (*(unsigned short *)&Actors[i]->kind == 0x0b5f)
                j++;
        }
        if (j > 1) {
            ActorAlertTimer = 0;
            CurrentTrainingLesson++;
        }
        break;
    case 5: /* Throw shuriken, with a reminder between repetitions. */
        if (motion->action == ACTOR_ACTION_RELEASE_THROW && PlayerActor->active_item == 4 &&
            motion->count == motion->motion->time / 2) {
            TrainingRepetitions++;
            if (TrainingRepetitions >= CurrentTrainingLesson->repetitions)
                CurrentTrainingLesson++;
            else if (XaPlaybackState == -1)
                PlayXaTrack(19);
        }
        break;
    case 6: /* Enter wall/peek views twice. */
        i = CameraMode;
        switch (i) {
        case 9:
        case 10:
            if (TrainingPreviousCamera == 0)
                TrainingRepetitions++;
            break;
        case 11:
            if (TrainingPreviousCamera == 9)
                TrainingRepetitions++;
            break;
        case 12:
            if (TrainingPreviousCamera == 10)
                TrainingRepetitions++;
            break;
        }
        TrainingPreviousCamera = i;
        if (TrainingRepetitions >= 2)
            CurrentTrainingLesson++;
        break;
    case 7: /* Leave a wall action. */
        if ((unsigned int)((unsigned short)motion->action - 0x530) >= 8)
            CurrentTrainingLesson++;
        break;
    case 8: /* Select grapple before selecting shuriken. */
        if (TrainingRepetitions == -1 && PlayerActor->selected == 4)
            CurrentTrainingLesson++;
        else if (PlayerActor->selected == 0)
            TrainingRepetitions = -1;
        break;
    case 9: /* Look, then wait for narration to finish. */
        if (CameraMode == CAMERA_LOOK)
            TrainingRepetitions = 1;
        if (TrainingRepetitions && XaPlaybackState == -1)
            CurrentTrainingLesson++;
        break;
    }

    if (TrainingCaption->h)
        DrawSprite(TrainingCaption, 1);
    if (CurrentTrainingLesson->radius) {
        face = TrainingMarker->header->faces;
        for (i = 0; i < 5; i++) {
            TrainingPulses[i].angle += 50;
            TrainingPulses[i].brightness =
                (rsin(TrainingPulses[i].angle) * 127 >> 12) + 128;
        }
        for (i = 0; i < TrainingMarker->header->face_count; i++, face++) {
            for (j = 0; j < 4; j++) {
                if (face->vertex_offset[j] != -1)
                    face->shade[j][0] = TrainingPulses[face->vertex_offset[j] >> 3].brightness;
            }
        }
        TrainingMarker->root.rotation.vy += 30;
        UpdateModelPart(&TrainingMarker->root);
        ModelDrawMode = 0;
        DrawModelInstance(TrainingMarker);
        ModelDrawMode = 6;
        DrawModelInstance(TrainingMarker);
    }
}
