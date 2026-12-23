# Gmail Bulk Cleanup

## Confirm scope and permission for each account

- Ask the user to name the account, the category or senders, and the destination for the move before you start.

- Run the move with the normal Gmail command for that account, without a separate permission-status preflight.

- Treat each connected account as a separate permission scope even when earlier accounts already succeeded.

- If a move fails for that account with a scope error, follow the Gmail connector Add access flow for that account alone and wait for the user to finish before retrying.

- Keep categories the user wants as source material out of the move even when they sit inside a broader category.

- Show the user a count and a sender sample for approval before you move anything.

## Reconcile counts before you move

- Count candidates with the exact query you will move with and record that count.

- Count the current inbox separately and compare the two counts before you move.

- Explain any gap between candidate count and inbox count as messages already outside the inbox.

- Re-count after a partial move and report moved, remaining, and unexplained counts separately.

- Stop and ask the user when the unexplained gap grows instead of moving on.

- Report candidate counts as both messages and threads, and say which unit each number uses. Gmail search counts messages; the inbox display counts threads.
- Before moving, state protection rules as exclusions (unread, named senders, named labels, last N days) and include the excluded count in the sample shown for approval.
- Label before archiving as the standard route, so the moved set can be searched and restored in bulk later.
- Estimate quota units before a large move, not just request count. As a guide, `messages.batchModify` costs 50 units per call and `messages.modify` 5, against a per-user budget of 6,000 units per minute; verify current figures in Google's quota doc before relying on them.
- Group messages that share the exact same label change into one batch call, but send a single-message change as a single modify, not a one-id batch. Example: archiving 1 message costs 5 units as modify versus 50 as batchModify; archiving 500 with the same change is one 50-unit batch call.
- Prefer metadata or minimal reads when classifying senders; full-message reads cost several times more quota for the same decision.
- Treat `maxResults` as a page size, not a total cap (default 100, maximum 500): keep passing `nextPageToken` back as `pageToken` until it is absent, and dedupe collected IDs, because the mailbox can change between pages.
- Collect the full ID list before modifying anything. Archiving or labeling while paging shifts the result set under the token and can skip messages that were never collected; modify only after the list pass finishes, or deliberately re-fetch the first page each time.
- Never use `resultSizeEstimate` as an exact count or a completeness check; it is an estimate. Prove completeness by exhausting `nextPageToken`, then re-running the query after the move and reporting what still matches. Example: a query estimates 1,200, paging at 500 collects 1,187 unique IDs, and the post-move re-query showing 0 is the completion evidence, not the estimate.
- Treat `messages.batchModify` as best-effort, not atomic: it takes up to 1,000 IDs, returns an empty success response with no per-message echo, and a partial failure can leave some messages changed and others not. Never assume a failed batch changed nothing, and never assume a successful-looking batch changed everything; re-query to see what still matches.
- Use the label delta's idempotency to resume safely: adding a label a message already has, or removing one it lacks, is a no-op, so re-running the same delta on the still-matching IDs converges instead of compounding. Checkpoint each chunk (IDs sent, time, result) and resume from the re-query remainder, not from the original list. Example: 1,187 IDs in chunks of 500; chunk 2 fails partway, the re-query returns 212 still matching, and only those 212 are re-sent.
- Do not blindly re-apply an old delta long after the fact: if a person may have undone the change by hand in the meantime, a stale retry revives the label they removed. Resume promptly from the checkpoint, or re-confirm scope with the user before re-applying.

- Remember labels exist only on messages, not on threads: `threads.modify` adds or removes the label on all messages existing in the thread at that moment, and messages added later do not inherit it. A cleanup that labels or archives an ongoing conversation therefore covers only the messages present at run time; a new reply lands unlabeled (and back in the inbox) unless a filter catches it or the label is re-applied. Say so in the report instead of claiming the conversation is handled for good.
- A thread showing a label does not mean every message in it carries the label, since the thread's label list is the union over its messages. Verify completion per message (count messages still matching the original query), not by checking that the thread displays the label. Example: a 12-message thread labeled at cleanup time receives 2 new replies; the thread still shows the label, but the message-level re-query correctly reports 2 remaining.

