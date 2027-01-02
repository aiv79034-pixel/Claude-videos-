npx esbuild $1.js --bundle --outfile=$1.b.js --log-level=error && timeout ${2:-70} node $1.cjs
