# Monitor a live threshold without flooding alerts

## Agree the watch before it starts

- Agree the thresholds, the direction of each crossing, the step size, and the hysteresis band with the user before monitoring starts.

- Agree the minimum interval between alerts, the batch size for progress reports, and the stop condition before monitoring starts.

- Record the entry price, the starting balance, and the source of truth for profit before the first check.

- Record what ends the watch, such as a balance floor, a price break, or a user close instruction.

## Alert once per crossing

- Send one alert when a level is crossed and then disarm that level until it re-arms.

- Re-arm a level only after the price has moved back beyond the hysteresis band on the other side.

- Combine crossings that happen inside the minimum interval into one short summary instead of sending one alert per crossing.

- Send no further alert for a level while the price stays inside its band.

- Record each value's fetch time and a freshness limit. Never alert from a stale value; report it as unconfirmed instead.
- Persist alerted levels and re-arm state to a file, so a restart does not re-send the same alert.
- When one check jumps over several levels at once, send one combined summary, not one alert per level.
- Require a confirmation count or dwell time before alerting when single readings are noisy, and state the added detection delay it buys. Example: alert only after 2 consecutive checks beyond the level, so one stray tick sends nothing.
- Size the hysteresis band wider than the value's normal short-term wiggle; a band narrower than the wiggle still flaps.
- Key each firing by rule plus observation time and record the key before sending, so a retry or overlapping run does not send the same alert twice.
- Send a recovery notice only for a level whose alert was actually sent, and put the clear level and how long the alert stayed open in the notice, so recovery reads as "crossed the clear line you chose", not as a certificate that all is well.
- Apply the same confirmation count on the recovery side as on the trigger side when readings are noisy; one reading back inside the band does not close the alert.
- Damp flapping explicitly: if a level re-triggers within the agreed window after recovering, count it as a flap instead of sending a fresh alert each time, and after the agreed flap count send one summary saying the level is flapping and either widen the band or pause that level until the user decides. Example: trigger 320, clear 315, flap window 30 minutes, flap limit 3 — three trigger/recover cycles inside 30 minutes produce one flapping summary, not six messages.
- Watch the watcher with a dead man's switch: each successful check records a heartbeat (last-success time), and silence past the agreed interval plus grace raises its own alert. A monitor that died, was never started, or lost its data source sends no threshold alerts at all, so "no alerts" must never be read as "all clear" without a fresh heartbeat.
- Send the heartbeat only after a check actually fetched a fresh value and evaluated it, not merely because the job ran; a run that exits cleanly on stale or empty data is the silent failure this guard exists to catch. Keep missed (never ran), failed (ran and errored), and late (ran past the grace) as distinct reports, since they point at different owners. Example: checks every 5 minutes with 10 minutes of grace; last heartbeat 14:00, so at 14:15 with no new heartbeat the alert is "monitor silent since 14:00", not a price alert.

- Test the alert path itself end to end, not just the rule: periodically, and after any change to the destination or routing, send a clearly marked test notification (for example a `[TEST]` prefix) through the same sending path a real alert uses, and confirm the receiver actually got it with the expected severity and labels. A rule that fires into a broken webhook, a wrong address, or a muted channel is indistinguishable from all-clear until a real event is missed.
- Keep test notifications out of the real alert record: a test must not open or close an alert, count toward flap limits, or refresh the heartbeat, and a failed test is its own finding to report through a different route if one exists, since the broken path cannot report itself. Example: a weekly `[TEST]` message to the same chat the price alerts use; if it does not arrive, report "alert path broken" separately instead of waiting for a threshold crossing to reveal it.

- Separate three different timers instead of one vague "don't spam" rule: a short grouping wait before the first notification (collect crossings that arrive together into one message), a group interval (minimum gap before notifying again when the set of firing levels changed), and a repeat interval (how long an unchanged, still-firing alert waits before a reminder is re-sent). State all three when agreeing the watch; a repeat interval shorter than the group interval effectively rounds up to a multiple of it, so set them as a pair, not independently.
- Dedupe on the alert identity (rule + level + state), not on message text, and expire the dedupe record when the alert recovers or the repeat interval passes. A dedupe window with no expiry silently swallows the reminder for a condition that is still firing hours later, while no window at all re-sends on every check. Example: group wait 30 seconds, group interval 5 minutes, repeat interval 4 hours — three levels crossing together produce one message, a fourth level joining 2 minutes later is reported at the next 5-minute tick, and an unchanged firing alert reminds once every 4 hours until it recovers.