- Record the mailbox `historyId` at the end of a cleanup (from the most recent message or a `history.list` response) so the next run can ask `users.history.list` with that `startHistoryId` and see only what changed since: messages added, deleted, or label-changed. That turns "did new mail matching the cleaned category arrive?" into a small delta check instead of a full re-query, and catches the new replies that thread-level cleanup does not cover.
- Treat an expired checkpoint as a full-sync signal, not an error to retry: history records are typically kept at least a week (sometimes only hours), history IDs increase but are not contiguous, and an out-of-range `startHistoryId` returns HTTP 404. On 404, discard the delta path, re-run the original query in full, and store the fresh `historyId`. Page through history results with `nextPageToken` the same way as message lists, and store the returned `historyId` only after the last page, so an interrupted delta check does not skip records. Example: cleanup ends at historyId 99120; the next day `history.list` returns 3 `messageAdded` records matching the category, so only those 3 are labeled; a month later the same checkpoint returns 404 and the run falls back to a full query.

- Pair a one-off cleanup with a Gmail filter only as a user-created, forward-looking guard, never as a substitute for the cleanup itself: filter creation is a settings action the user performs (it is not available through the Gmail connector here), so hand over the exact search criteria and actions to enter instead of claiming the filter was set. A filter acts on new incoming mail by default; existing mail is touched only if the user also ticks "Also apply filter to matching conversations", and a reply is filtered only if the reply itself matches the criteria, so a `from:` filter still lets other senders' replies in the same thread land in the inbox.
- Validate filter criteria as a search first and keep state operators out of them: show the search result count and sample for the exact criteria before proposing the filter, and do not build a filter from `older_than:`, `is:unread`, or similar state conditions, because a filter is evaluated once when a message arrives, not continuously as mail ages or is read. Keep verifying with the history-delta check after the filter exists; "filter created" is not evidence that new matching mail was labeled. Example: cleanup labels 1,187 messages from `billing@example.com`; the proposed filter is `from:billing@example.com` with Apply label + Skip Inbox, the user creates it and ticks also-apply, and the next delta check confirms 2 new arrivals were labeled while 1 reply from a colleague was not.

## Move in bounded batches and handle limits

- Move in small batches and report progress after each batch.

- Classify senders in batches rather than checking every sender one by one when a category is large.

- Pause the work when the connector reports a rate limit and report partial progress.

- Save the stopping point, the remaining sender list, and the next planned run time when a batch stalls.

- Resume from the saved stopping point in order instead of restarting the whole category.

## Handle reversals and keep a clean record

- Stop the move at once when the user reverses an instruction and confirm what stayed untouched.

- Leave untouched any category the user withdrew and report its count separately.

- Prefer trash or archive over permanent deletion so a mistaken move can be undone.

- End with a per account summary that names the account, the category, the moved count, and the remaining count.

- Aggregate candidates by sender domain to find the big sources, but never act on a domain blind: show the per-address breakdown inside the domain first (counts, newest date, a sample subject per address), because one domain mixes bulk mail with mail the user deals with directly (`from:@bank.example` catches statements as well as offers). If any address in the domain looks protected (starred, user-labeled, recently replied to, or named by the user), narrow the cleanup to the named bulk addresses instead of the whole domain, and say which addresses were carved out.
- Never propose a domain-wide cleanup for shared mailbox domains (gmail.com and similar public providers) or for a domain whose senders are mostly distinct people; aggregate those by full address only. Rank domains by message count and by thread count separately, and propose protection rules from the sample (exclude starred / user-labeled / last-N-days) with the excluded count shown, so the user approves the carve-outs, not just the total. Example: `shop.example` totals 2,300 messages, but 40 are `receipts@shop.example` with user labels, so the proposal is `from:(deals@shop.example OR news@shop.example) -is:starred -has:userlabels`, not `from:@shop.example`.

