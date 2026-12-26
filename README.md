# 湿っ地屋敷 3Dモデル（生成スクリプト）

「思い出のマーニー」の湿っ地屋敷を参考にした、屋敷と周辺の3DモデルをPythonで組み立てるスクリプトです。
Blenderでのアニメーション練習用に作っています。`.blend` ファイルは含まれていないので、下の手順で生成してください。

非公式のファン制作物で、権利者とは関係ありません。

## 必要なもの

- Python 3.13
- Blender 5.2 LTS（できた `.blend` を開くため）
- `requirements.txt` のライブラリ（`bpy` が見つからないときは `--extra-index-url https://download.blender.org/pypi/` を付ける）

## 使い方

```bash
pip install -r requirements.txt
```

```bash
python build_all.py
```

`out/marsh_house.blend` ができます。テクスチャは初回に `out/textures/` へ自動で描かれ、`.blend` にも同梱されます。
保存先は環境変数 `OUTB`、テクスチャの置き場所は `TEXDIR` で変えられます。絵柄のコードを変えたら `out/textures/` を消してから作り直してください。

できたファイルをBlenderで開くと、Scriptingタブの「はじめに読んでください」に操作方法があります。
時間帯・潮位・風・部屋の灯りは、「操作パネル」のカスタムプロパティで変えられます。

## ファイル

| ファイル | 内容 |
| --- | --- |
| `build_all.py` | 全体の組み立てと保存 |
| `common.py` | メッシュ・マテリアル作成の共通部品 |
| `ctrl.py` | 操作パネルとドライバー |
| `plan.py` | 間取り、壁・窓・扉の寸法 |
| `walls.py` / `openings.py` | 壁 / 窓と扉 |
| `house_ext.py` | 外観（屋根、煙突、破風など） |
| `house_int.py` / `house_rooms.py` / `furniture.py` | 内装 / 部屋ごとの配置 / 家具 |
| `mats.py` / `mats_in.py` / `site_mats.py` | マテリアル（外観 / 内装 / 敷地と水） |
| `tex.py` / `skypaint.py` | 壁紙・絨毯などの絵 / 空の絵 |
| `terrain.py` / `site_build.py` | 地形 / 石垣・水門・船着場・ボート・蔵・門 |
| `veg.py` / `village.py` | 草木 / 入り江の村 |
| `scene_setup.py` / `finish.py` | 照明・空・カメラ / 仕上げと説明文 |
| `render_rooms.py` / `render_floorplan.py` | 室内 / 断面図のレンダリング |
| `rtest.py` / `multi.py` / `camfit.py` | 確認用レンダリング / 複数視点の一覧 / 参考画像からのカメラ推定 |