- Use inhibition for cause-and-symptom pairs instead of letting both page: while a source alert is firing (for example the data source or host is down), mute notifications for target alerts that are its predictable symptoms (stale-value or level alerts for the same symbol or instance). Write the `equal` scope first (the labels that must have the same value on source and target, such as symbol or instance) and only then the source and target matchers; a rule with no `equal` mutes across everything. Inhibition suppresses the notification, not the alert: the target stays firing and visible, and when the source resolves the target notifies again on its own, so report inhibited alerts in the summary rather than treating silence as recovery.
- Guard the two silent failure shapes: a label missing on both source and target counts as equal (missing is treated as empty), so an `equal` label that neither alert actually carries widens the mute to everything; and a broad source matcher paired with an equally broad target (for example critical inhibits critical) can swallow a unique alert, including one matching both sides. Require every `equal` label to be present with a non-empty value on both alerts, and keep source and target matchers from overlapping. Example: `source: feed_down, target: level_crossed, equal: [symbol]` mutes level alerts for the symbol whose feed is down, leaves other symbols alerting, and the muted level alert surfaces again when the feed recovers if it is still firing.

## Report batch progress on a fixed cadence

- Report progress in the agreed batch size and at the agreed cadence instead of reporting every run or every bet.

- Reconcile any displayed profit against the change in balance and keep the balance as the basis for the report.

- Name any gap between a displayed total and the balance change instead of silently picking one figure.

- Separate an external credit from trading profit and loss in every report that includes both.

- Report dips, recoveries, and an underwater close plainly with the entry and closing values and no invented profit figure.

## Stop and close cleanly

- Stop all monitoring as soon as the balance floor is reached, the user closes the position, or the agreed break level is passed.

- Confirm in the closing report that monitoring has stopped and name the final state against the entry.

- Leave the watch armed for no level after it has stopped.

- Use a silence for planned work, and inhibition for cause-and-symptom: a silence is a human- or script-created mute with label matchers, an author, a comment, and a mandatory expiry (pending before its start, active during, expired after); inhibition is a standing rule that mutes symptom alerts while a source alert fires. Do not stretch a silence to cover a recurring quiet period or an open-ended outage: recurring windows belong in a named mute time interval on the route, and a silence with a distant expiry becomes a blind spot nobody remembers creating.
- Keep silence matchers as narrow as the work (alert name plus symbol/instance, not severity alone), record who created it and why, and list active silences in every summary while they run: a silenced alert still evaluates, stays firing, and notifies again at expiry if the condition holds, so silence is never reported as recovery. A silenced source alert can still inhibit its targets, so silencing the cause also hides the symptoms; check both layers before declaring a window quiet. When a script creates a silence for a deploy or a batch, it expires the silence on exit (including on failure) and keeps the duration as a backstop in case the script is killed. Example: maintenance on one feed gets `alert=level_crossed, symbol=USDJPY` for 2 hours with author and comment; EURUSD keeps alerting, and a still-crossed USDJPY level re-notifies when the silence expires.

- Define recurring quiet windows once as named `time_intervals` and reference them from routes with `mute_time_intervals` (or `active_time_intervals` for notify-only-inside windows): inside one interval spec the fields (`times`, `weekdays`, `days_of_month`, `months`, `years`) are ANDed, while entries in one list are ORed, weekday ranges are inclusive and can wrap the week (`friday:monday`), and a time range includes its start and excludes its end. Always set `location` to an IANA zone name; without it the window is evaluated in UTC, which is the classic reason a 23:00-07:00 quiet window mutes the wrong hours. The root route cannot carry mute or active intervals, and they are not inherited by child routes, so attach them to each route that needs them.
- There is no holiday calendar in the interval spec: cover holidays and vacations with additional named intervals (for example a year-end interval with explicit `months`/`days_of_month`) instead of hand-editing the base window and forgetting to revert it. When a mute window ends, send one summary of alerts still firing that were muted during it, so the end of quiet hours is a deliberate catch-up rather than a burst of individual repeats or silent loss; a muted alert was firing all along, not recovered. Example: `weekdays: ['monday:friday']`, `times: 23:00-07:00`, `location: 'Asia/Tokyo'` mutes weeknights in JST, a separate `new-year` interval covers Dec 29-Jan 3, and at 07:00 one summary lists the two levels still crossed.

