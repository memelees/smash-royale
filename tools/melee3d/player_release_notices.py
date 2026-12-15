"""Write one file with the licences of everything other people made, for each package."""
import json
from pathlib import Path

from native_compatibility import ENGINE_REVISION, ROOT
from player_release_metadata import REPOSITORY, VERSION

NOTICES = ROOT / 'notices'
RULE = '=' * 78


def components(platform):
    return [part for part in json.loads((NOTICES / 'components.json').read_text())['components'] if platform in part.get('platforms', ['mac', 'windows'])]


def unlisted(files, platform):
    """Libraries and programs in a package that no component accounts for."""
    known = {name.lower() for part in components(platform) for name in part.get('files', [])}
    return sorted({Path(name).name for name in files if Path(name).name.lower().removesuffix('.exe') not in known and Path(name).name.lower() not in known})


def write_notices(directory, platform, programs):
    """`programs` are the names of every program and library in the package."""
    directory = Path(directory)
    directory.mkdir(parents=True)
    if missing := unlisted(programs, platform):
        raise ValueError('Add these to notices/components.json first: ' + ', '.join(missing))
    parts = components(platform)
    lines = [f'Smash Royale {VERSION}', '',
             'Smash Royale is a free fan project. It is not made, approved or supported by',
             'Nintendo, HAL Laboratory or Sega. It contains no disc images, models, maps or music;',
             'setup makes those from your own discs, on your own computer.', '',
             'Smash Royale\'s own code is free software under the GNU General Public License,',
             'version 3 or any later version. It comes with no warranty. The complete source is at',
             f'  {REPOSITORY}/tree/v{VERSION}',
             'and the engine it changes is at', f'  https://github.com/999sian/melee-pc/tree/{ENGINE_REVISION}', '',
             'These parts were made by other people. Their licences follow the list.', '']
    lines += [f'- {part["name"]} {part["version"]}\n    {part["license"]}\n    {part["url"]}' for part in parts]
    used = {}
    for part in parts:
        for text in part['texts']:
            used.setdefault(text, []).append(part['name'])
    for text, names in used.items():
        lines += ['', RULE, ', '.join(dict.fromkeys(names)), RULE, '', (NOTICES / 'texts' / (text + '.txt')).read_text(encoding='utf-8', errors='replace').strip()]
    references = (NOTICES / 'import-references.md').read_text(encoding='utf-8')
    lines += ['', RULE, 'File format research', RULE, '', references.strip(), '']
    (directory / 'Third-party notices.txt').write_text('\n'.join(lines), encoding='utf-8')
