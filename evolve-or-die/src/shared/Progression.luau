--!strict
-- XP curve and level math. Pure functions, shared by server (authority) and client (display).

local Progression = {}

function Progression.xpToNext(level: number): number
	local n = level - 1
	return 5 + n * 3 + math.floor(n ^ 1.4)
end

-- Returns the new level, the leftover XP inside that level, and how many levels were gained.
function Progression.addXP(level: number, xp: number, amount: number): (number, number, number)
	xp += amount
	local gained = 0
	while xp >= Progression.xpToNext(level) do
		xp -= Progression.xpToNext(level)
		level += 1
		gained += 1
	end
	return level, xp, gained
end

return Progression
