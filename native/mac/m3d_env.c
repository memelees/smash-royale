/* SPDX-License-Identifier: GPL-3.0-or-later
 * The game reads its switches with getenv, about 1,500 times a frame in a
 * 32-fighter match, and nearly all of them are unset. The C library searches
 * the whole environment each time; on Windows it also takes a lock and
 * measures every entry, and under Wine that was a fifth of each frame.
 *
 * compat.h sends the game's C getenv calls here. The first call for a name
 * copies its value, later calls return the copy. Copies are never freed, so a
 * value another thread is still reading stays valid when the menu changes it.
 * Anything that changes the environment while the game runs goes through
 * pc_setenv. (main.c reads its settings file before anything calls getenv.) */
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
/* compat.h renamed stdlib.h's declaration as well; this file wants the C library's. */
#undef getenv
char* getenv(const char* name);

typedef struct PcEnvEntry {
    struct PcEnvEntry* next;
    char* _Atomic value;
    char name[];
} PcEnvEntry;

static PcEnvEntry* _Atomic env_buckets[512];

static PcEnvEntry* _Atomic* env_bucket(const char* name)
{
    uint32_t hash = 2166136261u;
    for (const unsigned char* c = (const unsigned char*)name; *c; c++)
        hash = (hash ^ *c) * 16777619u;
    return &env_buckets[hash & 511u];
}

static PcEnvEntry* env_find(PcEnvEntry* entry, const char* name)
{
    for (; entry != NULL; entry = entry->next)
        if (strcmp(entry->name, name) == 0) return entry;
    return NULL;
}

static char* env_copy(const char* value)
{
    if (value == NULL) return NULL;
    size_t size = strlen(value) + 1;
    char* copy = malloc(size);
    if (copy != NULL) memcpy(copy, value, size);
    return copy;
}

/* The one entry for name, read from the environment the first time it is
 * asked for. NULL only when memory runs out. */
static PcEnvEntry* env_entry(const char* name)
{
    PcEnvEntry* _Atomic* bucket = env_bucket(name);
    PcEnvEntry* head = atomic_load_explicit(bucket, memory_order_acquire);
    PcEnvEntry* found = env_find(head, name);
    if (found != NULL) return found;
    size_t size = strlen(name) + 1;
    PcEnvEntry* made = malloc(sizeof *made + size);
    if (made == NULL) return NULL;
    memcpy(made->name, name, size);
    const char* value = getenv(name);
    char* copy = env_copy(value);
    if (value != NULL && copy == NULL) {
        free(made);
        return NULL;
    }
    atomic_init(&made->value, copy);
    for (;;) {
        made->next = head;
        if (atomic_compare_exchange_weak_explicit(bucket, &head, made, memory_order_acq_rel,
                                                  memory_order_acquire))
            return made;
        /* Another thread added an entry first, perhaps for this name. */
        found = env_find(head, name);
        if (found != NULL) {
            free(copy);
            free(made);
            return found;
        }
    }
}

char* pc_getenv(const char* name)
{
    if (name == NULL) return NULL;
    PcEnvEntry* entry = env_entry(name);
    return entry != NULL ? atomic_load_explicit(&entry->value, memory_order_acquire) : getenv(name);
}

/* Changes the environment, then the copy. A thread that adds the entry at the
 * same time reads either value, and this store comes after both. */
void pc_setenv(const char* name, const char* value)
{
#ifdef _WIN32
    _putenv_s(name, value);
#else
    setenv(name, value, 1);
#endif
    PcEnvEntry* entry = env_entry(name);
    if (entry != NULL)
        atomic_store_explicit(&entry->value, env_copy(getenv(name)), memory_order_release);
}
