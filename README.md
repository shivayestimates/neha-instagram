# Neha on Instagram: automatic posting

You put photos and Reels into day folders. GitHub posts them at the right time. You never need to change the code.

- **Packs** are zip files with the photos, Reels and captions. They go on the repository's **Releases** page.
- **The robot** opens the packs and posts each day at its time.

2 January to 28 February 2027 is ready in the packs.

**This guide:** Parts A to E are done once. After that you only need "Every new month".

---

## Part A. Get ready (10 minutes)

You need a computer for the setup.

1. In the Instagram app, open Neha's profile and change it to a **professional account**. Choose **Creator**.
2. Make a free account at github.com. Choose the username carefully, because people can see it.

## Part B. Put the files on GitHub

Everything here is done on github.com, in the browser.

**First, the robot (small)**

1. Click **+ > New repository**. Name it `neha-instagram`, choose **Public**, and click **Create repository**. If you already made one, use that.
2. Unzip `1_Robot.zip`. Open the folder inside it until you see `robot`, `settings.json` and `README.md`.
3. In the repository, click **Add file > Upload files**. If the repository is empty, click the link **uploading an existing file**.
4. Drag in `robot`, `settings.json` and `README.md`. Click **Commit changes**.

**Second, the timer**

1. Click **Add file > Create new file**.
2. In the name box, type exactly `.github/workflows/instagram.yml`. Each `/` makes a folder.
3. Open `Timer_file.txt`, select all of it, copy, and paste it into the big empty box.
4. Click **Commit changes**.

**Third, the packs (big)**

**Don't unzip the packs.** Upload the zip files as they are.

1. Open the repository's main page. On the right side, click **Releases**, then **Create a new release**.
2. Click **Choose a tag** (or **Select tag**), type `packs`, and click **Create new tag**.
3. Write `Packs` as the title.
4. Drag the pack zip files into the box that says **Attach binaries by dropping them here**. You can do one at a time.
5. Wait until every file has finished uploading.
6. Click **Publish release**.

To add more packs later, open the same release, click the pencil, drag in the new zip, and click **Update release**.

> The repository must be public, because free GitHub accounts need that for Part C. Anyone who finds it can download the coming photos and Reels. Never put case videos or passwords here.

## Part C. Switch on GitHub Pages

Instagram collects each file from a web address, and this gives it one.

1. Open the repository on github.com.
2. Go to **Settings > Pages**.
3. Under **Source**, choose **GitHub Actions**.

## Part D. Get Neha's Instagram token

The token lets GitHub post as Neha.

1. Open **developers.facebook.com** and log in with a Facebook account.
2. Go to **My Apps > Create App**. Any name is fine. For the use case, choose **Manage messaging & content on Instagram**.
3. On the app's dashboard, click **Customize the Manage messaging & content on Instagram use case**. Then choose **API setup with Unified login** on the left. If it is missing, connect the app to a business portfolio in **App settings > Basic**.
4. Under **Configure your app**, click **Create new configuration**. Check that `instagram_basic` and `instagram_content_publish` are in it. Choose **Never** for the token's expiry if you can. Click **Use this configuration**.
5. Under **Generate access tokens**, click **Add account** and invite Neha's account as an Instagram Tester. Accept it on instagram.com under **Settings > Website permissions > Apps and websites > Tester invites**. Then click **Generate token**, choose her account, and copy the token. It is shown only once.
6. On github.com, open the repository: **Settings > Secrets and variables > Actions > New repository secret**.
7. Name: `IG_TOKEN`. Secret: paste the token. Click **Add secret**.

Meta changes the names of these menus now and then, so a button may look a little different.

> Never send this token to anyone or write it in a file. Whoever has it can post as Neha.

If the token has an end date, GitHub sends you a message about 12 days before. Then repeat steps 5 to 7 and replace the old secret.

## Part E. Test it

