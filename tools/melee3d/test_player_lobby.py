import errno
import time
import unittest
from unittest.mock import patch
from player_lobby import Client,Host,connection_problem,parse_code,player_name

class LobbyTests(unittest.TestCase):
 def test_names_round_trip_without_delimiter_or_control_injection(self):
  for name in ('Bad|name','Bad\nname','A'*17,'100%','🐸'):
   with self.assertRaises(ValueError):player_name(name)
  host=Host({},lambda chars,options:dict(key='a'*64,compatibility='b'*64,delay=4,seed=1,frames=120,names=options['names']),
            'sonic',dict(humans=2,fighters=32),bind='127.0.0.1',advertise='127.0.0.1',nickname='Host')
  client=Client(host.code,{},'link',nickname='Buddy_2')
  try:
   self.wait(lambda:len(host.players)==2);self.assertEqual(host.snapshot()['players'][1]['name'],'Buddy_2')
   client.ready(True);self.wait(lambda:host.players[1]['ready']);host.start()
   self.assertEqual(host.invite['names'],['Host','Buddy_2'])
  finally:client.close();host.close()
 def wait(self,test,seconds=3):
  until=time.monotonic()+seconds
  while time.monotonic()<until:
   if test():return
   time.sleep(.02)
  self.fail('Lobby condition timed out')
 def test_ready_choices_disconnect_and_start(self):
  calls=[]
  def factory(characters,options):
   calls.append(characters)
   return dict(key='a'*64,compatibility='b'*64,humans=2,delay=4,seed=1,frames=600)
  host=Host({'build':'same'},factory,'sonic',dict(humans=2,fighters=32,mode='coin'),bind='127.0.0.1',advertise='127.0.0.1')
  client=Client(host.code,{'build':'same'},'link')
  try:
   self.wait(lambda:len(host.snapshot()['players'])==2)
   with self.assertRaisesRegex(ValueError,'Ready'):host.start()
   client.ready(True,'fox')
   self.wait(lambda:host.snapshot()['players'][1]['ready'])
   host.start();self.assertEqual(calls,[['sonic','fox']])
   self.wait(lambda:not client.thread.is_alive())
   events=[]
   while not client.events.empty():events.append(client.events.get())
   self.assertTrue(events[-1]['running']);self.assertEqual(events[-1]['seat'],1)
   self.assertEqual(events[-1]['invite']['humans'],2)
  finally:client.close();host.close()
 def test_mismatched_build_and_invalid_room_codes(self):
  host=Host({'build':'same'},lambda *_:None,'sonic',dict(humans=2,fighters=32),bind='127.0.0.1',advertise='127.0.0.1')
  client=Client(host.code,{'build':'other'},'link')
  try:
   self.wait(lambda:not client.thread.is_alive())
   self.assertIn('a different Smash Royale',client.events.get()['error']);self.assertEqual(len(host.players),1)
  finally:client.close();host.close()
  for code in ('','http://example.com','smashroyale://1.2.3.4/nope','smashroyale://127.0.0.1:4/'+'a'*66):
   with self.assertRaises(ValueError):parse_code(code)
 def test_connection_problems_say_what_to_do(self):
  host=Host({},lambda *_:None,'sonic',dict(humans=2,fighters=32),bind='127.0.0.1',advertise='127.0.0.1')
  code=host.code;host.close();client=Client(code,{},'link')
  self.assertIn('isn’t open any more',client.events.get(timeout=8)['error'])
  with patch('player_lobby.sys.platform','darwin'):
   self.assertIn('Local Network',connection_problem(OSError(errno.EHOSTUNREACH,'No route to host'),False))
  with patch('player_lobby.sys.platform','win32'):
   self.assertIn('firewall',connection_problem(OSError(errno.EHOSTUNREACH,'No route to host'),False))
  self.assertIn('didn’t answer',connection_problem(TimeoutError('timed out'),False))
  self.assertIn('was lost',connection_problem(ConnectionError('closed'),True))
  self.assertEqual(connection_problem(ValueError('The room code did not match.'),False),'The room code did not match.')
 def test_departed_player_releases_seat(self):
  host=Host({},lambda *_:None,'sonic',dict(humans=2,fighters=32),bind='127.0.0.1',advertise='127.0.0.1')
  client=Client(host.code,{},'link')
  try:
   self.wait(lambda:len(host.players)==2);client.close();self.wait(lambda:len(host.players)==1)
  finally:client.close();host.close()

class ExpandedLobbyTests(unittest.TestCase):
 def test_32_authenticated_humans_share_valid_choices_and_cursors(self):
  from native_lineup import PLAYERS
  host=Host({},lambda *_:None,'sonic',dict(humans=32,fighters=32),bind='127.0.0.1',advertise='127.0.0.1')
  clients=[Client(host.code,{},PLAYERS[i][0]) for i in range(31)]
  try:
   deadline=time.monotonic()+10
   while len(host.players)!=32 and time.monotonic()<deadline:time.sleep(.02)
   self.assertEqual(len(host.players),32)
   for i,client in enumerate(clients):client.choose(PLAYERS[i][0],i-15,10-i*.4)
   while (sum('x' in p for p in host.players.values())<31) and time.monotonic()<deadline:time.sleep(.02)
   self.assertEqual(sum('x' in p for p in host.players.values()),31)
   self.assertEqual({p['seat'] for p in host.snapshot()['players']},set(range(32)))
   for p in host.players.values():self.assertIn(p['character'],{r[0] for r in PLAYERS})
   with self.assertRaises(ValueError):host.choose('none',0,0)
   with self.assertRaises(ValueError):host.choose('sonic',float('nan'),0)
   with self.assertRaises(ValueError):host.choose('sonic',100,0)
   client=clients[0];client.choose('fox',1,2);client.ready(True,'fox')
   while not any(p['character']=='fox' and p['ready'] for seat,p in host.players.items() if seat>0) and time.monotonic()<deadline:time.sleep(.02)
   self.assertTrue(any(p['character']=='fox' and p['ready'] for seat,p in host.players.items() if seat>0))
  finally:
   for client in clients:client.close()
   host.close()
 def test_cpu_fill_uses_every_unused_character_before_repeats(self):
  from native_lineup import PLAYERS,room_lineup
  for count in range(1,33):
   picks=['sonic']*count;rows=room_lineup(32,picks,123)
   self.assertEqual(len(rows),32);self.assertEqual([r[0] for r in rows[:count]],picks)
   self.assertEqual(len(set(rows)),33-count)
   self.assertTrue(all(r in PLAYERS for r in rows))
