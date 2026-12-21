# Bulk Drive rename and merge

## Inventory and classify first

- List the target folder with `/opt/hatch/bin/hatch_gws_cli drive files list` and set pageSize to 1000 so a default page does not silently truncate the list.

- Follow every page token until the listing ends and record the total count before any change.

- Classify each file by its current name and ID into rename, hold and exclude groups and record the count for each group.

- Read the owners field for each file when the folder sits in another account Drive.

## Test then batch by ID

- Rename a small test batch of ten files first and read each result back before the full batch.

- Rename the full batch by file ID and never by name alone so a name collision cannot redirect a rename.

- Keep a verified backup copy of any index sheet before a merge and compare existing columns after the merge.

- Update linked index cells by file ID after the rename and leave a single noted exception when a text mention cannot be linked.

## Verify counts before you report

- Re list the folder after the batch with the same pageSize and page token follow and count the files present.

- Reconcile the before count, the renamed count, the held count and the excluded count and explain any difference.

- Report only files confirmed in the destination with the new name as renamed and list the rest with the reason.

- Report a transient readback failure separately and confirm it with a fresh read before you count it as failed.

## Available connectors

- [Google Drive](/opt/hatch/connectors/google_drive/CONNECTOR.md) for listing, renaming and verifying files in the connected account.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Offer to split the rename by category when one batch will not finish inside the run time budget.

- Offer a pilot merge on a copy of the index sheet when the column match is uncertain.
