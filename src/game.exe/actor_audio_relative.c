#include "actor_control.h"
#include "audio.h"
#include "model_draw.h"

void PlayActorVoiceRelativeTo(Actor *actor, VECTOR *reference, short voice)
{
    if (voice < 16)
        voice |= actor->voice_bank << 4;
    PlayActorSoundRelativeTo(actor->position, reference, voice);
}

void PlayActorSoundRelativeTo(VECTOR *position, VECTOR *reference, short sound)
{
    VECTOR delta;
    int direction = 0;
    int volume = 127;

    if (!CameraActor)
        return;
    if (position && position != CameraActor->position) {
        delta.vx = position->vx - reference->vx;
        delta.vy = position->vy - reference->vy;
        delta.vz = position->vz - reference->vz;
        volume = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy + delta.vz * delta.vz) >> 4;
        if (volume >= ModelDepthLimit)
            return;
        volume = 127 - volume * 127 / ModelDepthLimit;
        direction = (ratan2(-delta.vx, -delta.vz) - CameraActor->rotation->vy) >> 4;
    }
    PlaySoundEffect(sound, (direction << 8) | volume);
}
