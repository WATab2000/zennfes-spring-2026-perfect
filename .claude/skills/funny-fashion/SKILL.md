---
name: funny-fashion
description: スコア(1-10)でビジネススーツを基準に段階的にfunnyになる服装画像を生成。1=ビジネススーツ、2-3=色の個性化、4-6=形の個性化、7-10=チグハグ（別の服に差し替え）。「レベルXのファッション」「スコアX」などで呼び出す。
---

# Funny Fashion Skill

スコア1の「ビジネススーツ」を起点に、スコアが上がるにつれて段階的にfunnyになる。

## スコア体系

| スコア | 変化の種類 | 変えるパーツ数 | 説明 |
|--------|-----------|--------------|------|
| 1 | なし | 0 | ビジネススーツ（革靴・長ズボン・白シャツ・ジャケット） |
| 2 | **色**を個性的に | 1 | ジャケット・長ズボン・シャツのうち1つだけ派手な色に |
| 3 | **色**を個性的に | 2 | 2つを派手な色に |
| 4 | **形**を個性的に | 1 | 1つだけ変わった形に（オーバーサイズ等） |
| 5 | **形**を個性的に | 2 | 2つを変わった形に |
| 6 | **形**をとても個性的に | 2 | 2つを極端な形に（とても大きい・膨らみすぎ等） |
| 7 | **チグハグ** | 1 | 1つを全く別の服に差し替え |
| 8 | **チグハグ** | 2 | 2つを全く別の服に差し替え |
| 9 | **チグハグ** | 3 | 3つを全く別の服に差し替え |
| 10 | **チグハグ** | 全部 | 全パーツを全く別の服に（最大カオス） |

## VTO APIのパーツ対応

VTO APIは upper_body / lower_body / full_body 単位で服を差し替える。

| 服のパーツ | APIカテゴリ |
|-----------|-----------|
| ジャケット | `upper_body` |
| シャツ     | `upper_body`（ジャケットと同じ） |
| 長ズボン   | `lower_body` |
| 全体       | `full_body` |

※ ジャケットとシャツは同じ `upper_body` のため、同時には変えられない。
  「2つを変える」場合は `upper_body` + `lower_body` の組み合わせで考える。

## トリガー条件

- 「レベル10のファッション」「スコア7にして」「score 3 fashion」
- 「最高にfunny」→ 10、「ビジネス」「普通」「フォーマル」→ 1

---

## 実行手順

### ステップ1: スコアを特定する

メッセージからスコア(1〜10)を読み取る。

### ステップ2: 変化の内容を決める

スコアの体系に従い、今回何をどう変えるかを具体的に決める。
**同じスコアを連続して頼まれた場合は、前回と違うパーツ・違う服を選ぶこと。**

#### スコア1（ビジネススーツ）
ビジネススーツの参照画像を選ぶ。
- Wikipedia: `https://en.wikipedia.org/wiki/Suit_(clothing)` や `https://en.wikipedia.org/wiki/Business_casual`
- 革靴・長ズボン・白シャツ・ジャケットが揃ったビジネススーツ写真を使う
- `full_body` で適用

#### スコア2〜3（色を個性的に）
スーツの**形はそのまま**で、色だけが大胆な参照画像を選ぶ。

変える組み合わせの例（毎回クリエイティブに選ぶこと）:
- スコア2（1パーツ）: 蛍光ピンクのジャケット / ブライトレッドのパンツ / 派手な柄シャツ
- スコア3（2パーツ）: 上記から2つを組み合わせる

Wikipedia検索例:
- 派手なジャケット: `https://en.wikipedia.org/wiki/Tartan` / `https://commons.wikimedia.org/wiki/Category:Colourful_suits`
- 派手なシャツ: `https://en.wikipedia.org/wiki/Dress_shirt` → 派手な柄もの
- 派手なパンツ: `https://en.wikipedia.org/wiki/Trousers` → colorful examples

#### スコア4〜6（形を個性的に）
色はフォーマル系でも、**形が独特**な参照画像を選ぶ。

