# ReaderWrangler User Guide

*Wrangle your reader chaos — Your books, your order.*

You have hundreds (maybe thousands) of Kindle books, and great reads are buried in the pile. ReaderWrangler imports your Amazon library and gives you a visual book explorer to organize, rediscover forgotten favorites, and never lose track of what to read next.

This guide covers everything from first setup to power-user workflows.

---

## Table of Contents

1. [Getting Started](#getting-started)
2. [Mobile Setup](#mobile-setup)
3. [Organizing Your Library](#organizing-your-library)
4. [Finding Books](#finding-books)
5. [Managing Your Data](#managing-your-data)
6. [Keyboard Shortcuts](#keyboard-shortcuts)
7. [Power User Tips](#power-user-tips)
8. [Troubleshooting](#troubleshooting)
9. [FAQ](#faq)

---

## Getting Started

### Step 1: Set Up the Relay

The relay is a secure, encrypted connection between Amazon and ReaderWrangler. It lets you import your library with one click.

1. Open ReaderWrangler on your desktop browser
2. Go to **File > Relay Setup**
3. Follow the prompts to generate your encryption keys and bookmarklet
4. Drag the bookmarklet to your browser's bookmarks bar

Your credentials are unique to you. All data is encrypted end-to-end — nobody (including the relay server) can read your library data.

### Step 2: Import Your Library

1. Click your **Library Download** bookmarklet — it navigates to the right Amazon page automatically
2. Wait for the fetcher to finish (roughly 1-2 minutes per 1000 books)
3. Back in ReaderWrangler, go to **File > Import from Relay**
4. Your books appear in the Inbox, ready to organize

### Step 3: Import Collections (Optional)

To get your Amazon reading status (Read/Unread) and collections:

1. Click your **Collections Download** bookmarklet (navigates to the right page automatically)
2. Import from Relay in ReaderWrangler

### Step 4: Import Your Wishlist (Optional)

The wishlist bookmarklet works from any Amazon book product page, series page, or author page:

1. Navigate to a book, series, or author page on Amazon
2. Click your **Wishlist Download** bookmarklet
3. Import from Relay in ReaderWrangler
4. Wishlist books appear with a heart badge on their covers

---

## Mobile Setup

ReaderWrangler has a dedicated mobile viewer for browsing your library on your phone.

### Pairing with Desktop

1. On your **phone**, open ReaderWrangler (readerwrangler.com)
2. The pairing screen appears with a camera viewfinder
3. On your **desktop**, go to **File > Relay Setup** — a QR code is displayed
4. Point your phone's camera at the QR code
5. Your phone and desktop are now paired. Your phone will automatically stay in sync with any changes you make on desktop.

**Alternative**: You can also pair by entering your Channel ID and Passphrase manually, or by importing a credentials file.

### What You Can Do on Mobile

- Browse your library with dashboard shelves showing each folder
- Navigate folders and subfolders
- View pinned tag collections
- Search across titles, authors, series, tags, and notes
- Sort by Manual Order, Date Added, Title, Author, or Rating
- Switch between cover grid and list views
- Tap any book for full details (description, reviews, ratings, price)
- View on Amazon directly from book detail
- Toggle between Light, Dark, and Auto themes
- Filter to Deals Only (books at or below your price goal)

Mobile is a **read-only viewer** — organize on desktop, browse anywhere.

### Keeping Mobile in Sync

Your desktop pushes updates to the relay automatically. On mobile, pull down or reopen the app to get the latest. If you reorganize on desktop, your mobile view updates next time it syncs.

### Credentials

Don't worry too much about credentials. If you ever lose them, you can generate a new set from **File > Relay Setup** on desktop — you'll just need to reinstall the bookmarklet and pair your phone again.

---

## Organizing Your Library

### The Book Explorer

ReaderWrangler's Book Explorer works like a file explorer (think Windows File Explorer, macOS Finder, or any file manager) — except instead of files, you're organizing books. The left pane shows your folder tree; the right pane shows the books inside the selected folder.

Anything you'd do with files in a file explorer, you can do with books here: create folders, nest them, drag and drop, cut/copy/paste, rename, delete. Plus you get book-specific features like cover grid view, ratings, reviews, and metadata.

### Moving Books

- **Drag and drop**: Drag books onto any folder in the left pane
- **Cut/Copy/Paste**: Ctrl+X or Ctrl+C, navigate to target folder, Ctrl+V
- **Context menu**: Right-click > **Move to** or **Copy to** and pick a folder

A book can live in multiple folders at once. **Copy to** places a book in an additional folder without removing it from the current one. **Move to** relocates it.

### The Inbox

New books from Import from Relay land in the **Inbox**. Think of it as your sorting tray — organize books into folders from here.

### Auto-Organize Wizard

For large libraries, the wizard can create folders automatically:

1. Click the wand icon (🪄) in the folder tree header
2. The wizard analyzes books in your Inbox and groups them by author
3. Configure the minimum books threshold (how many books an author needs to get a folder)
4. Optionally create series subfolders within author folders
5. Preview the folder structure before committing
6. Click **Organize Now** — one Ctrl+Z undoes the entire operation

### Tags

Tags are flexible labels you define and apply to any book:

- Right-click a book > **Tags** to add or remove tags
- Drag a book onto a pinned tag view in the left pane to tag it
- **Pin a tag** to make it appear as a virtual folder in the left pane
- Tag views support manual ordering, just like regular folders
- Manage all tags from the Tags filter dropdown > **Manage Tags**

### Deleting Books

Delete a book (DEL key or right-click > Delete) and it moves to the Trash Bin at the bottom of the folder tree. Restore it anytime by right-clicking > **Restore**, or dragging it back to a folder. Ctrl+Z also works immediately after deleting.

To permanently remove books, right-click in the Trash > **Empty Trash** or **Delete Permanently** on individual books. Permanent deletes are synced to the relay so the books won't return on next import.

### Editing Book Details

Double-click any book (or click its row in list view) to open the book detail dialog:

- Click the **pencil icon** in the header to edit Title, Author, Series, Position, and Notes inline
- Changes are protected from being overwritten by future Amazon imports
- **Bulk edit**: Select multiple books, right-click > Edit > Author, Series, Position, or Ownership

### Hiding Books

Right-click a book > **Hide Books** to hide it from normal views. Hidden books only appear when you enable **Show Hidden** in the toolbar. Useful for books you don't want to see but don't want to delete.

---

## Finding Books

### Search

The search box at the top filters books by title and author:
- Results update as you type
- Search history is saved (up to 15 recent searches)
- Use arrow keys to navigate history, Enter to select
- Works across all views (All Books, folders, tag views)

### Filters

The toolbar provides layered filters that can be combined:

| Filter | Options |
|--------|---------|
| **Read Status** | Read, Unread, Unknown |
| **Ownership** | Purchased, Wishlist, Sample, Borrowed, Prime, Kindle Unlimited, KOLL, Comixology, Orphan (removed from Amazon) |
| **Tags** | Any combination of your tags |
| **Amazon Rating** | 1+ through 5+ stars |
| **My Rating** | 1+ through 5+ stars, or Unrated |
| **Collections** | Filter by Amazon collection name, or "Not in collection" |
| **Series** | Filter by series name, or "Not in series" |
| **Date Added** | Last 30/90 days, last 12 months, this year, last year, or custom date range |
| **Deals Only** | Books where current price is at or below your price goal |
| **Show Hidden** | Include hidden books in results |

### Sorting

Click the sort indicator in the toolbar to open the sort picker:
- Sort by any column: Title, Author, Date Added, Rating, My Rating, Series, Price, Page Count, and more
- Click to sort, click again to reverse direction
- **Shift+click** to add a secondary sort
- **Manual Order** preserves the order you've set by dragging books within a folder

### Grouping

Toggle the Group button in the toolbar to insert collapsible dividers between groups of books. Groups follow the current sort column — sort by Author and you get author groups, sort by Series and you get series groups. Click any group header to collapse/expand it.

### Cover Badges

In cover grid view, books display visual indicators:
- **Top-right**: Amazon rating (gold star)
- **Bottom-right**: Read status (green checkmark)
- **Top-left**: Collections count, wishlist heart
- **Bottom-left**: Price tag (green when at goal price)
- **Ownership badges**: SAMPLE, BORROWED, KU, etc.

---

## Managing Your Data

### Import from Relay

**File > Import from Relay** pulls the latest library data from the relay. A progress dialog shows the import status and how many new books were added. Your existing organization (folders, tags, positions) is preserved — only book metadata gets updated.

**How often to import**: Whenever you buy new books, or periodically to refresh prices, ratings, and reviews.

### Save and Restore Backups

- **File > Save Backup**: Saves a complete snapshot of your library and organization as a file. Includes books, folders, tags, settings, and relay credentials. It works at any moment, even while your library is still loading.
- **"… (incomplete).json"**: If part of your library couldn't be read when you saved, the file's name says "(incomplete)", and the message after saving says exactly what's missing. Everything else is in it. Keep your last complete backup too.
- **File > Restore Backup**: Puts your library back as the backup has it. When a backup is damaged or doesn't have part of your library — an older one made before Book Lists, say — Restore keeps what you have for that part instead of refusing the whole file, and before it changes anything it shows you what it will replace, keep and add. Inside the backup, a book, folder, Book List, Search or tag it can't use (a book with no ID, say) is left out and named — everything else is restored.
- **File > Restore from Relay…**: Brings your library back from your cloud library — books, folders, Book Lists, Searches and tags — with no backup file. It always shows what it will do first, dated with when your cloud library last saved your library, and it sends nothing back. Greyed out until Cloud Sync is set up.

Keep backups in cloud storage (Google Drive, Dropbox, OneDrive) for safekeeping. Backups include your relay credentials, so they double as disaster recovery.

### Data Status

**File > Data Status** shows a health summary of your library:
- Total books, books with collections, books with descriptions
- Duplicate detection with cleanup option
- Relay connection status
- Last import date

### Relay Setup

**File > Relay Setup** lets you:
- View your current relay credentials (Channel ID and Passphrase)
- Generate new credentials (if setting up for the first time)
- Enter existing credentials (if restoring access on a new device)
- View and install bookmarklets for each fetcher

### Reset App

**Tools > Reset App** clears all data and returns to a fresh state. This is irreversible — save a backup first if you want to keep anything. If you have relay credentials, you can restore your library by setting up the relay again and importing.

---

## Keyboard Shortcuts

On a Mac, use **⌘ (Command)** wherever this says **Ctrl** — the app shows ⌘ itself.

### Selection & Clipboard

| Shortcut | Action |
|----------|--------|
| **Click** | Select a single book |
| **Ctrl+Click** | Toggle selection (add/remove) |
| **Shift+Click** | Select range of books |
| **Ctrl+A** | Select all visible books |
| **Ctrl+X** | Cut selected books |
| **Ctrl+C** | Copy selected books |
| **Ctrl+V** | Paste books into current folder |
| **Esc** | Clear selection and clipboard |

### Actions

| Shortcut | Action |
|----------|--------|
| **Del** | Delete selected books (move to Trash) |
| **Del** (in Trash) | Permanently delete selected books |
| **Del** (in tag view) | Remove tag from selected books |
| **F2** | Rename current or selected folder |
| **Ctrl+Z** | Undo |
| **Ctrl+Y** | Redo |
| **Ctrl+Shift+Z** | Redo (alternative) |

### Navigation

| Shortcut | Action |
|----------|--------|
| **Alt+Left** | Navigate back |
| **Alt+Right** | Navigate forward |
| **Esc** | Close dialog, context menu, or toast |
| **Arrow keys** | Navigate between books in detail dialog |

---

## Power User Tips

### Themes

Go to **View > Theme** (desktop) or the hamburger menu (mobile) to switch between:
- **Auto (System)** — matches your OS preference
- **Light**
- **Dark**
- **High Contrast Light**
- **High Contrast Dark**

### Wishlist Price Goals

Right-click a wishlist book > **Set Price Goal** to set a target price. When the book's price drops to your goal, it appears in the **Deals Only** filter. Preset options: $0.99 through $4.99, or set a custom amount.

### Series & Author Bulk Import

On an Amazon series page or an author's page, click the bookmarklet and choose **Add Series to Wishlist** or **Add Bibliography to Wishlist** to add a whole series or an author's books to your wishlist at once. For an author, you choose the language first (only the languages that author has, or All languages) and see how many Kindle books match; it adds Kindle books only, and skips any already in your library. Any tab of the author's page works.

### Folder Organization Strategies

**Status-Based**:
- "Currently Reading", "Next Up", "Read", "Want to Read Eventually"

**Author/Series**:
- Use Auto-Organize Wizard to create author folders with series subfolders automatically

**Genre + Priority**:
- Top-level genre folders, with "Priority" subfolders for books you want to read next

**Tip**: A book can be in multiple folders (Copy to). Put a book in both "Sci-Fi" and "Next Up" without removing it from either.

### Drag and Drop Tips

- Drag books onto folders in the left pane to move them
- Hold **Ctrl** while dropping to **copy** instead of move
- Drag books onto subfolders shown in the right pane (list or cover view)
- Drag a folder onto another folder to nest it
- Drag a folder onto "My Library" to move it to the top level
- Drag from Trash to any folder to restore a deleted book there

### Collapse All

Click the **▲** button next to "My Library" to collapse all folders at once. The button appears when any folder is expanded and disappears when all are collapsed.

---

## Troubleshooting

### Fetcher Issues

**Bookmarklet not working on Amazon**
- Make sure you're on [amazon.com/yourbooks](https://www.amazon.com/yourbooks) (not the mobile site)
- You must be logged into Amazon
- Try refreshing the Amazon page and clicking the bookmarklet again
- Check the browser console (F12) for error messages

**Fetcher says "Backup data found on relay instead of library data"**
- This means the relay contains a backup snapshot instead of fetcher data
- Run the library fetcher again to push fresh library data to the relay
- Then import from relay in the app

**Import shows 0 new books**
- The fetcher is incremental — it stops when it reaches books you already have
- This is normal if you haven't bought new books since last import
- Enrichment (descriptions, reviews, prices) still runs even when no new books are found

### App Issues

**Organization not persisting between sessions**
- Don't use private/incognito mode — data doesn't persist there
- Check that your browser allows site data storage
- Use **File > Save Backup** periodically as an external safety net

**Can't find a book I know I own**
- Check if filters are active (clear all filters first)
- Search by title or author
- The book may be in Trash — check the Trash Bin at the bottom of the folder tree
- If you just imported, the book is in the Inbox

**"ReaderWrangler couldn't load"**
- Part of the app didn't arrive from the internet. Your library is safe — it wasn't touched.
- Check your internet connection, then press **Reload the page**. If reloading doesn't help, the website part of the app comes from may be down — try again later.
- Don't reset: your library is fine.

**"Something went wrong"**
- The app loaded but stopped with an error while starting. Press **Reload the page** — that's often enough to fix it.
- If you see the screen again, press **Report this problem** first, so we can fix it. Then press **Save, reset and restore…**. It saves your books, folders and settings to a backup file, erases everything ReaderWrangler keeps in this browser, then reopens ReaderWrangler and asks you to restore the file you just saved. If the save doesn't work, nothing is erased.
- If the file goes to your Downloads folder, check that it's there, then press **Erase and restore**. Nothing is erased until you do.

**"Your folders couldn't be loaded"**
- ReaderWrangler couldn't read the folders and Book Lists saved in this browser. Your books themselves aren't affected; if you have books, for now they're all in the Inbox.
- ReaderWrangler doesn't replace the folders it couldn't read. While your books wait in the Inbox, it doesn't save changes to your folders, Book Lists and Searches; changes to your books (tags, notes, ratings) still save.
- If you have a backup, press **Restore Backup…**: it brings your folders back, and saving starts again. If this keeps happening, press **Report a problem…** — we may ask you for the copy it kept.

**App won't open at all**
- Go to `readerwrangler.com/reset.html`. Press **Save my data to a file first**, then reset to start over.
- Restore your backup after resetting. If you have relay credentials, you can also set up the relay again and import.

### Browser Compatibility

**Recommended**: Chrome, Edge, or any Chromium-based browser. Firefox is also fully supported.

**Safari**: Desktop and iOS Safari are untested. If you encounter issues, please report them.

**Private/Incognito mode**: Data won't persist between sessions. Use normal browsing mode.

---

## FAQ

### General

**Q: Is my data private?**
A: Your library data is encrypted end-to-end when passing through the relay. The relay server cannot read your data — only your browser (with your unique encryption keys) can decrypt it. Your organization is stored locally in your browser.

**Q: Do I need to install anything?**
A: No installation required. ReaderWrangler runs entirely in your browser. The bookmarklets are just browser bookmarks — no extensions or software to install.

**Q: Does ReaderWrangler work offline?**
A: The organizer works offline once your library is loaded. Importing from Amazon and syncing with the relay require an internet connection.

### Library Updates

**Q: How do I get new purchases into ReaderWrangler?**
A: Go to Amazon, run the library bookmarklet, then **File > Import from Relay** in the app. The import is incremental — it only fetches new books, so it's fast.

**Q: Will re-importing mess up my organization?**
A: No. Your organization (folders, book positions, tags) is stored separately. Importing updates book metadata (ratings, reviews, covers, prices) without touching your organization. Books are matched by their Amazon ID (ASIN).

**Q: What happens to books Amazon removes from my library?**
A: The orphan scan (Phase 5 of the library fetcher) detects books that no longer appear in your Amazon library. They're flagged as "Orphan" and you can filter for them using the Ownership dropdown. You can then delete them or keep them.

### Organization

**Q: Can a book be in multiple folders?**
A: Yes. Use **Copy to** (right-click or Ctrl+C / Ctrl+V) to place a book in additional folders. The book appears in all of them. **Move to** (or Ctrl+X / Ctrl+V) relocates it.

**Q: How do I file an omnibus or a short-story collection in its series?**
A: A book can have only one position in its series for now; letting one book sit at several positions is planned. Until then, give it the position of the first volume it holds, and list what's inside in its **Note**. For example, an omnibus of volumes 1 to 3 goes at 1, with "Volumes 1, 2 and 3" in its Note. A collection of stories set between two volumes can take a half number, such as 2.5, so it sorts between Book 2 and Book 3. To set them, open the book, click ✏️, and fill in **Position / Number** and **Note**. Numbers you type yourself stay the next time you update your library from Amazon. Give these books a tag of your own, such as **Omnibus** (right-click the book > **Tags**), so you can find them all again when several positions arrive.

**Q: What happens if I delete a folder?**
A: The folder is removed and its books move to the parent folder. Books are never lost when deleting folders.

**Q: Can I undo a mistake?**
A: Yes. **Ctrl+Z** undoes your last action (delete, move, rename, organize, etc.). **Ctrl+Y** redoes it. Undo history is unlimited within a session.

### Multi-Device

**Q: Can I use ReaderWrangler on my phone?**
A: Yes. Open ReaderWrangler on your phone and pair with your desktop via QR code. The mobile viewer lets you browse your organized library, search, sort, and view book details. Organizing is desktop-only.

**Q: Can I use ReaderWrangler on multiple computers?**
A: Yes. On your second computer, go to **File > Relay Setup** and enter your existing credentials (Channel ID and Passphrase). Then **File > Import from Relay** to pull your library. To sync organization between computers, use **File > Save Backup** on one and **File > Restore Backup** on the other.

**Q: Can I maintain separate organizational states?**
A: Yes. Use **File > Save Backup** to save your current state, then **Tools > Reset App** to start fresh. Create a different organization. Switch between them by restoring different backup files. Name them descriptively (e.g., `my-actual-library.json`, `demo-state.json`).

### Your Library in This Browser

**Q: Can my browser delete my ReaderWrangler library?**
A: It can, though it rarely does. A browser keeps each site's data on a "best effort" basis: when your disk runs low, or all sites together pass what the browser will use, it clears the least recently used sites first, everything of each site at once. So a ReaderWrangler you haven't opened in a while could be cleared, most likely while it's closed, and nothing can warn you when it happens.

A browser can also be asked to keep a site's data for good. Then it never clears it to free space; only you can, in the browser's settings. ReaderWrangler doesn't ask for that yet (it's planned). Until then, keep a recent backup: **File > Save Backup**.

Safari is stricter: it deletes a site's data after 7 days of using Safari without visiting that site. Use Chrome or Edge.

**Q: My library is gone. How do I get it back?**
A: With Cloud Sync set up, **File > Restore from Relay…** brings back your books, folders, Book Lists, Searches and tags from your cloud library — no backup file needed. Before it changes anything it shows what it will replace and add, and when your cloud library last saved them. Or restore your backup file: **File > Restore Backup**.

When ReaderWrangler opens with an empty library (after a reset, a cleared browser, or leaving the Demo Library) and your cloud library has a copy, it asks first: **Restore from Relay**, **Restore backup file…** or **Start fresh** — and until you choose, nothing is sent to your cloud library, so the copy with your folders is kept.

If the browser lost your Cloud Sync credentials too, the empty screen asks: click your bookmarklet on the ReaderWrangler page and it hands them back — ReaderWrangler asks before keeping them. A backup file made since your credentials were created brings them back too: **Load credentials from backup file…**.

**Q: How do I clear ReaderWrangler out of this browser?**
A: **Tools > Reset App.** It removes your books, your folders, Book Lists and tags, and your filters from this browser. Your saved backup files aren't touched, and neither is your cloud library. Save a backup first if you may want it back. If the app won't open at all, the **Emergency Reset** page (its link is at the foot of readerwrangler.com) clears your library from this browser so the app can start fresh — press **Save my data to a file first** before you reset.

A site can't give back "keep my data for good" once a browser has agreed to it; clearing the data is how you take it out.

**Q: What if I don't use ReaderWrangler for a long time?**
A: Keep a backup file somewhere safe, such as a cloud drive. Two things can happen while you're away:
1. **Your browser** may clear ReaderWrangler's data to free space (see above).
2. **Cloud Sync** isn't long-term storage: books you sent from Amazon wait 90 days to be imported; the copy of your library that **Restore from Relay…** brings back is kept 90 days after your last change; and a cloud library nobody uses for a year will be deleted (this cleanup is planned).

A backup file is the one copy only you control.

### New Devices & Recovery

**Q: I got a new phone. How do I set it up?**
A: Just repeat the pairing process — open ReaderWrangler on your new phone and scan the QR code from your desktop's **File > Relay Setup**.

**Q: I got a new desktop. How do I set it up?**
A: If you have a backup file, restore it on the new computer (**File > Restore Backup**). You'll need to generate new relay credentials (**File > Relay Setup**), reinstall the bookmarklet, and pair your phone again.

If you don't have a backup but have your relay credentials, enter them in **File > Relay Setup** and **File > Import from Relay** to get your books back (organization will need to be rebuilt).

**Q: What if I lose my relay credentials?**
A: Losing them never touches the books and organization in this browser. Look for a copy, in this order:
1. **A backup file:** **File > Relay Setup > Load credentials from backup file** takes only the credentials from it — your library isn't touched.
2. **Your phone**, if it's paired: ⋮ → Sync → **Show credentials** → **Copy**. On the computer, enter them with **File > Relay Setup > Enter credentials manually**.
3. **A copy you saved:** enter it with **File > Relay Setup > Enter credentials manually**.
4. **Another computer or browser** where you set up ReaderWrangler: its **File > Relay Setup** shows them.
5. **None of those?** Make new ones with **File > Relay Setup > Regenerate credentials**, then drag a fresh bookmarklet and pair your phone again. Your cloud library starts empty; your next update from Amazon and your next change fill it.

If someone else may have your credentials, they're not lost but *compromised* — see the next question.

**Q: What if someone else may have my credentials?**
A: Lock that copy out: **File > Relay Setup > Revoke credentials & wipe relay** first, then **Regenerate credentials**, drag a fresh bookmarklet and pair your phone again. Making new credentials alone leaves the old ones working for whoever has them.

**Q: What if I accidentally reset the app?**
A: If you have a backup file, restore it. Otherwise, set up the relay again and re-import from Amazon — your books are still on Amazon, so you'll get them back. Your organization would need to be rebuilt unless you have a backup.

**Q: We asked for your backup file, but it won't restore. How do you send it without your relay credentials?**
A: Your backup file holds your relay credentials, which open your cloud library — never send that part. Take them out of a copy first:
1. Make a copy of the backup file, and open the copy in a plain text editor (Notepad on Windows).
2. Search for `"relay"`. Delete from the line `"relay": {` down to its closing `}` — and the comma after it, if there is one. The lines in between hold `"channelId"` and `"passphrase"`.
3. If there was no comma after it, delete the comma at the end of the line just above where `"relay"` was.
4. Save the copy, and send that one.

If you're not sure, tell us. We'll walk you through it.

---

## Getting Help

- Check the [README](README.md) for an overview
- See [CHANGELOG.md](CHANGELOG.md) for version history
- [Open an issue on GitHub](https://github.com/Ron-L/ReaderWrangler/issues) for bugs or feature requests

---

**Version**: Guide updated 2026-03-05 for v6.0.0
