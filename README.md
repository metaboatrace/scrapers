![GitHub Workflow Status](https://github.com/metaboatrace/scrapers/actions/workflows/publish.yml/badge.svg)
![GitHub Workflow Status](https://github.com/metaboatrace/scrapers/actions/workflows/tests.yml/badge.svg)
![GitHub Workflow Status](https://github.com/metaboatrace/scrapers/actions/workflows/lint.yml/badge.svg)
![PyPI version](https://img.shields.io/pypi/v/metaboatrace.scrapers.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python version](https://img.shields.io/badge/python-3.13-blue.svg)
![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)

## 概要

ボートレース関連の WEB サイトのスクレイピングライブラリ

以下の機能を備える

- [ボートレース公式サイト](https://boatrace.jp/) に対応する下記
  - URL の生成
  - スクレイピング

## パッケージの構成

名前空間パッケージになっており、共通の名前空間 (`metaboatrace`) を保持する同種のパッケージがある。

- [metaboatrace.models](https://github.com/metaboatrace/models)

### ボートレース公式サイトに対応する規約

名前空間は以下のように切られている。

- metaboatrace.scrapers.official.website.v1707

この `v1707` の部分はボートレース公式サイトのバージョンに対応している。

バージョニングは、Ubuntu でのそれに近い。  
Ubuntu は 22.04 のように年と月という形でバージョニングされている（22.04.1 のようセキュリティパッチのリビジョンも付くことがある）。

ボートレースの公式サイトが現行のものになったのは 2017 年の 7 月なので、それに合わせてここでは `v1707` としている。

## 機能

`metaboatrace/scrapers/official/website/v1707/pages` 直下に、公式サイトのページに対応した名前空間がある。  
例えば、[公式サイトの月間スケジュール](https://boatrace.jp/owpc/pc/race/monthlyschedule)に対応するものは `monthly_schedule_page` である。

これらの配下に `location` と `scraping` というモジュールがある。

前者は引数（日付など）をもとに公式サイトの URL を生成するような責務を負った関数が包含されている。  
例えば、年と月を与えたら "https://boatrace.jp/owpc/pc/race/monthlyschedule?ym=202209" といったそのデータに対応する公式サイトの月間スケジュールの URL を返すような関数が入っている。

後者は、公式サイトの HTML ファイルをスクレイピングのモジュールである。  
例えば、ここに入ってる関数は "https://boatrace.jp/owpc/pc/race/monthlyschedule?ym=202209" のファイルをスクレイピングして[エンティティ](https://github.com/metaboatrace/models)を返すような処理を行う。

※ ここでいうエンティティはクリーンアーキテクチャの定義上のエンティティのことであり、[metaboatrace.models](https://github.com/metaboatrace/models)はそういったものを提供しているパッケージ

## ブランチ戦略

`main` と `develop` の 2 本を軸にした git-flow を採用している。

| ブランチ | 役割 | 分岐元 | マージ先 |
| ---- | ---- | ---- | ---- |
| `main` | 公開済みのコード。push すると PyPI への公開が走る | - | - |
| `develop` | 次のリリースに向けた統合ブランチ | - | - |
| `feature/*` `fix/*` `refactor/*` `chore/*` など | 個々の作業 | `develop` | `develop` |
| `release/<バージョン>` | リリースの準備（バージョンの更新） | `develop` | `main` と `develop` |
| `hotfix/*` | 公開済みのコードへの緊急の修正 | `main` | `main` と `develop` |

マージは fast-forward にせず、マージコミットを残す。

## リリース手順

1. `develop` から `release/<バージョン>` を切る（例: `release/3.7.1`）
2. `pyproject.toml` の `version` を上げ、`uv lock` で `uv.lock` を追従させて、`chore: bump version to <バージョン>` としてコミットする
3. `release/<バージョン>` を `develop` と `main` にマージする
4. `main` と `develop` を push する

`main` への push で [publish ワークフロー](.github/workflows/publish.yml) が動き、PyPI への公開と、タグ `v<バージョン>`・GitHub Release の作成までを行う。タグと Release を手で作る必要はない。

`pyproject.toml` のバージョンに対応するタグが既にあれば、ワークフローは公開をスキップする。したがって、バージョンを上げずに `main` へ push しても（バージョンを据え置いた hotfix など）新しい版は公開されない。

バージョンは、機能追加を含むならマイナーを、修正やリファクタリングだけならパッチを上げる。
