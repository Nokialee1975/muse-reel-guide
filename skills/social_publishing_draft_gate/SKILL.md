# Social Publishing Draft Gate

## Lock the approval object

- Fix one approval object per post before drafting: account, platform, format, media files in order, caption text, links, mentions, disclosure wording, and scheduled time.

- Treat any change to account, platform, audience, language, or purpose as a new approval object that needs fresh approval.

- Keep drafting separate from publishing. A finished draft is not authorization to post.

### Approval object template (one sheet per post, per destination)

Copy this and fill every field before asking for approval. One sheet per destination: the same campaign on two accounts is two approval objects, because caption, media crop, disclosure, and timing differ per destination.

```text
Post ID / version:                 (e.g. 2026-12-23-carousel v2 — approval binds to this version)
Destination:                       (platform + exact account handle, written in full)
Format:                            (carousel/video/text; slide count; aspect ratio)
Scenario confirmed:                (yes/no, by whom, when — media is not made before this)
Media (in publish order):          (exact filenames, not "final"; alt text / video captions per file)
Caption (exact final text):        (full text as it will publish, incl. hashtags, mentions, first comment)
Links:                             (every URL with tracking parameters, opened and checked)
Claims and sources:                (each number/name/date next to the source actually opened)
Disclosure:                        (agreed wording verbatim + platform AI label yes/no; "none" only if decided)
Rights:                            (image/voice/logo permission and expiry, per asset)
Publish time:                      (date, time, time zone — never a bare clock time)
Approver:                          (one named person whose yes counts; backup if any)
Decision deadline / default:       (when needed; no decision = hold, never publish)
Status:                            (draft / in review / changes requested / approved / scheduled / published / held)
Decision record:                   (approved / changes requested, by whom, date+time, revision round)
Live URL after publishing:         (filled only after the live post is verified against this sheet)
```

- An empty field means not ready for approval: the approver must be able to inspect the exact media, full caption, and link destination together, without digging through chats. Placeholders ("image TBC", "caption to adapt") are sent separately, never inside an approval request.
- Status moves forward only in order: a post becomes scheduled only from approved, and published only from scheduled (or an approved immediate publish). Any change to caption, media, link, destination, disclosure, or timing after approval returns the sheet to in review with a new version number — the old approval does not carry over, however small the edit looks. The one exception is the editorial-only edit below, recorded as a diff on the same sheet.
- Record approval and publishing as two separate events with their own timestamps: a post approved today for next week can go stale (price, claim, rights, or context changed) before its slot, so re-check time-bound claims and rights at publish time, not only at approval.
- The decision record answers, without searching messages: which exact version, for which exact account, approved by whom, when, and what change would invalidate it.

## Run the gates in order

- Scenario gate: show the scenario or outline first and get it confirmed before making images, video, or carousels.

- Evidence gate: every factual claim, number, name, and date in the draft traces to a source that was actually opened. Unconfirmable items are written as unconfirmed, never guessed.

- Rights and disclosure gate: confirm the right to use each image, voice, and logo, and include required AI disclosure wording exactly as agreed (for example a fixed closing line).

- Format gate: check aspect ratio, file size, caption length, hashtag count, and link or mention validity for the destination platform.

- Approval gate: a named person approves the exact version. Short approvals of a shown draft count, and then publish exactly that version.

### Common failure modes: check and usual fix

