--!strict
-- Tracks living player characters so every system can iterate them cheaply,
-- and applies arena rules (health, speed, collision group) on spawn.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local ArenaBuilder = require(script.Parent.ArenaBuilder)
local PlayerState = require(script.Parent.PlayerState)

export type Entry = { player: Player, root: BasePart, humanoid: Humanoid }

local Characters = {}

local living: { [Player]: Entry } = {}

function Characters.livingRoots(): { Entry }
	local list = {}
	for _, entry in living do
		if entry.humanoid.Health > 0 and entry.root.Parent then
			table.insert(list, entry)
		end
	end
	return list
end

function Characters.anyAlive(): boolean
	for _, entry in living do
		if entry.humanoid.Health > 0 then
			return true
		end
	end
	return false
end

local function setGroup(instance: Instance)
	if instance:IsA("BasePart") then
		instance.CollisionGroup = ArenaBuilder.CollisionGroups.Players
	end
end

local function onCharacterAdded(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	local root = character:WaitForChild("HumanoidRootPart") :: BasePart
	-- The character may have been replaced while we waited.
	if player.Character ~= character then
		return
	end

	humanoid.MaxHealth = Config.Player.MaxHealth
	humanoid.Health = Config.Player.MaxHealth
	humanoid.WalkSpeed = Config.Player.WalkSpeed

	for _, descendant in character:GetDescendants() do
		setGroup(descendant)
	end
	character.DescendantAdded:Connect(setGroup)

	PlayerState.reset(player)
	living[player] = { player = player, root = root, humanoid = humanoid }

	humanoid.Died:Connect(function()
		if living[player] and living[player].humanoid == humanoid then
			living[player] = nil
		end
		PlayerState.markDead(player)
	end)
end

local function onPlayerAdded(player: Player)
	player.CharacterAdded:Connect(function(character)
		onCharacterAdded(player, character)
	end)
	if player.Character then
		task.spawn(onCharacterAdded, player, player.Character)
	end
end

function Characters.init()
	Players.PlayerAdded:Connect(onPlayerAdded)
	for _, player in Players:GetPlayers() do
		onPlayerAdded(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		living[player] = nil
	end)
end

return Characters
