// Leopard uses manual reference counting. There is no caller/callee
// autorelease handshake, so retain the returned object normally.
#import <Foundation/Foundation.h>
id objc_alloc(Class cls) { return [cls alloc]; }
id objc_retain(id obj) { return [obj retain]; }
id objc_retainAutoreleasedReturnValue(id obj) { return [obj retain]; }
void objc_release(id obj) { [obj release]; }
void *objc_autoreleasePoolPush(void) { return [[NSAutoreleasePool alloc] init]; }
void objc_autoreleasePoolPop(void *pool) { [(NSAutoreleasePool *)pool drain]; }

#ifdef TEST_OWNERSHIP
#include <assert.h>
static int released;
@interface G5Counter : NSObject
@end
@implementation G5Counter
- (void)dealloc { ++released; [super dealloc]; }
@end
int main(void) {
    void *outer = objc_autoreleasePoolPush();
    void *inner = objc_autoreleasePoolPush();
    id value = [[objc_alloc([G5Counter class]) init] autorelease];
    assert(objc_retainAutoreleasedReturnValue(value) == value);
    objc_autoreleasePoolPop(inner);
    assert(released == 0);
    assert(objc_retain(value) == value);
    objc_release(value);
    assert(released == 0);
    objc_release(value);
    assert(released == 1);
    assert(objc_retain(nil) == nil);
    objc_release(nil);
    objc_autoreleasePoolPop(outer);
    puts("Leopard ownership test passed");
    return 0;
}
#endif
