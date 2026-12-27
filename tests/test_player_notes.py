import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_player_notes import load, check_decision


def note(id='note-one', text='Mejora de interfaz'):
    return {'id': id, 'kind': 'improvement', 'text': text}


class Notes(unittest.TestCase):
    def test_validate_and_decision(self):
        old = [note()]
        new = [note('note-two'), *old]
        self.assertEqual(load(json.dumps(new).encode()), new)
        self.assertEqual(check_decision(new, old, ''), 'new-note')
        self.assertEqual(check_decision(old, old, 'Player-notes: none'), 'none')
        for entries, decision in [(old,''), ([note(text='Cambiado')], ''), (old+[note('note-two')], '')]:
            with self.assertRaises(ValueError):
                check_decision(entries, old, decision)

    def test_reject_bad_content(self):
        for rows in [[note(text='<b>')], [note(text='https://invalid')], [note(text='x'*161)], [note(), note()], [note(text='x\n')]]:
            with self.assertRaises(ValueError):
                load(json.dumps(rows).encode())
        with self.assertRaises(ValueError):
            load(b'[{"id":"a","id":"b","kind":"new","text":"x"}]')


if __name__ == '__main__':
    unittest.main()
