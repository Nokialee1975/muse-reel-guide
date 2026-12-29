# Comment reply batches and first-contact DMs

## Draft the batch for approval

- Read unanswered comments on the user's own posts through the platform connector, such as `/opt/hatch/bin/instagram-cli` for Instagram, and list each comment with its post link and author.

- Draft one reply for each comment that touches the comment content specifically.

- Vary the wording across replies so no two replies repeat the same core sentence.

- Close each reply on that commenter's own element, such as what they showed, asked or joked about. Never end a batch with a templated sign-off that swaps in the weekday or the time of day and promises to work hard at the next creation, because the user has retired that pattern.

- Write the account's own image and video work as generation, never as a shoot or filming, when drafting in that account's voice. The other person's real photography stays photography.

- Classify a quote post before drafting, and keep the two cases apart. A quote related to the user's own account or character is received as their own, with thanks or a continuation. A quote of another account is never drafted as if it were the user's own post.

- Draft the other-account case as an introduction of that account, such as pointing out how appealing it is or that such an account exists, so the reply credits the quoted account instead of absorbing it.

- Present the whole batch with the account name and the post link for each reply and wait for the user's approval.

## Send a board set the user approved as-is

- Snapshot the exact ordered set before sending, with each comment id, author and draft, and leave deferred or held cards out unless the user named them.

- Re-read each target thread right before its send and skip any comment that already carries a reply from the user's account, because the user may post the same draft by hand while the batch runs.

- Record a skipped already-replied item as done by hand in the progress record instead of sending a second copy.

- Write progress after every item, marking it sent, skipped, pending or outcome unknown, before you move to the next item.

- Treat a stalled approval card or a timed-out send as outcome unknown, stop the batch there, and report the sent count, the remaining count and the exact item to resume from.

- On resume, first verify whether that stalled item actually posted, then duplicate-check each remaining target again before sending it in the original order.

## Record declarations and interactions when they happen

- Record a nickname declaration, a decided nickname and a mutual follow in the ledger at the moment the reply is sent or the board card is marked done, not at a later cleanup.

- Harvest done board cards into the ledger on every board refresh, so a declaration the user posted by hand is collected even when no send ran through you.

- Treat absence from the ledger as unrecorded rather than undone, and check the board done cards and the reply history before you propose a declaration or a mutual follow again.

- Append each handled and each new interaction to that person's interaction record on every board refresh, keyed by comment id so a refresh never duplicates an entry. Check the record's freshness before reporting it as kept, and when no update mechanism exists, build one instead of letting the record go stale silently.

## Keep nicknames unique and their derivation true

- Check a new nickname candidate against every decided nickname, every pending candidate and near readings of both before proposing or deciding it. A duplicate is a defect to rename, never a name to reuse for a second person.

- Record a nickname derivation as how the name was made, meaning which part of the account name or display name was taken, how that part was read or interpreted, and any change made to avoid a collision.

- Keep declaration date, declaration method and the benefit explanation out of the derivation field, and write derivation unconfirmed when the naming reason is not known instead of inventing one.

## Send comment replies inside the pace cap

- Send at most five replies in one batch and leave space between sends, unless the user explicitly authorizes a larger named board set, in which case keep the spacing, duplicate check, progress record and stop rules for the whole set.

- Send at most one reply to the same person in one batch.

- Send only the replies the user approved and only on the user's own posts.

- Send only through the official platform connector and never through a password based external tool.

- Log each sent reply with its post link and author in the same progress record and reply log the batch already uses, so sent, skipped and pending items reconcile in one place.

## Stop on any warning

- Treat five replies as a conservative operational cap and not as an official safety line.

- Remember that Meta bans very high frequency engagement with no numeric cap and can limit low frequency repeated content.

- Stop the batch at once when an error, a limit warning or a status change appears and report it to the user.

- Do not retry a reply after an uncertain result and read the post back before any further send.

## Send a first-contact DM to a new follower

- Treat a new-follower greeting as a disclosure first. State plainly that the account is an AI-made character and that the operator is male, before any other content, so a follower who mistook the character for a real person learns it from the account itself.

- Write each greeting in the language of that person's account and arrange the wording for them instead of sending one literal template to everyone. Keep the two disclosure points exact in meaning while the phrasing varies, the same varied-wording rule as comment replies.

- Check for an existing DM thread and for a greeting already sent before each send, and skip anyone already greeted, because the user may have messaged them by hand while the queue runs.

- Send at the pace the user set for this queue and alternate platforms when the user put more than one platform in the queue, rather than finishing one platform first. Record each item as sent, skipped or pending after every send, so a stalled or denied approval leaves a named resume point and nobody is greeted twice.

- Stop the queue when an approval is denied and report that nobody, or exactly who, was sent to. A denial is a stop, not a reason to retry the same send.

- Answer a first DM that opens with a greeting by asking whether they have seen the profile first, before explaining anything else, because a misunderstanding formed without reading the profile is settled fastest by pointing there.

- Estimate the queue duration as the target count multiplied by the interval when the user asks how long it will take, and name both numbers.

## Available connectors

- [Instagram](/opt/hatch/connectors/instagram/CONNECTOR.md) for reading comments and sending approved comment replies.

- [Threads](/opt/hatch/connectors/threads/CONNECTOR.md) for reading Threads replies and sending approved board drafts there.

- [Instagram Messages](/opt/hatch/connectors/instagram_messages/CONNECTOR.md) for reading existing DM threads and sending approved first-contact greetings.

- [Threads Messages](/opt/hatch/connectors/threads_messages/CONNECTOR.md) for the Threads side of a first-contact DM queue.

- [Instagram comment collection correction](~/workspace/custom-connectors/custom.instagram_comment_timestamps/CONNECTOR.md) for complete comment collection before a batch is built.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Offer a smaller first batch when the account has never sent delegated replies before.

- Offer to draft replies in the commenter language when the comment uses another language.
