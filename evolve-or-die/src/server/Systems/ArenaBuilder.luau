--!strict
-- Builds the arena, lighting and collision groups from code. Skips anything that already exists,
-- so a hand-built "Arena" folder in Workspace is never overwritten.

local Lighting = game:GetService("Lighting")
local PhysicsService = game:GetService("PhysicsService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local STONE = Color3.fromRGB(42, 43, 50)
local STONE_DARK = Color3.fromRGB(26, 27, 33)
local LIGHTNING = Color3.fromRGB(70, 170, 255)
local FIRE = Color3.fromRGB(255, 130, 40)

local ArenaBuilder = {}

ArenaBuilder.CollisionGroups = {
	Players = "Players",
	Enemies = "Enemies",
}

local function part(parent: Instance, props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for key, value in props do
		(p :: any)[key] = value
	end
	p.Parent = parent
	return p
end

local function setupCollisionGroups()
	local groups = ArenaBuilder.CollisionGroups
	for _, name in { groups.Players, groups.Enemies } do
		if not PhysicsService:IsCollisionGroupRegistered(name) then
			PhysicsService:RegisterCollisionGroup(name)
		end
	end
	-- Enemies swarm the player without physically trapping or shoving them.
	PhysicsService:CollisionGroupSetCollidable(groups.Players, groups.Enemies, false)
end

local function setupLighting()
	Lighting.ClockTime = 19.2
	Lighting.Brightness = 1.6
	Lighting.Ambient = Color3.fromRGB(40, 44, 62)
	Lighting.OutdoorAmbient = Color3.fromRGB(60, 64, 90)
	Lighting.EnvironmentDiffuseScale = 0.4
	Lighting.EnvironmentSpecularScale = 0.4

	if not Lighting:FindFirstChildOfClass("Atmosphere") then
		local atmosphere = Instance.new("Atmosphere")
		atmosphere.Density = 0.38
		atmosphere.Offset = 0.1
		atmosphere.Color = Color3.fromRGB(70, 80, 110)
		atmosphere.Decay = Color3.fromRGB(40, 30, 50)
		atmosphere.Glare = 0
		atmosphere.Haze = 1.5
		atmosphere.Parent = Lighting
	end
	if not Lighting:FindFirstChildOfClass("BloomEffect") then
		local bloom = Instance.new("BloomEffect")
		bloom.Intensity = 0.7
		bloom.Size = 24
		bloom.Threshold = 1.4
		bloom.Parent = Lighting
	end
	if not Lighting:FindFirstChildOfClass("ColorCorrectionEffect") then
		local grade = Instance.new("ColorCorrectionEffect")
		grade.Contrast = 0.12
		grade.Saturation = 0.08
		grade.Parent = Lighting
	end
end

local function buildArena(): Folder
	local cfg = Config.Arena
	local size = cfg.Size
	local half = size / 2

	local arena = Instance.new("Folder")
	arena.Name = "Arena"

	-- Ground beyond the walls so the arena doesn't float in a void.
	part(arena, {
		Name = "Outskirts",
		Size = Vector3.new(800, 4, 800),
		Position = Vector3.new(0, -6, 0),
		Material = Enum.Material.Basalt,
		Color = STONE_DARK,
	})

	part(arena, {
		Name = "Floor",
		Size = Vector3.new(size + cfg.WallThickness * 2, 4, size + cfg.WallThickness * 2),
		Position = Vector3.new(0, -2, 0),
		Material = Enum.Material.Slate,
		Color = STONE,
	})

	-- Central dais with a lightning ring marks the spawn.
	part(arena, {
		Name = "Dais",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.4, 22, 22),
		CFrame = CFrame.new(0, 0.2, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Material = Enum.Material.Slate,
		Color = STONE_DARK,
		CanCollide = false, -- decorative; a lip here would snag the frictionless enemy colliders
	})
	part(arena, {
		Name = "DaisRing",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.3, 23, 23),
		CFrame = CFrame.new(0, 0.1, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Material = Enum.Material.Neon,
		Color = LIGHTNING,
		CanCollide = false,
	})

	-- Walls, a fire-colored boundary trim on the floor, and invisible barriers.
	local wallLength = size + cfg.WallThickness * 2
	local sides = {
		{ Vector3.new(0, 0, -half - cfg.WallThickness / 2), Vector3.new(wallLength, 0, cfg.WallThickness) },
		{ Vector3.new(0, 0, half + cfg.WallThickness / 2), Vector3.new(wallLength, 0, cfg.WallThickness) },
		{ Vector3.new(-half - cfg.WallThickness / 2, 0, 0), Vector3.new(cfg.WallThickness, 0, wallLength) },
		{ Vector3.new(half + cfg.WallThickness / 2, 0, 0), Vector3.new(cfg.WallThickness, 0, wallLength) },
	}
	for i, side in sides do
		local center, footprint = side[1], side[2]
		part(arena, {
			Name = `Wall{i}`,
			Size = footprint + Vector3.new(0, cfg.WallHeight, 0),
			Position = center + Vector3.new(0, cfg.WallHeight / 2, 0),
			Material = Enum.Material.Slate,
			Color = STONE_DARK,
		})
		part(arena, {
			Name = `Barrier{i}`,
			Size = footprint + Vector3.new(0, cfg.BarrierHeight, 0),
			Position = center + Vector3.new(0, cfg.BarrierHeight / 2, 0),
			Transparency = 1,
			CanQuery = false,
		})
		-- Trim strip on the floor just inside each wall: the visible edge of the play area.
		local inward = -center.Unit * (cfg.WallThickness / 2 + 0.5)
		local trimFootprint = if footprint.X > footprint.Z
			then Vector3.new(size, 0.1, 1)
			else Vector3.new(1, 0.1, size)
		part(arena, {
			Name = `Trim{i}`,
			Size = trimFootprint,
			Position = center + inward + Vector3.new(0, 0.05, 0),
			Material = Enum.Material.Neon,
			Color = FIRE,
			CanCollide = false,
			CanQuery = false,
		})
	end

	-- Corner pillars with lightning caps.
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			local base = Vector3.new(sx * (half + cfg.WallThickness / 2), 0, sz * (half + cfg.WallThickness / 2))
			part(arena, {
				Name = "Pillar",
				Size = Vector3.new(7, 14, 7),
				Position = base + Vector3.new(0, 7, 0),
				Material = Enum.Material.Slate,
				Color = STONE_DARK,
			})
			part(arena, {
				Name = "PillarCap",
				Size = Vector3.new(5, 1, 5),
				Position = base + Vector3.new(0, 14.5, 0),
				Material = Enum.Material.Neon,
				Color = LIGHTNING,
				CanCollide = false,
			})
		end
	end

	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "ArenaSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(6, 0.2, 6)
	spawn.Position = Vector3.new(0, 0.5, 0)
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Neutral = true
	spawn.Duration = Config.Player.SpawnForceFieldSeconds
	spawn.Parent = arena

	arena.Parent = workspace
	return arena
end

function ArenaBuilder.build()
	setupCollisionGroups()
	setupLighting()
	if not workspace:FindFirstChild("Arena") then
		buildArena()
	end
end

return ArenaBuilder
