rm -f rig.bin; (node rig.cjs 0 28 r1.json & node rig.cjs 28 57 r2.json & node rig.cjs 57 85 r3.json & node rig.cjs 85 112.95 r4.json & wait); . ../tts/bin/activate; python smooth.py
