#!/usr/bin/env python3
"""Free local voices with Chatterbox (MIT), no API key. Runs in .venv-cb; called by fishvoice_whole.py / quipvoice.py when
voice.json has "engine": "chatterbox".  usage: .venv-cb/bin/python tools/cb_tts.py jobs.json
jobs: [{"text", "ref", "out", "ex", "cfg", "temp", "seed"}]  (jobs that share a ref should be next to each other)"""
import sys, json, torch, soundfile as sf
from chatterbox.tts import ChatterboxTTS
dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
m = ChatterboxTTS.from_pretrained(dev); last = None
for j in json.load(open(sys.argv[1])):
    if (j['ref'], j['ex']) != last: m.prepare_conditionals(j['ref'], exaggeration=j['ex']); last = (j['ref'], j['ex'])
    torch.manual_seed(j['seed'])
    wav = m.generate(j['text'], exaggeration=j['ex'], cfg_weight=j['cfg'], temperature=j['temp'])
    sf.write(j['out'], wav.squeeze(0).cpu().numpy(), m.sr); print('ok', j['out'], f'{wav.shape[-1] / m.sr:.1f}s', flush=True)
