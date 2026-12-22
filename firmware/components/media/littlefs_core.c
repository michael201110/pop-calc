// Compile the pinned core as C99, not as C++. Retained BSD-3-Clause notices:
// third_party/littlefs/LICENSE.md. This is the sole core compilation.
#define LFS_NO_MALLOC
#define LFS_NO_DEBUG
#define LFS_NO_WARN
#define LFS_NO_ERROR
#include "third_party/littlefs/lfs.c"
#include "third_party/littlefs/lfs_util.c"
