# Meta Developer setup (do this once, in this order)

Anything here that says **YOU** means it needs your Facebook/Instagram login.
No AI agent and no code can do these steps for you.

## 1. Instagram account type

`@deejaymannyofficial` must be a **Business** or **Creator** account.
In the Instagram app: Settings → Account type and tools → Switch to professional
account. Personal accounts cannot use the messaging or comment APIs at all.

## 2. Create the Meta app

1. Go to <https://developers.facebook.com/apps> → **Create app**.
2. Use case: **Manage everything on your Page** / add the **Instagram** product.
3. Note your **App ID** and **App Secret** → these become `META_APP_ID` and
   `META_APP_SECRET`. The secret is server-side only; never send it to the browser.

## 3. Connect your Instagram account

1. In the app dashboard: Instagram → **API setup with Instagram login**.
2. Add your Instagram account as a tester / connect it.
3. Add the OAuth redirect URI **exactly** as it appears in `META_REDIRECT_URI`,
   e.g. `http://localhost:8000/api/v1/auth/instagram/callback`.
   A trailing-slash difference is the most common cause of failure.

## 4. Permissions

Request only these three:

| Scope | Purpose |
|---|---|
| `instagram_business_basic` | profile, media, comments |
| `instagram_business_manage_comments` | read comments, post public replies |
| `instagram_business_manage_messages` | DMs, private replies, incoming messages |

Do not add publishing or insights scopes you do not use; they slow review down.

## 5. Webhooks

1. Expose your API over HTTPS. For local testing use a tunnel (ngrok/cloudflared);
   Meta cannot call `localhost`.
2. Webhook callback URL: `https://<your-host>/webhooks/instagram`
   (implemented in Stage 4).
3. Verify token: any random string you choose → `META_WEBHOOK_VERIFY_TOKEN`.
   It must match on both sides.
4. Subscribe to the **comments** and **messages** fields.

## 6. Standard Access first

While the app is in Development mode, only people with a role on the app can use
it. That is enough to connect your own account, test end to end and record the
screencast for App Review. The dashboard will show each scope as
`standard_access`, not `approved`, until Meta approves it.

## 7. Business Verification and App Review

See [APP_REVIEW.md](APP_REVIEW.md). You will need:

- a legal business name/address and supporting documents,
- a public privacy policy URL,
- a data-deletion URL or instructions,
- a screencast per permission showing the real feature working.

## 8. What the platform will never do

- Ask for or store your Instagram password (OAuth tokens only).
- Send bulk or cold DMs.
- Claim a permission is approved when Meta has not approved it.
- Bypass App Review or rate limits.
