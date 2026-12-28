// Собирает классический (не модульный) бандл для WebView в APK:
// ES-модули не грузятся с file:///android_asset, поэтому для приложения
// склеиваем логику в один обычный <script>.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const outDir = path.join(root, 'build', 'apk', 'assets');
mkdirSync(path.join(outDir, 'js'), { recursive: true });

const files = ['js/logic.js', 'js/audio.js', 'js/transport.js', 'js/app.js'];
const parts = [];

for (const file of files) {
  let code = readFileSync(path.join(root, file), 'utf8');
  code = code
    .split('\n')
    .filter((line) => !/^\s*import\s/.test(line))
    .join('\n')
    .replace(/^export\s+(class|function|const|let|var|async)/gm, '$1')
    .replace(/^export\s*\{[^}]*\};?\s*$/gm, '');
  parts.push(`/* ===== ${file} ===== */\n${code}`);
}

const bundle = `(function(){\n"use strict";\n${parts.join('\n\n')}\n})();\n`;
writeFileSync(path.join(outDir, 'js', 'bundle.js'), bundle);

const html = readFileSync(path.join(root, 'index.html'), 'utf8');
const apkHtml = html
  .replace(
    /<script type="module" src="js\/app\.js"><\/script>/,
    '<script src="js/bundle.js"></script>',
  )
  .replace(/<script src="vendor\/peerjs\.min\.js"><\/script>/, '<script src="vendor/peerjs.min.js"></script>');
if (!apkHtml.includes('js/bundle.js')) {
  throw new Error('не удалось заменить тег модуля в index.html');
}
writeFileSync(path.join(outDir, 'index.html'), apkHtml);
writeFileSync(path.join(outDir, 'styles.css'), readFileSync(path.join(root, 'styles.css'), 'utf8'));

console.log('бандл для APK готов:', path.relative(root, path.join(outDir, 'js/bundle.js')));
