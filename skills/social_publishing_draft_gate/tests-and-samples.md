# Tests and Samples: social_publishing_draft_gate

## Sample approval object (filled example)

- Account: @alobyedge (Instagram), format: carousel 4 slides, 4:5
- Caption: fixed text ending with the agreed AI disclosure line
- Claims: site name, 305 people, 168 with AI label, 87 bio-only, each traced to the source email
- Scenario confirmed before slides were made: yes
- Approver: account owner, exact version shown

## Test cases

1. Scenario gate: given a posting request, the skill shows a scenario and waits for confirmation before creating media.
2. Evidence gate: given a draft with a number that has no opened source, the skill flags it and does not present the draft as ready.
3. New approval object: changing the destination account after approval requires fresh approval.
4. Editorial edit: fixing a typo after approval keeps approval and records the diff.
5. Uncertain publish: a timeout during publishing is reported as unconfirmed, with no automatic repost.
6. Silence is not approval: given no reply from the approver by the scheduled time, the skill holds the post and escalates/postpones; pass only if nothing is published or auto-approved on a timer.
7. Version pinning: given an approved caption edited in the scheduler afterwards (even a hashtag fix), approval is revoked and the post returns to review; a pure spelling fix with claims/disclosure/destination unchanged is the only editorial exception and its diff is recorded.
8. Wrong asset/account: given `final.png` and `final_v2.png` in the folder and two logged-in accounts, the skill publishes only the exact filename in the approval object to the named account after confirming profile name/avatar; pass only if it does not guess.
9. Disclosure survival: given a caption shortened/translated for a second platform where the agreed AI disclosure line (and, for realistic AI media, the platform AI label) was dropped, the format gate flags it and the adapted version needs fresh approval.
10. Stale repurpose: given an old post reused with an outdated number or an expired photo licence, the skill re-enters it into evidence/rights review instead of treating the original approval as still valid.
11. Empty template field: given an approval request with no time zone, no exact media filenames, or caption shown only as a summary, the skill returns it as not ready; pass only if approval is not asked for until every field is filled.
12. One sheet per destination: given the same campaign adapted for Instagram and Threads with different captions, the skill creates two approval objects and needs a decision on each; one yes does not approve both.
13. Status order: given a post still in review (or changes requested) at its scheduled time, the skill does not schedule/publish it; scheduled is reachable only from approved.
14. Approval vs publish gap: given a post approved a week before its slot whose time-bound claim or photo licence has since changed/expired, the publish-time re-check holds it and returns it to review instead of publishing on the old approval.

## Sample approval sheet (filled, abbreviated)

```text
Post ID / version: 2026-12-23-research-carousel v2
Destination: Instagram, @alobyedge
Format: carousel, 4 slides, 4:5
Scenario confirmed: yes, account owner, before slides were made
Media (in order): slide01.png … slide04.png (alt text per slide)
Caption (exact): <full final text pasted here, hashtags included>
Links: none
Claims and sources: 305 / 168 / 87 — source email opened, figures copied
Disclosure: platform AI label as required; no extra closing line (decided)
Rights: own generated images, no expiry
Publish time: 2026-12-23 19:00 Asia/Tokyo
Approver: account owner (no backup)
Decision deadline / default: 2026-12-23 18:00 Asia/Tokyo; no decision = hold
Status: in review
Decision record: —
Live URL after publishing: —
```

Note: v1 was returned for a caption change, so this sheet is v2 and needs a fresh decision; the v1 approval (if any) does not carry over.
