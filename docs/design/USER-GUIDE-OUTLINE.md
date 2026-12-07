# The User Guide's outline

_Adopted 2026-12-06 (Ron: "Yes. I'll take your word on this") from outside review 4, "a newcomer's first look" (its §4,
written by the outside reviewer; copied here verbatim so whoever writes the guide finds it). The decisions around it —
one file, the themed page, one FAQ, every feature covered by a check, built last — are in TODO "User Guide: rewrite it
around Searches, Book Lists and Folders…". Its words are GLOSSARY.md's, in the voice GLOSSARY.md's "How ReaderWrangler
speaks" sets._


**What it has to be** (from the TODO's decisions, which I take as given): one file, USER-GUIDE.md; shown as a page
reachable from Help; read by people, by the support assistant, and by anyone who pastes it into a chatbot of their
own; one FAQ inside it; written last, after the Cloud Sync rename. Its words are GLOSSARY.md's; where a heading
below uses a word the glossary doesn't have, I say so.

**Two facts about its readers that shape it**

1. **People don't read guides; they arrive in the middle with a question.** "Users never read manuals but start
   using the software immediately." (source 15). So the guide is not a book to be read from the top. It is a set of
   answers, each findable from its heading.
2. **The assistant is handed pieces, not the whole.** It answers from whichever section matches the question, so a
   section that says "as described above" hands it nothing. OpenAI's own advice for the files such an assistant
   reads: "Prefer clear, text-forward files when possible." (source 18).

**The rules that make each section stand alone** (these matter more than the order)

1. **The heading is the question as a person would type it**, or the thing's name as the screen shows it. "How do
   I get new purchases in?" — not "Updating".
2. **The first sentence answers it**, in full, naming the thing and where it is on screen. The steps and the
   reasons come after.
3. **No section leans on another.** No "above", "below", "as before", "the previous step". If a section needs a
   thing defined elsewhere, it repeats the one-sentence definition. Links may add; they never carry the answer.
4. **One name for each thing**, the glossary's, and every menu path written the same way each time (File → Save
   Backup…).
5. **Each section says what the thing does NOT do**, where people assume it does: "Removing a book from a Book
   List never deletes the book."
6. **Every number and every 'today' carries its release** ("as of 7.32"), so the assistant can say how old its
   answer is. The file opens with "Up to date through release …" (already decided).
7. **Pictures are extras.** Whatever a picture shows is also said in words; the assistant can't see pictures.
8. **Short enough to quote whole:** about 150 to 300 words a section. Long subjects become several sections.
9. **Repeating is allowed.** The setup steps appear twice on purpose — five lines near the top, and in full later.
   Each stands alone, so neither can be left out. Keeping the two the same is the price; the planned check that
   every screen points at a guide section can carry part of it.
10. **Four kinds of section, never mixed in one** (the Diátaxis split, source 17): a lesson to follow once (first
    setup); a recipe for a job ("move a series into a folder"); a plain description of a thing (what the Inbox
    is); an explanation of why (why your library is kept in two places).

**The outline** — in the order a newcomer needs it. Parts A to C are what must exist at launch; D to F can be
thinner at first and grow.

**A. Before you start** — _each of these answers a question people ask before they'll begin_

