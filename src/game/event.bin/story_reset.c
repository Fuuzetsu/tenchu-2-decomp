#include "story.h"

void ResetStoryMotion(void)
{
    int actor, joint;
    StoryAnimation *actor_animation;
    StoryMotion *camera;
    StoryAnimation *camera_animation;

    StoryFrame = -90;
    StoryExpressionCursor = (struct StoryExpression *)
        ((char *)StoryScript + StoryScript->expression_offset);
    StoryEffectCursor = (struct StoryEffectCommand *)
        ((char *)StoryScript + StoryScript->effect_offset);
    for (actor = 0; actor < STORY_FACE_ACTOR_COUNT; actor++)
    {
        StoryFaceStates[actor].channels = 0;
        StoryFaceStates[actor].animation = STORY_FACE_ANIMATION_ACTIVE;
    }
    camera = &StoryCameraMotion;
    camera->position[0] = StoryCameraAnimation->origin[0];
    camera->position[1] = StoryCameraAnimation->origin[1];
    camera->position[2] = StoryCameraAnimation->origin[2];
    camera->previous.vx = camera->previous.vy = camera->previous.vz = 0;
    camera_animation = camera->animation;
    camera->control[0].key = camera_animation->position;
    camera->control[1].key = camera_animation->rotation[0];
    camera->control[0].start_tangent.pad = camera_animation->flags & STORY_FRAME_MASK;
    camera->control[1].start_tangent.pad = camera_animation->flags & STORY_FRAME_MASK;
    UpdateStoryPositionSpline(camera->control, 0);
    UpdateStoryRotationSpline(camera->control + 1, 0);
    for (actor = 0; actor < StoryScript->actor_count - 1; actor++)
    {
        StoryActorMotions[actor].position[0] = StoryActorAnimations[actor]->origin[0];
        StoryActorMotions[actor].position[1] = StoryActorAnimations[actor]->origin[1];
        StoryActorMotions[actor].position[2] = StoryActorAnimations[actor]->origin[2];
        StoryActorMotions[actor].previous.vx = StoryActorMotions[actor].previous.vy =
            StoryActorMotions[actor].previous.vz = 0;
        actor_animation = StoryActorMotions[actor].animation;
        StoryActorMotions[actor].control[0].key = actor_animation->position;
        StoryActorMotions[actor].control[0].start_tangent.pad = actor_animation->flags & STORY_FRAME_MASK;
        UpdateStoryPositionSpline(StoryActorMotions[actor].control, 1);
        for (joint = 0; joint < StoryActorMotions[actor].animation->part_count; joint++)
        {
            StoryActorMotions[actor].control[joint + 1].key =
                StoryActorMotions[actor].animation->rotation[joint];
            StoryActorMotions[actor].control[joint + 1].start_tangent.pad =
                StoryActorMotions[actor].animation->flags & STORY_FRAME_MASK;
            UpdateStoryRotationSpline(StoryActorMotions[actor].control + 1 + joint, 1);
        }
    }
}
