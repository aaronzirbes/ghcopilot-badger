# Zorg Industries

A fictional Zorg Industries employee ID badge with clearance scans and corporate memos.

## Usage

The app has three screens. Press LEFT or RIGHT to move between them.

- **ID card**: shows your name, role, employee number, clearance level and a
  barcode. Press UP or DOWN to change your role. Press SELECT to change your
  clearance level.
- **Security checkpoint**: press SELECT to run a clearance scan. The case
  lights pulse during the scan. A higher clearance level gives a higher chance
  of "ACCESS GRANTED". OMEGA clearance always passes.
- **Internal memo**: a scrolling ticker of corporate memos. Press UP or DOWN to
  change the memo.

BACK returns to the previous screen. HOME returns to the menu.

## Requirements

No Wi-Fi is needed. The name comes from `CONTACT_NAME` in `secrets.py` (or the
Settings app). If it is empty, the app uses `GITHUB_USERNAME`, then "NEW HIRE".
The employee number is derived from the badge's unique ID. Role, clearance and
the scan count are saved in `/state/zorg_industries.json`.

## Credits

All code and artwork in this app are original. "Zorg Industries" is used as a
fictional company name only; the app contains no third-party logos or artwork.
