# Verify work board changes

## Pin down the unit, locus and identity first

- Inspect the current board before you interpret the request, and do not rebuild something that already exists in the place you first guessed.

- Restate a terse board instruction in your own words before you build, naming the unit, where the change lives and whose name or record it shows.

- Treat the unit as part of the instruction, such as many items in one post against a series of posts, and one latest item per person against every item.

- Treat the locus as part of the instruction, such as a control on the board against you adding items yourself, and a board-wide header against a header on each card.

- Treat identity as part of the instruction, such as the account being worked on against the person a card is addressed to, and derive it from what the user must identify while doing the task.

- Ask one short question before building when two readings would produce different boards and the current board and the task purpose do not settle which one is meant.

- Before building a selection board, restate its full specification for the user to check and wait for that check before building. Name the candidate pool exactly, such as every failing item against only the subset already judged a certain way, who selects, the user on the board against you selecting for them, what selecting does, such as automatically judging each pick to a named value with a switch between values and deselecting restoring the original judgement, what is excluded, such as already posted items and never-post marks, and the count and destination the selection is for. A selection side effect the user named is part of the specification, never a detail to skip or settle after the board exists.

- Read the project definition of every named item or image type from its source document before labelling board controls or captions, and never infer the meaning from the label alone. Check each label against a real example of that type, because near-synonym types are easy to swap.

- Read the live board state before asserting or questioning counts, judged status or remaining items from memory. The user may have bulk-judged or reset items since your last look, so a mismatch means your remembered state is stale until the live board proves otherwise.

## Build the rule into every place that regenerates the board

- Apply a display or ordering rule to the current board and to every scheduled refresh, seed builder and instruction file that can regenerate it.

- Read the saved refresh instructions back after you change them, and check that no older wording of the same rule survives beside the new one.

- Preserve done, deferred and manually moved states across a refresh unless the user asked to reset them.

- Never seed or upsert an existing card with empty text, draft or translation fields. Merge field by field so a non-empty stored value survives any refresh payload that omits it, and send the full stored record for done cards instead of a state-only stub.

- State how the rule treats edge cases the data already contains, such as a repeated person, a reply to a reply, an unknown name and a priority item that also matches a deferral rule.

## Collect the full source set, not the first page

- Measure how many items a list endpoint actually returns per page; a requested page size is not evidence. One platform returned 4 posts per page even when 50 were requested, so merging only the first page into the previous post list silently dropped every post in between.

- Page with the cursor until the results overlap IDs already known, or at least until the whole window that can carry board items is covered. Never merge only the first page into a stored list.

- Diff the collected ID set against the previous set, record the difference, and make sure items under the new IDs are actually collected. A gap in the ID sequence is a collection failure, not an absence of items.

- If paging stops early (cursor failure, error, cap reached), report the collection as incomplete instead of presenting the partial board as current.

- Include older unreplied items inside the agreed lookback window, not only items newer than the last refresh. A fresh-only window drops replies that were missed once and then age out of every later collection, so state the lookback in the refresh instructions and check an item older than a day still lands on the board.

- Write a corrected collection rule into the refresh instructions of every platform it applies to, and read each one back. Fixing the platform where the gap was found leaves the same first-page merge running on the others.

## Pin eligibility before importing an outside list

- Pin the inclusion rule in operational terms before importing any cards from an outside list. A label such as strong, active or dormant does not settle who counts, so state the account or person types included and excluded, such as personal accounts only against official, shop, group and media accounts, and what happens to entries that cannot be classified.

- Classify a sample of the source against that rule before the bulk import, and show the split when the rule is still a guess. Importing the first batches and redefining eligibility afterwards leaves ineligible cards on the board and work already done against the wrong set.

- Normalize the source before counting it. Split rows that carry several accounts or items, deduplicate by the stable handle or ID, and separate rows that are descriptions rather than entries at all.

- Keep unclassifiable entries in their own bucket and verify them through a source the user allows, such as public web search when direct platform checks are off limits. Never guess an unknown into the eligible set, and leave it marked unconfirmed when no allowed source settles it.

- Reconcile the arithmetic in the report, from source rows through split entries to eligible, excluded, duplicate, non-entry and unconfirmed counts, so a changed total is explained rather than discovered later.

## Inject cards in bounded, resumable batches

