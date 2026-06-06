---
name: security-review
description: 指定リポジトリまたはURLのセキュリティ脆弱性をレビューし、CVSS基本スコアを表示する。「セキュリティレビューして」「このリポジトリの脆弱性を調べて」「このURLのJSをチェックして」などで呼び出す。
---

# Security Review Skill

指定リポジトリまたはURLのセキュリティ脆弱性を調査し、各脆弱性にCVSS v3.1基本スコアを付与してレポートする。

## トリガー条件

- 「セキュリティレビューして」「脆弱性を調べて」「セキュリティチェック」
- 「このリポジトリを調べて」「このURLをチェックして」
- 引数なし → カレントディレクトリ（自分自身のリポジトリ）を対象にする

## 実行手順

### 1. 対象を特定する

引数の種類に応じて処理を分岐：

**a) リポジトリパスが指定された場合**
- そのディレクトリ配下のソースコードをレビュー

**b) URLが指定された場合**
- WebFetch でホームページのHTMLを取得
- インラインJS・外部JSファイルのURLを抽出
- 各JSをWebFetchで取得してレビュー
- Cookieフラグ、HTTPSリダイレクト、セキュリティヘッダーもチェック

**c) 引数なし（または「自分自身」「このリポジトリ」）**
- カレントディレクトリ（作業ディレクトリ）のコードをレビュー
- `find . -type f \( -name "*.py" -o -name "*.js" -o -name "*.ts" -o -name "*.go" -o -name "*.java" -o -name "*.rb" -o -name "*.php" \) | head -50` でファイル一覧取得
- `.env`、設定ファイル、依存関係ファイル（package.json, requirements.txt等）も確認

### 2. セキュリティレビューを実施する

以下のカテゴリを体系的にチェックする：

**インジェクション系**
- SQLインジェクション（プレースホルダ未使用、文字列結合クエリ）
- コマンドインジェクション（os.system、subprocess with shell=True、eval）
- XSS（innerHTML、document.write、unsanitized user input）
- XXE（XML外部エンティティ）
- テンプレートインジェクション

**認証・認可**
- ハードコードされたシークレット・APIキー・パスワード
- 弱いハッシュアルゴリズム（MD5、SHA1）
- JWTの検証省略・弱い署名
- セッション管理の不備
- 不適切なアクセス制御

**設定・通信**
- HTTPSでなくHTTPの使用
- 証明書検証の無効化（verify=False等）
- CORSの過剰な許可（*）
- セキュリティヘッダーの欠如（CSP、HSTS、X-Frame-Options等）
- デバッグモードの本番有効化

**依存関係**
- requirements.txt / package.json の既知脆弱ライブラリ（バージョンから推定）
- 廃止・メンテナンス停止パッケージ

**情報漏洩**
- スタックトレースの露出
- 過剰なログ出力（パスワード・トークンのログ）
- `.env`ファイルのgit追跡
- エラーメッセージへの内部情報の含有

### 3. CVSS v3.1 基本スコアを算出する

各脆弱性について以下の8指標を評価してスコアを計算する：

| 指標 | 略称 | 選択肢 |
|------|------|--------|
| Attack Vector | AV | Network(N) / Adjacent(A) / Local(L) / Physical(P) |
| Attack Complexity | AC | Low(L) / High(H) |
| Privileges Required | PR | None(N) / Low(L) / High(H) |
| User Interaction | UI | None(N) / Required(R) |
| Scope | S | Unchanged(U) / Changed(C) |
| Confidentiality | C | None(N) / Low(L) / High(H) |
| Integrity | I | None(N) / Low(L) / High(H) |
| Availability | A | None(N) / Low(L) / High(H) |

スコア範囲：
- **Critical**: 9.0 〜 10.0
- **High**: 7.0 〜 8.9
- **Medium**: 4.0 〜 6.9
- **Low**: 0.1 〜 3.9
- **None**: 0.0

### 4. レポートを出力する

以下の形式でMarkdownレポートを出力する：

```
# セキュリティレビューレポート
対象: <リポジトリパスまたはURL>
日時: <実施日時>
脆弱性件数: Critical X / High X / Medium X / Low X

---

## [CRITICAL] <脆弱性タイトル>
**CVSSスコア**: 9.8 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H)
**場所**: `ファイルパス:行番号`
**概要**: <何が問題か>
**影響**: <攻撃された場合の影響>
**修正案**: <具体的な修正方法・コード例>

---

## [HIGH] <脆弱性タイトル>
...
```

脆弱性が見つからない場合は「問題は検出されませんでした」と明示する。

## 注意事項

- 倫理的・合法的な範囲でのレビューのみ実施する
- 外部URLへのアクセスはWebFetchで読み取りのみ
- 実際のエクスプロイト（攻撃）は行わない
- CVSSスコアはコードの静的解析に基づく推定値であることを明示する
