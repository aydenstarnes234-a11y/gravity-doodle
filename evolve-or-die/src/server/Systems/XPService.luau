--!strict
-- XP orbs: dropped by defeated enemies, collected by walking near them (server-checked).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Characters = require(script.Parent.Characters)
local PlayerState = require(script.Parent.PlayerState)

type Orb = { part: Part, value: number, expiresAt: number }

local ORB_COLOR = Color3.fromRGB(90, 200, 255)

local XPService = {}

local orbs: { Orb } = {}
local folder: Folder

local function orbSize(value: number): number
	return math.min(2.4, 0.9 + value * 0.12)
end

local function removeAt(index: number)
	local orb = orbs[index]
	orb.part:Destroy()
	-- Swap-remove: order doesn't matter and this stays O(1).
	orbs[index] = orbs[#orbs]
	orbs[#orbs] = nil
end

function XPService.spawnOrb(position: Vector3, value: number)
	if #orbs >= Config.XP.MaxOrbs then
		-- At the cap, fold the value into an existing orb instead of losing it.
		local orb = orbs[math.random(#orbs)]
		orb.value += value
		local size = orbSize(orb.value)
		orb.part.Size = Vector3.new(size, size, size)
		return
	end
	local size = orbSize(value)
	local part = Instance.new("Part")
	part.Name = "XPOrb"
	part.Shape = Enum.PartType.Ball
	part.Size = Vector3.new(size, size, size)
	part.Material = Enum.Material.Neon
	part.Color = ORB_COLOR
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Position = Vector3.new(position.X, 1.2, position.Z)
	part.Parent = folder
	table.insert(orbs, { part = part, value = value, expiresAt = os.clock() + Config.XP.Lifetime })
end

function XPService.clearAll()
	for i = #orbs, 1, -1 do
		removeAt(i)
	end
end

local function step()
	local now = os.clock()
	local roots = Characters.livingRoots()
	local radius = Config.XP.PickupRadius
	for i = #orbs, 1, -1 do
		local orb = orbs[i]
		if now >= orb.expiresAt then
			removeAt(i)
			continue
		end
		local pos = orb.part.Position
		for _, entry in roots do
			local offset = entry.root.Position - pos
			if Vector3.new(offset.X, 0, offset.Z).Magnitude <= radius then
				PlayerState.addXP(entry.player, orb.value)
				removeAt(i)
				break
			end
		end
	end
end

function XPService.init()
	folder = Instance.new("Folder")
	folder.Name = "XPOrbs"
	folder.Parent = workspace

	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt)
		accumulator += dt
		if accumulator >= Config.XP.TickRate then
			accumulator = 0
			step()
		end
	end)
end

return XPService