- Test one small batch of cards first, then inject the rest in bounded batches with progress recorded after each batch, instead of one full-list payload.

- Treat a timeout on card injection as an unknown outcome, not a failure. Read the live board and its counts before retrying, so cards that did land are not duplicated and progress made on the board in the meantime is not overwritten by a stale snapshot.

- When full card bodies make the payload time out, shorten only the displayed body to an excerpt and keep the draft, links, state and image intact, with the full text kept in the local source. Say plainly that the board shows an excerpt, and never let the shortening blank a field.

- Verify the finished tab against the batch arithmetic, including that no empty cards were created and that done and remaining counts still add up after the retry.

## Verify what the user will actually see

- Open the finished board and work it as the user would, scrolling into the middle of a long card and on to the next card, instead of trusting a successful build.

- Check a fixed or sticky element at the scroll position where it matters, and confirm it identifies the right person or record for the card on screen and changes with the card.

- Check each filter and jump control against the visible cards, so a count or a next-item jump lands only on a card the user can see and still needs to act on.

- Reconcile the visible counts with the rule, such as one latest item per person in the main list, priority items first and deferred items out of the main list.

- Test a button on the board itself when the instruction was to add a control, and confirm it changes the board without you adding the items by hand.

- Work every tab, not only the first one. Confirm each tab carries the controls its task needs, such as a button that opens the original post, and that sorting and filtering work there.

- Perform one ordinary action on a card in a non-default tab and confirm the board stays on that tab or remembers the last tab opened, instead of bouncing back to the all-items tab after every action.

- On a selection board, verify selection stability deep in the list, not only at the top. Scroll far down, select several items there, and confirm the view does not jump back to the start, shift as headers or footers appear, or lose picks or the selection count across a re-render, a reload and a board fix. Keep fixed-height or overlay selection chrome so selecting never moves the list under the user, and preserve an in-progress selection through any fix unless the user confirms the set and asks for the next round, which is when posted items leave the candidate pool and the count resets.

- Reconcile list eligibility against the current source before presenting a list, under the same pinned rule used at import, so anyone now outside it is marked confirmed or removed and kept out of the remaining count.

- Open done cards after every refresh and confirm their original text and draft still render. Matching remaining and done counts alone never proves an update preserved the cards, because an empty overwrite keeps the counts while blanking the content.

- Make a card's action link land on the exact item, not only its container. When a comment id is available, build the link to open that comment directly and keep a separate link to the post, with the copy-and-open control under the draft it belongs to. Verify the rendered link carries the comment id, and say plainly that landing at the comment in the platform app stays unverified until the user checks it on their device.

## Verify the revision is the one rendered

- Give every revised image, video or sheet a new file name (`_v2`, `_v3`, …) before attaching or seeding it. Replacing a file at the same name and path can leave the client showing the old version, so the fix looks unapplied even when the bytes on disk changed.

- After a revision, compare what renders against the new file, not against your memory of the old one: check a visible detail that only the revision has, or the rendered asset's size or hash when the board exposes it.

- When the user reports a revision still looks unchanged, treat stale rendering as the first suspect and re-send under a fresh name before redoing the work itself.

## Act on the exact item the board names

- Match the full item identity, including any series or variant suffix in its ID, against the file name before posting, sending or exporting from a board. A same-scene file from another series or variant is the wrong item, however similar it looks.

- Fetch the exact file from the ledger or source store when it is not on local disk, and never substitute a local lookalike. Confirm the caption or export name carries the same full ID as the file being sent.

- When a selection is split into separate sets for different destinations, verify the split before posting or reporting it done. Check each set count, that item IDs and file hashes overlap by zero across sets, that each prepared folder matches its selection list in order, and that each caption matches its destination set, then report that distinctness check without waiting to be asked.

## Report the check, not just the build

- Report what you scrolled, filtered or counted to verify the change, and name anything you could not verify in the rendered board.

- Ask the user to look at the exact spot when you are correcting a problem they reported, because a passing build check is not confirmation that their problem is fixed.

- Record a corrected reading of a board term where the refresh instructions live, so the next rebuild does not restore the wrong locus or identity.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Change one board first and show it when the same rule will be copied to several boards and the reading is still uncertain.

- Keep a small set of representative cards for repeat checks, covering a duplicate person, a deferred item and a priority item, so each refresh rule can be verified against the same cases.