1. **What ReaderWrangler is — and what it isn't.** A place to organize the Kindle library you already own.
   Nothing changes on your Kindle or at Amazon; it doesn't open or read books; your folders and lists live in
   ReaderWrangler. (Today's guide never says the "isn't".)
2. **What it works with.** Amazon.com (the US store). Chrome or Edge on a computer for setup and organizing. A
   phone for looking, not for organizing. In English; books in any language. (The gate's "Say plainly…" task
   writes this.)
3. **What you need, and how long it takes.** A computer, Chrome, being signed in to Amazon.com; about five minutes
   plus the time to read your library — with a real figure per 1,000 books.
4. **Is it safe?** What the bookmarklet does on Amazon's page and what it never does; what leaves your computer
   and what we can read; who makes it and how it's paid for. Short, and links to Security & Privacy.
5. **Try it first with the sample library.**
6. **Setup in five lines** — the whole road on one screen, each line a link to its full section.

**B. Setting up — once** — _a lesson, followed in order; but each step still stands alone, because people get stuck
on one step and search for that step_

7. **Set up Cloud Sync.** What Cloud Sync is, in one sentence; your Cloud Sync Key; "nobody needs your key to help
   you".
8. **Put the ReaderWrangler bookmarklet on your bookmarks bar.** What a bookmarklet is, in one sentence. How to
   show the bar — Windows, Mac, and Chrome's menu. The drag. "I clicked it instead." "I can't see the bar."
9. **Bring in your books from Amazon** (the glossary's phrase for the act: _update your library from Amazon_).
   Where to click; what the box shows; how long; whether you can leave; what "Collections" adds (what you've read).
10. **Import them into ReaderWrangler.** Where they land: the Inbox.
11. **If setup goes wrong.** The handful that will happen: nothing happens when I click the bookmarklet · Amazon
    asks me to sign in, or to prove I'm human · the import finds nothing · I'm not in Chrome · my window shows the
    phone's screen · I set up on a phone.

**C. Your first ten minutes**

12. **A tour of the screen.** The left side — All Books, Searches, Book Lists, Folders, the Inbox, the Trash —
    and the right; List View and Cover View; the status area.
13. **Auto-Organize: author and series folders in three clicks** — and how to undo it.
14. **Find a book.** The search box and the filters.
15. **Undo.** Everything can be undone; what "everything" covers.
16. **Shelves, index cards and sticky notes: Folders, Book Lists and Tags — which do I use?** The help notes' own
    picture (SUPPORT-KB.md 197–204). This single section prevents more confusion than any other.

**D. Organizing** — _descriptions and recipes; this is where a returning person lands from a search or a "?"_

17. **All Books.** A view of everything — nothing is put into it or taken out of it.
18. **Folders.** Make, nest, move, copy, put in order, delete — and where a deleted folder's books go.
19. **Book Lists.** Hand-picked lists; the same book, not a copy.
20. **Searches.** Saved filters that stay up to date.
21. **One book, many places.** The same book in several folders and lists is one book.
22. **The Inbox** — and getting books out of it (into a folder, not a Book List).
23. **Tags, Amazon tags, and Tag from Collections.**
24. **Hide, the Trash, and deleting for good.**
25. **Removed books:** when a book leaves your Amazon library.
26. **A book's details:** what you can change, and what an update from Amazon will never overwrite.
27. **The wishlist and price goals:** adding a book, a series or an author's books from Amazon's pages; Goal Met.
28. **Views, columns, sorting, grouping** — and how to find books by something you can't filter on.
29. **Keyboard and mouse.**

**E. Keeping it current and safe**

30. **New purchases:** update your library from Amazon; how often.
31. **Save Backup and Restore Backup.** What's in the file — your key included; the key password; where to keep
    it; how old is too old.
32. **Where your library is kept, and what can lose it.** This browser and your cloud library; a browser clearing
    its storage; private windows (each browser's own name for them); Safari.
33. **Your Cloud Sync Key.** Seeing it; losing it; Make a new key; if someone else has it.
34. **Your phone.** Pairing; what it shows; adding it to the home screen; looking only.
35. **A second computer, and a new one.**
36. **Starting over.** Reset App — what it clears, what it keeps, how to come back; a different Amazon account.

**F. Answers**

37. **Something's wrong** — symptom, why, what to do; each entry its own short section, headed by the symptom in
    the person's words.
38. **Questions** — General · Security and privacy · Your data and backups · Your library. Including the decided
    "How is ReaderWrangler different from Readwise Books, Goodreads or StoryGraph?"
39. **What ReaderWrangler doesn't do (yet).**
40. **The words ReaderWrangler uses** — built from GLOSSARY.md's decided rows.
41. **Getting help.** Help → Report a problem…; Known problems; the email address; "never send your Cloud Sync Key
    or a backup file".

**What a newcomer needs first, and what can wait**

1. **First, before anything else exists:** A1–A4 and B7–B11. These are also the words the landing page, the
   Welcome screen and the setup window need — write them once, here, and let those screens borrow them.
2. **Next:** C12–C16 and E30–E32. The first ten minutes, and the three things that can cost a person their work.
3. **Can wait, and grow from real questions:** all of D, the rest of E, and F — except "What it doesn't do" and
   the glossary, which the TODO rightly calls the assistant's two best defences against made-up answers.

**Words in these headings that the glossary doesn't have yet** — proposals, for Ron to decide there first: "the
sample library" (the site says "Demo Library"; one or the other, everywhere); "List View" and "Cover View" (the
app's own menu words — readerwrangler.js 9799–9800 — but not in the glossary); "Removed books" (the app's menu
word, likewise); "Goal Met" (likewise).

**One disagreement with the plan.** The TODO has the guide "built last in Before launch" because it describes
screens still changing. For parts D to F, yes. But parts A and B are not a description of the screens — **they
are the screens' missing words**. Drafting them first, before the Cloud Sync rename's pass through the setup
window, would give that pass its text, and would give the landing page its headline, its three trust sentences and
its "what it works with". Write A and B early; write the rest last.

---

## Sources cited above (numbers as in the review's report)

- 15. Nielsen Norman Group, Jakob Nielsen, "Paradox of the Active User" (1998): "Users never read manuals but start using the software immediately." — https://www.nngroup.com/articles/paradox-of-the-active-user/
- 17. Diátaxis (four kinds of documentation: "A tutorial is a lesson…", "A how-to guide addresses a real-world goal or problem", reference, explanation) — https://diataxis.fr/ and https://diataxis.fr/start-here/
- 18. OpenAI Help, "Knowledge in GPTs" ("Prefer clear, text-forward files when possible."; "Complex layouts can make uploaded content harder for the GPT to use effectively.") — https://help.openai.com/en/articles/8843948-knowledge-in-gpts
