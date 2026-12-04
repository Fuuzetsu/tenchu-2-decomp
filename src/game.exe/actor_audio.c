#include "actor_control.h"
#include "audio.h"
#include "model_draw.h"

int abs(int value);

void PlayActorVoice(Actor *actor, short voice)
{
    /* Keep the signed test and OR, including their handling of negative cues. */
    if (voice < ACTOR_VOICE_BANK_SIZE)
        voice |= actor->voice_bank << ACTOR_VOICE_BANK_SHIFT;
    PlayActorSound(actor->position, voice);
}

void PlayActorSound(VECTOR *position, short sound)
{
    VECTOR delta;
    int direction = 0;
    int volume = SOUND_MAX_VOLUME;

    if (!CameraActor)
        return;
    if (position && position != CameraActor->position)
    {
        VECTOR *listener = CameraActor->position;
        delta.vx = position->vx - listener->vx;
        delta.vy = position->vy - listener->vy;
        delta.vz = position->vz - listener->vz;
        if (abs(delta.vx) > 32767 || abs(delta.vz) > 32767 || abs(delta.vy) > 16383)
            return;
        volume = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy + delta.vz * delta.vz) >> 4;
        if (volume >= ModelDepthLimit)
            return;
        volume = SOUND_MAX_VOLUME - volume * SOUND_MAX_VOLUME / ModelDepthLimit;
        direction = (ratan2(-delta.vx, -delta.vz) - CameraActor->rotation->vy) >> 4;
    }
    PlaySoundEffect(sound, (direction << SOUND_PAN_SHIFT) | volume);
}
