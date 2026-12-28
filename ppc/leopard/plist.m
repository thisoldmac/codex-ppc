// os_info uses the newer selector to read SystemVersion.plist.
#import <Foundation/Foundation.h>
@interface NSPropertyListSerialization (CodexLeopard)
+ (id)propertyListWithData:(NSData *)data options:(NSUInteger)options format:(NSPropertyListFormat *)format error:(NSError **)error;
@end
@implementation NSPropertyListSerialization (CodexLeopard)
+ (id)propertyListWithData:(NSData *)data options:(NSUInteger)options format:(NSPropertyListFormat *)format error:(NSError **)error {
    NSString *reason = nil;
    id value = [self propertyListFromData:data mutabilityOption:options format:format errorDescription:&reason];
    if (!value && error) {
        NSDictionary *info = reason ? [NSDictionary dictionaryWithObject:reason forKey:NSLocalizedDescriptionKey] : nil;
        *error = [NSError errorWithDomain:NSCocoaErrorDomain code:3840 userInfo:info];
    }
    [reason release];
    return value;
}
@end
#ifdef TEST_PLIST
#include <assert.h>
int main(void) {
    NSAutoreleasePool *pool = [NSAutoreleasePool new];
    NSError *error = nil;
    NSData *input = [NSData dataWithContentsOfFile:@"/System/Library/CoreServices/SystemVersion.plist"];
    id obj = [NSPropertyListSerialization propertyListWithData:input options:0 format:NULL error:&error];
    NSString *version = [obj objectForKey:@"ProductVersion"];
    assert(!error && ([version isEqualToString:@"10.5"] || [version hasPrefix:@"10.5."]));
    assert(![NSPropertyListSerialization propertyListWithData:[NSData dataWithBytes:"{" length:1] options:0 format:NULL error:&error]);
    assert(error);
    [pool drain];
    puts("Leopard plist checks passed");
    return 0;
}
#endif
