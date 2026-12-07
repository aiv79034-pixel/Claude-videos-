"""Cast for the Alaska video (placeholder specs; a ChatGPT PNG in assets/dolls_v3/<name>.png replaces the body)."""
from studio.core.doll import DollArt

SPECS = {
    'trader':   dict(coat='#6b4a2e', belt='#3a2616', fur_trim='#cdb38a', hat='fur', hat_col='#7a5a3a', hat_col2='#4a3220',
                     beard=True, hair_col='#4a2f1d', skin='#e9c29b'),
    'tsar':     dict(coat='#22432f', buttons='#e2c15a', epaulettes='#e2c15a', sash='#6fa7d8', double=False,
                     hair='side', hair_col='#8b6a4a', sideburns=True, moustache=True, skin='#f1cfaa'),
    'redcoat':  dict(coat='#b3242a', crossbelts='#f2efe6', buttons='#e2c15a', hat='shako', hat_col='#1c1c1f', hat_col2='#e2c15a',
                     hair='short', hair_col='#5a3b22', skin='#f2cda7'),
    'seward':   dict(coat='#262628', inner='#3d3a36', shirt='#f4f1ea', tie='#141414', hair='wavy', hair_col='#d6d1c8', skin='#f0c8a2'),
    'editor':   dict(coat='#5a5f66', inner='#8e6f4e', shirt='#f4f1ea', tie='#7a1f24', hat='bowler', hat_col='#2b2725', hat_col2='#141414',
                     moustache=True, hair_col='#3b2a1e', skin='#f1cba5'),
    'miner':    dict(coat='#a3302c', suspenders='#3e3b38', belt='#3a2616', hat='wide', hat_col='#7b6349', hat_col2='#3a2a1c',
                     beard=True, hair_col='#6a4a2b', skin='#e8bf95'),
    'oilman':   dict(coat='#d9772b', shirt='#3f5f87', hat='hardhat', hat_col='#f2c230', buttons='#2b2b2b', skin='#d9a77c'),
}

ART = {}
def art(name):
    if name not in ART:
        ART[name] = DollArt(name, SPECS[name])
    return ART[name]
