#!/usr/bin/env python3
"""Validate the player-facing journal; no deployment or network access."""
import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = 'player-release-journal.json'
ID = re.compile(r'[a-z0-9][a-z0-9-]{0,63}\Z')
SHA = re.compile(r'[0-9a-f]{40}\Z')


def pairs(items):
    found = {}
    for key, value in items:
        if key in found:
            raise ValueError('Duplicate journal field')
        found[key] = value
    return found


def load(raw):
    if not 0 < len(raw) <= 3900:
        raise ValueError('Journal size')
    entries = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs)
    if not isinstance(entries, list) or not 1 <= len(entries) <= 12:
        raise ValueError('Journal entry count')
    seen = set()
    for row in entries:
        if (not isinstance(row, dict) or set(row) != {'id','kind','text'}
            or not isinstance(row['id'], str) or not ID.fullmatch(row['id'])
            or row['id'] in seen or row['kind'] not in ('new','improvement','fix')):
            raise ValueError('Journal entry')
        text = row['text']
        if (not isinstance(text, str) or not 1 <= len(text) <= 160 or text != text.strip()
            or '<' in text or '>' in text or '://' in text
            or any(unicodedata.category(c).startswith('C') for c in text)):
            raise ValueError('Journal text')
        seen.add(row['id'])
    return entries


def check_decision(entries, old, decision):
    previous = {row['id']: row for row in old}
    if any(row['id'] in previous and previous[row['id']] != row for row in entries):
        raise ValueError('Existing stable note changed; use a new ID')
    new = [row for row in entries if row['id'] not in previous]
    if new and entries[:len(new)] != new:
        raise ValueError('New notes must be first')
    if not new and not re.search(r'^Player-notes: none\s*$', decision, re.M | re.I):
        raise ValueError('Add a new player note or state Player-notes: none in PR description')
    return 'new-note' if new else 'none'


def main():
    try:
        entries = load((ROOT / PATH).read_bytes())
        base = os.environ.get('PLAYER_NOTES_BASE_SHA', '')
        if not base:
            print('PLAYER_NOTES_VALID')
            return 0
        if not SHA.fullmatch(base):
            raise ValueError('Invalid base SHA')
        paths = subprocess.run(['git','ls-tree',base,'--',PATH],cwd=ROOT,check=True,capture_output=True).stdout
        old = load(subprocess.run(['git','show',base+':'+PATH],cwd=ROOT,check=True,capture_output=True).stdout) if paths else []
        print('PLAYER_NOTES_DECISION '+check_decision(entries, old, os.environ.get('PLAYER_NOTES_PR_BODY','')))
        return 0
    except (ValueError,TypeError,KeyError,OSError,subprocess.CalledProcessError):
        print('PLAYER_NOTES_BLOCKED: validate player journal and PR decision')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
