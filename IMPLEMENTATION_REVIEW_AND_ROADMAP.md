# I.M.P-Node Reintegration Build Review

## Current included systems
- Legacy relationship/progression/streak engine remains intact.
- SnapshotV2 wrapper feeds a larger shell UI.
- Dashboard, Map, Market, Inventory, RPG, Skills, Analytics, Lore, Achievements, Social, Settings, and Log tabs are active.
- Shop, inventory, equip/unequip, reroll, market simulation, skills, lore unlocks, achievements, friend-code social stub, and packet export are wired for local testing.
- First personality path implemented first: Scientist core with female and male presentation variants.

## Fast-path implementation strategy
1. Keep the legacy emotional loop untouched.
2. Expand the wrapper snapshot contract instead of coupling UI directly to engine internals.
3. Reinstate the shell tabs first so every future system has a place to live.
4. Add visible reward loops to every system (items, lore, achievements, social packet, skill levels, market P&L).
5. Treat external connectors as later-phase integrations once the local shell is stable.

## What this build is for
This is a reintegration test shell. It is intended to prove the shape of the final product and let you test all major surfaces quickly.

## Immediate next targets after validation
- Replace analytics textbox with real chart rendering.
- Add item comparison panel and sell flow.
- Add trait/perk trees and corruption-dependent events.
- Add codex categories and encounter archive.
- Add real social sync handshake and privacy toggles.
- Add separate male/female asset pipelines for the Scientist core.
