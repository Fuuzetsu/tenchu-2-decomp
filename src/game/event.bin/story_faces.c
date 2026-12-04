#include "story_playback.h"

int rand(void);

void UpdateStoryFaces(int frame)
{
    unsigned int actor, animation, channel, updated;

    for (actor = 0; actor < STORY_FACE_ACTOR_COUNT; actor++) {
        if (StoryFaceArchives[actor]) {
            updated = 0;
            animation = StoryFaceStates[actor].animation;
            channel = animation & 255;
            if ((animation & STORY_FACE_ANIMATION_ACTIVE) && (StoryFaceStates[actor].channels & 15) != 8) {
                if (animation & STORY_FACE_ANIMATION_PHASE_MASK) {
                    switch (animation & STORY_FACE_ANIMATION_PHASE_MASK) {
                    case 1:
                        ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[8],
                            StoryActorMotions[actor].model_id);
                        channel++;
                        break;
                    case 2:
                        ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[7],
                            StoryActorMotions[actor].model_id);
                        channel++;
                        break;
                    default:
                        ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[
                            StoryFaceStates[actor].channels & 15], StoryActorMotions[actor].model_id);
                        channel = STORY_FACE_ANIMATION_ACTIVE;
                        break;
                    }
                } else if (((StoryFrame >> 3) & 15) == actor && !(rand() & 7)) {
                    if (StoryFaceUploadCount < 8)
                        ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[7],
                            StoryActorMotions[actor].model_id);
                    channel++;
                }
            }
            updated |= channel;
            animation >>= 8;
            channel = animation & 255;
            if (animation & STORY_FACE_ANIMATION_ACTIVE) {
                if (animation & STORY_FACE_ANIMATION_PHASE_MASK) {
                    switch (animation & STORY_FACE_ANIMATION_PHASE_MASK) {
                    case 3:
                        ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[24],
                            StoryActorMotions[actor].model_id);
                        channel++;
                        break;
                    case 6:
                        ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[23],
                            StoryActorMotions[actor].model_id);
                        channel++;
                        break;
                    case 8:
                        if (rand() & 1)
                            channel -= 5;
                        else
                            channel++;
                        break;
                    case 9:
                        ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[
                            ((StoryFaceStates[actor].channels >> 8) & 255) + 16],
                            StoryActorMotions[actor].model_id);
                        channel = STORY_FACE_ANIMATION_ACTIVE;
                        break;
                    default:
                        channel++;
                        break;
                    }
                } else if (!(rand() & 1)) {
                    ApplyStoryFaceTexture(StoryFaceArchives[actor]->entries[23],
                        StoryActorMotions[actor].model_id);
                    if (rand() & 1)
                        channel += 7;
                    else
                        channel++;
                }
            }
            updated |= channel << 8;
            StoryFaceStates[actor].animation = updated;
        }
    }
}
