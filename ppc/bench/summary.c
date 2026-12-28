// The size profile retains security-framework's certificate display helper.
// Leopard can copy a common name, but has no subject summary API. The Rust
// caller expects an owned, non-null CFString even for a subject without a CN.
#include <CoreFoundation/CoreFoundation.h>
#include <Security/SecCertificate.h>

CFStringRef SecCertificateCopySubjectSummary(SecCertificateRef cert) {
    CFStringRef name = NULL;
    if (SecCertificateCopyCommonName(cert, &name) == 0 && name)
        return name;
    return (CFStringRef)CFRetain(CFSTR(""));
}
