// fsevent-sys immediately converts the nearest existing ancestor to a
// reference and back to recover its filesystem spelling. Use an FSRef
// round trip for that sequence. This is not a persistent file bookmark.
#include <CoreServices/CoreServices.h>
Boolean CFURLResourceIsReachable(CFURLRef url, CFErrorRef *err) {
    FSRef file;
    return CFURLGetFSRef(url, &file);
}
CFURLRef CFURLCreateFileReferenceURL(CFAllocatorRef alloc, CFURLRef url, CFErrorRef *err) {
    FSRef file;
    if (!CFURLGetFSRef(url, &file)) return NULL;
    return CFURLCreateFromFSRef(alloc, &file);
}
CFURLRef CFURLCreateFilePathURL(CFAllocatorRef alloc, CFURLRef url, CFErrorRef *err) {
    return CFURLCreateFileReferenceURL(alloc, url, err);
}
#ifdef TEST_WATCH
#include <assert.h>
#include <stdio.h>
int main(void) {
    CFURLRef root=CFURLCreateWithFileSystemPath(NULL,CFSTR("/"),kCFURLPOSIXPathStyle,true);
    CFURLRef absent=CFURLCreateWithFileSystemPath(NULL,CFSTR("/no-such-ppc-codex-probe"),kCFURLPOSIXPathStyle,false);
    assert(CFURLResourceIsReachable(root,NULL));
    assert(!CFURLResourceIsReachable(absent,NULL));
    CFURLRef ref=CFURLCreateFileReferenceURL(NULL,root,NULL);
    assert(ref);
    CFURLRef path=CFURLCreateFilePathURL(NULL,ref,NULL);
    assert(path);
    CFStringRef name=CFURLCopyFileSystemPath(path,kCFURLPOSIXPathStyle);
    assert(CFEqual(name,CFSTR("/")));
    CFRelease(name); CFRelease(path); CFRelease(ref); CFRelease(root); CFRelease(absent);
    puts("FSRef checks passed");
}
#endif
