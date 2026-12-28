#include <sys/types.h>
#include <sys/acl.h>
#include <stdint.h>
#include <errno.h>

int acl_get_permset_mask_np(acl_entry_t entry, uint64_t *mask) {
    static const acl_perm_t perms[] = {
        ACL_READ_DATA, ACL_WRITE_DATA, ACL_EXECUTE, ACL_DELETE, ACL_APPEND_DATA,
        ACL_DELETE_CHILD, ACL_READ_ATTRIBUTES, ACL_WRITE_ATTRIBUTES,
        ACL_READ_EXTATTRIBUTES, ACL_WRITE_EXTATTRIBUTES, ACL_READ_SECURITY,
        ACL_WRITE_SECURITY, ACL_CHANGE_OWNER
    };
    acl_permset_t set;
    if (!mask) { errno = EINVAL; return -1; }
    if (acl_get_permset(entry, &set)) return -1;
    uint64_t result = 0;
    for (size_t i=0;i<sizeof(perms)/sizeof(perms[0]);i++) {
        int present=acl_get_perm_np(set, perms[i]);
        if (present<0) return -1;
        if (present) result |= perms[i];
    }
    *mask=result;
    return 0;
}
#ifdef TEST_PERMISSIONS
#include <assert.h>
#include <stdio.h>
int main(void) {
    acl_t acl=acl_init(1);
    acl_entry_t entry;
    acl_permset_t set;
    uint64_t mask;
    assert(acl && !acl_create_entry(&acl,&entry));
    assert(!acl_get_permset(entry,&set) && !acl_clear_perms(set));
    assert(!acl_add_perm(set,ACL_READ_DATA));
    assert(!acl_get_permset_mask_np(entry,&mask) && mask==ACL_READ_DATA);
    assert(!acl_add_perm(set,ACL_DELETE));
    assert(!acl_get_permset_mask_np(entry,&mask) && mask==(ACL_READ_DATA|ACL_DELETE));
    acl_free(acl);
    puts("ACL checks passed");
}
#endif
