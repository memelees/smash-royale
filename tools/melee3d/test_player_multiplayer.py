"""Rooms: who may join, what an invitation must hold, and how the engine is started for one."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import player_lobby
import player_multiplayer as multi
from native_lineup import PLAYERS
from player_multiplayer import compatibility, create, validate

SAME = patch('player_multiplayer.local_identity', return_value={'build': 'example'})


class InvitationTests(unittest.TestCase):
    def setUp(self):
        SAME.start()
        self.addCleanup(SAME.stop)

    def test_any_changed_rule_or_player_needs_a_new_signature(self):
        invitation = create(2, 32, ('sonic', 'link'), frames=120)
        validate(invitation)
        for change in (lambda i: i['names'].__setitem__(1, 'Buddy'), lambda i: i.update(items='off')):
            change(invitation)
            with self.assertRaises(ValueError):
                validate(invitation)
            invitation['compatibility'] = compatibility(invitation)
            validate(invitation)

    def test_a_signed_invitation_still_has_to_make_sense(self):
        for key, value in (('lineup', lambda i: [i['lineup'][1]] * 2 + i['lineup'][2:]), ('mode', lambda i: 'unknown'), ('humans', lambda i: 40),
                           ('key', lambda i: 'ab'), ('delay', lambda i: 99), ('seconds', lambda i: -1), ('characters', lambda i: ['sonic', 'nobody'])):
            invitation = create(2, 32, ('sonic', 'link'), frames=120)
            invitation[key] = value(invitation)
            with self.subTest(key), self.assertRaises(ValueError):
                invitation['compatibility'] = compatibility(invitation)
                validate(invitation)

    def test_32_people_can_each_bring_another_fighter(self):
        invitation = create(32, 32, [name for name, _, _ in PLAYERS[:32]], frames=120)
        validate(invitation)
        self.assertEqual(len(set(invitation['lineup'])), 32)

    def test_a_different_game_cannot_join(self):
        invitation = create(2, 32, ('sonic', 'link'), frames=120)
        with patch('player_multiplayer.local_identity', return_value={'build': 'another'}), self.assertRaisesRegex(ValueError, 'different build'):
            validate(invitation)


class RoomTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.engine = self.root / 'melee'
        self.engine.write_bytes(b'the same engine')

    def installation(self, number):
        folder = self.root / str(number)
        folder.mkdir()
        (folder / 'player-install.json').write_text(json.dumps(dict(melee_sha256='same disc', files={
            'akaneia/files/PlSn.dat': 'same character', 'sunshine/native-preview/delfino.dlc': 'same map',
            'sunshine/source.json': f'a path on computer {number}', 'sunshine/delfino_plaza.wav': f'its own recording {number}'})))
        return folder

    def test_paths_and_locally_made_music_do_not_split_rooms(self):
        identities = []
        for number in range(2):
            with patch.object(multi, 'INSTALLATION', self.installation(number)), patch.object(multi, 'EXECUTABLE', self.engine):
                identities.append(multi.local_identity())
        self.assertEqual(*identities)

    def test_this_computers_graphics_mode_and_shaders_are_used_in_rooms_too(self):
        with SAME:
            invitation = create(2, 32, ('sonic', 'link'), frames=120)
        options = {'MELEE_BACKEND': 'd3d11', 'MELEE_CACHE_DIR': str(self.root / 'prepared')}
        with patch.object(multi, 'INSTALLATION', self.installation(0)), patch.object(multi, 'EXECUTABLE', self.engine), \
                patch.object(multi, 'DISC', self.root / 'melee.iso'), patch.object(multi, 'WORK', self.root / 'rooms'), \
                patch('player_multiplayer.subprocess.Popen') as started, patch.dict(os.environ, MELEE3D_LEFTOVER='1', MELEE_BACKEND='null'):
            for given in (options, None):
                multi.launch(invitation, 1, '192.0.2.7', 41032, self.root / 'seat', self.root / 'files', options=given)[1].close()
        chosen, default = (call.kwargs['env'] for call in started.call_args_list)
        self.assertEqual({key: chosen[key] for key in options}, options)
        self.assertNotIn('MELEE3D_LEFTOVER', chosen)
        self.assertNotEqual(default.get('MELEE_BACKEND'), 'null')
        self.assertIn('caches', default['MELEE_CACHE_DIR'])
        self.assertEqual((chosen['MELEE3D_ROOM'], chosen['MELEE3D_ROOM_SEAT'], chosen['MELEE3D_ROOM_HUMANS']), ('192.0.2.7:41032', '1', '2'))


class DiskTests(unittest.TestCase):
    def test_matches_share_the_music_and_only_recent_ones_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'music.wav').write_bytes(b'music')
            for number in range(9):
                match = root / f'matches/{1000 + number}-ab/player-0'
                match.mkdir(parents=True)
                multi.share_file(root / 'music.wav', match / 'music.wav')
            self.assertEqual((root / 'music.wav').stat().st_nlink, 10)
            multi.tidy_matches(root / 'matches', 4)
            self.assertEqual(sorted(p.name for p in (root / 'matches').iterdir()), ['1005-ab', '1006-ab', '1007-ab', '1008-ab'])
            self.assertEqual((root / 'music.wav').read_bytes(), b'music')
            multi.tidy_matches(root / 'nothing yet')


class AddressTests(unittest.TestCase):
    def test_the_usual_address_comes_first_and_useless_ones_are_left_out(self):
        found = '\tinet 127.0.0.1 netmask\n\tinet 192.168.1.5 netmask\n\tinet 169.254.3.4 netmask\n\tinet 100.64.0.9 --> 100.64.0.9\n'
        with patch('player_lobby.local_address', return_value='192.168.1.5'), patch('player_lobby.sys.platform', 'darwin'), \
                patch('player_lobby.subprocess.run') as listing:
            listing.return_value.stdout = found
            self.assertEqual(player_lobby.addresses(), ['192.168.1.5', '100.64.0.9'])
            listing.side_effect = OSError
            self.assertEqual(player_lobby.addresses(), ['192.168.1.5'])
        with patch('player_lobby.local_address', return_value='127.0.0.1'), patch('player_lobby.sys.platform', 'win32'), \
                patch('player_lobby.socket.gethostbyname_ex', return_value=('pc', [], ['127.0.0.1'])):
            self.assertEqual(player_lobby.addresses(), ['127.0.0.1'])


if __name__ == '__main__':
    unittest.main()
