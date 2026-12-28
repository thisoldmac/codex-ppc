// Leopard's proc_listpids returns bytes. The newer wrappers count PIDs.
#include <sys/types.h>
#include <libproc.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>

static int list(int kind, int id, pid_t *out, int bytes) {
    if (!out || bytes < sizeof(pid_t)) { errno = EINVAL; return -1; }
    int n = proc_listpids(kind, id, out, bytes);
    if (n <= 0) return n;
    return n / sizeof(pid_t);
}
int proc_listpgrppids(int group, void *out, int bytes) {
    return list(PROC_PGRP_ONLY, group, out, bytes);
}
int proc_listchildpids(int parent, void *out, int bytes) {
    if (!out || bytes < sizeof(pid_t)) { errno = EINVAL; return -1; }
    pid_t *all = NULL;
    int cap = 256, count;
    for (;;) {
        if (cap > INT_MAX / (2 * sizeof(pid_t))) { free(all); errno=EOVERFLOW; return -1; }
        pid_t *more = realloc(all, cap * sizeof(pid_t));
        if (!more) { free(all); return -1; }
        all = more;
        count = list(PROC_ALL_PIDS, 0, all, cap * sizeof(pid_t));
        if (count < cap) break;
        cap *= 2;
    }
    int found = 0;
    for (int i = 0; i < count && found < bytes / sizeof(pid_t); i++) {
        struct proc_bsdinfo info;
        if (all[i] > 0 && proc_pidinfo(all[i], PROC_PIDTBSDINFO, 0, &info, sizeof(info)) == sizeof(info)
                && info.pbi_ppid == parent && info.pbi_pid == all[i])
            ((pid_t *)out)[found++] = all[i];
    }
    free(all);
    return count < 0 ? -1 : found;
}
#ifdef TEST_PROCESS
#include <unistd.h>
#include <stdio.h>
#include <sys/wait.h>
#include <assert.h>
int main(void) {
    int fd[2]; assert(pipe(fd)==0);
    pid_t child=fork(); assert(child>=0);
    if (!child) { char c; close(fd[1]); read(fd[0],&c,1); _exit(0); }
    close(fd[0]);
    pid_t ids[64];
    int n=proc_listchildpids(getpid(),ids,sizeof(ids));
    close(fd[1]); waitpid(child,NULL,0);
    assert(n==1 && ids[0]==child);
    n=proc_listpgrppids(getpgrp(),ids,sizeof(ids));
    for(int i=0;i<n;i++) if(ids[i]==getpid()){puts("PID checks passed");return 0;}
    return 1;
}
#endif
