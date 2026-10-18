--!strict
-- Enemies are lightweight physics models (no Humanoid): one collider part driven by a
-- LinearVelocity, with welded cosmetic parts. All steering and contact damage runs in one
-- batched loop at Config.Enemy.TickRate; physics interpolation keeps movement smooth between ticks.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local ArenaBuilder = require(script.Parent.ArenaBuilder)
local Characters = require(script.Parent.Characters)
local XPService = require(script.Parent.XPService)

export type Enemy = {
	model: Model,
	root: Part,
	velocity: LinearVelocity,
	facing: AlignOrientation,
	visuals: { { part: BasePart, color: Color3 } },
	health: number,
	speed: number,
	damage: number,
	xp: number,
	halfWidth: number,
	lastContact: number,
	alive: boolean,
}

local LOOKS = {
	Grunt = { body = Color3.fromRGB(70, 40, 70), eyes = Color3.fromRGB(255, 80, 60) },
	Runner = { body = Color3.fromRGB(40, 60, 80), eyes = Color3.fromRGB(110, 210, 255) },
	Brute = { body = Color3.fromRGB(90, 35, 30), eyes = Color3.fromRGB(255, 160, 40) },
}
local HIT_FLASH = Color3.fromRGB(255, 255, 255)

local EnemyService = {}

local enemies: { Enemy } = {}
local templates: { [string]: Model } = {}
local folder: Folder
local fx: RemoteEvent

local function weldedPart(model: Model, root: BasePart, name: string, size: Vector3, offset: CFrame, color: Color3, material: Enum.Material): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.Color = color
	p.Material = material
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CFrame = root.CFrame * offset
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = p
	weld.Parent = p
	p.Parent = model
	return p
end

-- A blocky humanoid silhouette: legs, torso, arms, head and a glowing visor.
local function buildTemplate(typeName: string): Model
	local stats = Config.Enemy.Types[typeName]
	local look = LOOKS[typeName]
	local s = stats.Scale

	local model = Instance.new("Model")
	model.Name = typeName

	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.new(2, 5, 1.4) * s
	root.Transparency = 1
	root.CanQuery = false
	root.CanTouch = false
	root.CollisionGroup = ArenaBuilder.CollisionGroups.Enemies
	root.CustomPhysicalProperties = PhysicalProperties.new(1, 0, 0, 100, 100)
	root.Parent = model
	model.PrimaryPart = root

	local dark = look.body:Lerp(Color3.new(0, 0, 0), 0.35)
	weldedPart(model, root, "Legs", Vector3.new(2, 2, 1) * s, CFrame.new(0, -1.5 * s, 0), dark, Enum.Material.SmoothPlastic)
	weldedPart(model, root, "Torso", Vector3.new(2, 2, 1) * s, CFrame.new(0, 0.5 * s, 0), look.body, Enum.Material.SmoothPlastic)
	weldedPart(model, root, "ArmL", Vector3.new(0.9, 2, 0.9) * s, CFrame.new(-1.45 * s, 0.5 * s, 0), dark, Enum.Material.SmoothPlastic)
	weldedPart(model, root, "ArmR", Vector3.new(0.9, 2, 0.9) * s, CFrame.new(1.45 * s, 0.5 * s, 0), dark, Enum.Material.SmoothPlastic)
	weldedPart(model, root, "Head", Vector3.new(1.3, 1.3, 1.3) * s, CFrame.new(0, 2.15 * s, 0), look.body, Enum.Material.SmoothPlastic)
	weldedPart(model, root, "Visor", Vector3.new(1.1, 0.25, 0.1) * s, CFrame.new(0, 2.25 * s, -0.66 * s), look.eyes, Enum.Material.Neon)

	local attachment = Instance.new("Attachment")
	attachment.Name = "Drive"
	attachment.Parent = root

	local velocity = Instance.new("LinearVelocity")
	velocity.Name = "Velocity"
	velocity.Attachment0 = attachment
	velocity.RelativeTo = Enum.ActuatorRelativeTo.World
	velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
	velocity.PrimaryTangentAxis = Vector3.xAxis
	velocity.SecondaryTangentAxis = Vector3.zAxis
	velocity.PlaneVelocity = Vector2.zero
	velocity.MaxForce = math.huge
	velocity.Parent = root

	local facing = Instance.new("AlignOrientation")
	facing.Name = "Facing"
	facing.Mode = Enum.OrientationAlignmentMode.OneAttachment
	facing.Attachment0 = attachment
	facing.RigidityEnabled = true
	facing.Parent = root

	return model
end

local function getTemplate(typeName: string): Model
	local template = templates[typeName]
	if not template then
		template = buildTemplate(typeName)
		templates[typeName] = template
	end
	return template
end

