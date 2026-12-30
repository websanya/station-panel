import { build } from 'vite';
import vue from '@vitejs/plugin-vue';
import { readFile, writeFile } from 'node:fs/promises'

// The server keeps the dashboard bundle behind a session. No shared JS chunks.
const files = new Map()
for (const name of ['app', 'login']) {
  const result = await build({
    configFile: false,
    plugins: [vue()],
    define: { 'process.env.NODE_ENV': JSON.stringify('production') },
    build: {
      write: false,
      cssCodeSplit: false,
      lib: {
        entry: `src/${name}.js`, name: 'StationPanel', formats: ['iife'],
        fileName: () => `${name}.js`, cssFileName: 'styles'
      }
    }
  })
  for (const { output } of [result].flat()) {
    for (const item of output) {
      const file = item.fileName
      if (file !== name + '.js' && file !== 'styles.css') throw Error('Unexpected asset ' + file)
      const content = item.type === 'chunk' ? item.code : item.source
      if (files.has(file) && files.get(file) !== content) throw Error('Conflicting stylesheet')
      files.set(file, content)
    }
  }
}
if (files.size !== 3) throw Error('Missing asset')
const notices = await Promise.all(['legato-ui', 'vue'].map(name =>
  readFile(`node_modules/${name}/LICENSE`, 'utf8')))
const banner = '/*!\n' + notices.join('\n') + '*/\n'
for (const [file, content] of files) await writeFile(file, banner + content)
