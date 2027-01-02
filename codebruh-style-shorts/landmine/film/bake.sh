# apron for the whole film, four parts at once
(node cloth.cjs 43 55 c1.json & node cloth.cjs 55 62.45 c2.json & node cloth.cjs 62.3 84.2 c3.json & node cloth.cjs 93.8 103.6 c4.json & wait) | grep -v ms; node cloth.cjs join c1.json c2.json c3.json c4.json
