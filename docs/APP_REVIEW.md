# App Review checklist

Submit each permission **separately**. Meta rejects bundles that describe three
features in one submission.

## Per-permission submission

| Permission | What to write | What the screencast must show |
|---|---|---|
| `instagram_business_basic` | "Connect the creator's Instagram professional account to our dashboard and display their profile and recent media." | Login with Instagram → consent screen listing the scope → redirect back → profile and media visible in the dashboard |
| `instagram_business_manage_comments` | "Read comments on the creator's own posts and publish public replies from the dashboard." | A new comment on a post → appears in our activity feed → public reply posted → reply visible on Instagram |
| `instagram_business_manage_messages` | "Send a private reply to a comment and continue the conversation in DMs to answer booking enquiries." | Comment with keyword → private reply delivered → DM conversation → booking details saved |

## Screencast rules

- Record on the **deployed** app with a real Instagram account, not localhost.
- Show the full OAuth consent screen; Meta must see the scope names.
- Show the Instagram app side-by-side proving the message/comment actually landed.
- No cuts that hide what happened. No mock data on screen.
- 2–5 minutes per permission is plenty.

## Required before submission

- [ ] Business Verification approved
- [ ] Public privacy policy URL (states what data is stored, for how long, how to delete)
- [ ] Data deletion callback URL or documented deletion instructions
- [ ] App icon, category, and a working "website" URL
- [ ] Test user credentials provided to reviewers, if login is required
- [ ] Every permission the app requests is actually used in the product

## After approval

- Switch the app to **Live** mode.
- Keep the token refresh job running; long-lived tokens expire in ~60 days.
- Re-check the Graph API changelog each version bump; pin `GRAPH_API_VERSION`.

## Honest note

Nothing in this repository has been submitted to Meta. Until approval, the tool
works only for the account owner and app testers, and the dashboard says so.
