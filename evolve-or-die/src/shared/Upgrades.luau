--!strict
-- Upgrade definitions. The server applies them; the client reads names/descriptions for the menu.

export type Stats = {
	damage: number,
	interval: number,
	splashRadius: number,
	splashRatio: number,
}

export type Upgrade = {
	Id: string,
	Name: string,
	Description: string,
	Accent: string, -- "Lightning" | "Fire", picks the card color
	apply: (Stats, minInterval: number) -> (),
}

local Upgrades = {}

Upgrades.List = {
	{
		Id = "Power",
		Name = "Overcharge",
		Description = "+30% lightning damage",
		Accent = "Lightning",
		apply = function(stats: Stats, _minInterval: number)
			stats.damage *= 1.3
		end,
	},
	{
		Id = "Haste",
		Name = "Quickstrike",
		Description = "Attack 18% faster",
		Accent = "Lightning",
		apply = function(stats: Stats, minInterval: number)
			stats.interval = math.max(minInterval, stats.interval * 0.82)
		end,
	},
	{
		Id = "Blast",
		Name = "Firestorm",
		Description = "+3 blast radius and +15% blast damage",
		Accent = "Fire",
		apply = function(stats: Stats, _minInterval: number)
			stats.splashRadius += 3
			stats.splashRatio += 0.15
		end,
	},
} :: { Upgrade }

Upgrades.ById = {} :: { [string]: Upgrade }
for _, upgrade in Upgrades.List do
	Upgrades.ById[upgrade.Id] = upgrade
end

-- Picks up to `count` distinct upgrade ids. `random` returns an integer in [1, n].
function Upgrades.rollChoices(count: number, random: (number) -> number): { string }
	local pool = {}
	for _, upgrade in Upgrades.List do
		table.insert(pool, upgrade.Id)
	end
	local choices = {}
	for _ = 1, math.min(count, #pool) do
		table.insert(choices, table.remove(pool, random(#pool)) :: string)
	end
	return choices
end

return Upgrades
