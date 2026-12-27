# Art batches

One file per batch run with the `art-pipeline` skill (`.claude/skills/art-pipeline/`):
`<batch>.md`. It keeps what the repository cannot work out for itself - the designer's
word at each stop and the credits spent. Where each item has got to is computed:
`node tools/art-pipeline.mjs <ids>`.

Copy this into a new file:

```markdown
# <batch>: <items>

Kind: building | creature | person | vehicle. Started <date>.

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| First three (sheets, cards or swatches, where there are more) | | |
| A - sheets | | |
| B - models | | |
| Wired in | | |

## Credits

Cap for this job: <credits>, set <date>. Balance then: <credits>. Reserve kept: 15,000.

| Picture | Credits | US cents |
| --- | --- | --- |
| | | |
| **Total** | | |

## Notes

What was turned down and why, slips, anything the next run should know.
```
