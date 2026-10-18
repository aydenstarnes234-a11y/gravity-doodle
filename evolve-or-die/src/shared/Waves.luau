--!strict
-- Wave difficulty curve. Pure functions so the pacing can be unit tested.

export type WaveInfo = {
	spawnInterval: number,
	batchSize: number,
	healthMult: number,
	speedMult: number,
	weights: { { name: string, weight: number } },
}

local Waves = {}

Waves.Duration = 30 -- seconds per wave

function Waves.get(wave: number): WaveInfo
	local t = wave - 1
	return {
		spawnInterval = math.max(0.7, 2.2 - t * 0.15),
		batchSize = 2 + math.floor(t * 0.6),
		healthMult = 1 + t * 0.2,
		speedMult = math.min(1.4, 1 + t * 0.04),
		weights = {
			{ name = "Grunt", weight = 1 },
			{ name = "Runner", weight = if wave >= 2 then 0.3 + t * 0.05 else 0 },
			{ name = "Brute", weight = if wave >= 3 then 0.06 + t * 0.02 else 0 },
		},
	}
end

-- `roll` is a number in [0, 1).
function Waves.pickType(info: WaveInfo, roll: number): string
	local total = 0
	for _, entry in info.weights do
		total += entry.weight
	end
	local target = roll * total
	for _, entry in info.weights do
		target -= entry.weight
		if target < 0 then
			return entry.name
		end
	end
	return info.weights[1].name
end

return Waves