- Keep the two cleanup goals separate when aggregating by size: freeing storage is a size problem (a few large messages outweigh thousands of small ones), while clearing the inbox is a count problem. Archiving frees no storage at all, so never report an archive run as space recovered; only deletion followed by leaving Trash (and Spam) frees space, and the storage figure can take 48 to 72 hours to reflect a large deletion.
- Aggregate with size operators as a ladder, not one query: start at `larger:20M`, then `has:attachment larger:10M`, then `larger:5M` with `older_than:2y`, and check `in:sent larger:10M` and `in:anywhere larger:10M` so sent mail and Spam/Trash are not missed. `larger:` filters message size, not a single attachment, so a hit may be several medium files; present sender, date, subject, and size per candidate and keep the usual protections (starred, user-labeled, recent) as explicit exclusions with counts. Saving an attachment to Drive moves its cost to Drive rather than removing it; to keep the text without the file, download the attachment first or forward without it, then delete the original. Example: 38 messages over 10 MB total about 620 MB, while 4,000 promotion messages total 90 MB, so the size ladder runs first for a storage goal and the promotion sweep first for an inbox goal.

- Validate a combined search operator by operator before using it to move mail: spaces mean AND, `OR`/`{ }` mean any-of, a leading `-` excludes, and parentheses group, so add one operator at a time and record the message count after each step. An AND step must never increase the count and an exclusion must never increase it either; if it does, the grouping is not what you meant, so stop and fix the query instead of moving mail. Treat `category:` as an inbox-tab classification (only meaningful when categories are in use) and `label:` as message-level, and do not assume a category sweep covers archived mail that carries the same sender. For date boundaries write `YYYY/MM/DD`, remember API date-only `after:`/`before:` are interpreted at midnight PST with `after:` inclusive and `before:` exclusive (so one full day is `after:2026/02/01 before:2026/02/02`), widen by a day and inspect the boundary messages when the user's local day matters, and use a Unix timestamp in `after:`/`before:` when an exact cut-off is required. Example: `category:promotions older_than:1y -is:starred -has:userlabels` is checked as three counts (promotions, then older, then exclusions) and the boundary sample is shown before approval.

- Narrow attachment cleanup by type and name, and reconcile the subsets: `has:attachment` is any attached file, `filename:pdf` matches by extension or name fragment (`filename:invoice`, quoted names with spaces), and `{filename:pdf filename:docx}` is either type, while `has:drive` / `has:document` / `has:spreadsheet` find Drive-shared items that are not attachments at all, so `{has:attachment has:drive}` is the unsure-which sweep. Count `has:attachment` first, then each `filename:` subset, and check the subsets plus the remainder add back up; a message with two PDFs counts once in `filename:pdf`, and `larger:` still measures the whole message, so report message counts, not attachment counts, unless attachments were actually listed per message. Example: `has:attachment` 1,200 messages, `filename:pdf` 700, `{filename:zip filename:mp4}` 180, remainder 320 with other types, and 90 more only under `has:drive` that an attachment sweep would have missed.

- Split a file-carrying cleanup into three reconciled buckets before moving anything: attachment-only (`has:attachment -has:drive`), Drive-link-only (`has:drive -has:attachment`), and both (`has:attachment has:drive`), checking that the three sum to the `{has:attachment has:drive}` union and that `has:document` / `has:spreadsheet` / `has:presentation` counts sit inside `has:drive`, never added on top of it. The buckets have different consequences: deleting an attachment message eventually frees Gmail storage, while deleting a Drive-link message frees almost nothing and does not delete or unshare the Drive file, and the link may already be revoked or expired even though the mail remains. So never count Drive-link mail toward a storage goal, sample-open a few links before treating the mail as the only pointer to a file, and protect Drive-only messages that are the sole record of who shared what until the user confirms the file lives elsewhere. Example: union 1,290 = attachment-only 1,100 + Drive-only 90 + both 100; the storage estimate uses only the 1,200 attachment-bearing messages, and the 90 Drive-only messages are reported separately as pointers, not bytes.

