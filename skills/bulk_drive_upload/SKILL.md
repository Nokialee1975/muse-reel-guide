# Bulk Drive Upload

## Check the uploader quota before you start

- Check how much free space the connected account has before you upload anything, and record the number.

- Add up the total size of the files you plan to upload and compare it with that free space.

- Treat the destination folder owner free space as irrelevant when the folder sits in another account Drive. Files you upload consume the uploader quota, not the owner quota.

- Do not start the upload when the total size exceeds the free space. Report the shortfall and the options, such as a smaller batch, freeing space, or uploading as the account that owns the destination, and wait for the user choice.

- Do not treat ownership transfer as a scalable fix for thousands of files. Transfer needs per file consent from the owner, so name it only for a small set.

## Agree the batch size and the run route

- Agree the batch size with the user before a large upload, and keep each batch small enough to finish inside the run time budget.

- Expect an approval card for each upload in an interactive session, because the Drive connector asks for one by default for every upload.

- Stop the run at once when approval cards flood the user, report how many files landed and how many remain, and ask the user how to continue instead of pushing through.

- Save progress after each file or batch, with the count uploaded, the count remaining, and the next file to upload, so an interruption or a timeout resumes instead of restarting.

## Verify what landed before you report

- Re-list the destination folder after each batch and count the files actually present.

- Report only the files confirmed in the destination as uploaded, and list the rest as remaining with the reason.

- Never report an attempted count as an uploaded count.

- When a batch stalls or fails, report the exact count that landed, the count that did not, and the saved resume point.

- Build a manifest (file name + size) before uploading, and diff it against the destination listing.
- Classify each file as new, same name and size (skip candidate), or same name different size (needs a decision). Never silently overwrite the third class.
- Report the diff (missing, extra, size mismatch), not only the total count. A matching count can hide duplicates and stale versions.
- On resume, start from the manifest diff and do not re-upload files that already match.
- After an ambiguous timeout, check the destination against the manifest before retrying. A blind re-upload can create a duplicate of a file that already landed.
- Retry only retryable failures (network errors, 408, 429, 5xx) with truncated exponential backoff and jitter. Stop and report other 4xx errors instead of retrying a request that will stay wrong.
- Keep upload concurrency small and fixed for the batch; raising parallelism to catch up after a stall invites rate limits. Example: 3 parallel uploads, backoff 1s, 2s, 4s with jitter, capped.
- Use a resumable upload for files over 5 MB or when interruption is likely, and save the session URI with the manifest entry before sending bytes; the session URI expires after one week, so an older saved URI means starting a new session, not retrying the dead one.
- After an interruption, query the session status first (empty PUT with `Content-Range: bytes */<total>`) and resume from the offset Drive reports, sending chunks in multiples of 256 KiB except the last chunk. Never restart from byte 0 without checking what Drive already holds.
- Pre-generate file IDs (`files.generateIds`) and record one ID per manifest entry before creating, then create with that ID. If a create times out ambiguously, retrying with the same ID surfaces a conflict instead of a second copy; verify the existing file's name, parent, and size before counting it as landed. Example: manifest row `clip.mp4, 8123456, id=<pre-generated>` retried after a timeout returns 409, the file is verified in place, and no duplicate is made.
- Distinguish a shared drive from a shared folder before doing quota math. Files in a shared drive belong to the organization and count against its pooled storage, not the uploader's personal quota, so an upload can succeed even when the uploader's My Drive is full; files added to a folder someone shared from their My Drive still consume the uploader's quota. Example: a 40 GB batch into a shared drive is checked against the organization's pooled space and the drive's item count, while the same batch into a shared My Drive folder is checked against the uploader's free space.
- Check the shared drive's own limits too: at most 1,000,000 items including trash, and folder nesting at most 100 levels. A batch of many small files can hit the item limit long before it hits any byte quota, so count items as well as bytes when the destination is a shared drive.

- Do not double-count shortcuts in the manifest diff or the quota math: a shortcut is only a pointer to its target, uses no storage quota, and deleting it frees no space and leaves the original untouched. Resolve each shortcut to its target ID before classifying duplicates, and never report shortcut removal as space recovered. Example: the same clip appearing in two folders as one file plus one shortcut is one stored copy, not two, and trashing the shortcut changes the byte total by zero.
- Trashed files keep counting against storage until they are permanently deleted, which Drive does automatically after 30 days in trash; after a large permanent deletion the storage meter can take 48 to 72 hours to catch up. So when a batch needs room freed first, do not promise the space is available the moment items are trashed, and re-check the quota figure rather than assuming it dropped. Emptying trash is permanent and needs the user's explicit approval for that batch, never as a silent side step of an upload.

