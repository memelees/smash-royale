from pathlib import Path
import secrets
import socket
import struct
import threading
import unittest

from player_room import Room, Timeline, read_exact, sealed, tag, unseal

ROOT = Path(__file__).resolve().parents[2]


class RoomProtocolTests(unittest.TestCase):
    def test_full_roster_waits_for_every_human_and_preserves_seats(self):
        timeline = Timeline(32, 4, 3)
        self.assertEqual(len(timeline.ready()), 4)
        for seat in range(31):
            pad = struct.pack('!HbbbbBBHH', 0x100, seat, -seat, 0, 0, 0, 0, seat*100, 0)
            timeline.submit(seat, 0, 123, pad)
        self.assertEqual(timeline.ready(), [])
        timeline.submit(31, 0, 123, struct.pack('!HbbbbBBHH', 0x200, 31, 0, 0, 0, 0, 0, 3100, 0))
        frame, = timeline.ready()
        self.assertEqual(struct.unpack('!IIHH', frame[:12]), (4, (3+4*0x9e3779b9)&0xffffffff, 32, 0))
        self.assertEqual(struct.unpack('!HbbbbBBHH', frame[12+31*12:])[0], 0x200)

    def test_invalid_or_repeated_inputs_and_desync_fail_closed(self):
        for pad in (b'\xff'*12, struct.pack('!HbbbbBBHH', 0, -128, 0, 0, 0, 0, 0, 0, 0)):
            with self.assertRaises(ValueError): Timeline(2, 2, 1).submit(0, 0, 0, pad)
        timeline = Timeline(2, 2, 1)
        timeline.submit(0, 0, 7, bytes(12))
        with self.assertRaises(ValueError): timeline.submit(0, 0, 7, bytes(12))
        with self.assertRaisesRegex(ValueError, 'diverged'): timeline.submit(1, 0, 8, bytes(12))

    def test_round_finish_requires_agreement(self):
        done=bytes(11)+b'\x01'
        timeline=Timeline(2,2,1);timeline.ready()
        timeline.submit(0,0,7,done);timeline.submit(1,0,7,done)
        frame,=timeline.ready()
        self.assertEqual(struct.unpack('!IIHH',frame[:12])[-1],1)
        self.assertTrue(timeline.terminal)
        timeline=Timeline(2,2,1);timeline.ready()
        timeline.submit(0,0,7,done);timeline.submit(1,0,7,bytes(12))
        with self.assertRaisesRegex(ValueError,'disagreed'):timeline.ready()
        with self.assertRaises(ValueError):Timeline(2,2,1).submit(0,0,0,bytes(11)+b'\x02')

    def test_message_tampering_is_rejected(self):
        key = secrets.token_bytes(32)
        packet = sealed(key, b'example')
        self.assertEqual(unseal(key, packet), b'example')
        with self.assertRaises(ValueError): unseal(key, bytes([packet[0]^1])+packet[1:])

    def test_incompatible_client_is_rejected_without_occupying_seat(self):
        key, identity = secrets.token_bytes(32), secrets.token_bytes(32)
        room = Room(('127.0.0.1', 0), 2, key, identity, join_timeout=.3)
        worker = threading.Thread(target=room.run)
        worker.start()
        with socket.create_connection(room.address) as sock:
            challenge = read_exact(sock, 40)
            hello = struct.pack('!HH', 0, 0) + bytes(32)
            sock.sendall(hello + tag(key, challenge+hello, 32))
            self.assertEqual(sock.recv(1), b'')
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(room.result['rejected'], 1)
        self.assertEqual(room.clients, {})

    def test_terminal_frame_drains_the_input_delay_before_closing(self):
        from concurrent.futures import ThreadPoolExecutor
        key,identity=secrets.token_bytes(32),secrets.token_bytes(32)
        room=Room(('127.0.0.1',0),2,key,identity,delay=12,tick_timeout=2)
        thread=threading.Thread(target=room.run);thread.start()
        def peer(seat):
            with socket.create_connection(room.address,timeout=3) as sock:
                challenge=read_exact(sock,40);session=tag(key,challenge,32)
                hello=struct.pack('!HH',seat,0)+identity
                sock.sendall(hello+tag(key,challenge+hello,32))
                unseal(session,read_exact(sock,32))
                for frame in range(100):
                    pad=bytes(11)+bytes([int(frame>=5)])
                    sock.sendall(sealed(session,struct.pack('!II',frame,123)+pad))
                    response=unseal(session,read_exact(sock,12+24+16))
                    received,_,_,done=struct.unpack('!IIHH',response[:12])
                    self.assertEqual(received,frame)
                    if done:return frame
                self.fail('No synchronized completion')
        with ThreadPoolExecutor(max_workers=2) as pool:self.assertEqual(list(pool.map(peer,(0,1))),[17,17])
        thread.join(3);self.assertTrue(room.result['passed'],room.result)
        self.assertEqual(room.result['reason'],'round-complete')

    def test_lagging_player_stops_room_instead_of_inventing_inputs(self):
        key, identity = secrets.token_bytes(32), secrets.token_bytes(32)
        room = Room(('127.0.0.1', 0), 2, key, identity, join_timeout=1, tick_timeout=.15)
        worker = threading.Thread(target=room.run)
        worker.start()
        peers=[]
        try:
            for seat in range(2):
                sock=socket.create_connection(room.address);peers.append(sock)
                hello=struct.pack('!HH', seat, 0)+identity
                sock.sendall(hello+tag(key,read_exact(sock,40)+hello,32))
            worker.join(2)
            self.assertFalse(worker.is_alive())
            self.assertIn('stopped sending', room.result['error'])
            self.assertFalse(room.result['passed'])
        finally:
            for sock in peers:sock.close()


if __name__ == '__main__': unittest.main()
