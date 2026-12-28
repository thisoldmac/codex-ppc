#include <CoreFoundation/CoreFoundation.h>
#include <sys/select.h>
#include <poll.h>
#include <unistd.h>
#include <errno.h>

// This rustc passes the two-word CFRange indirectly. Let Apple GCC
// marshal the actual struct by value for the Darwin PPC ABI.
CFIndex g5_string_bytes(CFStringRef s, const CFRange *range, CFStringEncoding enc,
        UInt8 loss, Boolean ext, UInt8 *out, CFIndex len, CFIndex *used) {
    return CFStringGetBytes(s, *range, enc, loss, ext, out, len, used);
}

// Leopard poll returns POLLNVAL for the valid terminal in the TUI's
// readiness check. Only that one-fd read case needs select.
int g5_poll(struct pollfd *fds, nfds_t n, int ms) {
    int saved = errno;
    if (n != 1 || !fds || fds[0].events != POLLIN ||
        fds[0].fd < 0 || fds[0].fd >= FD_SETSIZE || !isatty(fds[0].fd)) {
        errno = saved;
        return poll(fds,n,ms);
    }
    fd_set reads;
    FD_ZERO(&reads);
    FD_SET(fds[0].fd,&reads);
    struct timeval timeout = {ms/1000, (ms%1000)*1000};
    errno = saved;
    int count = select(fds[0].fd+1,&reads,NULL,NULL,ms<0 ? NULL : &timeout);
    fds[0].revents = count > 0 ? POLLIN : 0;
    return count;
}
