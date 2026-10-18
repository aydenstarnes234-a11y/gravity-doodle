--!strict
-- Gameplay tunables. Pure data: no Roblox APIs, so tests can load it from the Luau CLI.

local Config = {}

Config.Arena = {
	Size = 140, -- playable square, studs per side
	WallHeight = 5,
	WallThickness = 4,
	BarrierHeight = 80, -- invisible wall so players can't jump out
	SpawnInset = 8, -- enemies spawn this far inside the walls
	MinSpawnDistanceFromPlayer = 28,
}

Config.Player = {
	MaxHealth = 100,
	WalkSpeed = 20,
	SpawnForceFieldSeconds = 3,
}

Config.Attack = {
	BaseDamage = 20,
	BaseInterval = 1.0, -- seconds between auto attacks
	MinInterval = 0.2,
	Range = 45, -- how far the bolt can reach
	BaseSplashRadius = 6,
	BaseSplashRatio = 0.5, -- splash damage as a fraction of the bolt damage
	TickRate = 1 / 20,
}

Config.Enemy = {
	TickRate = 1 / 10, -- steering + contact checks, all enemies batched
	MaxAlive = 70,
	ContactRange = 3.5, -- added to the enemy's half width
	ContactCooldown = 0.8,
	KillHeight = -50,
	Types = {
		Grunt = { Health = 30, Speed = 11, Damage = 8, Scale = 1.0, XP = 1 },
		Runner = { Health = 16, Speed = 17, Damage = 5, Scale = 0.8, XP = 1 },
		Brute = { Health = 140, Speed = 8, Damage = 18, Scale = 1.6, XP = 5 },
	},
}

Config.XP = {
	TickRate = 1 / 10,
	PickupRadius = 9,
	Lifetime = 60,
	MaxOrbs = 150,
}

return Config
