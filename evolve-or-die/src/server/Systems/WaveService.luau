--!strict
-- Shared wave clock. Runs while at least one player is alive; when everyone is down,
-- the arena is cleared and the next spawn starts again from wave 1.
-- Clients read the "Wave" and "WaveStart" attributes on Workspace.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Waves = require(ReplicatedStorage.Shared.Waves)
local Characters = require(script.Parent.Characters)
local EnemyService = require(script.Parent.EnemyService)
local XPService = require(script.Parent.XPService)

local TICK = 0.1

local WaveService = {}

local wave = 0
local waveStartedAt = 0
local nextSpawnAt = 0
local rng = Random.new()

local function setWave(n: number)
	wave = n
	waveStartedAt = os.clock()
	workspace:SetAttribute("Wave", n)
	workspace:SetAttribute("WaveStart", workspace:GetServerTimeNow())
end

local function spawnPoint(roots: { Characters.Entry }): Vector3
	local half = Config.Arena.Size / 2 - Config.Arena.SpawnInset
	local point = Vector3.zero
	for _ = 1, 8 do
		-- Random point on the inner edge of the arena.
		local along = rng:NextNumber(-half, half)
		local edge = if rng:NextInteger(0, 1) == 0 then -half else half
		point = if rng:NextInteger(0, 1) == 0 then Vector3.new(along, 0, edge) else Vector3.new(edge, 0, along)
		local clear = true
		for _, entry in roots do
			local offset = entry.root.Position - point
			if Vector3.new(offset.X, 0, offset.Z).Magnitude < Config.Arena.MinSpawnDistanceFromPlayer then
				clear = false
				break
			end
		end
		if clear then
			break
		end
	end
	return point
end

local function step()
	local roots = Characters.livingRoots()
	if #roots == 0 then
		if wave ~= 0 then
			EnemyService.clearAll()
			XPService.clearAll()
			setWave(0)
		end
		return
	end

	local now = os.clock()
	if wave == 0 then
		setWave(1)
		nextSpawnAt = now + 1.5 -- short breather before the first enemies
	elseif now - waveStartedAt >= Waves.Duration then
		setWave(wave + 1)
	end

	if now < nextSpawnAt then
		return
	end
	local info = Waves.get(wave)
	nextSpawnAt = now + info.spawnInterval
	local room = Config.Enemy.MaxAlive - EnemyService.count()
	for _ = 1, math.min(info.batchSize, room) do
		EnemyService.spawn(Waves.pickType(info, rng:NextNumber()), spawnPoint(roots), info.healthMult, info.speedMult)
	end
end

function WaveService.init()
	setWave(0)
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt)
		accumulator += dt
		if accumulator >= TICK then
			accumulator = 0
			step()
		end
	end)
end

return WaveService
