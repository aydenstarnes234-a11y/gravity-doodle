# Evolve or Die: Phase 1 prototype

A small survival arena. You walk around with the standard Roblox controls. Your character fires an automatic lightning bolt with a fire blast at the nearest enemy. Defeated enemies drop XP, and each level-up offers three upgrades. Waves get harder every 30 seconds.

This is a [Rojo](https://rojo.space) project. All gameplay lives in Luau source files. The arena, lighting and UI are built from code at runtime, so the place file needs no hand-placed assets.

## Running it in Roblox Studio

**Option A: build a place file (no live sync)**

```bash
cd evolve-or-die
rojo build -o EvolveOrDie.rbxlx
```

Open `EvolveOrDie.rbxlx` in Studio and press **Play** (F5).

**Option B: live sync into a place**

1. Install the Rojo Studio plugin (Studio → Toolbox / Plugins → "Rojo").
2. `cd evolve-or-die && rojo serve`
3. In Studio, open a new Baseplate place, then click **Rojo → Connect** in the plugin.
4. Delete the template `Baseplate` part (optional; the arena sits on top of it anyway) and press **Play**.

To test mobile layout: in Studio, use **Test → Device** (the phone icon) and pick a phone, in both portrait and landscape.

## Play-test checklist

| # | What to check | Expected |
|---|---|---|
| 1 | Press Play | Dark stone arena, orange floor trim on the boundary, blue-capped corner pillars, blue ring at spawn. No red errors in Output. |
| 2 | Walk / jump to the edge | WASD/thumbstick works. You can't leave the arena (invisible barrier above the low wall). |
| 3 | Wait ~2 s | "WAVE 1" banner. Purple blocky enemies spawn at the edges and walk toward you. |
| 4 | Let one reach you | Health bar drops; you take damage about once every 0.8 s per enemy. |
| 5 | Enemy in range (45 studs) | A blue bolt hits it about once per second, with an orange blast. Enemies flash white when hit, and burst plus drop a blue orb on defeat. |
| 6 | Walk over orbs | XP bar fills. After 5 XP you reach level 2: "LEVEL 2" banner, a blue ring, and the upgrade menu. |
| 7 | Pick an upgrade (click/tap, keys 1-3, or gamepad) | Menu closes. Overcharge = bigger hits, Quickstrike = faster bolts, Firestorm = wider orange blast. "Owned" count goes up on the next offer. |
| 8 | Survive 30 s | "WAVE 2" banner; blue Runners appear. Red Brutes start at wave 3. |
| 9 | Die | "DEFEATED" panel with survival time and level. Respawn after 4 s resets level, upgrades, timer and waves. |

Debug helpers (server-side Command Bar during Play):

```lua
-- Watch your stats change after picking upgrades
print(game.Players:GetPlayers()[1]:GetAttributes())
-- Jump ahead to wave 5
workspace:SetAttribute("Wave", 5) -- HUD only; spawn pacing follows WaveService's own counter
```

## Architecture

```
src/
  shared/      ReplicatedStorage.Shared     pure data + math, used by both sides
    Config        all tunables (arena, player, attack, enemies, XP)
    Progression   XP curve, level-up math
    Upgrades      the three upgrades and how they modify attack stats
    Waves         difficulty curve per wave, enemy type weighting
    Remotes       names and creates the RemoteEvents
  server/      ServerScriptService.Server   all gameplay authority
    Main          boot order
    Systems/
      ArenaBuilder  arena geometry, lighting, collision groups (skips an existing Workspace.Arena)
      Characters    tracks living characters; sets health/speed/collision group on spawn
      PlayerState   per-player stats, XP, level, upgrade offers + validation
      EnemyService  spawning, steering, contact damage, health, defeat
      CombatService the automatic attack (target, damage, blast)
      XPService     orb drops, pickup, expiry
      WaveService   wave clock, spawn pacing, reset when everyone is down
  client/      StarterPlayerScripts.Client  presentation only
    Main          boot
    HUD           timer, wave, health, XP, level, banners, defeat panel
    UpgradeMenu   level-up cards (mouse, touch, keys 1-3, gamepad)
    Effects       bolt / blast / defeat / level-up visuals
    UI            palette + helpers, viewport-based UI scaling
tests/run.luau  unit tests for the shared modules
```

**Server authority.** Targeting, damage, enemy health, XP pickup, levels and upgrade effects all run on the server. The client sends exactly one thing, `ChooseUpgrade(offerId, upgradeId)`. The server accepts it only if `offerId` is the player's oldest pending offer and `upgradeId` is one of the choices that offer contained. Clients can't grant themselves XP or pick upgrades they weren't offered.

**Data flow to the client.** Player attributes (`Level`, `XP`, `XPToNext`, `RunStart`, `Upgrade_*`, …) and Workspace attributes (`Wave`, `WaveStart`) feed the HUD. Health comes from the Humanoid. The survival timer is computed locally from `RunStart` using the synced server clock, so it costs no network traffic. Visuals arrive through one `Fx` RemoteEvent, carrying positions only.

**Performance choices.**
- Enemies use no Humanoids: each is one physics collider driven by `LinearVelocity` + `AlignOrientation`, plus welded cosmetic parts. The server owns their physics, so clients see smooth interpolated motion.
- Each system ticks on a throttled `Heartbeat` accumulator: enemies and XP at 10 Hz, attacks at 20 Hz, waves at 10 Hz. Each tick is one pass over a flat array.
- Removal is swap-remove, so nothing re-indexes.
- Hard caps: 70 enemies alive, 150 orbs (extra XP merges into existing orbs), orbs expire after 60 s.
- Effects are 5-7 short-lived neon parts per attack. Each tween destroys its part on completion. There are no particle emitters or lights.
- Every per-character connection is either on the character (destroyed with it) or explicitly disconnected on respawn.

**Collision.** Enemies and players are in separate collision groups that don't collide. The horde can surround you but can't physically pin you, which matters on mobile.

## Tests

```bash
cd evolve-or-die
./scripts/check.sh   # unit tests + rojo build + strict type check against the Roblox API
```

The type check needs [luau-lsp](https://github.com/JohnnyMorganz/luau-lsp) and its matching `globalTypes.d.luau`; see the script for paths.

## Known limitations (Phase 1)

- Waves are shared by everyone in the server. In multiplayer, a player who respawns mid-run rejoins the current wave at level 1. Waves reset only when everyone is down.
- The game does not pause while the upgrade menu is open. Enemies keep coming, by design for multiplayer.
- No sounds yet (none of the built-in assets fit the style).
- Default Roblox health regen is left on (about 1 HP/s).
- Enemies steer straight at the nearest player, with no pathfinding. The arena is open, so this is fine for now.
