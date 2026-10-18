--!strict
-- Single place that names every RemoteEvent. The server creates them; clients wait for them.
--   Fx            server -> all clients   (kind, ...) visual effects only, no gameplay
--   UpgradeOffer  server -> client        (offerId, { upgradeId }) or (nil) to close the menu
--   ChooseUpgrade client -> server        (offerId, upgradeId) validated by PlayerState

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local NAMES = { "Fx", "UpgradeOffer", "ChooseUpgrade" }
local FOLDER_NAME = "Remotes"

local Remotes = {}

local function getFolder(): Instance
	if RunService:IsServer() then
		local folder = ReplicatedStorage:FindFirstChild(FOLDER_NAME)
		if not folder then
			folder = Instance.new("Folder")
			folder.Name = FOLDER_NAME
			for _, name in NAMES do
				local remote = Instance.new("RemoteEvent")
				remote.Name = name
				remote.Parent = folder
			end
			folder.Parent = ReplicatedStorage
		end
		return folder :: Instance
	end
	return ReplicatedStorage:WaitForChild(FOLDER_NAME)
end

function Remotes.get(name: string): RemoteEvent
	assert(table.find(NAMES, name), `Unknown remote {name}`)
	return getFolder():WaitForChild(name) :: RemoteEvent
end

return Remotes
