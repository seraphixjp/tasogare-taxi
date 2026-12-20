// 黄昏タクシー: the Steam build in its own window.
// The game (dist/steam, written by tools/build.py) is served from app://game/, so that it runs as it does on the web:
// ES modules, fetch() of its own pictures and sounds, and localStorage for the save all need a real origin, which file:// is not.
const {app, BrowserWindow, Menu, protocol, net, shell, session} = require('electron');
const path = require('path');
const url = require('url');

// where the game is: next to this file once packed (game/), or straight from dist/steam while working
const GAME = [path.join(__dirname, 'game'), path.join(__dirname, '..', 'dist', 'steam')].find(d => require('fs').existsSync(path.join(d, 'index.html')));
const DEV = !app.isPackaged || process.argv.includes('--dev');

// the sounds start without a click first, as they would in a game
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
// the Steam overlay (Shift+Tab) draws over an Electron window only with these
app.commandLine.appendSwitch('in-process-gpu');
app.commandLine.appendSwitch('disable-direct-composition');
// a laptop with two GPUs should use the stronger one
app.commandLine.appendSwitch('force_high_performance_gpu');

protocol.registerSchemesAsPrivileged([{scheme: 'app', privileges: {standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true}}]);

const serve = () => protocol.handle('app', req => {
  const u = new URL(req.url);
  const rel = decodeURIComponent(u.pathname).replace(/^\/+/, '') || 'index.html';
  const file = path.normalize(path.join(GAME, rel));
  if (!file.startsWith(GAME + path.sep)) return new Response('', {status: 403});
  return net.fetch(url.pathToFileURL(file).toString());
});

let win = null;
const open = () => {
  win = new BrowserWindow({
    width: 1600, height: 900, minWidth: 960, minHeight: 540,
    fullscreen: !DEV, backgroundColor: '#050609', show: false, title: '黄昏タクシー',
    icon: path.join(GAME, 'img', 'icon_512.png'),
    webPreferences: {contextIsolation: true, sandbox: true, nodeIntegration: false, devTools: DEV, backgroundThrottling: false, spellcheck: false},
  });
  win.once('ready-to-show', () => win.show());
  // links (the credits) open in the player's own browser; the game window never leaves the game
  win.webContents.setWindowOpenHandler(({url: u}) => { if (/^https?:/.test(u)) shell.openExternal(u); return {action: 'deny'}; });
  win.webContents.on('will-navigate', (e, u) => { if (!u.startsWith('app://game/')) { e.preventDefault(); if (/^https?:/.test(u)) shell.openExternal(u); } });
  // Alt+Enter and F11 go in and out of full screen; F12 opens the tools only in a working copy
  win.webContents.on('before-input-event', (e, i) => {
    if (i.type !== 'keyDown') return;
    if ((i.alt && i.key === 'Enter') || i.key === 'F11') { win.setFullScreen(!win.isFullScreen()); e.preventDefault(); }
    else if (DEV && i.key === 'F12') win.webContents.toggleDevTools();
    else if (!DEV && (i.control || i.meta) && ['r', 'R'].includes(i.key)) e.preventDefault();  // no reload in the middle of a night
  });
  win.loadURL('app://game/index.html');
};

app.whenReady().then(() => {
  if (!GAME) { require('electron').dialog.showErrorBox('黄昏タクシー', 'ゲームのファイルが見つかりません。先に python3 tools/build.py steam を実行してください。'); app.quit(); return; }
  Menu.setApplicationMenu(null);
  // nothing is asked of the player: no camera, microphone, places or notifications
  session.defaultSession.setPermissionRequestHandler((wc, p, cb) => cb(p === 'fullscreen' || p === 'pointerLock'));
  serve();
  open();
});
app.on('window-all-closed', () => app.quit());