- Normalize names to Unicode NFC before comparing them in the manifest diff, and keep the original name for display and for opening the local file. The same visible name can arrive composed (NFC, e.g. a single code point for a voiced kana) or decomposed (NFD, base character plus combining mark, common from macOS), and a raw string comparison then reports a false "missing" and re-uploads a file that already landed. Do not use NFKC for identity: it folds full-width and other compatibility variants together and can merge two genuinely different names. Example: a local `がく.txt` in NFD and the Drive listing's NFC `がく.txt` compare equal only after NFC normalization, so the file is classified same-name instead of new.
- Treat a name match as a candidate, never as identity: Drive allows several files with the identical name in the same parent folder, each with its own ID, so same name plus same size can still be two different files, and a name search can return zero, one, or many. When the diff finds more than one same-name candidate, list their IDs, sizes, and modified times and ask which one is the counterpart instead of picking the first hit; record the chosen file ID in the manifest so later runs match by ID, not by name.

- For repeat batches to the same destination, reconcile from the Drive changes feed instead of re-listing everything each time: call `changes.getStartPageToken` before the first full listing (so changes made during that listing are not lost), store the token with the manifest, then on later runs call `changes.list` with the stored token and `includeRemoved=true`, following `nextPageToken` to the end. Store `newStartPageToken` only from the last page, after every page is applied; advancing the token early silently drops the unapplied tail. A shared drive has its own token: get and store it per `driveId`, never reuse a My Drive token for a shared drive.
- Handle the two removal shapes differently in the feed: `removed: true` (permanently deleted or access lost, usually with no `file` object) means delete that ID from the manifest so it is not counted as landed, while `file.trashed: true` means the file still exists in trash and still counts against storage until permanent deletion. If a stored token is rejected, discard it and fall back to a full listing reconciliation instead of retrying the same token; the changes between the old token and the new baseline are only recoverable that way. Example: a manifest of 500 clips, next run's feed returns 3 changes (1 renamed, 1 trashed, 1 removed) across 2 pages, so only those 3 rows are updated and the token advances once, after page 2.

- Treat an overwrite as a new revision, not as freed space: uploading new content to an existing blob file (video, image, PDF) keeps the old content as a revision under the same file ID, so the head size in the listing understates what the file costs. Before quota math for a batch that overwrites, list revisions (`revisions.list`) for the large files being replaced and count head plus retained revisions; a 1 GB clip overwritten three times can hold roughly 4 GB until old revisions are purged.
- Know the revision retention rules before promising either recovery or space: a non-head blob revision that is not marked Keep Forever (`keepForever=true`, at most 200 per file) is purgeable, typically after about 30 days or when 100 newer revisions exist, and only Keep Forever revisions can be downloaded or explicitly deleted; the last remaining revision and Google Docs/Sheets/Slides revisions cannot be deleted this way. Keep Forever revisions count against storage. So pin the pre-overwrite revision when rollback matters, and when space matters, delete named Keep Forever revisions with the user's approval for that batch instead of assuming an overwrite or a purge schedule frees space on a date. Example: before re-uploading a corrected 800 MB reel over the old one, mark the current head Keep Forever, record its revision ID in the manifest, and report the file as 1.6 GB held until that revision is deleted.

- When storage is tight, triage in this order and present candidates before deleting anything: first the per-service breakdown (Drive, Gmail, and Photos share one pool, so the blocker may not be Drive at all), then trash and spam bins (they still count until permanently deleted), then the largest files the user owns, then Keep Forever revisions, then hidden app data and old device backups. Files shared with the user count against their owner, not the user, and moving a file between folders frees nothing, so neither belongs in the recovery estimate. Stop as soon as enough headroom for the batch is identified instead of cleaning to zero.
- For each candidate category show the count, total size, and the largest few names, and get approval per category: emptying trash and deleting Keep Forever revisions are permanent, and a large file may be the only copy, so download, open to verify, and copy elsewhere before deleting it. After a large permanent deletion the storage meter can lag 48 to 72 hours, so re-check the quota figure before starting the batch rather than assuming the freed space is already usable. Example: a 40 GB batch needs 12 GB more; the breakdown shows 9 GB in Drive trash and 5 GB of Keep Forever revisions, so those two approved categories cover it and the large-file list is left untouched.

