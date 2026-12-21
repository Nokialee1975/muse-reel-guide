# Port a Dice strategy across pick sites

## Find the Strategy mode before you conclude it is missing

- Open the Dice page with `browser.browse` and look for the mode control before you read any condition.

- Move the mode control through every position it offers, including the rightmost position, and read the mode name at each position.

- Do not conclude that a site has no Strategy mode from tab labels or from the first view alone, because the mode can hide at one end of a toggle.

- Reload the page and check the control again when the first view shows Manual only.

- Treat a Strategy mode found on one sister site as a reason to check the same control position on the others, and check each site on its own before you report it.

## Port the strategy and verify by read back

- Copy the conditions one by one from the source strategy, and keep the source list beside the new strategy while you work.

- Confirm the currency for the run before you start it, and do not assume it matches the previous run.

- Apply the strategy card first and then read the currency again, because applying a card switches the currency to the currency saved on that card.

- Record the currency you read after the Apply step and use only that currency for the run.

- Leave the page once after you save, then return and reload it, because an edit can fail to persist until you leave the page.

- Scroll through the whole saved strategy list before you report that a card is missing or that a save failed, because a card can sit below the first view.

- When the first view does not show the card, scroll to the bottom and read every entry before you conclude it is absent.

- Read back every condition on the reloaded page and compare each one with the source list.

- Fix every mismatch before you run the strategy, and read back the fixed conditions a second time.

## Check each condition before you run it

- Read the trigger and the action of every condition, and check that the target field matches the source, such as a Bets target rather than a streak target.

- Flag any stop condition that is always true, such as a loss threshold set to zero, and correct it before you run the strategy.

- Check the balance in the balance or history view rather than trusting a header figure, and record the verified balance before you start.

- Compare every absolute stop amount with the verified balance in the run currency before you start.

- Do not start the run when the loss stop is larger than the balance, because that stop can never fire and the bet can escalate until the balance is gone.

- Do not start the run when the profit stop is out of reach for the balance at hand, and rescale the stops to the balance or refuse the run instead.

## Check the per-site limits before you scale a strategy

- Verify the minimum bet on the site you are about to use, and do not carry the minimum from another site.

- Treat the Polpick minimum of 0.00001 as Polpick only, because the Litepick minimum found was 0.00000010.

- Check every scaled bet against that site minimum before you create the card, and rescale the bet or refuse the card when the bet falls below it.

- Treat First streak on a pick site as firing only on the very first streak, because that is how it has behaved on the pick sites.

- When a First streak condition does not fire as expected on a pick site, rewrite it as a lower than condition, such as lower than 2, and read it back before you run it.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask the user to open the Dice page in their own browser when the live browser cannot reach the control, and read back what they show you.

- Port to one site first and verify it fully before you copy the same strategy to the other sister sites.
