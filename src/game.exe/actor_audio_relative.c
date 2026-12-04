#include "actor_control.h"
#include "audio.h"
#include "model_draw.h"

void PlayActorVoiceRelativeTo(Actor *actor, VECTOR *reference, short voice)
{
    /* Keep the signed test and OR, including their handling of negative cues. */
    if (voice < ACTOR_VOICE_BANK_SIZE)
        voice |= actor->voice_bank << ACTOR_VOICE_BANK_SHIFT;
    PlayActorSoundRelativeTo(actor->position, reference, voice);
}

void PlayActorSoundRelativeTo(VECTOR *position, VECTOR *reference, short sound)
{
    VECTOR delta;
    int direction = 0;
    int volume = SOUND_MAX_VOLUME;

    if (!CameraActor)
        return;
    /* The position-pointer shortcut still uses the camera actor. The supplied
     * reference changes only the subtraction, without axis-distance checks. */
    if (position && position != CameraActor->position) {
        delta.vx = position->vx - reference->vx;
        delta.vy = position->vy - reference->vy;
        delta.vz = position->vz - reference->vz;
        volume = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy + delta.vz * delta.vz) >> 4;
        if (volume >= ModelDepthLimit)
            return;
        volume = SOUND_MAX_VOLUME - volume * SOUND_MAX_VOLUME / ModelDepthLimit;
        direction = (ratan2(-delta.vx, -delta.vz) - CameraActor->rotation->vy) >> 4;
    }
    PlaySoundEffect(sound, (direction << SOUND_PAN_SHIFT) | volume);
}
