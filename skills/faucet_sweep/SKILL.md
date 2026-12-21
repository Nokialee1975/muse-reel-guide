# Run an hourly faucet sweep

## Budget each site and never wait

- Work through the sweep list in order and give each site a small fixed time budget.

- Move on to the next site as soon as the current site uses up its budget.

- Skip a site at once when it asks for a login approval, a human check, or a captcha, and continue with the next site.

- Never wait inside the sweep for the user to approve something, because waiting burns the time budget for every site still to come.

- Leave a stalled site for the next sweep instead of retrying it in the same sweep.

## Cool down a site that reports a limit

- Treat a site that reports it is limited or restricted as out of the sweep until the limit clears, and do not touch it in later sweeps while it reports the limit.

- A limited site is the exception to the next-sweep rule above. A stalled site returns in the next sweep, and a limited site does not.

- Name the limit and the condition that would bring the site back in the sweep report, so the user can clear it.

- Ask the user to clear the limit instead of spending sweep attempts on it.

- Keep claiming the other sites while a limited site cools down.

## Claim and verify each site

- Open each site with `browser.browse` and claim only where the saved login already works.

- Check the claimed amount in the site balance or history and record that figure.

- Treat a header or banner figure as untrusted until the balance confirms it.

- Keep a faucet credit separate from any betting or manual play on the same site.

## Report the sweep per site

- Send one short report per sweep that names each site claimed with its amount.

- List every skipped site with the reason it was skipped.

- Name any site waiting on a user-only action so the user can clear it before the next sweep.

- Say plainly when a sweep claimed nothing.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Split the sweep across two runs when the site list grows past the time budget.

- Ask the user to clear a pending login approval before the next sweep instead of spending sweep time on it.

- Run the sweep again at the next hour for skipped sites instead of retrying them in the same sweep.
