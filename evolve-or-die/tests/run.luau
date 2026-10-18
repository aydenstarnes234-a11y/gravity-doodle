-- Unit tests for the pure shared modules. Run from evolve-or-die/: luau tests/run.luau

local Config = require("../src/shared/Config")
local Progression = require("../src/shared/Progression")
local Upgrades = require("../src/shared/Upgrades")
local Waves = require("../src/shared/Waves")

local passed, failed = 0, 0
local function test(name: string, fn: () -> ())
	local ok, err = pcall(fn)
	if ok then
		passed += 1
	else
		failed += 1
		print(`FAIL {name}: {err}`)
	end
end
local function eq(a: any, b: any, msg: string?)
	if a ~= b then
		error(`{msg or "expected equal"}: got {a}, want {b}`, 2)
	end
end

test("xp curve starts small and always grows", function()
	eq(Progression.xpToNext(1), 5)
	for level = 1, 100 do
		assert(Progression.xpToNext(level + 1) > Progression.xpToNext(level), `curve flat at {level}`)
	end
end)

test("addXP carries leftovers and handles multi-level gains", function()
	local level, xp, gained = Progression.addXP(1, 0, 4)
	eq(level, 1); eq(xp, 4); eq(gained, 0)
	level, xp, gained = Progression.addXP(1, 4, 1)
	eq(level, 2); eq(xp, 0); eq(gained, 1)
	local big = Progression.xpToNext(1) + Progression.xpToNext(2) + 3
	level, xp, gained = Progression.addXP(1, 0, big)
	eq(level, 3); eq(xp, 3); eq(gained, 2)
end)

local function baseStats(): Upgrades.Stats
	return {
		damage = Config.Attack.BaseDamage,
		interval = Config.Attack.BaseInterval,
		splashRadius = Config.Attack.BaseSplashRadius,
		splashRatio = Config.Attack.BaseSplashRatio,
	}
end

test("each upgrade changes exactly its stat", function()
	local s = baseStats()
	Upgrades.ById.Power.apply(s, Config.Attack.MinInterval)
	eq(s.damage, Config.Attack.BaseDamage * 1.3)
	eq(s.interval, Config.Attack.BaseInterval)

	s = baseStats()
	Upgrades.ById.Haste.apply(s, Config.Attack.MinInterval)
	assert(s.interval < Config.Attack.BaseInterval)
	eq(s.damage, Config.Attack.BaseDamage)

	s = baseStats()
	Upgrades.ById.Blast.apply(s, Config.Attack.MinInterval)
	eq(s.splashRadius, Config.Attack.BaseSplashRadius + 3)
	assert(s.splashRatio > Config.Attack.BaseSplashRatio)
end)

test("haste never goes below the minimum interval", function()
	local s = baseStats()
	for _ = 1, 50 do
		Upgrades.ById.Haste.apply(s, Config.Attack.MinInterval)
	end
	eq(s.interval, Config.Attack.MinInterval)
end)

test("rollChoices returns three distinct valid ids", function()
	for seed = 1, 20 do
		local i = seed
		local choices = Upgrades.rollChoices(3, function(n)
			i = (i * 1103515245 + 12345) % 2147483648
			return (i % n) + 1
		end)
		eq(#choices, 3)
		local seen = {}
		for _, id in choices do
			assert(Upgrades.ById[id], `unknown id {id}`)
			assert(not seen[id], `duplicate {id}`)
			seen[id] = true
		end
	end
end)

test("waves get harder and unlock enemy types", function()
	local w1, w5 = Waves.get(1), Waves.get(5)
	assert(w5.spawnInterval < w1.spawnInterval)
	assert(w5.batchSize > w1.batchSize)
	assert(w5.healthMult > w1.healthMult)
	for roll = 0, 0.999, 0.01 do
		eq(Waves.pickType(w1, roll), "Grunt", "wave 1 is grunts only")
	end
	local seen = {}
	for roll = 0, 0.999, 0.001 do
		seen[Waves.pickType(Waves.get(6), roll)] = true
	end
	assert(seen.Grunt and seen.Runner and seen.Brute, "wave 6 mixes all types")
	for _, entry in w5.weights do
		assert(Config.Enemy.Types[entry.name], `wave references unknown enemy {entry.name}`)
	end
end)

test("pacing stays within the alive cap budget", function()
	for wave = 1, 40 do
		local info = Waves.get(wave)
		assert(info.spawnInterval >= 0.7)
		assert(info.speedMult <= 1.4)
	end
end)

print(`{passed} passed, {failed} failed`)
if failed > 0 then
	error("tests failed")
end