- Combine `active_time_intervals` and `mute_time_intervals` as a conjunction with mute winning overlaps: a route carrying both notifies only when now is inside at least one active interval and outside every mute interval, so business-hours active plus a Wednesday deploy mute carves the deploy window out of business hours rather than extending notification. Keep a severity split explicit: a warning route may be active-only in business hours, but a critical route that must page at night needs its own route without that active window (or a `continue: true` sibling), because the root route cannot carry intervals and child routes do not inherit them from a parent, so every leaf route that needs a window must name it itself. Test all four quadrants before relying on it (inside active/outside mute notifies; the other three do not) at the actual boundary minutes in the named `location`, and report muted-by-window separately from recovered. Example: active Mon-Fri 09:00-17:00 Asia/Tokyo plus mute Wed 14:00-16:00 notifies Tue 10:00, stays quiet Wed 15:00 and Sat 10:00, and a critical sibling route still pages Sat 10:00.

- Use `continue: true` when one alert must reach several receivers, and audit the catch-all trap it creates: children are checked in order, a matched child normally stops sibling matching, and `continue: true` on that child keeps checking the siblings after it, so severity=critical can page and also post to chat. A first child with no matchers and `continue: true` copies everything to an audit receiver, but because a child matched, an alert matching no later sibling never falls back to the root receiver; end the sibling list with an explicit no-matcher catch-all to the default receiver. Inhibition and silences still apply after routing, so a copied alert can be muted on one leg and not the other; test the exact label set and list every receiver it reaches, not just the first. Example: audit-webhook (continue) then team=db then catch-all default: a db warning reaches audit + db, a search warning reaches audit + default, never audit alone.

- Flatten the route tree to effective settings before judging any leaf: `receiver`, `group_by`, `group_wait`, `group_interval`, and `repeat_interval` are inherited per field from the nearest ancestor that sets them, so a child can override only `group_wait` while silently inheriting the root's receiver, grouping, and repeat interval, and a root edit propagates to every leaf that does not override that field. Contrast this with `mute_time_intervals` / `active_time_intervals`, which are not inherited and must be named on each leaf. When reviewing or changing routing, print each leaf's effective receiver, grouping, and timers with the level each came from, and re-check all leaves after any ancestor change instead of only the edited branch. Example: root sets receiver=default, group_by=[alertname, cluster], group_wait=30s, repeat=4h; the critical child overrides receiver=pager and group_wait=10s, so its effective grouping is still [alertname, cluster] and its repeat is still 4h, and raising the root repeat to 12h changes critical too unless critical pins its own.

- Treat `group_by: ['...']` as disabling aggregation, not as grouping more thoroughly: the special value must be the sole element and aggregates by all possible labels, so every distinct label set becomes its own group and notification, which is only sensible at very low alert volume or when the downstream system does its own grouping. The same failure arrives gradually when a high-cardinality label (instance, pod, container_id) is added to `group_by`: group count grows toward alert count and the grouping wait stops collapsing an outage into one message. Before accepting a grouping change, estimate groups from a recent alert sample under old and new keys, name the incident boundary the key represents (for example alertname+cluster+service), and flag any key whose group count is close to the alert count. Example: 50 NodeDown alerts from one cluster are 1 group under [alertname, cluster], 50 groups under ['...'] or [alertname, instance], and only the first matches one incident.

- Treat a missing `equal` label as an empty value, not as "does not match", and treat silence expiry as a state change to verify, not as proof of re-notification: if source and target both lack the `equal` label (for example `site`), empty equals empty and one unlabelled source can inhibit every unlabelled target, while missing-versus-present does not match. Before enabling a rule, measure label presence on recent source and target alerts, require the `equal` labels to be present and non-empty on both sides (matcher or validation), and test same-value, different-value, and both-missing cases. When a silence expires on a group that was already notified and is unchanged, Alertmanager can wait for `repeat_interval` instead of paging at expiry, so plan a handover check at expiry and again by the repeat deadline, and report last-notification time rather than assuming the page went out. Example: `equal: [site]` with site-less alerts mutes all of them from one source, and a 2-hour silence ending at 02:00 on an unchanged group with `repeat_interval: 4h` may not re-notify until the repeat window, long after the maintenance window closes.

- Read a missing first notification against `group_wait` before calling it a delivery failure: `group_wait` delays a new group's first notification so related or inhibiting alerts can arrive, and an alert that resolves before the wait ends sends no notification at all, while alerts joining an already-notified group wait for the next `group_interval` tick rather than starting their own wait. Shortening `group_wait` toward zero trades that flap filtering for incomplete first notifications and missed inhibition, so size it to the slowest related rule group or peer, and when auditing, record group creation, join, and resolve times rather than startsAt alone. Example: with group_wait 30s, a 20-second flap pages nobody by design, a second instance joining at 40s rides the group_interval update, and neither absence proves the receiver is broken.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Widen the step size or the hysteresis band when crossings arrive faster than the user can act on them.

- Switch a fast moving watch to a fixed interval summary when single crossing alerts stop adding decisions.
