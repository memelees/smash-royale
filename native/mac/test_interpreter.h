/* SPDX-License-Identifier: GPL-3.0-or-later
 * Stand-ins for the engine, so that tests can run the PowerPC interpreter and
 * the native-call adapters on their own. Included by test_native_*.py. */
#include "gw.h"
#include "gw_ppc.h"
#include "gw_mex_ftfunction.h"
#include "m3d_native_calls.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#undef memcpy
#undef memset
#undef memcmp

void gw_log(const char* format, ...)
{
    va_list ap; va_start(ap, format); vfprintf(stderr, format, ap); va_end(ap);
    fputc('\n', stderr);
}
void gw_panic(const char* format, ...)
{
    va_list ap; va_start(ap, format); vfprintf(stderr, format, ap); va_end(ap);
    fputc('\n', stderr); exit(2);
}
void gw_prof_begin(unsigned a, unsigned b) { (void)a; (void)b; }
void gw_prof_end(void) {}
void gw_prof_counter_detail(unsigned a, unsigned b, double v) { (void)a; (void)b; (void)v; }
int gw_Geno_DefinePPCProbe(uint32_t argument) { (void)argument; return 0; }
uint32_t gw_mex_bridge_lookup(uint32_t address, int* kind) { (void)address; if (kind) *kind=0; return 0; }
uint32_t gw_mex_bridge_guest_data(uint32_t address) { (void)address; return 0; }
int gw_mex_bridge_is_native_data(uint32_t address, uint32_t size) { (void)address; (void)size; return 0; }
void GXCmd1u8(unsigned char value) { (void)value; gw_panic("GX FIFO requires the in-game renderer adapter"); }
void GXCmd1u16(unsigned short value) { (void)value; gw_panic("GX FIFO requires the in-game renderer adapter"); }
void GXCmd1u32(unsigned value) { (void)value; gw_panic("GX FIFO requires the in-game renderer adapter"); }

void* gw_DVDReadFileAlloc(const char* path, uint32_t* size)
{
    FILE* file = fopen(path, "rb");
    void* buffer;
    long length;
    if (!file) return NULL;
    fseek(file, 0, SEEK_END); length=ftell(file); rewind(file);
    if (length <= 0 || length > 16*1024*1024) { fclose(file); return NULL; }
    buffer=malloc(length);
    if (!buffer || fread(buffer, 1, length, file) != (size_t)length) { free(buffer); fclose(file); return NULL; }
    fclose(file); *size=(uint32_t)length; return buffer;
}

static gw_ppc_native_fn resolve(uint32_t address, void* context, gw_ppc_sig* signature)
{
    (void)context; (void)signature;
    gw_panic("M3D BRIDGE unsupported native call 0x%08x", address);
    return NULL;
}

struct NativeValue { float value; void* owner; };
static void bump_native_value(struct NativeValue* value) { value->value+=1; }
