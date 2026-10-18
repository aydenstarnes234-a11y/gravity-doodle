--!strict
-- Level-up menu: shows the server's offer as three cards. Click/tap, press 1-3, or use a
-- gamepad to pick. The server validates the choice; this only sends (offerId, upgradeId).
-- The game keeps running while the menu is open.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Upgrades = require(ReplicatedStorage.Shared.Upgrades)
local UI = require(script.Parent.UI)

local player = Players.LocalPlayer
local C = UI.Colors

local UpgradeMenu = {}

local KEYS = { Enum.KeyCode.One, Enum.KeyCode.Two, Enum.KeyCode.Three }

function UpgradeMenu.init()
	local upgradeOffer = Remotes.get("UpgradeOffer")
	local chooseUpgrade = Remotes.get("ChooseUpgrade")

	local gui = UI.new("ScreenGui", {
		Name = "UpgradeMenu",
		ResetOnSpawn = false,
		DisplayOrder = 10,
		Enabled = false,
		Parent = player:WaitForChild("PlayerGui"),
	})
	UI.autoScale(gui)

	local root = UI.new("Frame", {
		Parent = gui,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.48),
		Size = UDim2.fromOffset(720, 300),
		BackgroundTransparency = 1,
	})
	UI.new("TextLabel", {
		Parent = root,
		Size = UDim2.new(1, 0, 0, 40),
		BackgroundTransparency = 1,
		FontFace = UI.Font,
		TextSize = 30,
		TextColor3 = C.Text,
		TextStrokeColor3 = C.Lightning,
		TextStrokeTransparency = 0.4,
		Text = "EVOLVE - CHOOSE AN UPGRADE",
	})
	local cardHolder = UI.new("Frame", {
		Parent = root,
		Position = UDim2.fromOffset(0, 52),
		Size = UDim2.new(1, 0, 1, -52),
		BackgroundTransparency = 1,
	})
	local layout = UI.new("UIListLayout", {
		Parent = cardHolder,
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = Enum.HorizontalAlignment.Center,
		VerticalAlignment = Enum.VerticalAlignment.Top,
		Padding = UDim.new(0, 16),
		SortOrder = Enum.SortOrder.LayoutOrder,
	})

	-- Portrait phones stack the cards vertically.
	local camera = UI.camera()
	local portrait = false
	local function updateOrientation()
		local viewport = camera.ViewportSize
		portrait = viewport.Y > viewport.X
		layout.FillDirection = if portrait then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
		root.Size = if portrait then UDim2.fromOffset(340, 560) else UDim2.fromOffset(720, 300)
	end
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(updateOrientation)
	updateOrientation()

	local currentOfferId: number? = nil
	local currentChoices: { string } = {}
	local cards: { TextButton } = {}

	local function choose(index: number)
		local upgradeId = currentChoices[index]
		if currentOfferId == nil or upgradeId == nil then
			return
		end
		chooseUpgrade:FireServer(currentOfferId, upgradeId)
		-- Hide right away; the server sends the next queued offer (or a close) in response.
		currentOfferId = nil
		gui.Enabled = false
	end

	local function clearCards()
		for _, card in cards do
			card:Destroy()
		end
		table.clear(cards)
	end

	local function buildCard(index: number, upgradeId: string): TextButton
		local upgrade = Upgrades.ById[upgradeId]
		local accent = if upgrade.Accent == "Fire" then C.Fire else C.Lightning
		local owned = (player:GetAttribute(`Upgrade_{upgradeId}`) :: number?) or 0
		local cardSize = if portrait then UDim2.fromOffset(340, 150) else UDim2.fromOffset(224, 240)

		local card = UI.new("TextButton", {
			Name = upgradeId,
			LayoutOrder = index,
			Size = cardSize,
			BackgroundColor3 = C.Panel,
			BackgroundTransparency = 0.05,
			AutoButtonColor = true,
			Text = "",
			Selectable = true,
		}, { UI.corner(14), UI.stroke(accent, 2) })
		UI.new("Frame", {
			Parent = card,
			Size = UDim2.new(1, 0, 0, 6),
			BackgroundColor3 = accent,
			BorderSizePixel = 0,
		}, { UI.corner(3) })
		UI.new("TextLabel", {
			Parent = card,
			Position = UDim2.fromOffset(14, 20),
			Size = UDim2.new(1, -28, 0, 30),
			BackgroundTransparency = 1,
			FontFace = UI.Font,
			TextSize = 24,
			TextColor3 = accent,
			TextXAlignment = Enum.TextXAlignment.Left,
			Text = upgrade.Name,
		})
		UI.new("TextLabel", {
			Parent = card,
			Position = UDim2.fromOffset(14, 56),
			Size = UDim2.new(1, -28, 1, -100),
			BackgroundTransparency = 1,
			FontFace = UI.FontRegular,
			TextSize = 18,
			TextWrapped = true,
			TextColor3 = C.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
			Text = upgrade.Description,
		})
		UI.new("TextLabel", {
			Parent = card,
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.new(0, 14, 1, -10),
			Size = UDim2.new(1, -28, 0, 22),
			BackgroundTransparency = 1,
			FontFace = UI.FontRegular,
			TextSize = 15,
			TextColor3 = C.SubText,
			TextXAlignment = Enum.TextXAlignment.Left,
			Text = `[{index}]   Owned: {owned}`,
		})
		card.Activated:Connect(function()
			choose(index)
		end)
		card.Parent = cardHolder
		return card
	end

	upgradeOffer.OnClientEvent:Connect(function(offerId: number?, choices: { string }?)
		clearCards()
		if offerId == nil or choices == nil then
			currentOfferId = nil
			gui.Enabled = false
			return
		end
		currentOfferId = offerId
		currentChoices = {}
		for index, upgradeId in choices do
			if Upgrades.ById[upgradeId] then
				table.insert(currentChoices, upgradeId)
				table.insert(cards, buildCard(index, upgradeId))
			end
		end
		gui.Enabled = true
		if UserInputService.GamepadEnabled and cards[1] then
			GuiService.SelectedObject = cards[1]
		end
	end)

	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or not gui.Enabled then
			return
		end
		local index = table.find(KEYS, input.KeyCode)
		if index then
			choose(index)
		end
	end)
end

return UpgradeMenu
