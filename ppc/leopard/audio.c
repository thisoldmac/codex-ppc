// Use Leopard's Component Manager for v2 audio units. Core Audio
// process taps and their loopback aggregate are unavailable here.
#include <CoreServices/CoreServices.h>
#include <CoreAudio/CoreAudio.h>
#include <AudioUnit/AudioUnit.h>
Component AudioComponentFindNext(Component prev, const ComponentDescription *desc) {
    ComponentDescription copy = *desc;
    return FindNextComponent(prev, &copy);
}
OSStatus AudioComponentInstanceNew(Component component, ComponentInstance *out) {
    return OpenAComponent(component, out);
}
OSStatus AudioComponentInstanceDispose(ComponentInstance instance) {
    return CloseComponent(instance);
}
OSStatus AudioHardwareDestroyProcessTap(AudioObjectID tap) {
    return kAudioHardwareUnsupportedOperationError;
}
OSStatus AudioHardwareDestroyAggregateDevice(AudioDeviceID device) {
    return kAudioHardwareUnsupportedOperationError;
}
#ifdef TEST_AUDIO
#include <assert.h>
#include <stdio.h>
int main(void) {
    ComponentDescription desc = {kAudioUnitType_Output,kAudioUnitSubType_DefaultOutput,kAudioUnitManufacturer_Apple,0,0};
    Component c=AudioComponentFindNext(NULL,&desc);
    assert(c);
    ComponentInstance instance=NULL;
    assert(!AudioComponentInstanceNew(c,&instance) && instance);
    assert(!AudioComponentInstanceDispose(instance));
    puts("Audio component checks passed");
}
#endif
