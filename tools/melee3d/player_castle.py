"""Verified local Melee Castle conversion and incremental stage-file mounting."""
import hashlib,json,os,shutil,tempfile
from pathlib import Path
from player_paths import source_file


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_castle(art,overlay):
    art=Path(art);overlay=Path(overlay);report=json.loads((overlay/'overlay-report.json').read_text())
    if report.get('stage')!=4 or report.get('archive_sha256')!=digest(art/'GrCs.dat'):raise ValueError('Castle donor/art identity mismatch')
    for name in ('castle.ovl','delfino.dln','castle.wtr','castle-blast.reg'):
        if report.get('files',{}).get(name)!=digest(overlay/name):raise ValueError('Castle private bank identity mismatch: '+name)
    if report.get('native_total_lines',16381)>16380 or report.get('navigation',{}).get('nodes',0)<32:raise ValueError('Castle bank capacity/navigation contract invalid')
    return report


def bank(installation):
    from build_peach_castle import VERSION,build
    installation=Path(installation);source=installation/'akaneia/files/GrCs.dat'
    if not source.is_file():return None
    tools=('build_peach_castle.py','peach_castle_source.py','peach_castle_shoreline.py','peach_castle_dressing.py','peach_castle_scale.py','peach_castle_stairs.py','peach_castle_blast.py','peach_castle_horizon.py','sunshine_navigation.py','mesh_simplify.py','sunshine_scene.py')
    identity=hashlib.sha256(json.dumps(dict(source=digest(source),version=VERSION,tools={n:digest(source_file(n))for n in tools}),sort_keys=True).encode()).hexdigest()[:24]
    cache=installation/'stages/castle';cache.mkdir(parents=True,exist_ok=True);target=cache/identity
    if target.is_dir():verify_castle(target/'art',target/'overlay');return target
    with tempfile.TemporaryDirectory(prefix='.castle-',dir=cache)as temporary:
        output=Path(temporary)/'bank';build(source,output)
        verify_castle(output/'art',output/'overlay')
        try:output.rename(target)
        except OSError:
            if not target.is_dir():raise
            verify_castle(target/'art',target/'overlay')
    return target


def mount(installation,target):
    """All imported files, with the converted Castle in place of the original."""
    installation=Path(installation);imported=installation/'akaneia/files';directory=installation/'stage-files';mark=installation/'stage-files.txt'
    report=verify_castle(target/'art',target/'overlay');castle=directory/'GrCs.dat'
    if mark.is_file()and mark.read_text()==target.name and castle.is_file()and digest(castle)==report['archive_sha256']:return directory
    for source in imported.rglob('*'):
        if not source.is_file()or source.name in('GrCs.dat','GrCs.usd'):continue
        dest=directory/source.relative_to(imported)
        if dest.is_file():continue
        dest.parent.mkdir(parents=True,exist_ok=True)
        try:os.link(source,dest)
        except OSError:shutil.copy2(source,dest)
    for name in('GrCs.dat','GrCs.usd'):
        (directory/name).unlink(missing_ok=True);shutil.copy2(target/'art/GrCs.dat',directory/name)
    mark.write_text(target.name)
    return directory


def configure(installation,metadata,profile,env):
    from player_pictures import picture
    target=bank(installation)
    if target is None:return
    env.update(MELEE_FILES_DIR=str(mount(installation,target)),MELEE3D_NATIVE_CASTLE_OVERLAY=str((target/'overlay').resolve()),MELEE3D_NATIVE_CASTLE_PREVIEW=str(picture(installation,'castle')))
