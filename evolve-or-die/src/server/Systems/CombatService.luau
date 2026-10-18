--!strict
-- The automatic attack, "Storm Bolt": a lightning bolt hits the nearest enemy in range and
-- bursts into a fire blast that damages everything around the target. Fully server-side;
-- clients only receive an Fx event to draw it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Characters = require(script.Parent.Characters)
local EnemyService = require(script.Parent.EnemyService)
local PlayerState = require(script.Parent.PlayerState)

local CombatService = {}

local fx: RemoteEvent

local function attack(entry: Characters.Entry, state: PlayerState.State, now: number)
	local origin = entry.root.Position + Vector3.new(0, 1.5, 0)
	local target = EnemyService.findNearest(origin, Config.Attack.Range)
	if not target then
		return -- keep the attack ready until something is in range
	end
	state.nextAttackAt = now + state.stats.interval

	local stats = state.stats
	local impact = target.root.Position
	local splashDamage = stats.damage * stats.splashRatio
	-- Gather the blast first: the primary hit may remove the target from the list.
	local caught = EnemyService.inRadius(impact, stats.splashRadius)

	EnemyService.damage(target, stats.damage)
	for _, enemy in caught do
		if enemy ~= target then
			EnemyService.damage(enemy, splashDamage)
		end
	end

	fx:FireAllClients("Bolt", origin, impact, stats.splashRadius)
end

local function step()
	local now = os.clock()
	for _, entry in Characters.livingRoots() do
		local state = PlayerState.get(entry.player)
		if state and state.alive and now >= state.nextAttackAt then
			attack(entry, state, now)
		end
	end
end

function CombatService.init()
	fx = Remotes.get("Fx")
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt)
		accumulator += dt
		if accumulator >= Config.Attack.TickRate then
			accumulator = 0
			step()
		end
	end)
end

return CombatService