1. On github.com, open the **Actions** tab. If it asks, click the green button to enable workflows.
2. Click **Instagram** on the left, then **Run workflow**.
3. Leave it on **Check everything** and click the green **Run workflow** button.
4. Open the run after a minute. You should see "Connected to Instagram account" with Neha's username, and a table of all waiting posts.
5. To test a real post, run it again with **Post one now** and write a folder such as `photos/2027-01/02`. **This really posts it.** Check the photos, caption and AI label on Instagram.

Now it runs by itself every day.

---

## Every new month

1. On your computer, make a folder for each day, like this:

```
photos/2027-03/05/     1.jpg, 2.jpg, 3.jpg and caption.txt
reels/2027-03/05/      reel.mp4 and caption.txt
```

2. In a `photos` day, put 1 to 10 photos. They post in name order, so name them `1`, `2`, `3`.
3. In a `reels` day, put **one** video.
4. Write the caption and hashtags in `caption.txt`, in every day folder.
5. Select the `photos` and `reels` folders together, right-click, and choose **Compress to ZIP file**. One zip can have any number of days, up to 2 GB.
6. On github.com, open **Releases**, click the pencil on your release, drag in the zip, and click **Update release**.
7. Open **Actions > Instagram > Run workflow** with **Check everything**. It lists every waiting post and anything that needs fixing.

**A day with no files is skipped.** You don't need to fill every day.

### Change or skip one day

**Only the caption or the date's message**

1. On github.com, click **Add file > Create new file**.
2. In the name box, type the day, like `reels/2027-02/05/caption.txt`.
3. Write the new caption and click **Commit changes**. It is used in place of the one in the pack.

To skip that day, write only the word `SKIP`.

**The photos or the Reel:** make a small zip with just that day, including `caption.txt`, and add it to the release. The newest pack wins.

### Reels that need a song from Instagram

GitHub cannot add songs from Instagram's music library. Write the song on the first line of `caption.txt`:

```
SONG: Lokan Do Do Yaar Banaye, from the start

दुनिया दो-दो रखे तो चुप... 😌
#Neha #Afwahganj
```

GitHub then sends you a reminder before the time, and you post that Reel yourself. If the song is already inside the video, leave this line out.

### A different time for one day

Write it on the first line of `caption.txt`:

```
TIME: 8:30 PM

Caption starts here
```

The robot works from 9:00 AM to 9:59 PM, Indian time.

### Different times for every week

Open `settings.json` on github.com, click the pencil, change the times, and commit.

---

## Files you can use

| | Photos | Reels |
|---|---|---|
| Type | JPG, PNG, WEBP | MP4, MOV |
| Number in a day | 1 to 10 | 1 |
| Shape | Any. Tall photos are cropped to 4:5 | 9:16 is best |
| Size | Any | Under 300 MB |

- The robot prepares a copy for Instagram. Your own files are not changed.
- Use the same shape for all photos in one set, because Instagram crops them all to match the first.

## Messages you may get

They arrive as GitHub "issues". Keep GitHub notifications on, by email or in the GitHub phone app.

| Message | What to do |
|---|---|
| Post by hand | Post that Reel yourself, with the song shown |
| Did not post | Open the link and read the line that starts with PROBLEM |
| Add new posts | The posts are nearly finished. Add the next month |
| Make a new Instagram token | Do Part D again, steps 5 to 7 |

If a post fails, GitHub keeps trying for 3 hours. After that, use **Post one now**.

## Stop or skip

- **Skip one day:** see "Change or skip one day" above.
- **Stop everything:** Actions > Instagram > the three dots > **Disable workflow**.
- **No AI label:** change `"ai_label": true` to `false` in `settings.json`. Keep it on for Neha, because she is AI-made.

## Good to know

- **If a date moves,** such as the trailer or a case, change that day's caption. Otherwise it goes out on the old date.
- **Days already past are not posted** when you start late. Post them yourself.
- **Old packs** can be deleted from the release once all their days are over.
- **Stories, the bio link and replies** are still done by hand.
