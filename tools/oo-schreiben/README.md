# oo-schreiben

Writes an **approved** change list, via OmniOutliner's JavaScript automation, into an **open** document on the Mac the teacher is using. It exists so the teaching-materials bot can apply agreed edits without ad-hoc scripts.

Call it only after the teacher has approved that exact list.

The live tool stays on the teacher's machines. This page is the public contract.

## Flow

1. Is the document open?
2. Check the whole list against the open document (every line id exists, every "old text" matches exactly).
3. If anything does not match: exit 3, **no backup, no write**.
4. Otherwise take a timestamped backup (never overwrite an existing backup).
5. Write the approved changes.
6. Compare before/after and write a proof copy of the XML, plus a run report.

## Change list (JSON)

```json
{
  "aenderungen": [
    {"art": "text", "id": "LINE_ID", "alt": "exact old text", "neu": "new text"},
    {"art": "einfuegen", "bezug_id": "LINE_ID", "bezug_alt": "text of the anchor line", "wo": "nach", "text": "new line"},
    {"art": "verschieben", "id": "LINE_ID", "alt": "exact old text", "bezug_id": "LINE_ID", "bezug_alt": "anchor text", "wo": "vor"},
    {"art": "ebene", "id": "LINE_ID", "alt": "exact old text", "richtung": "einruecken"},
    {"art": "praefix", "id": "LINE_ID", "alt": "exact old text", "wert": "None"}
  ]
}
```

One change per line and list. Other kinds exist in the live tool (for example replacing a figure on a picture-only line, or deleting a line when explicitly approved). They follow the same rule: match first, backup first, then write.

`wo` is one of `vor`, `nach`, `unter_anfang`, `unter_ende`.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Succeeded |
| 2 | Bad input |
| 3 | Old text or id did not match; nothing written, no backup |
| 4 | Backup failed; nothing written |
| 5 | Wrote, but the after-check looks off (backup is in the report; ask the teacher) |

## After a successful write

Copy the proof XML back and run `oo-formatcheck --abschnitt-id` for each edited section. The bot's report names the backup path, the changed lines, and the checker result.

If a sync conflict is visible, or it is unclear whether this Mac has the current document, do not write.
