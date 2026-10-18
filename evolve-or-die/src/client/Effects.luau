--!strict
-- Client-only visuals for server Fx events. Every effect is a handful of neon parts that
-- tween out and are destroyed, so nothing accumulates.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Remotes = require(ReplicatedStorage.Shared.Remotes)
local UI = require(script.Parent.UI)

local LIGHTNING = UI.Colors.Lightning
local LIGHTNING_CORE = Color3.fromRGB(200, 235, 255)
local FIRE = UI.Colors.Fire
local BOLT_SEGMENTS = 5
local BOLT_JITTER = 1.4

local Effects = {}

local folder: Folder
local rng = Random.new()

local function neonPart(color: Color3): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Material = Enum.Material.Neon
	p.Color = color
	return p
end

local function fadeAndDestroy(p: BasePart, duration: number, goal: { [string]: any })
	goal.Transparency = 1
	local tween = TweenService:Create(p, TweenInfo.new(duration, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), goal)
	tween.Completed:Once(function()
		p:Destroy()
	end)
	tween:Play()
end

local function bolt(from: Vector3, to: Vector3, radius: number)
	-- Jagged lightning: a few segments with random sideways offsets.
	local points = { from }
	for i = 1, BOLT_SEGMENTS - 1 do
		local t = i / BOLT_SEGMENTS
		local jitter = Vector3.new(rng:NextNumber(-1, 1), rng:NextNumber(-1, 1), rng:NextNumber(-1, 1)) * BOLT_JITTER
		table.insert(points, from:Lerp(to, t) + jitter)
	end
	table.insert(points, to)

	for i = 1, #points - 1 do
		local a, b = points[i], points[i + 1]
		local length = (b - a).Magnitude
		local segment = neonPart(if i % 2 == 0 then LIGHTNING_CORE else LIGHTNING)
		segment.Size = Vector3.new(0.35, 0.35, length)
		segment.CFrame = CFrame.lookAt((a + b) / 2, b)
		segment.Parent = folder
		fadeAndDestroy(segment, 0.18, { Size = Vector3.new(0.05, 0.05, length) })
	end

	-- Fire blast showing the actual damage radius.
	local blast = neonPart(FIRE)
	blast.Shape = Enum.PartType.Ball
	blast.Size = Vector3.one * 1.5
	blast.Transparency = 0.25
	blast.Position = to
	blast.Parent = folder
	fadeAndDestroy(blast, 0.3, { Size = Vector3.one * radius * 2 })
end

local function defeat(position: Vector3, size: number)
	local puff = neonPart(FIRE)
	puff.Size = Vector3.one * size * 1.5
	puff.Transparency = 0.2
	puff.CFrame = CFrame.new(position) * CFrame.Angles(rng:NextNumber(0, 3), rng:NextNumber(0, 3), 0)
	puff.Parent = folder
	fadeAndDestroy(puff, 0.35, { Size = Vector3.one * size * 4, Position = position + Vector3.new(0, 2, 0) })
end

local function levelUpRing()
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local ring = neonPart(LIGHTNING)
	ring.Shape = Enum.PartType.Cylinder
	ring.Size = Vector3.new(0.2, 4, 4)
	ring.CFrame = CFrame.new(root.Position - Vector3.new(0, 2.8, 0)) * CFrame.Angles(0, 0, math.rad(90))
	ring.Transparency = 0.2
	ring.Parent = folder
	fadeAndDestroy(ring, 0.6, { Size = Vector3.new(0.2, 26, 26) })
end

function Effects.init()
	folder = Instance.new("Folder")
	folder.Name = "ClientFx"
	folder.Parent = workspace

	Remotes.get("Fx").OnClientEvent:Connect(function(kind: string, a: any, b: any, c: any)
		if kind == "Bolt" then
			bolt(a, b, c)
		elseif kind == "Defeat" then
			defeat(a, b)
		end
	end)

	local player = Players.LocalPlayer
	local lastLevel = (player:GetAttribute("Level") :: number?) or 1
	player:GetAttributeChangedSignal("Level"):Connect(function()
		local level = (player:GetAttribute("Level") :: number?) or 1
		if level > lastLevel then
			levelUpRing()
		end
		lastLevel = level
	end)
end

return Effects
