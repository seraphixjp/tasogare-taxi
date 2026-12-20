# 黄昏タクシー Steam版（Electron）

ゲーム本体はリポジトリ直下の `index.html` です。ここはそれを PC 用の窓に包むだけの場所です。

## 準備（初回だけ）
- Node.js 20 以上、Python 3.9 以上と Pillow（`pip install Pillow`）
- `cd steam-app && npm install`

## 遊んでみる
```
npm run game    # dist/steam を作る（tools/build.py steam）
npm start       # 窓で起動。F12 で開発ツール、Alt+Enter / F11 で全画面の切り替え
```

## 書き出す
```
npm run pack:win     # out/TasogareTaxi-win32-x64/
npm run pack:linux   # out/TasogareTaxi-linux-x64/
```
- 毎回 `tools/build.py steam` を走らせてから、`game/` に入れて包みます
- .exe のアイコンと名前は Windows 上で書き出したときだけ付きます（rcedit が Windows でしか動かないため）
- Steam にはこのフォルダーの中身をそのまま上げます（起動するのは `TasogareTaxi.exe`）

## 中でしていること（main.js）
- ゲームは `app://game/` から読む（ES モジュール、`fetch`、セーブの localStorage を web と同じに動かすため）
- 最初から全画面。Alt+Enter / F11 で切り替え
- 「使用した音の素材」などのリンクは、ふだん使うブラウザーで開く
- Steam オーバーレイ（Shift+Tab）が出るように `--in-process-gpu` と `--disable-direct-composition`
- セーブは `%APPDATA%/黄昏タクシー/`（Windows）に入る。Steam クラウドを使うならこのフォルダーを指定する
