# TRAIL PASS SOSメール送信 設定手順（藤森さん側の作業）

サーバー側の送信処理は実装済みです。残りは「送信サービス（Resend）の登録」「DNS設定」「APIキーの登録」の3つで、所要時間は15分程度です。
**APIキーはチャットに貼らないでください。** 手順5の方法で直接データベースに登録します。

---

## 手順1：Resendに登録する

1. https://resend.com を開き「Sign Up」
2. メールアドレスとパスワードで登録（確認メールが届きます）
3. 無料プランでOKです（月3,000通・1日100通まで無料。SOS用途には十分です）

## 手順2：送信ドメインを追加する

1. Resendにログイン → 左メニュー「Domains」→「Add Domain」
2. Domain名に `mail.sallys.run` と入力
3. Regionは **Tokyo (ap-northeast-1)** を選択
4. 「Add Domain」を押すと、DNSレコードの一覧が表示されます。**この画面を開いたまま**次へ進んでください

## 手順3：ムームードメインでDNSレコードを追加する

1. ムームードメインのコントロールパネルにログイン
2. 「ドメイン操作」→「ムームーDNS」→ sallys.run の「変更」
3. 「カスタム設定」で、Resend画面に表示されたレコードを **3件** 追加します（2026-12-03の実際の画面で確認済みの形式）
- ムームーDNSの「サブドメイン」欄には、Resend画面のName欄の文字列を**そのまま**入力してください（末尾の `.mail` まで含めて表示されています）
- 追加するレコード：
| 種別 | サブドメイン欄 | 内容 |
|---|---|---|
| TXT | `resend._domainkey.mail` | Resend画面のDKIM値（`p=` で始まる長い文字列。コピーボタンで全文コピー） |
| CNAME | `rsend.mail` | Resend画面の値（`rsend-ap…mta.net`。コピーボタンで全文コピー） |
| CNAME | `send.mail` | Resend画面の値（`send.for…mta.net`。コピーボタンで全文コピー） |
- DMARC（`_dmarc` のTXT）は画面で「Recommended（推奨）」扱いの任意項目です。今回は入れなくて構いません
- 内容はResend画面の表示が正です。画面と違う場合はResend側を優先してください
4. **既存のレコードは絶対に消さないでください**（ムームーメールの送受信に影響します）。追加だけ行います
5. 「セットアップ情報変更」を押して保存

## 手順4：Resend側で認証を確認する

1. Resendの画面に戻り「Verify DNS Records」（または自動で認証が進みます）
2. Statusが **Verified** になれば完了です（反映まで数分〜1時間かかることがあります）

## 手順5：APIキーを発行して登録する

1. Resend →「API Keys」→「Create API Key」
- Name：`trail-pass`
- Permission：**Sending access**
- Domain：`mail.sallys.run` を選択（選べる場合）
2. 表示されたキー（`re_` で始まる文字列）をコピーします。**この画面でしか表示されません**
3. Supabaseの管理画面を開きます： https://supabase.com/dashboard/project/slgaaouigvygjdtdfduy/sql/new
4. 次のSQLを貼り、`ここにAPIキー` の部分をコピーしたキーに置き換えて「Run」を実行します

```sql
insert into private.tp_config (key, value)
values ('resend_api_key', 'ここにAPIキー')
on conflict (key) do update set value = excluded.value;
```

5. 実行できたら、このチャットで「登録した」とだけ教えてください（キーは送らないでください）

---

## 完了後

Muse側でテストSOSを発信し、テストレースの主催者メール（info@sallys.run）に届くことを確認して報告します。

### 送信仕様（実装済み）

- 送信元：`TRAIL PASS SOS <sos@mail.sallys.run>`
- 宛先：そのレースの主催者画面で登録した「SOS送信先メールアドレス」
- 件名：SOS ゼッケン◯◯ ◯◯さん（レース名）
- 本文：レース名・ゼッケン・選手名・発信時刻・位置（Google Mapsリンク）・主催者画面URL
- 送信タイミング：SOSがデータベースに記録された瞬間（オフライン送信で後から届いたSOSも、同期された時点でメール送信されます）
