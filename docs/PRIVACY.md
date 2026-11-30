# Privacy checklist

**English** · [Русский](PRIVACY.ru.md)

The site is public, and git history keeps everything that ever got into it. Go through this list before the first publish and before every big update.

## What not to commit

- [ ] Passwords, tokens, API keys, `.env` files, private SSH keys (`id_rsa`, `*.pem`). The site doesn't need any of them.
- [ ] Scans and photos of documents: passport, student ID, record book, social security number, bank cards.
- [ ] Original phone photos (`.heic`, RAW) and screenshots with other people's messages, email or browser tabs.
- [ ] Drafts and personal notes. The `drafts/` and `private/` folders are for them; both are in `.gitignore`.
- [ ] Other people's code and course materials that may not be shared: lab assignments, and solutions if the course rules forbid publishing them.

If a secret did get into a commit, deleting the file in the next commit is not enough: it stays in the history.
First revoke the secret (change the password, reissue the token), then clean the history (`git filter-repo`) and force push.

## Photos: EXIF and geolocation

A photo file usually stores the shooting location, the phone model, the date and the time. Remove them before publishing.

- [ ] Strip the metadata. Any of these works:
  - `exiftool -all= -overwrite_original photo.jpg` (install with `brew install exiftool`);
  - `magick photo.jpg -strip photo-clean.jpg` (ImageMagick);
  - on macOS in Preview: Tools → Show Inspector → GPS tab → "Remove Location Info". This removes only the coordinates.
- [ ] Check the result: `exiftool photo.jpg` must not show GPS, serial numbers or the owner's name.
- [ ] Look at the image itself: a house number, an address sign, a pass, a laptop screen, reflections.
- [ ] Put only the cleaned copy into the repository, and only at the size you need.

## What not to publish about yourself

- [ ] Home address, dorm room number, exact schedule and usual routes.
- [ ] Full date of birth, document numbers, student ID number.
- [ ] Personal phone number. Email and a link to GitHub or Telegram are enough for contact.
- [ ] Your main email address if your bank and government services are tied to it. A separate address for the site is better:
      an address on a web page gets harvested by spam bots.
- [ ] Other people's data (classmates' names, photos, messages) without their consent.
- [ ] Your group number and study stream, if you don't want to be easy to find in lists.

## Before publishing

- [ ] `python build.py --placeholders` shows only the placeholders you left on purpose.
- [ ] `git status` and `git diff --cached` show no extra files.
- [ ] `git log -p` for the new commits contains no secrets.
- [ ] Git is set up with a name and an email you are ready to show: they are visible in every commit.
      The email must be verified in your GitHub account, otherwise the commits won't be linked to you.
      GitHub can give you an address like `…@users.noreply.github.com` (Settings → Emails → Keep my email addresses private).
- [ ] "Enforce HTTPS" is on in Settings → Pages.

## What the site does by itself

- Loads nothing from third-party servers: fonts, scripts and styles sit next to the site. There is no analytics and no counters.
- Uses no cookies. The browser's `localStorage` keeps the chosen theme and language, and `sessionStorage` keeps the terminal command history.
  If `localStorage` is unavailable (private mode, an embedded frame), the theme and language are kept in `window.name` until the tab is closed.
  The next site opened in the same tab can read that property, so only these two values are written there, for example `{"lab":{"theme":"dark","lang":"en"}}`.
  This data never leaves the browser.
- Has no forms that send anything.
- External links open with `rel="noopener noreferrer"`: the site you link to doesn't learn where the visitor came from.

What the site can't do: GitHub, as the host, sees visitors' IP addresses and keeps its own logs. This is covered by GitHub's policy and can't be changed from the repository.
