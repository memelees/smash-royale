"""Recognising what a player drops on setup. Every disc here is a few synthetic kilobytes."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

import player_discs as discs
from player_discs import Disc, DiscProblem, choose, identify, open_plain, space_needed, survey, unpack

SEVEN_ZIP = shutil.which('7zz') or shutil.which('7za') or shutil.which('7z')


def header(code=b'GALE01', revision=2, title=b'Super Smash Bros Melee', magic=discs.GAMECUBE, extra=b''):
    data = bytearray(0x440)
    data[:6], data[7], data[0x1c:0x20] = code, revision, magic if magic == discs.GAMECUBE else bytes(4)
    if magic == discs.WII:
        data[0x18:0x1c] = magic
    data[0x20:0x20 + len(title)] = title
    data[0x200:0x200 + len(extra)] = extra
    return bytes(data)


MELEE = header()
SUNSHINE = header(b'GMSE01', 0, b'Super Mario Sunshine')


def stored_as(kind, start):
    """The beginning of a disc image in each format Dolphin can write."""
    if kind in ('rvz', 'wia'):
        return kind.upper().encode() + b'\x01' + bytes(0x54) + start[:0x80] + bytes(0x400)
    if kind == 'ciso':
        return b'CISO' + bytes(0x7ffc) + start
    if kind == 'tgc':
        return bytes.fromhex('ae0f38a2') + bytes(4) + struct.pack('>I', 0x8000) + bytes(0x8000 - 12) + start
    if kind == 'wbfs':
        return b'WBFS' + bytes(0x1fc) + start
    if kind in ('gcz', 'gcz-plain'):
        block = zlib.compress(start) if kind == 'gcz' else start
        flag = 0 if kind == 'gcz' else 1 << 63
        return struct.pack('<IIQQII', 0xB10BC001, 0, len(block), 0x4000, 0x4000, 2) + struct.pack('<2Q', flag, len(block)) + bytes(8) + block
    return start


class DiscTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.full = patch('player_discs.DISC_SIZE', 0x440)
        self.full.start()
        self.addCleanup(patch.stopall)

    def put(self, name, data=MELEE):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def zipped(self, name, **members):
        path = self.root / name
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
            for member, data in members.items():
                archive.writestr(member.replace('__', '/').replace('_iso', '.iso').replace('_txt', '.txt').replace('_zip', '.zip'), data)
        return path

    def refused(self, path, message):
        with self.assertRaisesRegex(DiscProblem, message):
            identify(path)

    # What works

    def test_both_games_are_recognised_by_content_in_every_format(self):
        for kind in ('iso', 'rvz', 'wia', 'gcz', 'gcz-plain', 'ciso', 'tgc', 'wbfs'):
            for game, start in (('melee', MELEE), ('sunshine', SUNSHINE)):
                with self.subTest(kind=kind, game=game):
                    found, = identify(self.put('a file with any name', stored_as(kind, start)))
                    self.assertEqual((found.game, found.format), (game, kind.removesuffix('-plain')))

    def test_discs_inside_archives_are_found_and_read_without_unpacking(self):
        path = self.zipped('Games.zip', Melee_iso=MELEE + b'melee', Mario__Sunshine_iso=SUNSHINE + b'mario', readme_txt=b'hello')
        found = {disc.game: disc for disc in identify(path)}
        self.assertEqual({game: disc.member for game, disc in found.items()}, {'melee': 'Melee.iso', 'sunshine': 'Mario/Sunshine.iso'})
        with open_plain(found['sunshine']) as stream:
            self.assertEqual(stream.read(), SUNSHINE + b'mario')
        self.assertEqual(choose(path, 'melee').name, 'Melee.iso')

    @unittest.skipUnless(SEVEN_ZIP, '7-Zip is not installed')
    def test_seven_zip_archives_and_their_names_in_any_language(self):
        member = self.put('ゲーム Épreuve/Sunshine ~ ディスク.iso', SUNSHINE + b'mario')
        archive = self.root / '圧縮 Épreuve.zip'  # The name says zip, the content decides.
        subprocess.run([SEVEN_ZIP, 'a', '-t7z', str(archive), str(member.parent.name)], cwd=self.root, check=True, stdout=subprocess.DEVNULL)
        found, = identify(archive)
        self.assertEqual((found.game, found.archive, found.name), ('sunshine', '7z', member.name))
        with open_plain(found) as stream:
            self.assertEqual(stream.read(), member.read_bytes())
        locked = self.root / 'locked.7z'
        subprocess.run([SEVEN_ZIP, 'a', '-psecret', '-mhe=off', str(locked), str(member)], check=True, stdout=subprocess.DEVNULL)
        self.refused(locked, 'needs a password')
        self.refused(self.put('broken.7z', archive.read_bytes()[:40]), 'damaged or incomplete')

    def test_a_whole_folder_can_be_dropped(self):
        self.put('Games/GameCube/Melee.rvz', stored_as('rvz', MELEE))
        plain = self.put('Games/GameCube/Melee copy.iso')
        self.put('Games/Sunshine.gcm', SUNSHINE)
        self.put('Games/notes.txt', b'notes')
        self.put('Games/broken.iso', b'not a disc')
        self.put('Games/.hidden/Melee.iso')
        report = survey([self.root / 'Games'])
        self.assertEqual(report['problems'], [])
        # The plain copy needs no unpacking, so it wins over the compressed one.
        self.assertEqual(report['discs']['melee']['path'], str(plain))
        self.assertEqual(report['discs']['sunshine']['title'], 'Super Mario Sunshine')
        (self.root / 'Empty').mkdir()
        self.assertEqual(survey([self.root / 'Empty'])['problems'][0]['message'], 'No usable copy of Melee or Sunshine in “Empty”.')

    def test_good_and_bad_files_can_be_dropped_together(self):
        report = survey([self.put('Melee.iso'), self.put('Wind Waker.iso', header(b'GZLE01', 0, b'The Wind Waker')), self.root / 'gone.iso'])
        self.assertEqual(set(report['discs']), {'melee'})
        self.assertEqual([(p['name'], p['message'][:40]) for p in report['problems']],
                         [('Wind Waker.iso', '“The Wind Waker” isn’t Melee or Sunshine'), ('gone.iso', 'This file can’t be read. If it’s on an e')])

    # What doesn't, and what the player is told

    def test_wrong_versions_say_what_is_needed(self):
        for start, message in ((header(b'GALP01'), 'European version of Super Smash Bros. Melee. Smash Royale needs the USA version 1.02'),
                               (header(b'GALJ01'), 'Japanese version'), (header(b'GMSJ01', 0), 'Japanese version of Super Mario Sunshine'),
                               (header(revision=0), 'version 1.00 of Super Smash Bros. Melee.*Rev 2'), (header(revision=1), 'version 1.01'),
                               (header(b'GMSE01', 1), 'later version of Super Mario Sunshine'), (header(b'GALE66'), 'modified copy'),
                               (header(b'RSBE01', 0, b'Smash Bros Brawl', discs.WII), '“Smash Bros Brawl” is a Wii game'),
                               (header(extra=b'NKIT'), 'shrunk with NKit'), (b'hello', 'isn’t a GameCube disc image'), (b'', 'isn’t a GameCube disc image')):
            with self.subTest(message):
                self.refused(self.put('disc.iso', start), message)
        # Sunshine is read file by file, so an NKit copy of it is fine.
        self.assertEqual(identify(self.put('disc.iso', header(b'GMSE01', 0, extra=b'NKIT')))[0].game, 'sunshine')

    def test_half_copied_melee_is_noticed(self):
        with patch('player_discs.DISC_SIZE', 1459978240):
            self.refused(self.put('Melee.iso'), r'incomplete: 0.00 GB of 1.46 GB')

    def test_archives_without_a_usable_disc_say_why(self):
        for path, message in ((self.zipped('a.zip', readme_txt=b'x'), 'no disc image inside'), (self.zipped('b.zip', inner_zip=b'x'), 'another archive inside'),
                              (self.zipped('c.zip', Other_iso=header(b'GZLE01', 0, b'Wind Waker')), 'isn’t Melee or Sunshine'),
                              (self.put('d.zip', b'PK\x03\x04 damaged'), 'damaged or uses an unusual format'), (self.put('e.rar', b'Rar!\x1a\x07'), 'can’t open .rar')):
            with self.subTest(message):
                self.refused(path, message)
        self.assertEqual(len(identify(self.zipped('f.zip', __MACOSX__Melee_iso=b'x', Melee_iso=MELEE))), 1)

    def test_the_other_game_in_a_slot_is_named(self):
        with self.assertRaisesRegex(DiscProblem, 'This is Super Mario Sunshine, not Super Smash Bros. Melee'):
            choose(self.put('Sunshine.iso', SUNSHINE), 'melee')

    # Unpacking

    def test_unpacking_reads_the_players_file_and_nothing_else(self):
        path = self.zipped('Games.zip', Melee_iso=MELEE + b'x' * 5000)
        before, work = path.read_bytes(), self.root / 'work'
        work.mkdir()
        seen = []
        result = unpack(identify(path)[0], work, progress=seen.append)
        self.assertEqual(result.read_bytes(), MELEE + b'x' * 5000)
        self.assertEqual(result.parent, work)
        self.assertEqual(seen[-1], 1)
        self.assertEqual(path.read_bytes(), before)
        plain = self.put('Melee.iso')
        self.assertEqual(unpack(identify(plain)[0], work), plain)

    @unittest.skipIf(os.name == 'nt', 'uses a shell script')
    def test_converter_problems_become_plain_words(self):
        source = identify(self.put('Melee.rvz', stored_as('rvz', MELEE)))[0]
        engine = self.put('engine')
        engine.chmod(0o700)
        script = '#!/bin/sh\necho "M3D DISC PROGRESS 50"\n{}\n'
        for ending, kind, message in (('exit 3', DiscProblem, '“Melee.rvz” is damaged or incomplete'), ('exit 4', DiscProblem, 'enough free space'),
                                      ('exit 9', RuntimeError, 'code 9'), ('exit 0', RuntimeError, 'code 0')):
            engine.write_text(script.format(ending))
            with patch('builtins.print'), self.assertRaisesRegex(kind, message):
                unpack(source, self.root, engine)
        engine.write_text(script.format('cp "$2" "$3"; echo "M3D DISC DONE"'))
        seen = []
        with patch('builtins.print'):
            result = unpack(source, self.root, engine, seen.append)
        self.assertEqual((result.name, seen), ('melee-disc.iso', [.5]))

    def test_space_for_compressed_discs_is_counted(self):
        plain, packed, zipped = Disc('melee', 'a', 'iso', size=9), Disc('melee', 'a', 'rvz', size=9), Disc('melee', 'a', 'rvz', 'zip', 'a', 9)
        self.assertEqual([space_needed([disc]) for disc in (plain, packed, zipped)], [0, 0x440, 0x440 + 9])


if __name__ == '__main__':
    unittest.main()