- Keep link-embedded mail out of attachment storage math: `has:youtube` finds messages including a YouTube video and the `has:` family also covers inline images, so a sweep built on `{has:attachment has:drive has:youtube}` mixes real bytes with pointers and body content. Reconcile in buckets again (attachment-bearing versus link/inline-only, e.g. `has:youtube -has:attachment`), count only attachment-bearing messages toward a storage goal, and sample link-only messages before deleting them because the mail may be the sole record of the link, title, or sender context even though deleting it frees almost nothing and does not delete the linked video or file. Do not assume `has:attachment` behaviour for inline images from the operator list alone; verify with a sampled message that actually shows its parts before classifying inline-only mail. Example: union 1,400 = 1,200 attachment-bearing + 150 Drive-only + 50 YouTube-only, so the storage estimate uses 1,200 and the 200 link-only messages are reported as pointers, not bytes.

- Read `larger:` hits as whole raw messages, never as single-attachment sizes, and split `in:anywhere` results by location before counting savings: the size includes body, inline images, every attachment, and encoding overhead, so three 4 MB attachments can cross `larger:10M` while no single file does, and a message can also appear inside a conversation because one message in the thread matched. Normal search excludes Spam and Trash; `in:anywhere larger:10M` includes them, so report the anywhere total as rest-of-mail plus Spam plus Trash, and remember mail already in Trash frees nothing new when "deleted" again and only stops counting when Trash is emptied or its 30 days pass. Example: `in:anywhere larger:10M` finds 40 messages, but 9 are already in Trash and 3 in Spam, so the new cleanup candidate set is 28, and the 9 in Trash are a separate empty-Trash decision, not 9 more deletions.

- Reconcile `category:` against `label:` and location instead of adding their counts: a category is Gmail's automatic inbox-tab classification, archived mail no longer appears in any tab, yet `category:promotions` search can still find categorized mail outside the inbox, so split it as `category:promotions in:inbox` plus `category:promotions in:archive` and check the parts against the category total. A user label is independent and can sit on the same message, so `category:promotions label:receipts` is an intersection, not a separate pile; report category-only, label-only, and both, and never sum category and label sweeps as if disjoint. Turning tabs off only hides the view and does not stop category search. Example: category:promotions finds 1,000, of which 700 are in:inbox and 300 in:archive, and 120 of the 1,000 also carry label:receipts, so a promotions sweep that must spare receipts targets 880, not 1,000 minus a separate label sweep.

- Treat `older_than:`/`newer_than:` as a moving boundary, not a fixed date: they count back from the moment of the search in documented units of days, months, or years only (`d`/`m`/`y`, so do not rely on hours or weeks), which means the same query run tomorrow legitimately matches more mail and a count approved today is not the count moved tomorrow. Record the search timestamp with the count, inspect the boundary sample, and convert the approved scope to fixed `after:`/`before:` dates (or a Unix timestamp) before moving anything when reproducibility matters; check `older_than:Nd` plus `newer_than:Nd` against the unfiltered total so a boundary gap or overlap is visible instead of assumed. Separately, audit `is:muted` before calling an inbox sweep complete: muted conversations skip the inbox even when new replies arrive, so they are invisible to `in:inbox` counts yet still exist and still match search, and unmuting or deleting them is its own decision, not a side step of the sweep. Example: `older_than:365d` approved at 1,000 messages on Monday matches 1,040 on Friday, so the move uses the fixed date converted on Monday, and 35 `is:muted` threads are reported beside the inbox total rather than inside it.

## Available connectors

- [Gmail](/opt/hatch/connectors/gmail/CONNECTOR.md) for searching, counting, and moving mail in a connected account.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Offer to unsubscribe from repeat senders or archive a whole category when trashing messages one by one will take too long.

- Offer to split a large cleanup by sender or by date when one category stalls.

- Offer a pilot batch on one sender before a large move when the scope is uncertain.
