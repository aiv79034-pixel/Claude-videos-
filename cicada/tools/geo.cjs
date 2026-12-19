const topo = require('topojson-client'); const fs = require('fs');
const w = require('world-atlas/countries-50m.json');
const fc = topo.feature(w, w.objects.countries);
const out = fc.features.map(f => ({ id: f.id, name: f.properties.name, geom: f.geometry }));
fs.writeFileSync(process.argv[2], JSON.stringify(out));
console.log(out.length, 'countries', out.filter(f => ['840', '203'].includes(f.id)).map(f => f.name));