| Failure | How it happens | Gate control |
| --- | --- | --- |
| Approved version ≠ published version | Caption approved in chat, image still old; or a typo/hashtag fix made directly in the scheduler after sign-off | Pin approval to one exact version (media files in order + final caption per platform); any later edit returns that post to review, even if it looks small |
| Wrong account / wrong channel copy | One "approve all" covers several destinations; manager logged into personal and brand accounts at once | Per-destination approval naming the exact account; confirm profile name/avatar and scheduler timezone at publish time |
| Wrong asset version | Files named `final`, `final_v2`, `finalREAL` — publisher guesses which is current | Approval object lists exact filenames; publish only the file that matches that name, never a look-alike |
| Silence treated as approval | No reply by deadline, timer or habit publishes unapproved copy | Silence holds the post. Never auto-approve on a deadline; escalate or postpone instead |
| Wrong / unnamed approver | A non-authorized contact says "looks good"; nobody knows whose yes counts, or a whole batch gets one vague yes | One named final approver per account; for important posts require an explicit yes per item, not per batch |
| Placeholder approved | Draft shown with "[image TBC]" or a master caption to be "adapted later" | Show exactly what will publish, final media and final caption per platform; send incomplete posts separately |
| Disclosure dropped in adaptation | AI label / agreed disclosure line lost when caption is shortened, translated, or moved to another platform; realistic AI image/video/audio posted unlabelled | Disclosure wording is part of the approval object and is re-checked in the format gate for each destination; on Meta surfaces, realistic AI media needs the AI label (unlabelled realistic AI can lose recommendation eligibility), minor edits and clearly stylized content are the usual exemptions — when in doubt, label |
| Stale repurpose / expired rights | Old post reused with outdated claims, prices, or a photo licence/consent that has since expired | Repurposing re-enters review; re-check claims, rights, and consent expiry right before publishing, not only at draft time |
| Broken link / wrong handle | Link copied from a doc, tracking stripped, handle typo, first-comment link forgotten | Actually open every link and check every mention/tag in the format gate; do not trust the visible text |

- Most approval failures are a gap between what the approver saw and what went live, not bad intent. If the team cannot answer "which exact version, for which exact account, approved by whom" without searching messages, the gate has already failed — stop and re-pin the approval object.

## Handle edits after approval

- Editorial-only edits (spelling, punctuation) keep approval if claims, disclosure, and destination are unchanged. Record the diff.

- Any change to a claim, number, asset, link, disclosure, or translation returns the draft to the affected gate.

- If evidence or rights become uncertain after approval, hold the post and report why.

## Publish and verify

- Publish only from the approved version, to the approved account, at the approved time.

- After publishing, verify the live post matches the approved object (media order, caption, disclosure) and record the result.

- If publishing fails or the outcome is uncertain, report it as unconfirmed and do not repost automatically, since the first attempt may have gone live.

## Sources

- https://openmax.com/resources/blog/social-media-approval-workflow
- https://marketingrunbook.com/ai-content-approval-workflow
- https://vibeday.com/blog/ai-content-approval-workflow-small-team
- https://signaldeck.us/guides/client-approval-workflow-for-social-media
- https://duosocial.ai/blog/client-approval-workflow/
- https://postyly.com/blog/avoid-publishing-errors-a-social-specific-preflight-checklist
- https://www.pryv.ai/guides/instagram-ai-label-rules-december-2026
- https://preflight.social/guides/social-media-approval-workflow
- https://www.octocrew.ai/blog/social-media-approval-workflow/
- https://welinks.ai/en/blog/social-media-approval-workflow
- https://queuepid.io/blog/social-media-approval-checklist

## 分かりやすさ判定（シーケンス図テスト、2026-12-22反省から）
「分かりやすく」だけでは判定できない。シナリオ・キャプションを書いたら、一度シーケンス図に変換する:
- 登場する人・物を箱に書く（絵に描ける具体名で。「本人」「それ」は箱に書けないので不合格）
- 誰が→何に→どうする、を矢印で引く。矢印が一意に決まらなければ書き直す
- 1行に新しい情報は1つまで
- 前提知識なしで読んで、誰が・何が・どうした、が言えるか（初見テスト）
例: 「本人は出てこない」→箱が決まらない。「AIの女の子は出てこなかった」→箱が決まる。
# Social publishing draft gate

## Keep a draft request a draft

- Treat a request for a draft, caption idea or post pack as draft work only, even when the destination account is already named. Stop at the draft or pack and name that stopping point in the reply.

- Never read a polite go-ahead, approval of the wording, choosing an image, or the flow of the conversation as permission to publish. Those approve the draft in front of the user, not the act of posting it.

- Publish only when the user explicitly asks you to post or schedule it and the destination is clear. When either part is unclear, ask one short question instead of starting the posting flow.

- Keep an explicit series authorization inside its stated terms, such as its account, cadence, item set and per-post approval step. A series authorization never extends to a different post, account or series.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Hand over a ready-to-post pack with the exact text, media order and destination when the user posts by hand, so their step stays a paste rather than a rebuild.
