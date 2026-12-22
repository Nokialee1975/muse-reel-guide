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

## Available connectors

- [Gmail](/opt/hatch/connectors/gmail/CONNECTOR.md) for searching, counting, and moving mail in a connected account.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Offer to unsubscribe from repeat senders or archive a whole category when trashing messages one by one will take too long.

- Offer to split a large cleanup by sender or by date when one category stalls.

- Offer a pilot batch on one sender before a large move when the scope is uncertain.
