"""Compile the exact surface rules shared by floor rays and the render cutaway."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
class SurfaceRules(unittest.TestCase):
 @unittest.skipUnless(shutil.which('cc'), 'a C compiler is required')
 def test_steep_walls_and_supporting_surfaces(self):
  with tempfile.TemporaryDirectory() as folder:
   source=Path(folder)/'surface.c';binary=Path(folder)/'surface'
   source.write_text('''#include "m3d_surface.h"
#include <assert.h>
int main(void){
 assert(m3d_surface_kind(1)==0);assert(m3d_surface_kind(.64f)==0);
 assert(m3d_surface_kind(.63f)==2);assert(m3d_surface_kind(0)==2);
 assert(m3d_surface_kind(-.1f)==2);assert(m3d_surface_kind(-.63f)==2);
 assert(m3d_surface_kind(-.64f)==1);assert(m3d_surface_kind(-1)==1);
 /* Pavement, landings, slopes, rooftops at the player's feet stay opaque. */
 assert(m3d_surface_support(1,24,24));assert(m3d_surface_support(1,24,24.9f));
 assert(m3d_surface_support(.7f,20,24));assert(m3d_surface_support(1,70,70));
 assert(!m3d_surface_support(0,24,24));
 /* A roof above the player can still be cut away. */
 assert(!m3d_surface_support(1,70,24));
 assert(m3d_surface_support(-1,24,24)); /* stabilized pre-landing floor */
 assert(!m3d_surface_support(-1,70,24)); /* foreground roof still fades */
 assert(!m3d_surface_support(1,26,24)); /* low object cap is not pavement */return 0;}
''')
   subprocess.run(['cc','-std=c11','-I',str(ROOT/'native/mac/world'),str(source),'-o',str(binary)],check=True,capture_output=True)
   subprocess.run([str(binary)],check=True)
