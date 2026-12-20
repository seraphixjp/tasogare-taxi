// Writes the game out for Windows and/or Linux into steam-app/out/.
//   npm run pack:win     → out/黄昏タクシー-win32-x64/
//   npm run pack:linux   → out/黄昏タクシー-linux-x64/
// It first makes dist/steam (tools/build.py steam) and puts it inside as game/.
const {packager} = require('@electron/packager');
const {execFileSync} = require('child_process');
const fs = require('fs');
const path = require('path');

(async () => {
  const plats = process.argv.slice(2).length ? process.argv.slice(2) : ['win32'];
  const root = path.join(__dirname, '..');
  execFileSync(process.platform === 'win32' ? 'python' : 'python3', [path.join(root, 'tools', 'build.py'), 'steam'], {stdio: 'inherit'});
  const game = path.join(__dirname, 'game');
  fs.rmSync(game, {recursive: true, force: true});
  fs.cpSync(path.join(root, 'dist', 'steam'), game, {recursive: true});
  for (const platform of plats) {
    const out = await packager({
      dir: __dirname, out: path.join(__dirname, 'out'), overwrite: true, platform, arch: 'x64',
      name: 'TasogareTaxi', executableName: 'TasogareTaxi', appCopyright: '',
      asar: false,  // the pictures and sounds stay as files: quicker to start, and Steam updates only what changed
      ignore: [/^\/out($|\/)/, /^\/pack\.js$/, /^\/node_modules($|\/)/, /^\/README/, /^\/icon\.ico$/],
      // the icon and the name inside the .exe are written with rcedit, which needs Windows (or Wine): built elsewhere, the .exe keeps Electron's
      ...(platform === 'win32' && process.platform === 'win32' ? {icon: path.join(__dirname, 'icon.ico'), win32metadata: {ProductName: '黄昏タクシー', FileDescription: '黄昏タクシー', CompanyName: 'SERAPHIX'}} : {}),
    });
    console.log('written:', out.join(', '));
  }
})().catch(e => { console.error(e); process.exit(1); });
