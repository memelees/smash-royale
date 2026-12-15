import unittest
from native_lineup import RETAIL,ADDED,PLAYERS,BY_NAME,lineup,allowed_kinds


class PlazaLineupTests(unittest.TestCase):
    def test_all_retail_forms_and_human_preserved_at_capacity(self):
        for name,_,_ in PLAYERS:
            for seed in (1,2,7,100):
                with self.subTest(character=name,seed=seed):
                    rows=lineup(32,name,seed)
                    self.assertEqual(rows[0],BY_NAME[name])
                    self.assertEqual(len(rows),32)
                    self.assertEqual(len(set(rows)),32)
                    self.assertTrue(set(RETAIL)<=set(rows))
                    self.assertEqual(len(set(rows)&set(ADDED)),6)
    def test_smaller_games_unique_and_cpu_only_has_no_reserved_human(self):
        for n in (2,16,24,32):
            rows=lineup(n,'sonic')
            self.assertEqual(len(rows),n)
            self.assertEqual(len(set(rows)),n)
            rows=lineup(n,'sonic',humans=0)
            self.assertEqual(len(rows),n)
            self.assertEqual(len(set(rows)),n)
            if n==32:self.assertTrue(set(RETAIL)<=set(rows))
    def test_rotates_added_selection_without_losing_retail_or_selected_human(self):
        choices=[set(lineup(32,seed=seed)) for seed in range(1,7)]
        self.assertEqual(set.union(*choices),set(PLAYERS))
        self.assertEqual(len({tuple(lineup(32,seed=seed)) for seed in range(1,7)}),6)
    def test_namespace_and_legitimate_native_form_changes(self):
        self.assertEqual(len(PLAYERS),33)
        self.assertEqual(len({r[0] for r in PLAYERS}),33)
        self.assertEqual(len({r[1] for r in PLAYERS}),33)
        self.assertEqual(len({r[2] for r in PLAYERS}),33)
        self.assertEqual(allowed_kinds(19),{7,19})
        self.assertEqual(allowed_kinds(10),{10,11})
        self.assertEqual(allowed_kinds(37),{37})
    def test_bad_options(self):
        for kwargs in (dict(fighters=33),dict(fighters=32,character='masterhand'),
                       dict(fighters=32,roster='garbage'),dict(fighters=32,humans=2)):
            with self.assertRaises(ValueError):lineup(**kwargs)


if __name__=='__main__':unittest.main()
