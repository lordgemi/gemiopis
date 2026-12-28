# Connecting the channels

Do each part once. Keys go only into GitHub: [the repository's secrets page](https://github.com/lordgemi/gemiopis/settings/secrets/actions) > **New repository secret**. Never paste one in a chat or a file, because this repository is public. Menu names at Google and Meta change now and then.

## 1. The small website (both ask for one)
1. Open [the repository's Pages settings](https://github.com/lordgemi/gemiopis/settings/pages) (not the Pages screen in your account settings). Under Build and deployment, set Source to **GitHub Actions**.
2. Open [the Website workflow](https://github.com/lordgemi/gemiopis/actions/workflows/website.yml) > Run workflow.
3. You now have `https://lordgemi.github.io/gemiopis/` and `https://lordgemi.github.io/gemiopis/privacy.html`.

## 2. YouTube
1. Open [console.cloud.google.com](https://console.cloud.google.com), signed in with the Google account that owns the channel. Make a project, for example `opis-nanaman`.
2. APIs & Services > Library > **YouTube Data API v3** > Enable.
3. **Google Auth Platform** (OAuth consent screen): app name `Opis Nanaman Poster`, audience **External**, your email. Under Branding fill in the two web addresses above and the authorized domain `lordgemi.github.io`.
4. Audience > **Publish app**. Do this before step 6: while the app is in "Testing", the key dies after 7 days. You do not need to send it for verification.
5. Clients > Create client > **Web application**. Authorized redirect URI: `https://developers.google.com/oauthplayground`. Save the ID as secret `YT_CLIENT_ID` and the client secret as `YT_CLIENT_SECRET`.
6. Open [developers.google.com/oauthplayground](https://developers.google.com/oauthplayground). Gear icon > tick **Use your own OAuth credentials** > paste the two values.
7. Left side, "Input your own scopes", paste this line, then **Authorize APIs**:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly`
8. Choose the **Opis Nanaman** channel. At "Google hasn't verified this app" choose Advanced > continue (it is your own app). Allow both.
9. **Exchange authorization code for tokens**. Save the **Refresh token** as secret `YT_REFRESH_TOKEN`.

## 3. Facebook and Instagram (one key for both)
1. Instagram first: switch the account to **Professional (Creator)** and connect it to the Opis Nanaman Page (Page settings > Linked accounts). You can skip this and make a new key later.
2. Open [developers.facebook.com](https://developers.facebook.com) > My Apps > Create app. Use cases: **Manage everything on your Page** and **Manage messaging & content on Instagram**.
3. In both use cases, Customize > add the permissions named in step 4.
4. Open the [Graph API Explorer](https://developers.facebook.com/tools/explorer). Pick your app, "User token", and add: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`. **Generate Access Token**, and select the Opis Nanaman Page and Instagram account.
5. Paste that token in the [Access Token Debugger](https://developers.facebook.com/tools/debug/accesstoken) > Debug > **Extend Access Token**. Copy the long one.
6. Back in the Explorer, put the long token in the Access Token box, type `me/accounts` and Submit. Copy the `access_token` next to **Opis Nanaman**. (If the list is empty: in the Access Token Debugger, Granular Scopes shows the Page ID next to `pages_manage_posts`. Type `PAGE_ID?fields=name,access_token` with that number instead of `me/accounts`. No number there means the Page was not ticked in the popup.) Save it as secret `META_TOKEN`.
7. App settings > Basic: privacy policy address `https://lordgemi.github.io/gemiopis/privacy.html`, pick a category, save. Then switch the app to **Live** (or "Publish"). Until you do, only you can see the posts.

## 4. TikTok (through Buffer, optional)
Connect **only TikTok** in Buffer, make an API key there, save it as secret `BUFFER_API_KEY`.

## 5. Check, test, go live
Open [the Post workflow](https://github.com/lordgemi/gemiopis/actions/workflows/post.yml) > Run workflow:
- `check` only looks whether the keys work and belong to Opis Nanaman.
- `test` really uploads episode 1, but nothing public: private on YouTube, a draft on Facebook, checked but not published on Instagram. Delete the YouTube and Facebook test copies afterwards.
- `post` publishes. It is locked until `"live"` is `true` in `cast.json`. After that, one episode a day goes out by itself at about 7 PM Manila time.

If something needs a look, the robot opens an issue in this repository and GitHub emails you.