local function removeAt(index: number)
	local enemy = enemies[index]
	enemy.alive = false
	enemy.model:Destroy()
	enemies[index] = enemies[#enemies]
	enemies[#enemies] = nil
end

local function flash(enemy: Enemy)
	for _, visual in enemy.visuals do
		visual.part.Color = HIT_FLASH
	end
	task.delay(0.08, function()
		if not enemy.alive then
			return
		end
		for _, visual in enemy.visuals do
			visual.part.Color = visual.color
		end
	end)
end

function EnemyService.spawn(typeName: string, position: Vector3, healthMult: number, speedMult: number)
	local stats = Config.Enemy.Types[typeName]
	local model = getTemplate(typeName):Clone()
	local root = model.PrimaryPart :: Part

	local visuals = {}
	for _, child in model:GetChildren() do
		if child:IsA("BasePart") and child ~= root and child.Name ~= "Visor" then
			table.insert(visuals, { part = child, color = child.Color })
		end
	end

	model:PivotTo(CFrame.new(position + Vector3.new(0, root.Size.Y / 2 + 0.5, 0)))
	model.Parent = folder
	root:SetNetworkOwner(nil) -- server simulates enemies; clients only render them

	table.insert(enemies, {
		model = model,
		root = root,
		velocity = root:FindFirstChild("Velocity") :: LinearVelocity,
		facing = root:FindFirstChild("Facing") :: AlignOrientation,
		visuals = visuals,
		health = stats.Health * healthMult,
		speed = stats.Speed * speedMult,
		damage = stats.Damage,
		xp = stats.XP,
		halfWidth = root.Size.X / 2,
		lastContact = 0,
		alive = true,
	})
end

-- Applies damage; returns true if this hit defeated the enemy.
function EnemyService.damage(enemy: Enemy, amount: number): boolean
	if not enemy.alive then
		return false
	end
	enemy.health -= amount
	if enemy.health > 0 then
		flash(enemy)
		return false
	end
	local index = table.find(enemies, enemy)
	local position = enemy.root.Position
	if index then
		removeAt(index)
	end
	fx:FireAllClients("Defeat", position, enemy.halfWidth)
	XPService.spawnOrb(position, enemy.xp)
	return true
end

function EnemyService.findNearest(position: Vector3, maxRange: number): Enemy?
	local best, bestDist = nil, maxRange
	for _, enemy in enemies do
		local dist = (enemy.root.Position - position).Magnitude
		if dist < bestDist then
			best, bestDist = enemy, dist
		end
	end
	return best
end

function EnemyService.inRadius(position: Vector3, radius: number): { Enemy }
	local found = {}
	for _, enemy in enemies do
		local offset = enemy.root.Position - position
		-- Flat distance plus the enemy's width so big enemies are easier to catch.
		if Vector3.new(offset.X, 0, offset.Z).Magnitude <= radius + enemy.halfWidth then
			table.insert(found, enemy)
		end
	end
	return found
end

function EnemyService.count(): number
	return #enemies
end

function EnemyService.clearAll()
	for i = #enemies, 1, -1 do
		removeAt(i)
	end
end

local function step()
	local roots = Characters.livingRoots()
	local now = os.clock()
	for i = #enemies, 1, -1 do
		local enemy = enemies[i]
		local pos = enemy.root.Position
		if pos.Y < Config.Enemy.KillHeight then
			removeAt(i)
			continue
		end

		local target: Characters.Entry? = nil
		local bestDist = math.huge
		for _, entry in roots do
			local dist = (entry.root.Position - pos).Magnitude
			if dist < bestDist then
				target, bestDist = entry, dist
			end
		end

		if not target then
			enemy.velocity.PlaneVelocity = Vector2.zero
			continue
		end

		local offset = target.root.Position - pos
		local flat = Vector3.new(offset.X, 0, offset.Z)
		local flatDist = flat.Magnitude
		local reach = enemy.halfWidth + Config.Enemy.ContactRange
		if flatDist > 0.5 then
			local dir = flat / flatDist
			-- Slow to a crawl when touching so the horde doesn't jitter on top of the player.
			local speed = if flatDist < reach * 0.6 then enemy.speed * 0.2 else enemy.speed
			enemy.velocity.PlaneVelocity = Vector2.new(dir.X, dir.Z) * speed
			enemy.facing.CFrame = CFrame.lookAt(Vector3.zero, dir)
		end

		if flatDist <= reach and math.abs(offset.Y) < 6 and now - enemy.lastContact >= Config.Enemy.ContactCooldown then
			enemy.lastContact = now
			target.humanoid:TakeDamage(enemy.damage)
		end
	end
end

function EnemyService.init()
	fx = Remotes.get("Fx")
	folder = Instance.new("Folder")
	folder.Name = "Enemies"
	folder.Parent = workspace

	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt)
		accumulator += dt
		if accumulator >= Config.Enemy.TickRate then
			accumulator = 0
			step()
		end
	end)
end

return EnemyService