変える形の例（スコアが上がるほど極端に）:
- スコア4（1パーツ軽め）: やや大きめジャケット / ワイドパンツ / ゆったりシャツ
- スコア5（2パーツ中程度）: オーバーサイズジャケット + バルーンパンツ
- スコア6（2パーツ極端）: 極端にオーバーサイズなジャケット + 膨らみすぎたバルーンパンツ

Wikipedia検索例:
- オーバーサイズジャケット: `https://en.wikipedia.org/wiki/Oversized_clothing`
- バルーンパンツ: `https://en.wikipedia.org/wiki/Balloon_trousers`
- パフスリーブ: `https://en.wikipedia.org/wiki/Puff_sleeve`
- ゆったりシャツ: `https://en.wikipedia.org/wiki/Peasant_blouse` / `https://en.wikipedia.org/wiki/Poet_shirt`

#### スコア7〜10（チグハグ）
フォーマルと全く関係ない服に差し替える。毎回違う服を選ぶこと。

差し替えの組み合わせ例:
- スコア7（1パーツ）: 下半身だけパジャマ / 上半身だけサッカーユニフォーム / 下半身だけスカート
- スコア8（2パーツ）: 上半身はアロハシャツ + 下半身はジャージパンツ
- スコア9（3パーツ）: 上半身は着ぐるみ上 + 下半身はバレエチュチュ → さらに全体を別の何かで重ねる
- スコア10（全部）: 上下それぞれ全く無関係な服 + full_bodyで最終的に別の何かを重ねる

Wikipedia検索例（チグハグ用）:
- パジャマ: `https://en.wikipedia.org/wiki/Pajamas`
- セーラー服: `https://en.wikipedia.org/wiki/Sailor_fuku`
- 着ぐるみ: `https://en.wikipedia.org/wiki/Onesie_(jumpsuit)`
- バレエ: `https://commons.wikimedia.org/wiki/Category:Ballet_tutus`
- スポーツウェア: `https://en.wikipedia.org/wiki/Tracksuit`
- 民族衣装: `https://en.wikipedia.org/wiki/Folk_costume`

### ステップ3: Wikipediaから参照画像URLを取得する

各パーツの服に対応するWikipediaページをWebFetchで取得し、
その服を着た人が写っているWikimedia Commons URLを取得する。

```
WebFetch(url, prompt="Find a direct full-resolution Wikimedia Commons image URL
(upload.wikimedia.org) showing a person wearing [clothing description].
Return the URL without thumbnail px sizing.")
```

URLが404 / NSFWエラーになった場合は別のURLを試す（最大3回）。

### ステップ4: 対象画像を特定する

1. ユーザー指定のパスがあればそれを使う
2. カレントディレクトリの `model.jpg` を使う
3. なければユーザーに確認

### ステップ5: スクリプトを実行する

**1パーツの場合（スコア1・2・4・7）:**
```bash
set -a && source .env && set +a
python3 funny_fashion.py <画像パス> <category> "<ref_url>"
```

**2パーツ以上の場合（チェーン実行）:**
```bash
set -a && source .env && set +a

# ステップA: 1つ目のパーツを適用
STEP1=$(python3 funny_fashion.py <画像パス> <category1> "<ref_url1>" | grep "完了" | sed 's/.*→ //')

# ステップB: 1つ目の出力を入力にして2つ目のパーツを適用
python3 funny_fashion.py "$STEP1" <category2> "<ref_url2>"
```

**3パーツ以上の場合はさらに続けてチェーン:**
```bash
STEP2=$(python3 funny_fashion.py "$STEP1" <category2> "<ref_url2>" | grep "完了" | sed 's/.*→ //')
python3 funny_fashion.py "$STEP2" <category3> "<ref_url3>"
```

### ステップ6: 結果を表示する

最終出力画像をReadツールで表示し、以下を説明する:
- スコアと選んだ変化の種類
- 変えたパーツ（upper_body / lower_body / full_body）
- 各パーツに使った参照画像の服の説明とURL

## エラー対応

| エラー | 対応 |
|--------|------|
| `error_download_image` | 参照URLが無効 → 別のWikipediaページでリトライ |
| `Potential NSFW content` | 別の参照画像URLを探してリトライ |
| `HTTP Error 404` | 別のURLを試す |
| `PERFECT_CORP_API_KEY` 未設定 | `.env` を確認するよう伝える |
