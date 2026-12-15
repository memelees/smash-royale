"""Adapt the bundled m-ex module runtime (native/gd-runtime) to 64-bit hosts.

native/gd-runtime holds unmodified files from GurekamDhillon/melee (pc-port
branch, revision f5662df14c3534652b68bca94e5e0d35e2a24962), GPL-2.0-or-later.
The adapted copies are written into the build folder and keep that licence;
the adapters in native/mac are GPL-3.0-or-later.
"""
from pathlib import Path

from native_compatibility import ROOT, stage_module


def prepare_bridge(destination):
    source = ROOT / "native/gd-runtime"
    out = Path(destination)
    out.mkdir(parents=True, exist_ok=True)

    def write(name, text):
        """Keep timestamps of unchanged files so builds stay incremental."""
        path = out / name
        if not path.is_file() or path.read_text() != text:
            path.write_text(text)

    for name in ("gw_mex_bridge.h", "gw_mex_ftfunction.h", "gw_test.h", "gw_profiler.h"):
        stage_module(source / name, out / name)
    header = (source / "gw.h").read_text()
    seam = "/* ---- byte-swapped access to game memory"
    header = header.replace(seam, '#include "m3d_guest_memory.h"\n#undef memcpy\n#undef memset\n#undef memcmp\n#define memcpy m3d_guest_memcpy\n'
                            '#define memset m3d_guest_memset\n#define memcmp m3d_guest_memcmp\n\n' + seam)
    header = header.replace("return *(const uint8_t *)p;", "uint8_t v; memcpy(&v,p,1); return v;")
    header = header.replace("*(uint8_t *)p = v;", "memcpy(p,&v,1);")
    write("gw.h", header)
    vm = (source / "gw_ppc.c").read_text()
    # An upstream register hexdump may cross one of our deliberately sparse
    # object views and fail itself. Preserve the actual fault before dumping.
    fault='    gw_ppc_dump_state(m, ip);\n    gw_panic("ppc: guest access violation'
    if vm.count(fault)!=1:raise ValueError('Unexpected interpreter access-fault seam')
    vm=vm.replace(fault,'    gw_log("ppc: original access fault ip=0x%08X ea=0x%08X",ip,ea);\n'+fault)
    vm = vm.split("/* ---- end-to-end test ")[0]
    before = "sp = gw_ppc_host_args_in(&hb, guest_fn, a, na, sp, (uint32_t) (uintptr_t) &saved);"
    if vm.count(before) != 1:
        raise ValueError("Unexpected interpreter host-stack seam")
    vm = vm.replace(before, "/* DELFINO: callers pass explicit guest handles, never native stack addresses. */\n"
                    "    memset(&hb, 0, sizeof hb);")
    # A few original command-grab helpers retain their body behind a spatial
    # adapter. Internal direct/conditional/indirect calls must honor the same
    # exact typed registry as callbacks arriving from the native engine.
    branch = "if (gw_ppc_in_blob(m, target)) {"
    if vm.count(branch) != 3:
        raise ValueError("Unexpected interpreter branch dispatch seams")
    vm = vm.replace(branch, "if (gw_ppc_in_blob(m, target) && !m3d_native_is_bound(target)) {")
    vm = vm.replace('#include "gw_ppc.h"', '#include "gw_ppc.h"\n#include "m3d_native_calls.h"')
    seam = "static void gw_ppc_bridge_call(gw_ppc_machine *m, uint32_t guest_addr) {"
    if vm.count(seam) != 1:
        raise ValueError("Unexpected interpreter native-call seam")
    vm = vm.replace(seam, seam + "\n    if (m3d_native_invoke(guest_addr, &m->cpu)) return; // DELFINO: typed host ABI")
    # A spatial adapter can re-enter an original move initializer with its
    # real floating-point arguments. Keep arguments local to each invocation;
    # the interpreter's existing full-machine save still owns reentrancy.
    signature = ("uint32_t gw_ppc_call_profile_body(uint32_t guest_fn, const uint32_t *gpr_args, int nargs, uint32_t rtoc,\n"
                 "                     uint32_t sp)")
    if vm.count(signature) != 2:
        raise ValueError('Unexpected interpreter typed-entry seam')
    typed_signature = signature[:-1] + ', const float *fpr_args, int nfargs)'
    vm = vm.replace(signature, typed_signature)
    invocation = 'gw_ppc_call_profile_body(guest_fn, gpr_args, nargs, rtoc, sp)'
    if vm.count(invocation) != 1:
        raise ValueError('Unexpected interpreter ordinary-entry call')
    vm = vm.replace(invocation, invocation[:-1] + ', NULL, 0)')
    initialize = '    c->gpr[1] = sp;'
    if vm.count(initialize) != 1:
        raise ValueError('Unexpected interpreter floating register setup')
    vm = vm.replace(initialize,
                    '    if (nfargs < 0 || nfargs > 8 || (nfargs && !fpr_args))\n'
                    '        gw_panic("Invalid explicit floating-point entry arguments");\n'
                    '    for (i = 0; i < nfargs; ++i) c->fpr[1 + i].d = fpr_args[i];\n' + initialize)
    vm += ('\nuint32_t gw_ppc_call_f32(uint32_t guest_fn, const uint32_t *gpr_args, int nargs,\n'
           '                         const float *fpr_args, int nfargs, uint32_t rtoc, uint32_t sp) {\n'
           '    return gw_ppc_call_profile_body(guest_fn, gpr_args, nargs, rtoc, sp, fpr_args, nfargs);\n'
           '}\n')
    header_end = '#ifdef __cplusplus\n}\n#endif\n#endif /* GW_PPC_H */'
    header = (source / "gw_ppc.h").read_text()
    if header.count(header_end) != 1:
        raise ValueError('Unexpected interpreter typed-entry declaration seam')
    write("gw_ppc.h", header.replace(header_end,
                         'uint32_t gw_ppc_call_f32(uint32_t guest_fn, const uint32_t *gpr_args, int nargs,\n'
                         '                         const float *fpr_args, int nfargs, uint32_t rtoc, uint32_t sp);\n\n' + header_end))
    # x86 extended signatures pack doubles/aggregates into stack words. They
    # must receive typed adapters before being admitted on Apple Silicon.
    vm = vm.replace("if (sig.ext != NULL) {", 'if (sig.ext != NULL) {\n'
                    '        gw_panic("native Mac bridge requires a typed extended-signature adapter");')
    seam="    if (sig.ext != NULL) {"
    vm=vm.replace(seam,'    if (sig.ext || sig.float_args || sig.ret_float)\n'
                  '        gw_panic("Native floating/extended call must use the typed registry");\n'+seam)
    vm += "\nuint32_t m3d_ppc_pc(void) { return gw_ppc_m.cpu.pc ? gw_ppc_m.cpu.pc-4 : 0; }\n"
    write("gw_ppc.c", vm)
    loader = (source / "gw_mex_ftfunction.c").read_text().split("/* ---- tests")[0]
    # Keep the complete loader, remove only its executable test registry.
    if "void gw_ftfunction_tests_register" in loader:
        marker = loader.find("/* ----", loader.find("void gw_ftfunction_free"))
        if marker < 0:
            raise ValueError("Unexpected loader test boundary")
        loader = loader[:marker]
    write("gw_mex_ftfunction.c", loader)
    for name in ("m3d_guest_memory.h", "m3d_guest_memory.c", "m3d_native_calls.h", "m3d_native_calls.c", "m3d_vm.h", "m3d_vm.c", "m3d_scene_pool.h"):
        stage_module(ROOT / "native/mac" / name, out / name)
    stage_module(source / "LICENSE", out / "UPSTREAM-LICENSE")
    return out

