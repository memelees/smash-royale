"""Exercise the production DVD callbacks used by native menu preloading."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from native_compatibility import ROOT


@unittest.skipUnless(shutil.which('clang++'), 'clang++ required')
class NativeStageMount(unittest.TestCase):
    def test_menu_preload_and_synchronous_reads_share_both_converted_stages(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root/'aurora').mkdir()
            (root/'aurora/dvd.h').write_text('''
#include <cstdint>
#include <cstddef>
using s32=int32_t;
struct AuroraOverlayFile {const char* fileName;void* userData;size_t size;};
struct AuroraOverlayCallbacks {
 void* (*open)(void*);void (*close)(void*);
 int64_t (*read)(void*,uint8_t*,size_t);int64_t (*seek)(void*,int64_t,int32_t);
};
void aurora_dvd_overlay_callbacks(const AuroraOverlayCallbacks*);
void aurora_dvd_overlay_files(const AuroraOverlayFile*,size_t,s32*);
''')
            source = root/'check.cpp'
            source.write_text('''
#include <cassert>
#include <map>
#include <fstream>
''' + '#include "' + str(ROOT/'native/mac/m3d_audio.cpp') + '"\n' + '''
static AuroraOverlayCallbacks cb;
static std::map<std::string,std::string> loaded;
void aurora_dvd_overlay_callbacks(const AuroraOverlayCallbacks* c){cb=*c;}
void aurora_dvd_overlay_files(const AuroraOverlayFile* fs,size_t n,s32* ids){
 for(size_t i=0;i<n;i++){
  auto& f=fs[i];void* h=cb.open(f.userData);assert(h);
  std::vector<uint8_t> bytes(f.size);assert(cb.read(h,bytes.data(),bytes.size())==(int64_t)bytes.size());
  assert(cb.seek(h,0,SEEK_SET)==0);uint8_t first;assert(cb.read(h,&first,1)==1&&first==bytes[0]);cb.close(h);
  loaded[f.fileName]=std::string(bytes.begin(),bytes.end());ids[i]=i;
 }
}
int main(int argc,char**argv){
 assert(argc==2);setenv("MELEE3D_NATIVE_AKANEIA","1",1);setenv("MELEE_FILES_DIR",argv[1],1);
 std::filesystem::create_directory(std::filesystem::path(argv[1])/"audio");
 for(const char* name:{"GrOt.dat","GrOt.usd","GrCs.dat","GrCs.usd","audio/fighter.ssm"})
  std::ofstream(std::filesystem::path(argv[1])/name)<<name;
 setenv("MELEE3D_NATIVE_ONETT_OVERLAY","onett",1);setenv("MELEE3D_NATIVE_CASTLE_OVERLAY","castle",1);
 assert(m3d_audio_mount());assert(loaded.size()==5);
 for(const char* name:{"GrOt.dat","GrOt.usd","GrCs.dat","GrCs.usd"})assert(loaded[std::string("/")+name]==name);
 loaded.clear();unsetenv("MELEE3D_NATIVE_ONETT_OVERLAY");assert(m3d_audio_mount());
 assert(loaded.size()==3&&loaded.count("/GrCs.dat")&&loaded.count("/GrCs.usd")&&!loaded.count("/GrOt.dat"));
 loaded.clear();setenv("MELEE3D_NATIVE_CASTLE_OVERLAY","",1);assert(m3d_audio_mount());assert(loaded.size()==1);
}
''')
            binary = root/'check'
            subprocess.run(['clang++','-std=c++17','-fsanitize=address,undefined',
                            '-I'+str(root),str(source),'-o',str(binary)],check=True,capture_output=True)
            subprocess.run([str(binary),str(root)],check=True,capture_output=True)


if __name__ == '__main__':
    unittest.main()
