# Verify work board changes

## Pin down the unit, locus and identity first

- Inspect the current board before you interpret the request, and do not rebuild something that already exists in the place you first guessed.

- Restate a terse board instruction in your own words before you build, naming the unit, where the change lives and whose name or record it shows.

- Treat the unit as part of the instruction, such as many items in one post against a series of posts, and one latest item per person against every item.

- Treat the locus as part of the instruction, such as a control on the board against you adding items yourself, and a board-wide header against a header on each card.

- Treat identity as part of the instruction, such as the account being worked on against the person a card is addressed to, and derive it from what the user must identify while doing the task.

- Ask one short question before building when two readings would produce different boards and the current board and the task purpose do not settle which one is meant.

- Read the project definition of every named item or image type from its source document before labelling board controls or captions, and never infer the meaning from the label alone. Check each label against a real example of that type, because near-synonym types are easy to swap.

- Read the live board state before asserting or questioning counts, judged status or remaining items from memory. The user may have bulk-judged or reset items since your last look, so a mismatch means your remembered state is stale until the live board proves otherwise.

## Build the rule into every place that regenerates the board

- Apply a display or ordering rule to the current board and to every scheduled refresh, seed builder and instruction file that can regenerate it.

- Read the saved refresh instructions back after you change them, and check that no older wording of the same rule survives beside the new one.

- Preserve done, deferred and manually moved states across a refresh unless the user asked to reset them.

- Never seed or upsert an existing card with empty text, draft or translation fields. Merge field by field so a non-empty stored value survives any refresh payload that omits it, and send the full stored record for done cards instead of a state-only stub.

- State how the rule treats edge cases the data already contains, such as a repeated person, a reply to a reply, an unknown name and a priority item that also matches a deferral rule.

## Verify what the user will actually see

- Open the finished board and work it as the user would, scrolling into the middle of a long card and on to the next card, instead of trusting a successful build.

- Check a fixed or sticky element at the scroll position where it matters, and confirm it identifies the right person or record for the card on screen and changes with the card.

- Check each filter and jump control against the visible cards, so a count or a next-item jump lands only on a card the user can see and still needs to act on.

- Reconcile the visible counts with the rule, such as one latest item per person in the main list, priority items first and deferred items out of the main list.

- Test a button on the board itself when the instruction was to add a control, and confirm it changes the board without you adding the items by hand.

- Work every tab, not only the first one. Confirm each tab carries the controls its task needs, such as a button that opens the original post, and that sorting and filtering work there.

- Perform one ordinary action on a card in a non-default tab and confirm the board stays on that tab or remembers the last tab opened, instead of bouncing back to the all-items tab after every action.

- Reconcile list eligibility against the current source before presenting a list, so a dormant-follower list holds only people who are still followers and anyone already outside is marked confirmed or removed. Keep ineligible entries out of the remaining count.

- Open done cards after every refresh and confirm their original text and draft still render. Matching remaining and done counts alone never proves an update preserved the cards, because an empty overwrite keeps the counts while blanking the content.

- Make a card's action link land on the exact item, not only its container. When a comment id is available, build the link to open that comment directly and keep a separate link to the post, with the copy-and-open control under the draft it belongs to. Verify the rendered link carries the comment id, and say plainly that landing at the comment in the platform app stays unverified until the user checks it on their device.

## Verify the revision is the one rendered

- Give every revised image, video or sheet a new file name (`_v2`, `_v3`, …) before attaching or seeding it. Replacing a file at the same name and path can leave the client showing the old version, so the fix looks unapplied even when the bytes on disk changed.
- After a revision, compare what renders against the new file, not against your memory of the old one: check a visible detail that only the revision has, or the rendered asset's size or hash when the board exposes it.
- When the user reports a revision still looks unchanged, treat stale rendering as the first suspect and re-send under a fresh name before redoing the work itself.

## Act on the exact item the board names

- Match the full item identity, including any series or variant suffix in its ID, against the file name before posting, sending or exporting from a board. A same-scene file from another series or variant is the wrong item, however similar it looks.

- Fetch the exact file from the ledger or source store when it is not on local disk, and never substitute a local lookalike. Confirm the caption or export name carries the same full ID as the file being sent.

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
