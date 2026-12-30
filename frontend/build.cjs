const fs = require('fs')
require('esbuild').buildSync({entryPoints:['app.jsx'],bundle:true,minify:true,charset:'ascii',outfile:'app.js',define:{'process.env.NODE_ENV':'"production"'}})
fs.writeFileSync('LICENSES.txt',['react','react-dom','scheduler','lucide-react'].map(n=>n+'\n'+fs.readFileSync('node_modules/'+n+'/LICENSE','utf8')).join('\n\n'))