- Present duplicates as evidence tiers, never as a Drive verdict: Drive has no built-in duplicate finder, so same name and same size is only a candidate (and a renamed or differently-foldered copy is invisible to a name search). Call a group exact only when owned binary files match on size and the same checksum algorithm (`md5Checksum`/`sha256Checksum` from the API, not shown in the web UI); Google Docs/Sheets/Slides and shortcuts have no such checksum and go on a manual-review list, never an auto-delete list. For each exact group show every ID, name, parent, modified time, and the reclaimable bytes as `(copies - 1) * size`, keep one named original (the manifest-recorded ID when there is one), and check sharing/links on the copies to be removed before trashing them, since a shared link to a trashed copy breaks even though the original survives. Trashing is not permanent deletion and frees nothing until permanent deletion, so report the two steps separately. Example: three 800 MB clips with identical size and SHA-256 are one exact group reclaiming 1.6 GB after permanent deletion of two copies, while two same-name Docs are manual review with zero promised recovery.

- Check the uploader's shared-drive role before starting a batch, not after the first 403: Viewer and Commenter cannot create or add files at all, Contributor can create and upload in the web UI but is read-only in Drive for desktop and the Chrome OS Files app (Content manager or Manager is needed there), and only Manager and Content manager can move files within the drive or trash them, so a Contributor batch that lands in the wrong folder cannot be reorganized or cleaned up by the uploader. Only a Manager can add or change members, so name who that is in the plan when access may need fixing mid-batch, and run a one-file pilot in the exact client (web, desktop, API) the batch will use. Example: a Contributor uploads 200 clips fine in the browser, but the same account syncing via Drive for desktop sees the shared drive as read-only, and a misplaced folder needs a Content manager to move.

- Check who can see the destination before uploading, reading both halves of the share dialog: the named people/groups list and the general-access setting. Restricted means only named people can open it, organization-wide means anyone in the organization, and anyone-with-the-link means anyone holding the link can open it without signing in, so a batch uploaded into a link-shared folder is link-visible the moment it lands. Files and subfolders inherit the parent folder's sharing, and a file cannot be made less accessible than its folder, so a sensitive subset needs its own restricted folder rather than a per-file tightening after upload. Work/school admins may also restrict external or link sharing, which can make a planned share fail even though the upload succeeds. Never change sharing settings as a side step of an upload; report the destination's current visibility, upload a one-file pilot, re-check that file's effective access, and get explicit approval before widening or narrowing access. Example: 200 clips headed for a folder set to anyone-with-the-link are reported as link-visible before the batch starts, and the 5 unreleased clips are split into a restricted folder instead of being locked down one by one afterwards.

- Treat expiry and download controls as per-person / per-file settings, not folder-wide guarantees, when a batch is shared externally: on work or school accounts an access expiry (up to one year; folders only for the Viewer role) can be set per named person and revokes that person's access on the date, while personal accounts may not offer it, so plan a manual removal date instead of promising auto-expiry. Hiding download/print/copy applies to Viewers and Commenters and lives on each file (new files added to the folder later need it checked again), editors can still copy unless separately restricted, and none of it stops screenshots or photos of the screen. Report these as friction, not a lock, verify on one pilot file as the recipient role, and never change them as a side step of an upload without explicit approval. Example: 50 clips shared to a client as Viewer with download hidden on the existing files and a 30-day expiry still leaves a clip uploaded next week downloadable until its own setting is checked, and a screenshot remains possible throughout.

## Available connectors

- [Google Drive](/opt/hatch/connectors/google_drive/CONNECTOR.md) for uploading, listing, and checking files in the connected account.

- [Google Drive ownership correction](~/workspace/custom-connectors/custom.google_drive_ownership/CONNECTOR.md) for bulk move and trash handling when items are owned by another account.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Offer to upload as the account that owns the destination folder when that account has free space and the user can connect it.

- Offer to split a large upload by category or by date when one batch will not fit the free space or the time budget.

- Offer a small pilot batch first when the destination, the quota, or the approval flow is uncertain.
